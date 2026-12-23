"""Prespecified descriptive examples. Reconstruct after verifying the entire seal."""
import argparse
from collections import defaultdict
from pathlib import Path

from .game import OFFERS
from .h3_analysis import export, writer, zipped_text
from .m3_design import M3, N, T, rotations, seeds
from .m3_run import ROOT, iter_blocks
from .m3_train import FIXED, play, population

FOCAL = tuple(OFFERS.index(tuple(x)) for x in M3["focal_offers"])
WINDOW = M3["persistence_visits"]


def joint(a,b):
    return "RR" if a == b == 0 else "AA" if a == b == 1 else "mixed"


def preference(qa, qb, k):
    d = [q[2*k+1]-q[2*k] for q in (qa, qb)]
    return "RR" if max(d) < 0 else "AA" if min(d) > 0 else "mixed"


def first_persistent(rows, direction):
    """Round closing the first 20-visit window with strict agreement and ≥18 matching actions."""
    streak, hits = 0, 0
    for j, row in enumerate(rows):
        streak = streak+1 if row["preference"] == direction else 0
        hits += joint(row["a"],row["b"]) == direction
        if j >= WINDOW:
            prev = rows[j-WINDOW]
            hits -= joint(prev["a"],prev["b"]) == direction
        if streak >= WINDOW and hits >= .9*WINDOW:
            return row["round"]
    return None


def describe(rows, frozen):
    observed = [joint(r["a"],r["b"]) for r in rows]
    prefs = [r["preference"] for r in rows]
    strict = [p for p in prefs if p != "mixed"]
    length = 0
    for x in reversed(prefs):
        if x != prefs[-1]:
            break
        length += 1
    return dict(visits=len(rows), first=rows[0]["round"] if rows else None,
                last=rows[-1]["round"] if rows else None,
                first_rr=first_persistent(rows,"RR"), first_aa=first_persistent(rows,"AA"),
                tail_preference=prefs[-1] if prefs else None, tail_length=length,
                switches=sum(x != y for x,y in zip(strict,strict[1:])),
                rr=observed.count("RR"), single=observed.count("mixed"),
                both=observed.count("AA"), frozen=frozen)


def select(iterator):
    """Keep block 0 pair 0 and first opposite endpoints, separately per tape and deal."""
    found, chosen = set(), defaultdict(list)
    for record, history in iterator:
        b = record["block"]
        for start, labels in ((0,"AC"), (N*T,"BD")):
            arms = [record["arms"][x] for x in labels]
            for i in range(N):
                for k in FOCAL:
                    outcomes = [joint(arm["a"][i][k], arm["b"][i][k]) for arm in arms]
                    reason = "_".join(outcomes)
                    selections = ["anchor"] if (b,i) == (0,0) else []
                    if reason in ("AA_RR","RR_AA") and (labels,k,reason) not in found:
                        selections.append(reason)
                        found.add((labels,k,reason))
                    if selections:
                        key = (b,labels)
                        chosen[key].append((i,k,outcomes,selections,arms,history[start:start+N*T]))
    return chosen


def analyze(iterator, output, *, development=False):
    selected = select(iterator)
    summaries = []
    with (zipped_text(output/"case_visits.csv.gz") as stream,
          zipped_text(output/"supplier_visits.csv.gz") as sellers):
        suppliers = writer(sellers, ["arm","round","pair","offer","a","b","profit",
                                    *(f"q{k}" for k in FOCAL)])
        visits = writer(stream, ("case","block","pair","arm","offer","round","visit","supplier",
                                 "a","b","ra","rb","rs","qa_r","qa_a","qb_r","qb_a","qs",
                                 "epsilon","preference"))
        number = 0
        for (b, labels), cases in sorted(selected.items()):
            streams = seeds(b, development)
            records = {(label,i,k): [] for label in labels for i,k,*_ in cases}
            tape = cases[0][-1]
            for idx, label in enumerate(labels):
                def trace(t,i,j,k,a,buyer_b,ra,rb,rs,qa,qb,qs):
                    if b == j == 0:
                        suppliers.writerow(dict(arm=label, round=t+1, pair=i, offer=k,
                                                a=a, b=buyer_b, profit=rs,
                                                **{f"q{x}":qs[x] for x in FOCAL}))
                    rows = records.get((label,i,k))
                    if rows is None:
                        return
                    eps = M3["floor"]+(M3["start"]-M3["floor"])*(1-t/T)
                    rows.append(dict(round=t+1, visit=len(rows)+1, supplier=j, a=a, b=buyer_b,
                                     ra=ra, rb=rb, rs=rs, qa_r=qa[2*k], qa_a=qa[2*k+1],
                                     qb_r=qb[2*k], qb_a=qb[2*k+1], qs=qs[k] if qs else None,
                                     epsilon=eps, preference=preference(qa,qb,k)))

                schedule = FIXED if label == "A" else rotations(b, development) if label == "B" else None
                rebuilt, raw = play(population(streams,label), schedule,
                                    replay=tape if idx else None, trace=trace)
                if raw != tape or rebuilt != cases[0][-2][idx]:
                    raise ValueError("trajectory reconstruction differs from frozen release")
            for i,k,frozen,selections,arms,_ in cases:
                for reason in selections:
                    for idx,label in enumerate(labels):
                        rows = records[label,i,k]
                        if len(rows) != arms[idx]["visits"][i][k]:
                            raise ValueError("missing visits")
                        key = dict(case=number, block=b, pair=i, arm=label, offer=k)
                        summaries.append(dict(**key, selection=reason, **describe(rows,frozen[idx])))
                        visits.writerows(key | r for r in rows)
                    number += 1
    export(output/"cases.csv", summaries)
    print(f"{number} matched cases, {len(selected)*2*N*T:,} reconstructed markets (diagnostics only)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    analyze(iter_blocks(args.root), args.output or args.root)
