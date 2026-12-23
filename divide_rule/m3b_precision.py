"""Development-only paired precision scenario. No hypothesis test or effect output."""
import csv
import json
from math import sqrt
from pathlib import Path
from statistics import mean, stdev
from tempfile import TemporaryDirectory

from .m3b_run import BLOCKS, run_jobs, read


def strict(q,k,action):
    return all(q[role][2*k+action] > q[role][2*k+1-action] for role in ("qa","qb"))


def main():
    n=40
    with TemporaryDirectory() as directory:
        work=Path(directory)
        run_jobs(work,"precision",n,3,dev=True)
        eligible, events=[],[]
        for b in range(n):
            data=json.loads(read(work,"precision",b,True))
            scores=[int(strict(p["forks"][str(k)]["E"],k,0))-int(strict(p["forks"][str(k)]["C"],k,0))
                    for p in data["pairs"] for k in (6,9) if strict(p["checkpoint"],k,1)]
            eligible.append(len(scores))
            events.append(sum(scores))
    center=sum(events)/sum(eligible)
    sd=stdev((x-center*m)/mean(eligible) for x,m in zip(events,eligible))
    se=sd/sqrt(BLOCKS)
    path=Path("configs/m3b-precision.csv")
    with path.open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["development_blocks","eligible","sd","projected_se","half_width_95","detectable_80"])
        writer.writerow([n,sum(eligible),sd,se,1.96*se,2.8*se])


if __name__=="__main__":
    main()
