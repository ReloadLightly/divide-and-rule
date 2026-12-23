"""Generate manuscript inputs and plots only from an audited record."""
import csv
import importlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

from .audit import fingerprint, verify_inputs
from .reference import check

BLUE, TEAL, ORANGE, INK, PALE = "#235fba", "#007877", "#c24a14", "#122946", "#dfe8f2"
OUT = Path("figures/lab")
STYLE = {"font.family": "DejaVu Sans", "font.size": 10, "svg.fonttype": "none",
         "pdf.fonttype": 42, "svg.hashsalt": "division", "axes.edgecolor": PALE,
         "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
         "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
         "ytick.major.size": 0, "xtick.major.size": 0, "axes.titlelocation": "left",
         "axes.titlepad": 12, "axes.titleweight": "bold", "axes.axisbelow": True}


def read(sid, root=None):
    root = root or Path("results/lab")/sid
    cfg, seal, analysis = verify_inputs(sid, root)
    receipt = json.loads((root/"audit.json").read_bytes())
    check(receipt["analysis"] == fingerprint(root/"analysis.json")
          and receipt["scalar_replay"] == seal["blocks"], "release requires complete validation")
    for path, digest in receipt["sources"].items():
        check(fingerprint(path) == digest, "audit code drift")
    with (root/"summary.csv").open() as file:
        return {r["endpoint"]: r for r in csv.DictReader(file)}


def interval(rows, name, scale=100):
    return np.array([float(rows[name][k])*scale for k in ("mean", "lo", "hi")])


def fmt(rows, key, scale=100, digits=2):
    m, lo, hi = interval(rows, key, scale)
    return f"{m:.{digits}f} [{lo:.{digits}f}, {hi:.{digits}f}]".replace("-", "−")


def save(fig, name, title, caption):
    OUT.mkdir(parents=True, exist_ok=True)
    svg = OUT/(name+".svg")
    fig.savefig(svg, metadata={"Title": title, "Description": caption, "Date": None})
    src = svg.read_text().replace("<svg ", '<svg role="img" aria-labelledby="title desc" ', 1)
    src = src.replace("<title>", '<title id="title">', 1)
    src = src.replace("</title>", '</title>\n <desc id="desc">'+escape(caption)+"</desc>", 1)
    svg.write_text("\n".join(line.rstrip() for line in src.splitlines())+"\n")
    fig.savefig(OUT/(name+".pdf"), metadata={"Title": title, "Subject": caption,
                                            "CreationDate": None, "ModDate": None})
    plt.close(fig)


def forest(rows, contrasts, name, title, label, primary, note):
    fig, ax = plt.subplots(figsize=(10, 1.66+.47*len(contrasts)))
    fig.subplots_adjust(left=.32, right=.76, bottom=.24, top=.82)
    fig.text(.025, .92, title, fontsize=15, weight="bold")
    fig.text(.025, .037, note, fontsize=9, color="#445e7a")
    ax.set_xlabel(label, labelpad=7)
    ax.axvline(0, color=INK, lw=1)
    ax.grid(axis="x", color=PALE)
    ax.set_yticks(range(len(contrasts)), [c[0] for c in contrasts])
    ax.tick_params(pad=6)
    ax.set_ylim(len(contrasts)-.45, -.55)
    for i, (text, key) in enumerate(contrasts):
        m, lo, hi = interval(rows, key)
        color = ORANGE if key == primary else BLUE
        ax.plot([lo, hi], [i, i], color=color, lw=3, solid_capstyle="round",
                gid="interval-"+str(i))
        ax.scatter([m], [i], color=color, marker="D" if key == primary else "o",
                   zorder=4, s=36, edgecolors="white", linewidths=.6, gid="point-"+str(i))
        ax.text(1.04, i, fmt(rows, key, digits=3 if key == primary else 2), color=color,
                va="center", transform=ax.get_yaxis_transform(), gid="estimate-"+str(i),
                fontsize=9.2, weight="bold" if key == primary else "normal")
    ax.margins(x=.09)
    save(fig, name, title, label+". "+note)


def report(cfg, root):
    sid = cfg["id"]
    rows = read(sid, root)
    target = Path("docs/lab")/(sid+"_estimates.md")
    with mpl.rc_context(STYLE):
        body = importlib.import_module("lab.plot_"+sid).draw(rows, cfg, root)
    header = (f"# {sid.upper()} · Estimates from the verified archive\n\n"
              f"[Protocol]({sid}_protocol.md) · [All estimates](../../{root}/summary.csv) · "
              f"[Verification](../../{root}/audit.json)\n\n"
              "The primary interval has 98⅓% coverage. Other intervals are descriptive 95% intervals. "
              "All estimates use entire independent blocks.\n\n")
    target.write_text(header+body)
    print("Wrote", target)
