"""Fill the manuscript's numerical tables from the locked analyzer's output."""
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from .m3_run import ROOT

ARMS = "ABCD"
CONTRASTS = {"feedback":"**Feedback (B−A)−(D−C)**", "live":"Live B−A",
             "replay":"Replay D−C", "fixed":"Fixed A−C", "rotating":"Rotating B−D"}


def rows(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


def table(columns, body):
    def render(row):
        return "| " + " | ".join(map(str,row)) + " |"
    return "\n".join(map(render,[columns,["---"]+["---:"]*(len(columns)-1),*body]))


def num(x, factor=1, digits=2):
    return f"{float(x)*factor:,.{digits}f}".replace("-","−")


def interval(row, digits=3):
    return "["+", ".join(num(row[k],100,digits) for k in ("lo","hi"))+"]"


def exploratory_overlap():
    """Post-analysis description of fixed 650/650 selection. No inference."""
    groups = defaultdict(list)
    with gzip.open(ROOT/"policies.jsonl.gz") as f:
        for record in map(json.loads,f):
            live, replay = (record["arms"][arm] for arm in "AC")
            for i in range(8):
                key = tuple("RA"[arm["a"][i][5]] + "RA"[arm["b"][i][5]]
                            for arm in (live,replay))
                groups[key].append(live["visits"][i][5])
    return table(["A","C","Matched pairs","Fewest visits","Most visits"],
                 [[a,c,len(ns),min(ns),max(ns)] for (a,c),ns in sorted(groups.items())])


def build():
    s = {(r["comparison"],r["metric"]): r for r in rows("summary.csv")}
    o = {(r["comparison"],int(r["offer"])):r for r in rows("offers.csv")}
    by_offer = {(r["comparison"],int(r["offer"]),r["metric"]):r for r in rows("offer_summary.csv")}
    diffs = rows("contrasts.csv")
    def arm_table(fields):
        return table(["Measure","A","B","C","D"],
                     [[title]+[num(s[arm,key]["mean"],100 if pct else 1)+("%" if pct else "")
                               for arm in ARMS] for title,key,pct in fields])
    refusal = arm_table([("Held-out joint refusal","heldout",1),
                         ("Held-out single signature","heldout_single",1),
                         ("Held-out bilateral signing","heldout_both",1),
                         ("Buyer 1 return","heldout_A",0),("Buyer 2 return","heldout_B",0),
                         ("Combined return","heldout_buyers",0),("Supplier profit","heldout_profit",0)])
    full = arm_table([("All-offer resistance","robust",1),("Uniform joint refusal","uniform",1),
                      ("Both 1,100/100 orientations refused","split_both",1),
                      ("Exploitable offers per pair","holes",0),
                      ("Mean maximum supplier profit","br_profit",0),
                      ("Mean minimum combined payoff","min_buyers",0),
                      ("Unilateral signing / equilibrium violations","non_ne",1),
                      ("Bilateral signing / inferior buyer equilibrium","inferior",1),
                      ("Buyer 1 mean Q(sign) − Q(refuse)","qdiff_A",0),
                      ("Buyer 2 mean Q(sign) − Q(refuse)","qdiff_B",0)])
    effects, counts = [], []
    for key,label in CONTRASTS.items():
        r = s[key,"heldout"]
        effects.append([label,num(r["mean"],100,3),interval(r),
                        num(r["sd"],100,3),num(r["mcse"],100,3),
                        interval(dict(lo=r["normal_lo"],hi=r["normal_hi"]))])
        signs = Counter((v>0)-(v<0) for v in (float(x["heldout"]) for x in diffs
                                             if x["comparison"]==key))
        counts.append([label,signs[-1],signs[0],signs[1]])
    deals = []
    for k in range(15):
        r = o["feedback",k]
        deals.append([f'{r["x"]}/{r["y"]}',r["presentations"],
                      *[num(o[a,k]["both"],100) for a in ARMS],
                      *[num(o[c,k]["heldout_contribution"],100,3) for c in ("live","replay","feedback")]])
    focus = []
    for k in (5,6,9):
        r = o["feedback",k]
        def aa(label):
            d = by_offer[label,k,"both"]
            return num(d["mean"],100)+" "+interval(d,2)
        focus.append([f'{r["x"]}/{r["y"]}',*[aa(c) for c in ("fixed","rotating","feedback")]])
    tables = {
        "OVERLAP": exploratory_overlap(),
        "REFUSAL": refusal, "FULL": full,
        "EFFECTS": table(["Contrast","Mean","95% bootstrap","Block SD","MCSE","95% normal"],effects),
        "COUNTS": table(["Paired difference","Negative","Tied","Positive"],counts),
        "DEALS": table(["Offer","Panel n","AA in A","AA in B","AA in C","AA in D",
                        "Live RR","Replay RR","Feedback RR"],deals),
        "FOCUS": table(["Offer","Fixed A−C","Rotating B−D","Interaction"],focus)
    }
    report = Path(__file__).with_suffix(".md.in").read_text()
    for key,value in tables.items():
        if report.count("{{"+key+"}}") != 1:
            raise ValueError("missing or repeated table "+key)
        report = report.replace("{{"+key+"}}",value)
    return report


if __name__ == "__main__":
    Path("docs/m3_report.md").write_text(build())
