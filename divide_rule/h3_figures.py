"""Vector plates for H3. Run after training has been locked and analyzed.

The interval estimates come directly from the prospective block analysis. Other
panels show counts, frequencies and training paths without additional inference.
"""

import csv
from itertools import islice
from pathlib import Path

from . import figures as base
from .allocation import H3, rotations
from .figures import AMBER, BG, BLUE, ICE, INK, MUTED, PANEL, RULE, panel
from .game import OFFERS

import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator, PercentFormatter


ARMS = "ABCD"
N = H3["blocks"]
GROUPS = H3["pairs_per_block"]
T = H3["episodes_per_agent"]
RESULTS = Path("results/h3")
LABEL = {"A": "Fixed · standard", "B": "Rotating · standard",
         "C": "Fixed · high", "D": "Rotating · high"}
COLOR = dict(A=AMBER, B=ICE, C=AMBER, D=ICE)
SOURCE = "800 matched blocks   /   Required 50% sharing"
BAND = "95% intervals resample whole blocks."


class Plate(base.Plate):
    def __init__(self, height, number, label, title, note=SOURCE):
        super().__init__(height, f"H3.{number:02d}   /   {label}", title, note)

    def save(self, name, description):
        (base.DEST / "h3").mkdir(exist_ok=True, parents=True)
        super().save("h3/"+name, description)

    def arm(self, y, arm, x=34):
        self.box(x, y-11, 24, 22, COLOR[arm])
        self.text(x+12, y, arm, 12, BG, "center", True)
        self.text(x+36, y, LABEL[arm], 13, INK)

    def guide(self, top, bottom, left, width, ticks, end, suffix=""):
        for tick in ticks:
            x = left + width*tick/end
            self.line(x, top, x, bottom)
            self.text(x, bottom+20, f"{tick:g}{suffix}", 11, MUTED, "center")


def load():
    """Reduce the visual inputs without retaining every block in memory."""
    from .h3_run import iter_blocks

    with (RESULTS / "summary.csv").open() as f:
        stats = {(r["comparison"], r["metric"]): np.array(
            [float(r[col]) for col in ("mean", "lo", "hi")])
            for r in csv.DictReader(f) if r["mean"]}
    with (RESULTS / "contrasts.csv").open() as f:
        diff = np.array([float(r["heldout"]) for r in csv.DictReader(f)
                         if r["comparison"] == "standard"])
    if len(diff) != N or not np.isclose(diff.mean(), stats["standard", "heldout"][0]):
        raise ValueError("block differences disagree with primary result")
    frequencies = np.zeros((3, 4, len(OFFERS)), np.int64)
    paths = np.zeros((4, 20, 3))
    exposure = np.zeros((4, len(OFFERS)+1), np.int64)
    seen = set()
    for block in iter_blocks():
        seen.add(block["block"])
        if block["block"] == 0:
            example = block["arms"]
        for i, arm in enumerate(ARMS):
            r = block["arms"][arm]
            paths[i] += r["curve"]
            for row, field in enumerate(("visits", "recent")):
                frequencies[row, i] += np.sum(r[field], axis=0)
            frequencies[2, i] += np.bincount(r["choices"], minlength=len(OFFERS))
            holes = np.logical_or(r["a"], r["b"]).sum(axis=1)
            exposure[i] += np.bincount(holes, minlength=len(OFFERS)+1)
    totals = N*GROUPS*np.array([T, 800, 1])[:, None]
    if seen != set(range(N)) or not (frequencies.sum(2) == totals).all():
        raise ValueError("incomplete study")
    for i, arm in enumerate(ARMS):
        if not np.isclose(exposure[i, 0]/(N*GROUPS), stats[arm, "robust"][0]):
            raise ValueError("full-menu frequencies disagree with analysis")
    return stats, diff, exposure, frequencies / totals[:, :, None], paths/N, example


def rotation(schedule):
    p = Plate(579, 1, "Assignment", "The same eight suppliers, two ways to train",
              "Block 0   /   First eight rounds")
    for left, title, table in [(34, "Fixed", np.tile(np.arange(8), (8, 1))),
                               (522, "Rotating", schedule)]:
        p.text(left, 127, title, 16, INK, bold=True)
        p.text(left+243, 127, "Training round", 13, MUTED, "center")
        p.text(left, 163, "Pair", 12, MUTED, bold=True)
        for t in range(8):
            p.text(left+69+t*49, 163, t+1, 12, MUTED, "center")
        for i in range(8):
            y = 196 + i*34
            p.text(left+12, y, i, 12, MUTED, "center")
            for t in range(8):
                x, supplier = left+69+t*49, table[t, i]
                p.box(x-22, y-15, 44, 30, (AMBER if left == 34 else ICE) if supplier == 0 else PANEL)
                p.text(x, y, supplier, 13, BG if supplier == 0 else INK, "center", supplier == 0)
    p.line(34, 481, 966, 481)
    p.text(34, 512, "Each cell gives the supplier ID. Follow supplier 0 through a cycle. Every supplier serves one pair per round.", 13)
    p.text(34, 546, "Buyer partners stay together. Each agent retains its own values and random stream across all 8,000 rounds.")
    p.save("rotation", "The first balanced cycle in block zero. Fixed pairs repeatedly see one supplier. "
           "Rotating pairs encounter all eight suppliers once each. Highlighting follows supplier zero.")


def design():
    p = Plate(578, 2, "Study design", "Four matched arms share one independent test panel",
              "800 blocks   /   256 million training markets")
    p.text(34, 130, "Training in each block", 15, INK, bold=True)
    for x, heading, color in [(290, "Fixed supplier", AMBER), (538, "Rotating suppliers", ICE)]:
        p.text(x, 172, heading, 14, color, "center", True)
    for i, schedule in enumerate(("standard", "high")):
        y = 232+110*i
        start, end = H3["schedules"][schedule]
        p.text(34, y-11, schedule.capitalize(), 14, INK, bold=True)
        p.text(34, y+15, f"{start:.0%} → {end:.0%}", 13, MUTED)
        for j, x in enumerate([290, 538]):
            arm = ARMS[2*i+j]
            p.box(x-113, y-43, 226, 86, PANEL)
            p.box(x-113, y-43, 4, 86, COLOR[arm])
            p.text(x-85, y, arm, 19, COLOR[arm], "center", True)
            p.text(x+16, y-13, "8 buyer pairs", 13, INK, "center")
            p.text(x+16, y+13, "8 suppliers", 13, INK, "center")
    p.text(34, 172, "Exploration", 12, MUTED, bold=True)
    p.box(696, 132, 270, 253, "#152f46", "#365575")
    for y, label, size, color, bold in [
        (166, "Held-out panel", 16, ICE, True),
        (201, "8 further fixed trios", 13, INK, False),
        (224, "Standard exploration", 13, INK, False),
        (287, "Freeze their suppliers", 13, ICE, True),
        (319, "Every pair in every arm", 13, INK, False),
        (342, "faces all 8 suppliers", 13, INK, False),
    ]:
        p.text(831, y, label, size, color, "center", bold)
    p.line(721, 255, 941, 255, "#365575")
    p.text(34, 419, "Each learner makes 8,000 decisions. All buyers share half their signing payments.", 13)
    p.line(34, 448, 966, 448)
    p.text(34, 485, "Primary comparison", 14, ICE, bold=True)
    p.text(248, 485, "B minus A in joint refusal against the held-out panel, paired within each block.", 13)
    p.text(34, 532, "Secondary checks", 14, BLUE, bold=True)
    p.text(248, 532, "D minus C, the difference between rotation effects, and all 15 offers per pair.", 13)
    p.save("design", "Two exploration schedules crossed with fixed or balanced rotating suppliers. "
           "Each block has an independent test panel shared by all four arms.")


def heldout(stats):
    p = Plate(520, 3, "Generalization", "Do both buyers refuse an unfamiliar supplier?",
              "51,200 held-out matches per arm")
    p.text(34, 129, "Training arm", 13, MUTED, bold=True)
    p.text(277, 129, "Joint refusal", 13, MUTED, bold=True)
    p.text(966, 129, "Mean   [95% interval]", 13, MUTED, "right", True)
    p.guide(156, 348, 277, 419, range(0, 101, 25), 100, "%")
    for i, arm in enumerate(ARMS):
        y = 177+50*i
        p.arm(y, arm)
        mean, lo, hi = stats[arm, "heldout"]
        p.line(277, y, 277+419*mean, y, COLOR[arm], 3)
        p.interval(277, y, 419, (mean, lo, hi), INK)
        p.text(795, y, f"{mean:.2%}", 14, COLOR[arm], "right", True)
        p.text(966, y, f"[{lo:.2%}, {hi:.2%}]", 13, INK, "right")
    p.line(34, 393, 966, 393)
    delta, lo, hi = 100*stats["standard", "heldout"]
    p.text(34, 431, "Primary effect   /   B − A", 15, INK, bold=True)
    p.text(966, 431, f"{delta:+.2f} percentage points   [{lo:+.2f}, {hi:+.2f}]", 15, ICE, "right", True)
    p.text(34, 481, "The same eight test suppliers face all arms within a block. "+BAND)
    p.save("heldout", "Mean joint rejection against the independent fixed-supplier panel. "
           "The primary effect compares rotating and fixed assignments under standard exploration.")


def differences(stats, diff):
    p = Plate(515, 4, "Primary contrast", "How much does the effect vary across blocks?",
              "Standard exploration   /   800 paired differences")
    # Rates are multiples of 1/64. Each bar represents one attainable difference.
    scores = np.rint(diff*64).astype(int)
    if not np.allclose(diff, scores/64):
        raise ValueError("primary differences are not integer match counts")
    counts = np.bincount(scores+64, minlength=129)
    keys = np.arange(-64, 65)
    x = keys*100/64
    ax = panel(p, 87, 165, 585, 228, "Number of blocks")
    ax.bar(x, counts, color=np.where(keys < 0, AMBER, np.where(keys > 0, ICE, BLUE)), width=1.34)
    lim = 10*np.ceil((np.max(np.abs(scores))*100/64+1)/10)
    ax.set(xlim=(-lim, lim), ylim=(0, counts.max()*1.09))
    ax.yaxis.set_major_locator(MaxNLocator(5, integer=True))
    ax.xaxis.set_major_locator(MaxNLocator(8, integer=True))
    p.text(378, 451, "Rotating minus fixed joint refusal, percentage points", 13, INK, "center")
    p.text(718, 138, "Blocks by sign", 14, INK, bold=True)
    for y, color, label, count in [
        (188, ICE, "Higher", (scores > 0).sum()), (226, BLUE, "Equal", (scores == 0).sum()),
        (264, AMBER, "Lower", (scores < 0).sum()),
    ]:
        p.key(718, y, color, label)
        p.text(966, y, f"{count:,}", 14, INK, "right", True)
    p.line(718, 301, 966, 301)
    mean, lo, hi = 100*stats["standard", "heldout"]
    p.text(718, 335, f"Mean   {mean:+.2f} points", 14, INK, bold=True)
    p.text(718, 371, f"95% interval   [{lo:+.2f}, {hi:+.2f}]", 12, MUTED)
    p.text(34, 489, "One bar per attainable difference. A one-match change in 64 tests moves a block by 1.5625 points.")
    p.save("differences", "Distribution of all 800 paired differences in held-out rejection. "
           "Cyan indicates increased rejection under rotation, orange decreased rejection and blue a tie.")


def interaction(stats):
    p = Plate(512, 5, "Interaction", "Does exploration change the effect of rotation?")
    ax = panel(p, 87, 166, 367, 229, "Held-out joint refusal")
    ax.set(xlim=(-.2, 1.2), ylim=(0, 1.025), xticks=[0, 1], xticklabels=["Standard", "High"],
           yticks=np.linspace(0, 1, 5))
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    for arms, marker, color in [("AC", "s", AMBER), ("BD", "o", ICE)]:
        values = np.array([stats[a, "heldout"] for a in arms])
        ax.plot([0, 1], values[:, 0], lw=2.5, marker=marker, ms=8, color=color)
        ax.vlines([0, 1], values[:, 1], values[:, 2], color=INK, lw=1.2)
    p.text(270, 450, "Exploration schedule", 12, MUTED, "center")
    p.key(510, 139, AMBER, "Fixed")
    p.key(621, 139, ICE, "Rotating")
    p.text(510, 192, "Rotation effect", 13, MUTED, bold=True)
    p.text(966, 192, "Points   [95% interval]", 13, MUTED, "right", True)
    for idx, (contrast, label) in enumerate([("standard", "Standard   B − A"),
                                             ("high", "High   D − C"),
                                             ("interaction", "High minus standard")]):
        y = 239+55*idx
        if idx == 2:
            p.box(498, y-23, 479, 46, PANEL)
        mean, lo, hi = 100*stats[contrast, "heldout"]
        p.text(510, y, label, 13, bold=idx == 2)
        p.text(966, y, f"{mean:+.2f}   [{lo:+.2f}, {hi:+.2f}]", 13, INK, "right", idx == 2)
    p.text(510, 423, "The interaction is (D − C) − (B − A).", 13, BLUE)
    p.text(34, 482, "Each block contributes both rotation effects on the same independent test panel. "+BAND)
    p.save("interaction", "Joint refusal by exploration and assignment. The interaction is the high-exploration "
           "rotation effect minus the standard-exploration rotation effect in percentage points.")


def robustness(stats):
    p = Plate(516, 6, "Robustness", "Which pairs hold out against every offer?",
              "6,400 pairs per arm   /   15 deals per pair")
    p.text(34, 134, "Training arm", 13, MUTED, bold=True)
    p.text(271, 134, "Resist all 15 offers   [95% interval]", 13, MUTED, bold=True)
    p.text(829, 134, "Uniform", 13, MUTED, "right", True)
    p.text(966, 134, "Both splits", 13, MUTED, "right", True)
    p.guide(160, 347, 271, 240, range(0, 101, 25), 100, "%")
    for i, arm in enumerate(ARMS):
        y = 177+i*50
        p.arm(y, arm)
        mean, lo, hi = stats[arm, "robust"]
        p.interval(271, y, 240, (mean, lo, hi), COLOR[arm])
        p.text(594, y, f"{mean:.1%}", 14, COLOR[arm], "right", True)
        p.text(735, y, f"[{lo:.1%}, {hi:.1%}]", 12, INK, "right")
        p.text(829, y, f"{stats[arm, 'uniform'][0]:.1%}", 13, INK, "right")
        p.text(966, y, f"{stats[arm, 'split_both'][0]:.1%}", 13, INK, "right")
    p.line(34, 397, 966, 397)
    p.text(34, 428, "Resisting every deal also defeats a profit-maximizing supplier. Uniform gives each offer equal weight.", 13)
    p.text(34, 474, "The last column counts pairs refusing both 1,100 / 100 and 100 / 1,100. "+BAND)
    p.save("robustness", "Full-menu resistance counts a pair only if it refuses every offer. The other columns "
           "show average refusal under uniform exposure and resistance to both asymmetric splits.")


def exposure(counts):
    p = Plate(513, 7, "Vulnerability", "How many offers break cooperation?",
              "6,400 pairs per arm   /   15 deals per pair")
    p.key(34, 129, AMBER, "Fixed")
    p.key(150, 129, ICE, "Rotating")
    p.text(966, 129, "Share of buyer pairs", 13, MUTED, "right")
    rates = counts/(N*GROUPS)
    top = np.ceil(10*rates.max()+.3)/10
    for j, (left, title) in enumerate([(84, "Standard exploration   /   A and B"),
                                        (567, "High exploration   /   C and D")]):
        ax = panel(p, left, 201, 392, 195, title)
        for i, color in enumerate([AMBER, ICE]):
            ax.bar(np.arange(16)+(i-.5)*.4, rates[j*2+i], color=color, width=.37, zorder=3)
        ax.set(xticks=range(16), xlim=(-.55, 15.55), ylim=(0, top))
        ax.yaxis.set_major_locator(MaxNLocator(5, steps=[1, 2, 5, 10]))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    p.text(500, 449, "Number of offers eliciting at least one signature", 13, INK, "center")
    p.text(500, 483, "Zero means complete resistance. Each pair contributes once to its arm’s distribution.", 12, MUTED, "center")
    p.save("exposure", "The distribution of exploitable offer counts among 6,400 pairs per arm. "
           "An offer is exploitable if either buyer signs.")


def profit(stats):
    p = Plate(529, 8, "Exploitation", "What can a supplier earn from a frozen pair?",
              "Mean supplier profit   /   Payoff units")
    p.text(34, 127, "Training arm", 13, MUTED, bold=True)
    p.text(966, 127, "Best response   [95% interval]", 13, MUTED, "right", True)
    top = max(stats[arm, "br_profit"][2] for arm in ARMS)
    ticks = MaxNLocator(5, steps=[1, 2, 5, 10]).tick_values(0, top)
    p.guide(153, 343, 290, 408, ticks, ticks[-1])
    for i, arm in enumerate(ARMS):
        y = 176+48*i
        p.arm(y, arm)
        mean, lo, hi = stats[arm, "br_profit"]
        earned = stats[arm, "final_profit"][0]
        x = 290+408*earned/ticks[-1]
        p.line(290, y, x, y, COLOR[arm], 5)
        p.line(x, y, 290+408*mean/ticks[-1], y, "#455977", 5)
        p.canvas.plot(x, y, marker="s", color=COLOR[arm], ms=7)
        p.interval(290, y, 408, np.array([mean, lo, hi])/ticks[-1], INK)
        p.text(790, y, f"{mean:.2f}", 14, INK, "right", True)
        p.text(966, y, f"[{lo:.2f}, {hi:.2f}]", 13, INK, "right")
    p.line(34, 390, 966, 390)
    p.text(34, 423, "Colored bars give the final assigned supplier’s frozen profit. Pale dots give the exact best response.", 13)
    p.text(34, 463, "The best response maximizes profit separately for each pair. A pair resisting all 15 offers yields zero profit.")
    p.text(34, 495, "The final assignment is the original supplier in fixed arms and the last of eight suppliers in rotating arms.")
    p.save("profit", "For each training arm, mean maximum profit over all offers compared with profit earned "
           "by the final assigned supplier. The best-response interval uses whole-block resampling.")


def diversity(stats):
    p = Plate(552, 9, "Behavioral diversity", "How many different offers do the buyers face?")
    p.text(34, 163, "Training arm", 13, MUTED, bold=True)
    p.text(383, 121, "During training", 13, INK, "center", True)
    p.text(751, 121, "Frozen suppliers", 13, INK, "center", True)
    p.line(267, 141, 509, 141)
    p.line(537, 141, 966, 141)
    columns = [
        (322, "All rounds", "all_effective", 15), (453, "Last 800", "recent_effective", 15),
        (597, "Encountered", "frozen_effective", 8), (742, "All eight", "population_effective", 8),
        (894, "Distinct deals", "population_distinct", 8),
    ]
    for x, title, _, _ in columns:
        p.text(x, 163, title, 12, MUTED, "center", True)
    for i, arm in enumerate(ARMS):
        y = 206+i*51
        p.arm(y, arm)
        for x, title, metric, maximum in columns:
            val = stats[arm, metric][0]
            p.text(x, y-4, f"{val:.2f}", 14, INK, "center", True)
            p.line(x-54, y+15, x+54, y+15, RULE, 3)
            p.line(x-54, y+15, x-54+108*val/maximum, y+15, COLOR[arm], 3)
    p.line(34, 402, 966, 402)
    p.text(34, 433, "The first four columns give effective offer counts, exp(entropy). Repeated offers reduce effective diversity.", 13)
    p.text(34, 470, "Counts are computed before averaging. Frozen columns use suppliers each pair met, then all eight in its arm.")
    p.text(34, 506, "The last column counts unique offers among all eight. Bars span 0–15 during training and 0–8 after freezing.")
    p.save("diversity", "Effective counts from each pair’s offer distribution during training and from frozen "
           "policies. The final column counts unique frozen offers across each arm’s eight suppliers.")


def offer_header(p, y, left, step):
    """Shared header for the two plates indexed by ordered deal."""
    p.text(34, y, "To A", 12, MUTED, bold=True)
    p.text(34, y+30, "To B", 12, MUTED, bold=True)
    for k, (a, b) in enumerate(OFFERS):
        x = left+step*k
        if k % 4 == 0:
            width = min(4, len(OFFERS)-k)*step
            p.box(x-step/2+2, y-13, width-4, 26, PANEL)
            p.text(x-step/2+width/2, y, f"{a:,}", 13, INK, "center", True)
        p.text(x, y+30, str(b), 11, MUTED, "center")


def frequency(freq):
    p = Plate(688, 10, "Offer frequencies", "Which deals do the suppliers offer?",
              "Percent of offers in each arm and window")
    left, step = 165, 55
    upper = np.ceil(20*freq.max())/20
    ramp = LinearSegmentedColormap.from_list("exposure", [PANEL, "#30639b", ICE])
    offer_header(p, 126, left, step)
    for group, title in enumerate(["All 8,000", "Last 800", "Frozen"]):
        y = 192+140*group
        p.text(34, y, title, 12, INK, bold=True)
        for i, arm in enumerate(ARMS):
            cy = y+31*i
            p.text(120, cy, arm, 13, COLOR[arm], "center", True)
            for k, rate in enumerate(freq[group, i]):
                x = left+k*step
                p.box(x-step/2+1, cy-14, step-2, 28, ramp(rate/upper))
                p.text(x, cy, f"{100*rate:.1f}", 11, INK if rate/upper < .64 else BG, "center")
    p.text(34, 596, "A   Fixed", 12, AMBER)
    p.text(130, 596, "B   Rotating", 12, ICE)
    p.text(252, 596, "Standard exploration", 12, MUTED)
    p.text(526, 596, "C   Fixed", 12, AMBER)
    p.text(622, 596, "D   Rotating", 12, ICE)
    p.text(744, 596, "High exploration", 12, MUTED)
    for n in range(101):
        p.box(84+2*n, 633, 2.1, 13, ramp(n/100))
    p.text(72, 640, "0%", 12, INK, "right")
    p.text(300, 640, f"{upper:.0%}", 12, INK)
    p.text(370, 640, "Each row sums to 100% before rounding. Frozen counts all 6,400 supplier choices.")
    p.save("frequency", "Pooled ordered offer frequencies by arm over all rounds, the last 800 and frozen "
           "greedy supplier policies. Percentages share one color scale.")


def learning(paths):
    p = Plate(517, 11, "Training dynamics", "How do refusal and profit change during training?")
    for i, arm in enumerate(ARMS):
        x = 34+239*i
        style = "-" if i < 2 else "--"
        p.canvas.plot([x, x+32], [131, 131], color=COLOR[arm], ls=style, lw=2.7)
        p.text(x+43, 131, f"{arm}   {LABEL[arm]}", 12, INK)
    for col, (left, title) in enumerate([(86, "Joint refusal"), (577, "Mean supplier profit")]):
        ax = panel(p, left, 205, 373, 194, title)
        ax.set(xlim=(0, T), xticks=np.arange(0, T+1, 2000))
        if col == 0:
            ax.set(ylim=(0, 1), yticks=np.linspace(0, 1, 5))
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        else:
            ax.set_ylim(bottom=0, top=100*np.ceil(paths[:, :, col].max()/100))
        for i, arm in enumerate(ARMS):
            ax.plot(np.arange(200, T, 400), paths[i, :, col], color=COLOR[arm],
                    marker="s" if arm in "AC" else "o", markersize=3.5,
                    linestyle="-" if i < 2 else "--", lw=2.3)
    p.text(500, 454, "Training round   /   Points average 400 consecutive rounds per block", 13, INK, "center")
    p.text(500, 488, "Training outcomes include exploration. The held-out suppliers never enter these markets.", 12, MUTED, "center")
    p.save("learning", "Mean joint rejection and supplier profit for all four arms in nonoverlapping "
           "400-round windows, plotted at their centers. These are training outcomes with exploration.")


def strategies(example):
    p = Plate(608, 12, "Frozen policies", "What does one matched buyer pair learn?",
              "Block 0   /   Pair 0   /   All four arms")
    left, step = 165, 55
    offer_header(p, 126, left, step)
    panel_choices = example["H"]["choices"]
    p.text(34, 193, "Tests", 12, MUTED, bold=True)
    for k in range(len(OFFERS)):
        p.text(left+k*step, 193, panel_choices.count(k), 12, INK, "center")
    p.line(34, 215, 966, 215)
    for i, arm in enumerate(ARMS):
        r = example[arm]
        y = 248+i*41
        p.text(34, y, arm, 14, COLOR[arm], bold=True)
        p.text(59, y, "Fixed" if arm in "AC" else "Rotating", 11, INK)
        chosen = r["choices"][r["last"][0]]
        for k in range(len(OFFERS)):
            a, b = r["a"][0][k], r["b"][0][k]
            x = left+k*step
            p.box(x-25, y-18, 50, 36, "#402c2a" if a or b else "#14354c",
                  INK if k == chosen else "none")
            p.text(x, y, "RA"[a]+"RA"[b], 12, AMBER if a or b else ICE, "center", True)
    p.text(34, 438, "R = reject, A = accept. The first letter is buyer A’s decision. The outlined cell is the final supplier’s deal.")
    p.text(34, 469, "The test row counts held-out suppliers choosing each deal. Arms A and B use standard exploration.")
    p.line(34, 498, 966, 498)
    for i, arm in enumerate(ARMS):
        r = example[arm]
        refused = sum(not (r["a"][0][k] or r["b"][0][k]) for k in panel_choices)
        x = 36+239*i
        p.text(x, 531, f"{arm}    {refused} of 8 refused", 13, COLOR[arm], bold=True)
    p.text(34, 576, "First block and pair by index. The matched arms start from the same agent seeds. C and D use high exploration.")
    p.save("strategies", "All 15 frozen joint actions for pair 0 in block 0, chosen by index. Highlighted "
           "deals belong to each pair’s last assigned supplier. Panel counts retain duplicate offers.")


def main():
    stats, diff, counts, freq, paths, example = load()
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "svg.hashsalt": "divide-and-rule-h3", "svg.fonttype": "path"}):
        rotation(np.array(list(islice(rotations(0), 8))))
        design()
        heldout(stats)
        differences(stats, diff)
        interaction(stats)
        robustness(stats)
        exposure(counts)
        profit(stats)
        diversity(stats)
        frequency(freq)
        learning(paths)
        strategies(example)


if __name__ == "__main__":
    main()
