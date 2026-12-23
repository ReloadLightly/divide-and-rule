"""Descriptive histories selected by the rules in m3b_protocol.md."""
import argparse
import csv
import json
import subprocess
from pathlib import Path

from .m3b_analysis import zipped
from .m3b_run import ROOT, iter_blocks, jsonline, require


def status(a,b):
    if a[0]==a[1] or b[0]==b[1]:
        return "tie"
    return "RA"[int(a[1]>a[0])]+"RA"[int(b[1]>b[0])]


def joint(record,k):
    return status(record["qa"][2*k:2*k+2],record["qb"][2*k:2*k+2])


def select(iterator):
    selections={}
    for record in iterator:
        for i,p in enumerate(record["pairs"]):
            for k in (6,9):
                if joint(p["checkpoint"],k)!="AA":
                    continue
                c,e,l=states=[joint(p["forks"][str(k)][name],k) for name in "CEL"]
                for label,keep in (("anchor",True),("escape",(c,e)==("AA","RR")),
                                   ("entrench",(c,e)==("RR","AA")),
                                   ("early_only",(l,e)==("AA","RR")),
                                   ("late_only",(l,e)==("RR","AA"))):
                    if keep:
                        selections.setdefault((k,label),(record["block"],i,p,states))
    return selections


def analyze(iterator,output,*,dev=False):
    chosen=select(iterator)
    summary=[]
    with zipped(output/"case_visits.csv.gz") as stream:
        rows=csv.writer(stream,lineterminator="\n")
        rows.writerow("case block pair offer arm round visit a b reward profit qa_r qa_a qb_r qb_a epsilon preference".split())
        for idx,((k,reason),(b,i,p,states)) in enumerate(chosen.items()):
            summary.append(dict(case=idx,block=b,pair=i,offer=k,selection=reason,**dict(zip("CEL",states))))
            trace=json.loads(subprocess.check_output(["node","scripts/m3b_trace.cjs"],
                              input=jsonline(dict(b=b,i=i,k=k,dev=dev))))
            require(trace["checkpoint"]==p["checkpoint"],"inconsistent case checkpoint")
            for label,branch in trace["branches"].items():
                require(branch["out"]==p["forks"][str(k)][label],"history or terminal state changed")
                require(branch["digest"]==p["schedules"][str(k)][label]["digest"],"altered case input")
                for n,r in enumerate(branch["visits"],1):
                    rows.writerow([idx,b,i,k,label,r["round"],n,r["a"],r["b"],r["r"],r["profit"],
                                   *r["qa"],*r["qb"],r["epsilon"],status(r["qa"],r["qb"])])
    with (output/"cases.csv").open("w",newline="") as f:
        rows=csv.DictWriter(f,"case block pair offer selection C E L".split(),lineterminator="\n")
        rows.writeheader()
        rows.writerows(summary)
    print(f"{len(summary)} illustrative cases regenerated. No new observations.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    analyze(iter_blocks(args.root),args.output or args.root)
