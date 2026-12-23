"""Exploratory M3 transitions. All bootstrap draws keep complete blocks intact."""
import csv
import gzip
from itertools import combinations

import numpy as np

from .m3_retrospective import ARMS, FOCAL, HEADER, N, OUT, STATES, TIMES, classify

BLOCKS = 800
DRAWS = 20_000
SEED = 32_000_000


def read():
    shape = (BLOCKS, len(ARMS), N, len(FOCAL), len(TIMES))
    states = np.empty(shape, dtype=np.int8)
    exposures = np.empty(shape[:-1]+(5,), dtype=np.int16)
    with gzip.open(OUT/"snapshots.csv.gz", "rt") as f:
        records = csv.DictReader(f)
        if records.fieldnames != HEADER:
            raise ValueError("incorrect snapshot header")
        for index, row in zip(np.ndindex(shape), records, strict=True):
            b, a, i, j, t = index
            expected = (b,ARMS[a],i,FOCAL[j],TIMES[t])
            if (int(row["block"]),row["arm"],int(row["pair"]),int(row["offer"]),
                    int(row["round"])) != expected:
                raise ValueError("misordered trajectories")
            if classify(*(float(row[x]) for x in HEADER[6:10])) != row["state"]:
                raise ValueError("inconsistent preference")
            states[index] = STATES.index(row["state"])
            window_counts = tuple(int(row[x]) for x in HEADER[11:])
            if t == 0:
                exposures[index[:-1]] = window_counts
            elif tuple(exposures[index[:-1]]) != window_counts:
                raise ValueError("inconsistent exposure records")
            if t > 0:
                end = (None,1,2,4,5)[t]
                if sum(window_counts[:end]) != int(row["visits"]):
                    raise ValueError("inconsistent cumulative count")
    if not np.array_equal(exposures[:, :2], exposures[:, 2:]):
        raise ValueError("M3 donor and recipient exposure mismatch")
    return states, exposures


def weights(draws=DRAWS, n=BLOCKS, seed=SEED):
    """Count resampled block IDs. Reuse the same indices for all summary rows."""
    rng = np.random.default_rng(seed)
    result = np.empty((draws,n), np.uint8)
    for start in range(0,draws,250):
        batch = result[start:start+250]
        index = rng.integers(n,size=batch.shape) + np.arange(len(batch))[:,None]*n
        counts = np.bincount(index.ravel(), minlength=batch.size)
        if counts.max() > 255:
            raise ValueError("resampling multiplicity overflow")
        batch[:] = counts.reshape(batch.shape)
    return result


def bootstrap(w, x, y):
    """Recompute ratios of totals, never mean conditional probabilities by block."""
    values = np.hstack((x,y)).astype(float)
    ratios = np.empty((len(w), x.shape[1]))
    for start in range(0,len(w),500):
        batch = w[start:start+500].astype(float)
        num, den = np.hsplit(batch @ values, 2)
        ratios[start:start+len(batch)] = np.divide(
            num, den, out=np.full_like(num,np.nan), where=den!=0)
    empty = np.isnan(ratios).sum(0)
    limits = np.quantile(ratios,[.025,.975],axis=0,method="linear")
    for missing, (lo,hi) in zip(empty,limits.T):
        yield dict(empty_draws=missing,lo=lo if not missing else "",hi=hi if not missing else "")


def export(name, data, w):
    rows = []
    indices = []
    for r,x,y in data:
        if y.sum():
            indices.append((len(rows),x,y))
        rows.append(r | dict(empty_draws=len(w),lo="",hi=""))
    for j in range(0,len(indices),64):
        row_ids, num, den = zip(*indices[j:j+64])
        limits = bootstrap(w,np.column_stack(num),np.column_stack(den))
        for pos, ci in zip(row_ids,limits,strict=True):
            rows[pos].update(ci)
    with (OUT/name).open("w",newline="") as stream:
        output = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        output.writeheader()
        output.writerows(rows)


def prop(key, eligible, event):
    den = eligible.sum(axis=(1,2))
    num = (eligible & event).sum(axis=(1,2))
    n, count = den.sum(), num.sum()
    row = key | dict(count=count,n=n,rate=count/n if n else "",contributing_blocks=(den>0).sum())
    return row,num,den


def report():
    states, exposures = read()
    evolution, transitions, exposure, counts, checks = [], [], [], [], []
    for a,arm in enumerate(ARMS):
        for label, offer in [("pooled",slice(None)),("6",slice(0,1)),("9",slice(1,2))]:
            key = dict(arm=arm,offer=label)
            s = states[:,a,:,offer]
            v = exposures[:,a,:,offer]
            full = np.ones(s.shape[:-1],dtype=bool)
            for t,time in enumerate(TIMES):
                for z,state in enumerate(STATES):
                    evolution.append(prop(key|dict(round=time,state=state),full,s[...,t]==z))
            for t,u in combinations(range(len(TIMES)),2):
                for z,initial in enumerate(STATES):
                    for h,final in enumerate(STATES):
                        row = key|dict(start=TIMES[t],end=TIMES[u],initial=initial,final=final)
                        transitions.append(prop(row,s[...,t]==z,s[...,u]==h))
            aa, rr = s[...,1]==0, s[...,-1]==3
            if label == "pooled":
                counts.append((aa.sum(),(aa&rr).sum()))
                totals = aa.sum((1,2))
                events = (aa&rr).sum((1,2))
                for block,(den,num) in enumerate(zip(totals,events)):
                    checks.append(dict(block=block,arm=arm,strict_AA=den,AA_to_RR=num))
                p = events.sum()/totals.sum()
                se = np.std(events-p*totals,ddof=1)/np.mean(totals)/np.sqrt(BLOCKS)
                print(f"{arm}: eligible {aa.sum()}, RR {(aa&rr).sum()}, AA per block "
                      f"{totals.mean():.4f} (SD {totals.std(ddof=1):.4f}), "
                      f"range {totals.min()}..{totals.max()}, ratio SE {se:.6f}",flush=True)
            groups = {"all":full,**{state:s[...,1]==z for z,state in enumerate(STATES)},
                      "AA_to_AA":aa & (s[...,-1]==0),"AA_to_RR":aa & rr}
            for group,mask in groups.items():
                den = mask.sum((1,2))
                for j,window in enumerate(HEADER[11:]):
                    raw = v[...,j][mask]
                    quantiles = (np.quantile(raw,[0,.1,.25,.5,.75,.9,.95,1],method="linear")
                                 if raw.size else [""]*8)
                    data = dict(zip(("min","p10","p25","median","p75","p90","p95","max"),quantiles))
                    data.update(n=raw.size, contributing_blocks=(den>0).sum(),
                                mean=raw.mean() if raw.size else "",
                                le40=(raw<=40).mean() if raw.size else "",
                                ge180=(raw>=180).mean() if raw.size else "")
                    row = key|dict(stratum=group,window=window)|data
                    exposure.append((row,(v[...,j]*mask).sum((1,2)),den))
    fixed_rr = states[:,0,:,:,1]==3
    created = fixed_rr & (states[:,0,:,:,-1]==0)
    print("Fixed RR and RR -> AA:",fixed_rr.sum(),created.sum(),flush=True)
    if counts != [(4228,2522),(4542,586),(4427,739),(4668,503)] or fixed_rr.sum()!=8471 or created.any():
        raise ValueError("M3 transition counts conflict with the exploratory finding")
    with (OUT/"eligibility.csv").open("w",newline="") as stream:
        output = csv.DictWriter(stream,fieldnames=list(checks[0]),lineterminator="\n")
        output.writeheader()
        output.writerows(checks)
    w = weights()
    export("exposure.csv",exposure,w)
    export("evolution.csv",evolution,w)
    export("transitions.csv",transitions,w)


if __name__ == "__main__":
    report()
