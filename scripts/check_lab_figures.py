"""Decode numerical positions and labels from rendered SVGs. No plot imports."""
import csv
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
import numpy as np


def group(root, name):
    nodes = root.findall(".//*[@id='"+name+"']")
    assert len(nodes) == 1, name
    return nodes[0]


def series(root, name):
    path = group(root, name).findall("./{*}path")
    match = re.compile(r"[ML]\s*(-?[\d.]+)\s+(-?[\d.]+)")
    points = [tuple(map(float, xy)) for line in path for xy in match.findall(line.attrib["d"])]
    assert points, name
    return np.array(points)


def document(name):
    base = Path("figures/lab")/name
    assert base.with_suffix(".pdf").read_bytes().startswith(b"%PDF")
    root = ET.parse(base.with_suffix(".svg")).getroot()
    assert root.attrib.get("aria-labelledby") == "title desc"
    for key in ("title", "desc"):
        assert group(root, key).text
    return root


def scale(data, coordinates, direction=1):
    # All marks must obey one affine map including the whiskers. SVG and PDF
    # coordinates run downward. SVG writers round to six decimal places.
    data = np.asarray(data)
    screen = np.asarray(coordinates)
    assert screen.shape == data.shape and np.ptp(data) > 0
    m, c = np.polyfit(data.ravel(), screen.ravel(), 1)
    assert m * direction > 0
    np.testing.assert_allclose(data*m+c, screen, atol=.00003, rtol=0)
    return m, c


def values(rows, endpoint, unit=100):
    r = rows[endpoint]
    return [unit*float(r[key]) for key in ("mean", "lo", "hi")]


def forest(name, ordered, rows, primary):
    svg = document(name)
    original, plotted = [], []
    for i, key in enumerate(ordered):
        d = str(i)
        data = values(rows, key)
        original.extend(data)
        limits = series(svg, "interval-"+d)
        assert limits.shape == (2, 2)
        marker = group(svg, "point-"+d).find(".//{*}use")
        np.testing.assert_allclose(limits[:, 1], float(marker.attrib["y"]), atol=.00001)
        plotted.extend([float(marker.attrib["x"]), limits[0, 0], limits[1, 0]])
        places = 3 if key == primary else 2
        expected = [f"{n:.{places}f}" for n in data]
        label = group(svg, "estimate-"+d).find(".//{*}text").text
        assert re.findall(r"-?\d+\.\d+", label.replace("−", "-")) == expected, (label, expected)
    scale(original, plotted)
    return len(ordered)


def m4(rows, path, cfg):
    contrasts = ("active-blind active-once active-refusal early-base late-base early-late "
                 "earlyR-lateR flatE-flatL").split()
    n = forest("m4_effect", [f"mixed/{a}/AA" for a in contrasts], rows, cfg["primary"])
    root = document("m4_time")
    for outcome, at_end, multiplier in (("N", "visits", 1), ("AA", "AA", 100)):
        original, plotted = [], []
        for arm in ["active", "once", "blind"]:
            points = series(root, "curve-"+outcome+"-"+arm)
            cis = series(root, "ci-"+outcome+"-"+arm)
            assert len(points) == 11 and len(cis) == 22
            assert np.all(np.diff(points[:, 0]) > 0)
            scale(np.log(cfg["landmarks"]), points[:, 0])
            np.testing.assert_allclose(np.repeat(points[:, 0], 2), cis[:, 0])
            for i, t in enumerate([2, 10, 50, 200, 1000, 1001, 2000, 3001, 4001, 6000, 8000]):
                metric = outcome+str(t) if t != 8000 else at_end
                original.extend(values(rows, "mixed/"+arm+"/"+metric, multiplier))
                plotted.extend([points[i, 1], cis[2*i, 1], cis[2*i+1, 1]])
                n += 1
        scale(np.log(original) if outcome == "N" else original, plotted, -1)
    panel = document("m4_panel")
    with (path/"accounting.csv").open() as f:
        accounting = {(r["comparison"], r["metric"]): r for r in csv.DictReader(f)}
    widths, effects = [], []
    for arm in ("early-late", "earlyR-lateR"):
        for key in ("same_offer", "other_offers", "panel"):
            corners = series(panel, arm+"-"+key)
            widths.append(corners[1, 0]-corners[0, 0])
            effects.append(100*float(accounting[arm, key]["mean"]))
            n += 1
    _, intercept = scale(effects, widths)
    assert abs(intercept) < .0001
    return n


def check(sid):
    path = Path("results/lab")/sid
    cfg = json.loads(Path(f"configs/lab/{sid}.json").read_bytes())
    with (path/"summary.csv").open() as f:
        rows = {r["endpoint"]: r for r in csv.DictReader(f)}
    count = {"m4": m4}[sid](rows, path, cfg)
    print(f"{sid}: {count} plotted estimates agree with the source, including coordinate checks.")


if __name__ == "__main__":
    for study in sys.argv[1:] or ["m4"]:
        check(study)
