"""Prospective H5 inference on sealed, paired M3b records."""
import argparse
import csv
import gzip
import io
import json
import math
import os
from contextlib import contextmanager
from pathlib import Path
from statistics import NormalDist

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np

from .m3b_eval import (ARMS, CHECKPOINT, END, FOCAL, FORKS, M, METRICS, N, STATES,
                       TIMES, UNIQUE, evaluate)

CONFIG = json.loads(Path("configs/m3b.json").read_text())
DRAWS, SEED = CONFIG["bootstrap_draws"], CONFIG["bootstrap_seed"]
CONTRASTS = tuple(f"{s}{i}-{s}{j}" for s in ("","K","H")
                  for i,j in (("E","C"),("L","C"),("E","L")))
COMPARISONS = (*ARMS,*CONTRASTS,"high_minus_standard","high_timing_shift")
ORIENTATIONS = {"pooled": slice(None), "6": slice(0,1), "9": slice(1,2)}
SCOPES = ("all", "AA", "RR", "AR", "RA", "tie")
FLOW = (*STATES, "margin_A", "margin_B", "visits")
MARKETS = 3*END+len(FOCAL)*len(FORKS)*(END-CHECKPOINT)


@contextmanager
def zipped(path):
    with path.open("wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as gz:
        with io.TextIOWrapper(gz, encoding="utf-8", newline="") as stream:
            yield stream


def write_table(path, rows):
    with path.open("w", newline="") as stream:
        out = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def decision(lo, hi):
    if lo is None or hi is None:
        return "not_estimable"
    if lo > 0:
        return "support"
    if hi < 0:
        return "entrenchment"
    return "inconclusive"


def contrasts(x):
    """Apply all contrasts to *numerators* with one common denominator per block."""
    arms = dict(zip(ARMS, np.moveaxis(x,1,0), strict=True))
    for label in CONTRASTS:
        a,b = label.split("-")
        arms[label] = arms[a]-arms[b]
    arms["high_minus_standard"] = arms["HE-HC"]-arms["E-C"]
    arms["high_timing_shift"] = arms["HE-HL"]-arms["E-L"]
    return np.stack([arms[label] for label in COMPARISONS],axis=1)


def bootstrap_weights(n, draws=DRAWS, seed=SEED):
    """Exact frequencies of row-ordered NumPy indices, retained for all endpoints."""
    if not 2 <= n <= 65535 or draws < 2:
        raise ValueError("need multiple blocks and replicates")
    rng = np.random.default_rng(seed)
    out = np.empty((draws,n), dtype=np.uint16)
    for start in range(0,draws,250):
        w = out[start:start+250]
        idx = rng.integers(0,n,size=w.shape)
        idx += n*np.arange(len(w))[:,None]
        w[:] = np.bincount(idx.ravel(),minlength=w.size).reshape(w.shape)
    return out


def summarize(numerators, denominators, weights):
    """Pooled ratios with cluster influence diagnostics and whole-block resampling."""
    num = np.asarray(numerators,dtype=float)
    den = np.asarray(denominators,dtype=float)
    if (num.ndim != 2 or den.shape != (len(num),) or weights.shape[1] != len(num)
            or not np.isfinite(num).all() or not np.isfinite(den).all()
            or np.any((den < 0) | (den != np.floor(den))) or np.any(num[den == 0] != 0)):
        raise ValueError("invalid block numerator or denominator")
    total, present = int(den.sum()), int(np.count_nonzero(den))
    sums = num.sum(axis=0)
    sampled_den = np.empty(len(weights))
    for j in range(0,len(weights),250):
        batch = weights[j:j+250]
        sampled_den[j:j+len(batch)] = batch @ den
    empty = int(np.count_nonzero(sampled_den == 0))
    m = num.shape[1]
    if total:
        means = sums / total
        residual = (num-den[:,None]*means)/den.mean()
        sd = residual.std(axis=0,ddof=1)
        mcse = sd/math.sqrt(len(num))
        width = NormalDist().inv_cdf(.975)*mcse
        normal = means-width, means+width
    if not empty:
        # Ignore identically null columns in multiplication, then restore their exact 0s.
        limits = np.zeros((2,m))
        active = np.flatnonzero(np.any(num != 0,axis=0))
        for i in range(0,len(active),80):
            cols = active[i:i+80]
            block_totals = np.ascontiguousarray(num[:,cols])
            rep = np.empty((len(weights),len(cols)))
            for j in range(0,len(weights),250):
                batch = weights[j:j+250]
                rep[j:j+len(batch)] = (batch @ block_totals) / sampled_den[j:j+len(batch),None]
            limits[:,cols] = np.quantile(rep,[.025,.975],axis=0,method="linear",overwrite_input=True)
    return [dict(numerator=float(sums[i]),denominator=total,
                 mean=float(means[i]) if total else None,
                 lo=float(limits[0,i]) if not empty else None,
                 hi=float(limits[1,i]) if not empty else None,
                 mcse=float(mcse[i]) if total else None,sd=float(sd[i]) if total else None,
                 normal_lo=float(normal[0][i]) if total else None,
                 normal_hi=float(normal[1][i]) if total else None,
                 nonempty_blocks=present,empty_draws=empty) for i in range(m)]


def read_scores(iterator, output, expected):
    """Retain only numerical arrays needed for paired resampling."""
    shape = (expected,N,len(FOCAL))
    initial = np.empty(shape,dtype=np.int8)
    metrics = np.empty((*shape,len(ARMS),len(METRICS)))
    paths = np.empty((*shape,len(ARMS),len(TIMES),4))
    seen = 0
    with zipped(output/"outcomes.csv.gz") as stream:
        out = csv.writer(stream,lineterminator="\n")
        out.writerow(["block","pair","orientation","arm","initial","terminal",*METRICS])
        for b,record in enumerate(iterator):
            if b >= expected or record["block"] != b:
                raise ValueError("incomplete, repeated or unordered block")
            initial[b],metrics[b],paths[b] = evaluate(record)
            for i,pair in enumerate(record["pairs"]):
                expected_states = [STATES[z] for z in initial[b,i]]
                if (pair["checkpoint"]["initial"] != expected_states or
                        pair["checkpoint"]["steps"] != CHECKPOINT or
                        pair["decisions"] != MARKETS or pair["panelChoice"] != record["panel"][i]):
                    raise ValueError("eligibility, budget or panel mismatch")
                for f,k in enumerate(FOCAL):
                    for j,label in enumerate(ARMS):
                        terminal = STATES[int(paths[b,i,f,j,-1,0])]
                        out.writerow([b,i,k,label,expected_states[f],terminal,*metrics[b,i,f,j]])
            seen += 1
    if seen != expected:
        raise ValueError("incomplete experiment")
    return initial,metrics,paths


def primary_blocks(initial,metrics):
    eligible = initial == STATES.index("AA")
    n = eligible.sum(axis=(1,2))
    counts = (metrics[...,METRICS.index("RR")]*eligible[...,None]).sum(axis=(1,2)).astype(int)
    for b,(den,nums) in enumerate(zip(n,counts,strict=True)):
        row = dict(block=b, eligible=int(den), **dict(zip(ARMS,map(int,nums))))
        row["difference"] = row["E"]-row["C"]
        yield row


def aggregate(initial,metrics,paths,weights):
    summaries, transitions, trajectories = [], [], []
    for orientation,idx in ORIENTATIONS.items():
        states, observations, path = initial[:,:,idx], metrics[:,:,idx], paths[:,:,idx]
        for group in SCOPES:
            mask = np.ones_like(states,bool) if group == "all" else states == STATES.index(group)
            den = mask.sum(axis=(1,2))
            names = METRICS if group in ("all","AA") else STATES
            # Axis order is block, pair, orientation, arm, metric.
            totals = np.einsum("bpf,bpfam->bam",mask,observations[...,:len(names)])
            values = contrasts(totals)
            records = summarize(values.reshape(len(den),-1),den,weights)
            for j,label in enumerate(COMPARISONS):
                base = dict(orientation=orientation,initial=group,comparison=label)
                for m,name in enumerate(names):
                    stats = records[j*len(names)+m]
                    summaries.append(dict(**base,metric=name,**stats))
                    if name in STATES and group != "all" and label in ARMS:
                        transitions.append(dict(**base,terminal=name,**stats))
            # Landmark trajectory summaries and paired AA-to-RR intervals.
            flow = np.empty((len(den),len(ARMS),len(TIMES),len(FLOW)))
            for c in range(len(STATES)):
                flow[...,c] = np.einsum("bpf,bpfat->bat",mask.astype(float),path[...,0] == c)
            flow[...,len(STATES):] = np.einsum("bpf,bpfatm->batm",mask,path[...,1:])
            totals = contrasts(flow)
            arm_means = totals.sum(axis=0)/den.sum() if den.sum() else None
            if group == "AA":
                rr = summarize(totals[...,0].reshape(len(den),-1),den,weights)
            for j,label in enumerate(COMPARISONS):
                for t,step in enumerate(TIMES):
                    point = {name: (arm_means[j,t,i] if arm_means is not None else None)
                             for i,name in enumerate(FLOW)}
                    bounds = rr[j*len(TIMES)+t] if group == "AA" else {}
                    trajectories.append(dict(orientation=orientation,initial=group,
                                             comparison=label,round=step,denominator=int(den.sum()),
                                             **point,RR_lo=bounds.get("lo"),RR_hi=bounds.get("hi")))
    return summaries,transitions,trajectories


def analyze(iterator, output, *, expected=CONFIG["blocks"], draws=DRAWS, seed=SEED):
    output = Path(output)
    output.mkdir(exist_ok=True,parents=True)
    initial,metrics,paths = read_scores(iterator,output,expected)
    blocks = list(primary_blocks(initial,metrics))
    weights = bootstrap_weights(expected,draws,seed)
    summary,transitions,trajectories = aggregate(initial,metrics,paths,weights)
    primary = next(row for row in summary if row["orientation"]=="pooled" and row["initial"]=="AA"
                   and row["comparison"]=="E-C" and row["metric"]=="RR")
    if (primary["denominator"] != sum(r["eligible"] for r in blocks)
            or primary["numerator"] != sum(r["difference"] for r in blocks)):
        raise ArithmeticError("eligibility or matched numerator disagrees with primary block ledger")
    write_table(output/"primary_blocks.csv",blocks)
    write_table(output/"summary.csv",summary)
    write_table(output/"transitions.csv",transitions)
    write_table(output/"trajectories.csv",trajectories)
    n = N*expected
    budget = dict(blocks=expected,live_markets=END*n,donor_markets=END*n,panel_markets=END*n,
                  fork_markets=(MARKETS-3*END)*n,total_markets=MARKETS*n,
                  heldout_matches=expected*UNIQUE*N,full_menu=expected*UNIQUE*M,
                  constant_checks=n*len(FOCAL))
    report = dict(budget=budget,primary=dict(**primary,verdict=decision(primary["lo"],primary["hi"])),
                  bootstrap_draws=draws,bootstrap_seed=seed)
    (output/"primary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    return report


if __name__ == "__main__":
    from .m3b_run import ROOT,iter_blocks

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(iter_blocks(args.root),args.output or args.root),indent=2))
