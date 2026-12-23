"""M4 manuscript charts. Registered endpoint names only, except marked accounting."""
import csv
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.ticker import PercentFormatter

from .m4_diagnostics import diagnostics
from .m4_bound import bound
from .publication import BLUE, INK, TEAL, PALE, ORANGE, forest, fmt, interval, save


def trends(rows, cfg):
    times = cfg["landmarks"]
    axis = times
    fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(9.5, 6.1))
    fig.subplots_adjust(top=.80, bottom=.17, hspace=.39, left=.10, right=.96)
    title = "Suppliers return sooner when they learn from the first sales"
    fig.text(.025, .937, title, fontsize=15, weight="bold")
    for arm, name, color, marker in [
        ("active", "All sales credited", BLUE, "o"),
        ("once", "First sale omitted", TEAL, "s"),
        ("blind", "Focal sales omitted through 1,000", ORANGE, "^"),
    ]:
        for ax, metric, final, scale in [(top, "N", "visits", 1), (bottom, "AA", "AA", 100)]:
            series = [interval(rows, f"mixed/{arm}/"+(metric+str(t) if t < 8000 else final), scale)
                      for t in times]
            means, lo, hi = np.array(series).T
            ax.plot(axis, means, color=color, lw=1.65, label=name, marker=marker, ms=5, mew=.7,
                    mec="white", zorder=3, gid="curve-"+metric+"-"+arm)
            ax.vlines(axis, lo, hi, color=color, lw=1.6, zorder=4, gid="ci-"+metric+"-"+arm)
    for ax in [top, bottom]:
        ax.grid(axis="y", color=PALE)
        ax.set_xscale("log")
        ax.axvline(1000, color="#8090a5", dashes=[3, 3], lw=1.2)
        ax.set_xlim(1.73, 9600)
        ax.minorticks_off()
    top.set_title("a     Mean cumulative presentations of the focal offer", fontsize=11)
    top.set_yscale("log")
    top.set_yticks([1, 10, 100, 1000], ["1", "10", "100", "1,000"])
    top.minorticks_off()
    top.legend(frameon=False, bbox_to_anchor=(0, 1.44), loc="upper left",
               ncol=3, fontsize=10, borderaxespad=0)
    bottom.set_title("b     Pairs strictly preferring joint signing at that offer", fontsize=11)
    bottom.yaxis.set_major_formatter(PercentFormatter(100))
    bottom.set_ylim(15, 102)
    ticks = [2, 10, 50, 200, 1000, 2000, 4001, 8000]
    bottom.set_xticks(ticks, [f"{t:,}" for t in ticks])
    bottom.set_xlabel("Calendar round   ·   Log scale", labelpad=7)
    note = "Points show post-update states. Bars give 95% intervals. The dashed line marks the end of masking."
    fig.text(.025, .025, note, fontsize=9, color=INK)
    save(fig, "m4_time", title, note+" Cumulative presentations are on a log scale.")


def accounting(root):
    with (root/"accounting.csv").open() as f:
        data = {(r["comparison"], r["metric"]): r for r in csv.DictReader(f)}
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.4, 3.9), sharey=True)
    fig.subplots_adjust(left=.15, right=.98, top=.75, bottom=.26, wspace=.14)
    title = "Moving visits earlier can cost resistance at other offers"
    fig.text(.025, .89, title, fontsize=15, weight="bold")
    for ax, key, subtitle in [(a, "early-late", "After a first sale"),
                              (b, "earlyR-lateR", "After a first refusal")]:
        ax.set_title(subtitle, fontsize=11)
        ax.axvline(0, color=INK, lw=.9)
        ax.grid(axis="x", color=PALE)
        for i, (name, color) in enumerate([("same_offer", BLUE), ("other_offers", ORANGE),
                                           ("panel", TEAL)]):
            m, lo, hi = interval(data, (key, name))
            ax.barh(i, m, height=.5, color=color, alpha=.8, gid=key+"-"+name)
            ax.plot([lo, hi], [i, i], color=INK, lw=1.6)
            ax.text(max(0, hi)+.12, i, f"{m:+.2f}".replace("-", "−"), va="center", weight="bold", fontsize=10)
        ax.set_yticks([0, 1, 2], ["Focal offer", "All others", "Panel total"])
        ax.set_xlim(-1, 6.1)
        ax.set_ylim(2.6, -.6)
    fig.text(.55, .117, "Early minus late contribution to panel refusal (percentage points)", ha="center")
    note = "Exploratory accounting   ·   Same number of presentations per offer   ·   Pointwise 95% block intervals"
    fig.text(.025, .027, note, fontsize=9)
    save(fig, "m4_panel", title, note)


def draw(rows, cfg, root):
    diagnostics(root)
    envelope = bound(root)
    contrasts = [("Credit all vs mask through 1,000", "active-blind"),
                 ("Credit all vs omit first sale", "active-once"),
                 ("First sale vs first refusal, live", "active-refusal"),
                 ("Early vs base after sale", "early-base"),
                 ("Late vs base after sale", "late-base"),
                 ("Early vs late after sale", "early-late"),
                 ("Early vs late after refusal", "earlyR-lateR"),
                 ("Early vs late, flat exploration", "flatE-flatL")]
    forest(rows, [(name, f"mixed/{arm}/AA") for name, arm in contrasts], "m4_effect",
           "A first sale and the supplier’s feedback pull in opposite directions",
           "Change in final joint signing preference (points)", cfg["primary"],
           "Diamond shows the primary 98⅓% interval. Circles show descriptive 95% intervals. Negative favors less signing.")
    trends(rows, cfg)
    accounting(root)
    lines = ["## First action and feedback", "",
             "Both orientations of 650/800, 16 distinct pairs per block. AA is a strict preference. "
             "Panel and menu outcomes use frozen actions. Visits are cumulative means.", "",
             "| Branch | AA (%) | Visits at 1,000 | Visits at 8,000 | Panel refusal (%) | Refuse all (%) |",
             "|---|---:|---:|---:|---:|---:|"]
    for arm in cfg["arms"]:
        cells = [f"{interval(rows, f'mixed/{arm}/{m}', scale)[0]:.2f}"
                 for m, scale in [("AA", 100), ("visit1k", 1), ("visits", 1),
                                  ("panel", 100), ("robust", 100)]]
        lines.append("| "+" | ".join([arm]+cells)+" |")
    lines += ["", "## Paired effects", "", "All differences are in percentage points.", "",
              "| Comparison | AA | Panel refusal | Refuse all |", "|---|---:|---:|---:|"]
    for label, arm in contrasts+[("Credit × first action", "feedbackXsale"),
                                 ("Timing × first action", "timingXsale")]:
        values = [fmt(rows, f"mixed/{arm}/{key}",
                      digits=3 if (arm, key) == ("active-blind", "AA") else 2)
                  for key in ("AA", "panel", "robust")]
        lines.append("| "+" | ".join([label]+values)+" |")
    lines += ["", "## Manipulation check", "",
              "Probabilities after an initial joint signature. The second outcome requires both a return "
              "to the focal offer in round two and a switch to strict RR at that visit.", "",
              "| Credit rule | Return, theory (%) | Observed (%) | Return and RR, theory (%) | Observed (%) |",
              "|---|---:|---:|---:|---:|"]
    e = .02+(.6-.02)*(1-1/8000)
    for branch, p in [("active", 1-14*e/15), ("blind", 1/15)]:
        lines.append(f"| {branch} | {100*p:.2f} | {fmt(rows,'mixed/'+branch+'/repeat')} | "
                     f"{100*p*(e/2)**2:.2f} | {fmt(rows,'mixed/'+branch+'/returnRR')} |")
    lines += ["", "## Exploratory first-return bound", "",
              "The envelope includes all pairs that would reverse on a first return at the "
              "largest possible exploration threshold. Each contribution uses all 16,000 "
              "assigned pairs in its denominator, including zeros. The last interval here "
              "is descriptive. Use the primary interval above for the decision.", "",
              "| Set | Sum | Contribution to active minus blind AA (points) |",
              "|---|---:|---:|"]
    for key, label in [("in", "Inside"), ("out", "Outside"), ("all", "All pairs")]:
        row = envelope[key]
        val = 100*row["count"]/row["denominator"]
        lines.append(f'| {label} | {row["count"]} | {val:.3f} '
                     f'[{100*row["lo"]:.3f}, {100*row["hi"]:.3f}] |')
    return "\n".join(lines)+"\n"
