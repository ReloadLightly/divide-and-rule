"""Independent checks on the printed claims and public evidence links."""
import csv
import json
from pathlib import Path
import re

ROOT = Path("manuscript/generated")


def rows(name):
    with Path(name).open() as f:
        return list(csv.DictReader(f))


def contains(file, record, unit=100, places=2):
    values = [f"{float(record[k])*unit:.{places}f}" for k in ["mean", "lo", "hi"]]
    expected = "$%s$ & $[%s, %s]$" % tuple(values)
    assert expected in (ROOT/(file+".tex")).read_text(), (file, expected)


def past():
    for r in rows("results/contrasts.csv"):
        if r["test"] in ("H1", "H2"):
            contains("prior", dict(r, mean=r["effect"]))
    for sid, names in (("h3", ("standard", "high")),
                       ("m3", ("live", "replay", "fixed", "rotating", "feedback"))):
        source = rows(f"results/{sid}/summary.csv")
        for label in names:
            [r] = [p for p in source if p["comparison"] == label and p["metric"] == "heldout"]
            contains("prior", r)
    source = rows("results/m3b/summary.csv")
    for key in ("E-C", "E-L"):
        [r] = [p for p in source if p["comparison"] == key and p["orientation"] == "pooled"
               and p["initial"] == "AA" and p["metric"] == "RR"]
        contains("prior", r)


def check_m4(records):
    for arm in ("active-blind active-once refusal-blindR active-refusal blind-blindR feedbackXsale "
                "early-base late-base early-late earlyR-lateR flatE-flatL").split():
        contains("credit", records["mixed/"+arm+"/AA"], places=3 if arm == "active-blind" else 2)
    for key in (5, 6, 9):
        contains("credit", records[f"{key}/active-blind/AA"])
    report = Path("docs/lab/m4_report.md").read_text()
    for a in ("active", "blind"):
        n = int(float(records["mixed/"+a+"/AA"]["numerator"]))
        assert f"{n:,}/16,000" in report
    bound = json.loads(Path("results/lab/m4/first_return.json").read_bytes())
    for key in ("in", "out", "envelope"):
        s = f'{bound[key]["count"]:,}'
        assert s in Path("manuscript/credit.tex").read_text()
        assert s.replace("-", "−") in report


def check():
    past()
    state = json.loads(Path("docs/lab/memory.json").read_bytes())
    seen = []
    for study in state["studies"]:
        sid = study["id"]
        assert sid not in seen and (not seen or study["parent"] in seen)
        seen.append(sid)
        for field in ("evidence", "protocol", "estimates", "analysis", "training", "audit", "theory"):
            if field in study:
                assert Path(study[field]).is_file(), (sid, field)
        if study["status"] != "verified":
            continue
        primary = json.loads(Path(study["analysis"]).read_bytes())["primary"]
        records = {r["endpoint"]: r for r in rows(study["estimates"])}
        assert primary["decision"] == study["decision"]
        assert primary["endpoint"] == json.loads(Path("configs/lab/"+sid+".json").read_bytes())["primary"]
        assert float(records[primary["endpoint"]]["mean"]) == primary["mean"]
        assert study["tag"] == sid+"-protocol-v1"
        for asset in study.get("exploratory", []):
            assert Path(asset).exists()
        # Verify the signed estimate and each limit separately, allowing Markdown emphasis.
        narrative = Path(study["evidence"]).read_text().replace("−", "-")
        for col in ("mean", "lo", "hi"):
            s = f"{100*primary[col]:.3f}"
            assert s in narrative, (sid, s)
        {"m4": check_m4}[sid](records)
    for doc in [Path("RESEARCH_STATUS.md"), *Path("docs/lab").glob("*.md")]:
        for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
            if link.startswith(("https:", "http:", "#")):
                continue
            assert (doc.parent/link.split("#")[0]).exists(), (doc, link)
    print("Evidence links and printed comparisons agree with archived estimates for", *seen)


if __name__ == "__main__":
    check()
