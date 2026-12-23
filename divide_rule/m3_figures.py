"""M3 vector figures from the locked estimators and matched history reconstructions."""

import csv
import gzip
from pathlib import Path

from . import figures as base
from .figures import AMBER, BG, BLUE, ICE, INK, MUTED, PANEL, RULE, panel
from .game import OFFERS, payoffs
from .m3_design import M3, N, T

import matplotlib as mpl
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MaxNLocator
import numpy as np

ROOT = Path("results/m3")
BLOCKS = M3["blocks"]
FOCAL = [OFFERS.index(tuple(k)) for k in M3["focal_offers"]]
ARMS = "ABCD"
LABEL = {"A": "Live fixed", "B": "Live rotating",
         "C": "Fixed replay", "D": "Rotating replay"}
CONTRASTS = {
    "live": "Live rotation   B − A",
    "replay": "Replay rotation   D − C",
    "fixed": "Fixed   A − C",
    "rotating": "Rotating   B − D",
    "feedback": "Feedback interaction",
}
SOURCE = f"{BLOCKS} paired blocks   /   Mandatory 50% sharing"
RATE = "Held-out joint refusal   /   Percentage points"


def money(k):
    return " / ".join(f"{v:,}" for v in OFFERS[k])


def sign(x):
    return ICE if x > 0 else AMBER if x < 0 else BLUE


def plus(x, digits=2):
    return f"{x:+.{digits}f}".replace("-", "−") if round(x, digits) else f"{0:.{digits}f}"


def rows(filename):
    path = ROOT / filename
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        yield from csv.DictReader(f)


def estimates():
    stats = {(r["comparison"], r["metric"]): np.array([float(r[k]) for k in ("mean", "lo", "hi")])
             for r in rows("summary.csv")}
    effects = {key: [] for key in CONTRASTS}
    for r in rows("contrasts.csv"):
        dest = effects[r["comparison"]]
        if int(r["block"]) != len(dest):
            raise ValueError("unpaired contrast")
        dest.append(float(r["heldout"]))
    for label, series in effects.items():
        if len(series) != BLOCKS or not np.isclose(stats[label, "heldout"][0], np.mean(series)):
            raise ValueError("incomplete block distribution")
    offers = {(r["comparison"], int(r["offer"])): r for r in rows("offers.csv")}
    for label in (*ARMS, *CONTRASTS):
        part = [offers[label, k] for k in range(len(OFFERS))]
        if (sum(int(r["presentations"]) for r in part) != BLOCKS*N*N or
                not np.isclose(sum(float(r["heldout_contribution"]) for r in part),
                               stats[label, "heldout"][0])):
            raise ValueError("offer contributions disagree with published contrasts")
    return stats, effects, offers


class Plate(base.Plate):
    def __init__(self, height, number, label, title, context=SOURCE):
        super().__init__(height, f"M3.{number:02d}   /   {label}", title, context)

    def save(self, name, description):
        dest = base.DEST / "m3"
        dest.mkdir(exist_ok=True, parents=True)
        super().save("m3/"+name, description)
        svg = dest / (name+".svg")
        lines = svg.read_text(encoding="utf-8").splitlines()
        svg.write_text("".join(line.rstrip()+"\n" for line in lines), encoding="utf-8")

    def arm(self, y, arm, x=34):
        self.box(x, y-11, 24, 22, ICE if arm in "AB" else BLUE)
        self.text(x+12, y, arm, 12, BG, "center", True)
        self.text(x+36, y, LABEL[arm], 13, INK, bold=True)

    def arrow(self, x, y, u, v, color=MUTED):
        self.canvas.annotate("", (u, v), (x, y),
                             arrowprops=dict(arrowstyle="-|>", color=color, lw=1.6,
                                             mutation_scale=15))

    def node(self, x, y, width, title, detail, color=ICE):
        self.box(x-width/2, y-35, width, 70)
        self.box(x-width/2, y-35, 3, 70, color)
        self.text(x, y-12, title, 13, color, "center", True)
        self.text(x, y+13, detail, 12, INK, "center")


def feedback(anchor):
    p = Plate(595, 1, "Mechanism", "What changes when the same offers are replayed?",
              "One offer path   /   Two learning processes")
    p.text(34, 127, "LIVE", 12, ICE, bold=True)
    p.text(140, 127, "A supplier updates its estimate of the profit from the offer it just made.", 13)
    p.node(148, 199, 228, "Learning supplier", "Chooses an offer")
    p.node(500, 199, 228, "Two buyers", "Choose simultaneously")
    p.node(852, 199, 228, "Market settles", "All three learners update")
    p.arrow(262, 199, 386, 199, ICE)
    p.arrow(614, 199, 738, 199, ICE)
    p.line(852, 234, 852, 266, ICE, 1.5)
    p.line(852, 266, 672, 266, ICE, 1.5)
    p.line(328, 266, 148, 266, ICE, 1.5)
    p.arrow(148, 268, 148, 234, ICE)
    p.text(500, 266, "Realized profit can affect future offers", 12, ICE, "center", True)
    p.text(34, 311, "REPLAY", 12, BLUE, bold=True)
    p.text(140, 311, "Fresh buyers face the same sequence. Their decisions cannot change later offers.", 13)
    p.node(148, 380, 228, "Recorded offers", "In chronological order", BLUE)
    p.node(500, 380, 228, "Two new buyers", "Independent draws", BLUE)
    p.node(852, 380, 228, "Market settles", "Only the buyers update", BLUE)
    p.arrow(262, 380, 386, 380, BLUE)
    p.arrow(614, 380, 738, 380, BLUE)
    p.line(34, 439, 966, 439)
    k = int(anchor[0][0]["offer"])
    p.text(34, 471, f"{money(k)}   /   First five visits", 13, INK, bold=True)
    p.text(34, 505, "Block 0   ·   Pair 0   ·   Fixed", 12, MUTED)
    for y, label, color in [(467, "Round", MUTED), (496, "A   Live", ICE), (525, "C   Replay", BLUE)]:
        p.text(300, y, label, 12, color, bold=True)
    for j, (donor, recipient) in enumerate(zip(*anchor)):
        if j >= 5:
            break
        x = 439+116*j
        p.text(x, 467, donor["round"], 12, MUTED, "center")
        for y, record in [(496, donor), (525, recipient)]:
            p.box(x-52, y-13, 104, 26)
            p.text(x, y, action(record), 13, INK, "center", True)
    p.text(34, 565, "R = refuse, A = accept. The first letter gives buyer 1’s action. Only offers are copied.",
           12, MUTED)
    p.save("feedback", "A live supplier learns from profit. Replay buyers learn from their own actions "
           "and rewards on the identical offer path. The example shows the first five focal visits "
           "of fixed pair zero in block zero.")


def design():
    p = Plate(601, 2, "Experimental design", "Each live population supplies one set of histories",
              "800 matched blocks   /   256 million markets")
    p.text(34, 130, "Training inside each block", 15, INK, bold=True)
    for x, title, source, target, detail in [
            (178, "Fixed supplier", "A", "C", "Each pair meets one supplier"),
            (491, "Rotating suppliers", "B", "D", "Eight suppliers every eight rounds")]:
        p.text(x, 178, title, 14, INK, "center", True)
        p.node(x, 240, 288, f"{source}    Live training", detail)
        p.line(x, 275, x, 286, BLUE, 1.6)
        p.text(x, 303, "Copy 8 ordered histories", 12, BLUE, "center", True)
        p.arrow(x, 318, x, 342, BLUE)
        p.node(x, 378, 288, f"{target}    Replay training", "Eight fresh buyer pairs", BLUE)
    p.box(673, 130, 293, 283, "#102e44", "#365575")
    for y, title, tint, emph in [(163, "Independent test panel", ICE, True),
                                 (207, "Train 8 additional fixed trios", INK, False),
                                 (236, "Freeze all 8 suppliers", INK, False),
                                 (303, "Cross each arm’s 8 pairs", INK, False),
                                 (331, "with all 8 test suppliers", INK, False),
                                 (380, "64 tests per arm", ICE, True)]:
        p.text(820, y, title, 13, tint, "center", emph)
    p.line(695, 270, 944, 270, "#365575")
    p.text(34, 450, "Every live arm has eight permanent pairs and eight suppliers. Each agent makes 8,000 decisions.", 13)
    p.line(34, 480, 966, 480)
    p.text(34, 515, "Training budget", 13, INK, bold=True)
    for x, val, detail, color in [(249, "102.4 million", "Live markets", ICE),
                                  (492, "102.4 million", "Replay markets", BLUE),
                                  (735, "51.2 million", "Holdout markets", INK)]:
        p.text(x, 515, val, 16, color, bold=True)
        p.text(x, 550, detail, 12, MUTED)
    p.save("design", "Fixed and rotating groups generate schedules for independent replay buyers. "
           "Every arm meets the same test suppliers. Each of 800 blocks accounts for 320,000 markets.")


def primary(stats):
    p = Plate(549, 3, "Primary test", "Does feedback change the rotation penalty?", RATE)
    mean, lo, hi = 100*stats["feedback", "heldout"]
    p.text(34, 136, "Live rotation effect   −   Replay rotation effect", 15, INK, bold=True)
    p.text(966, 136, "(B − A) − (D − C)", 15, INK, "right", True)
    p.box(34, 172, 286, 185, PANEL)
    p.text(59, 207, "Mean interaction", 13, MUTED, bold=True)
    p.text(59, 259, f"{plus(mean)} points", 25, INK, bold=True)
    p.text(59, 317, f"95% CI    [{plus(lo)}, {plus(hi)}]", 13, INK)
    x, width = 380, 547
    extent = max(abs(lo), abs(hi))+.15
    ticks = MaxNLocator(6, steps=[1, 2, 2.5, 5, 10]).tick_values(-extent, extent)

    def scaled(value):
        return (value-ticks[0])/(ticks[-1]-ticks[0])

    for v in ticks:
        cx = x+width*scaled(v)
        p.line(cx, 225, cx, 305, MUTED if v == 0 else RULE)
        p.text(cx, 329, f"{v:g}".replace("-", "−"), 12, INK, "center")
    p.interval(x, 262, width, (scaled(v) for v in (mean, lo, hi)), INK)
    p.text(x, 192, "More harmful live", 13, AMBER, bold=True)
    p.text(x+width, 192, "Less harmful live", 13, ICE, "right", True)
    p.line(34, 388, 966, 388)
    verdict = ("Supports H4" if hi < 0 else
               "Opposite direction to H4" if lo > 0 else "Inconclusive for H4")
    p.text(34, 426, verdict, 15, INK, bold=True)
    p.text(34, 466, "H4 predicts a more negative rotation effect on refusal in live training than in replay.", 13)
    p.text(34, 508, "The 95% percentile interval uses 20,000 resamples of 800 blocks, keeping all four arms together.")
    p.save("primary", f"Live minus replay rotation effect on held-out refusal, {plus(mean)} percentage "
           f"points with 95% interval from {plus(lo)} to {plus(hi)}. {verdict}.")


def effects(stats):
    p = Plate(610, 4, "Components", "How often do both buyers refuse an unseen supplier?")
    p.text(34, 134, "Arm", 13, MUTED, bold=True)
    p.text(278, 134, "Joint refusal", 13, MUTED, bold=True)
    p.text(966, 134, "Mean   [95% interval]", 13, MUTED, "right", True)
    for v in range(0, 101, 25):
        x = 278+3.97*v
        p.line(x, 161, x, 331)
        p.text(x, 350, f"{v}%", 11, MUTED, "center")
    for i, label in enumerate(ARMS):
        y = 180+i*43
        p.arm(y, label)
        mean, lo, hi = stats[label, "heldout"]
        color = ICE if label in "AB" else BLUE
        p.line(278, y, 278+397*mean, y, color, 3)
        p.interval(278, y, 397, (mean, lo, hi), INK)
        p.text(795, y, f"{mean:.2%}", 14, color, "right", True)
        p.text(966, y, f"[{lo:.2%}, {hi:.2%}]", 13, INK, "right")
    p.line(34, 385, 966, 385)
    for i, key in enumerate(("live", "replay", "fixed", "rotating")):
        x, y = 34+476*(i%2), 422+70*(i//2)
        p.text(x, y, CONTRASTS[key], 13, MUTED, bold=True)
        mean, lo, hi = stats[key, "heldout"]*100
        p.text(x, y+30, f"{plus(mean)} points    [{plus(lo)}, {plus(hi)}]", 15, INK, bold=True)
    p.text(34, 572, "Differences use percentage points. Intervals resample whole blocks and retain repeated offers.")
    p.save("effects", "Joint refusal in the four arms. Differences compare rotation to fixed within each "
           "mode, then live to replay within each assignment. All intervals are paired by block.")


def distributions(effects):
    p = Plate(678, 5, "Block variation", "Do all 800 blocks point the same way?", RATE)
    labels = ("feedback", "live", "replay", "fixed", "rotating")
    values = np.array([effects[label] for label in labels])
    grid = N*N
    scores = np.rint(values*grid).astype(int)
    if not np.allclose(values, scores/grid):
        raise ValueError("inconsistent block effects")
    bound = max(abs(scores.ravel()))
    keys = np.arange(-bound, bound+1)
    counts = np.array([np.bincount(row+bound, minlength=len(keys)) for row in scores])
    limit = 10*np.ceil(1+100*bound/grid/10)
    p.text(34, 134, "Paired difference", 13, MUTED, bold=True)
    p.text(487, 134, "Count of blocks", 13, MUTED, "center", True)
    for x, title, tint in [(780, "Negative", AMBER), (860, "Zero", BLUE), (936, "Positive", ICE)]:
        p.text(x, 134, title, 12, tint, "center", True)
    peak = np.ceil(counts.max()/10)*10
    for i, key in enumerate(labels):
        y = 160+i*87
        ax = panel(p, 293, y, 406, 68, "")
        ax.set(xlim=(-limit, limit), ylim=(0, peak), yticks=[0, peak])
        ax.bar(keys*100/grid, counts[i], width=90/grid,
               color=[sign(k) for k in keys])
        ax.axvline(0, color=BLUE, lw=.8, alpha=.65, zorder=0)
        ticks = np.linspace(-limit, limit, 5)
        ax.set_xticks(ticks)
        ax.tick_params(labelsize=10, labelbottom=i == 4)
        p.text(34, y+36, CONTRASTS[key], 12, INK, bold=i == 0)
        for x, mask in [(780, keys < 0), (860, keys == 0), (936, keys > 0)]:
            p.text(x, y+36, counts[i, mask].sum(), 14, INK, "center", True)
    p.text(34, 642, "Possible effects are spaced 1.5625 points apart. All five distributions use the same scales.")
    p.save("distributions", "Histograms of paired block effects in joint refusal. Each row contains "
           "800 observations. Orange marks a negative difference, blue a tie and cyan a positive difference.")


def vulnerability(offers):
    p = Plate(590, 6, "Equilibrium selection", "Which deals do both buyers sign?",
              "6,400 frozen pairs per arm   /   Joint signing")
    ramp = LinearSegmentedColormap.from_list("signing", [PANEL, "#374c78", "#c47455", AMBER])
    p.text(34, 128, "Each cell is a percentage. Rows give the offer to buyer 1, columns the offer to buyer 2.", 13)
    upper = max(.1, np.ceil(10*max(float(offers[l, k]["both"]) for l in ARMS for k in range(15)))/10)
    for idx, label in enumerate(ARMS):
        left = 34+237*idx
        p.arm(179, label, left)
        for j, v in enumerate([100, 650, 800, 1100]):
            p.text(left+61+44*j, 218, v, 10, MUTED, "center")
            p.text(left+32, 255+40*j, v, 10, MUTED, "right")
        for k in range(15):
            x, y = left+61+(k % 4)*44, 255+40*(k // 4)
            v = float(offers[label, k]["both"])
            p.box(x-21, y-19, 42, 38, ramp(v/upper), INK if k in FOCAL else "none")
            p.text(x, y, f"{100*v:.1f}", 11, INK if v/upper < .59 else BG, "center", True)
        p.text(left+193, 375, "×", 16, MUTED, "center")
    for j in range(101):
        p.box(72+j*2, 429, 2.1, 14, ramp(j/100))
    p.text(61, 436, "0%", 12, MUTED, "right")
    p.text(286, 436, f"{upper:.0%}", 12, MUTED)
    p.text(378, 436, "Outlined cells identify the three offers specified before training.", 12)
    p.line(34, 474, 966, 474)
    p.text(34, 513, "Each pair faces all 15 offers. The 1,100 / 1,100 deal exceeds the budget. Values round to 0.1 point.")
    singles = [sum(int(offers[label, k]["menu_single"]) for k in range(15)) for label in ARMS]
    counts = "     ".join(f"{arm}   {n:,}" for arm, n in zip(ARMS, singles))
    p.text(34, 549, "Cases with only one signature per 96,000 tests, counted separately", 12, MUTED)
    p.text(966, 549, counts, 13, INK, "right", True)
    p.save("vulnerability", "Four matrices give joint signing rates on all feasible offers. Highlighted "
           "offers are 650/650, 650/800 and 800/650. Unilateral signatures in A to D total "
           + ", ".join(map(str, singles)) + " respectively.")


def contributions(stats, offers):
    p = Plate(768, 7, "Decomposition", "Which deals account for changes in refusal?", RATE)
    parts = ("live", "replay", "feedback")
    values = np.array([[100*float(offers[key, k]["heldout_contribution"])
                        for k in range(15)] for key in parts])
    bound = np.max(np.abs(values)) or 1
    p.text(34, 129, "Offer", 12, MUTED, bold=True)
    p.text(221, 129, "Tests", 12, MUTED, "right", True)
    for j, name in enumerate(("Live rotation", "Replay rotation", "Interaction")):
        p.text(360+j*246, 129, name, 13, INK, "center", True)
    for k in range(15):
        y = 167+31*k
        if k in FOCAL:
            p.box(28, y-15, 944, 30, PANEL)
            p.box(28, y-15, 3, 30, BLUE)
        p.text(41, y, money(k), 12, INK, bold=k in FOCAL)
        tests = int(offers["A", k]["presentations"])
        p.text(221, y, f"{tests:,}", 12, MUTED, "right")
        for j, column in enumerate(values):
            v = column[k]
            x = 335+246*j
            p.line(x, y-15, x, y+15, MUTED)
            p.line(x, y, x+76*v/bound, y, sign(v), 9)
            p.text(x+131, y, plus(v, 3), 11, INK, "right")
    p.line(34, 632, 966, 632)
    p.text(41, 657, "All offers", 13, INK, bold=True)
    p.text(221, 657, f"{BLOCKS*N*N:,}", 13, INK, "right", True)
    for j, key in enumerate(parts):
        p.text(466+246*j, 657, plus(100*stats[key, "heldout"][0], 3), 12, INK, "right", True)
    p.key(34, 701, AMBER, "Negative")
    p.key(160, 701, ICE, "Positive")
    p.key(276, 701, BLUE, "Focal offers")
    p.text(445, 701, f"Bars share a scale of ±{bound:.3f} points. Totals use unrounded data.")
    p.text(34, 739, "Tests count presentations per arm. Divide each net refusal count by 51,200 and multiply by 100.")
    p.save("contributions", "Additive offer contributions to the live and replay rotation effects "
           "and their difference. Tests include every held-out supplier even when offers repeat.")


def robustness(stats):
    p = Plate(550, 10, "Robustness", "Can the buyers refuse all 15 offers?",
              "6,400 pairs per arm   /   Full menu")
    p.text(34, 132, "Training arm", 13, MUTED, bold=True)
    p.text(249, 132, "All 15 offers   [95% interval]", 13, MUTED, bold=True)
    for x, label in [(730, "Uniform"), (843, "Both splits"), (966, "Vulnerable")]:
        p.text(x, 132, label, 13, MUTED, "right", True)
    ticks = MaxNLocator(4, steps=[1, 2, 5, 10]).tick_values(
        0, 100*max(stats[a, "robust"][2] for a in ARMS))
    for tick in ticks:
        x = 249+189*tick/ticks[-1]
        p.line(x, 162, x, 353)
        p.text(x, 376, f"{tick:g}%", 11, MUTED, "center")
    for i, label in enumerate(ARMS):
        y = 181+i*51
        p.arm(y, label)
        val = stats[label, "robust"]
        c = ICE if i < 2 else BLUE
        p.interval(249, y, 189, 100*val/ticks[-1], c)
        p.text(520, y, f"{val[0]:.2%}", 13, c, "right", True)
        p.text(646, y, f"[{val[1]:.1%}, {val[2]:.1%}]", 11, INK, "right")
        p.text(730, y, f"{stats[label, 'uniform'][0]:.1%}", 13, INK, "right")
        p.text(843, y, f"{stats[label, 'split_both'][0]:.2%}", 13, INK, "right")
        p.text(966, y, f"{stats[label, 'holes'][0]:.2f} / 15", 13, INK, "right")
    p.line(34, 404, 966, 404)
    p.text(34, 438, "Uniform weights each deal equally. The split test requires refusal of 1,100 / 100 and 100 / 1,100.", 13)
    p.text(34, 477, "The last column counts deals with a signature, averaged over pairs. Zero means full resistance.")
    p.text(34, 516, "Intervals resample all 800 blocks. Every feasible sale is profitable for the supplier.", 12, MUTED)
    p.save("robustness", "Fraction of pairs resisting all offers, average refusal under uniform offers, "
           "resistance to both asymmetric splits and mean number of exploitable offers.")


def economics(stats):
    p = Plate(574, 11, "Economic outcomes", "What does a profitable weakness cost the buyers?",
              "Mean payoffs in game units")
    p.text(34, 162, "Training arm", 13, MUTED, bold=True)
    p.text(434, 127, "Supplier profit", 14, INK, "center", True)
    p.text(824, 127, "Combined buyer payoff", 14, INK, "center", True)
    p.line(252, 144, 666, 144)
    p.line(696, 144, 966, 144)
    p.key(254, 167, ICE, "Held out")
    p.key(385, 167, AMBER, "Maximum")
    p.text(805, 167, "Held out", 12, MUTED, "right", True)
    p.text(966, 167, "Minimum", 12, MUTED, "right", True)
    peak = max(stats[a, "br_profit"][0] for a in ARMS)
    end = 50*np.ceil(peak/50)
    for tick in np.linspace(0, end, 5):
        x = 254+307*tick/end
        p.line(x, 201, x, 424)
        p.text(x, 444, f"{tick:g}", 11, MUTED, "center")
    for i, label in enumerate(ARMS):
        y = 222+i*60
        p.arm(y, label)
        for dy, metric, color in [(-10, "heldout_profit", ICE), (10, "br_profit", AMBER)]:
            value = stats[label, metric][0]
            p.line(254, y+dy, 254+307*value/end, y+dy, color, 7)
            p.text(658, y+dy, f"{value:,.2f}", 13, color, "right", True)
        p.text(805, y, f"{stats[label, 'heldout_buyers'][0]:,.2f}", 14, INK, "right", True)
        p.text(966, y, f"{stats[label, 'min_buyers'][0]:,.2f}", 14, INK, "right")
    p.line(34, 473, 966, 473)
    p.text(34, 504, "The common panel gives the held-out payoffs. The maximum and minimum use all 15 deals for each pair.")
    p.text(34, 541, "Joint refusal pays buyers 2,000 in total. A sale splits 1,950 among three agents. Buyers share equally.")
    p.save("economics", "Mean supplier profit on the independent panel and under a pair-specific best "
           "response. Combined buyer payoffs are shown on the panel and under the worst offer.")


def action(row):
    return "RA"[int(row["a"])]+"RA"[int(row["b"])]


def examples():
    """Follow the protocol order for illustrating paired trajectories."""
    summaries = {(r["case"], r["arm"]): r for r in rows("cases.csv")}
    live = [r for r in summaries.values() if r["arm"] in "AB"]
    anchor = next(r for r in live if r["selection"] == "anchor" and r["arm"] == "A"
                  and int(r["offer"]) == FOCAL[1])
    selected = []
    for reason in ("AA_RR", "RR_AA"):
        preferred = [r for r in live if r["selection"] == reason and
                     r["arm"] == "B" and int(r["offer"]) == FOCAL[1]]
        if preferred:
            selected.append(preferred[0])
    for row in sorted(live, key=lambda r: r["selection"] == "anchor"):
        if len(selected) < 2 and row not in selected:
            selected.append(row)
    records = {}
    cases = []
    for row in [anchor, *selected]:
        labels = "AC" if row["arm"] == "A" else "BD"
        keys = [(row["case"], label) for label in labels]
        cases.append([(summaries[key], records.setdefault(key, [])) for key in keys])
    for r in rows("case_visits.csv.gz"):
        dest = records.get((r["case"], r["arm"]))
        if dest is not None:
            dest.append(r)
    for (a, first), (b, second) in cases:
        if ([r["round"] for r in first] != [r["round"] for r in second] or
                int(a["visits"]) != len(first) or int(b["visits"]) != len(second)):
            raise ValueError("matched visit times disagree")
        for r in first+second:
            rewards = payoffs(OFFERS[int(r["offer"])], int(r["a"]), int(r["b"]), .5)
            if rewards != tuple(float(r[key]) for key in ("ra", "rb", "rs")):
                raise ValueError("training reward does not match the simultaneous choices")
    return (cases[0][0][1], cases[0][1][1]), cases[1:]


def training_axis(p, left, top, title, limits, ticks):
    ax = panel(p, left, top, 380, 153, title)
    ax.set(xlim=(0, T), xticks=np.arange(0, T+1, 2000), ylim=limits, yticks=ticks)
    ax.tick_params(labelsize=10, pad=6)
    return ax


def identify(summary):
    return f"Block {summary['block']}   /   Pair {summary['pair']}   /   {money(int(summary['offer']))}"


def buyers(cases):
    p = Plate(756, 8, "Buyer learning", "When does signing look better than refusing?",
              "Two selected cases   /   Estimated action values")
    p.key(34, 126, ICE, "Buyer 1")
    p.key(165, 126, AMBER, "Buyer 2")
    p.text(966, 126, "Vertical axis     Q(sign) − Q(refuse) for the focal offer", 13, INK, "right")
    for j, pair in enumerate(cases):
        left = 87+j*483
        p.text(left, 176, identify(pair[0][0]), 14, INK, bold=True)
        for i, (summary, trace) in enumerate(pair):
            y = 245+i*231
            label = f"{summary['arm']}    {'Live' if i == 0 else 'Replay'}"
            ax = training_axis(p, left, y, label, (-1020, 1020), [-1000, -500, 0, 500, 1000])
            ax.axhline(0, color=MUTED, lw=.9)
            rounds = [0]+[int(r["round"]) for r in trace]+[T]
            for buyer, c in [("qa", ICE), ("qb", AMBER)]:
                gap = [0]+[float(r[buyer+"_a"])-float(r[buyer+"_r"]) for r in trace]
                ax.step(rounds, gap+[gap[-1]], where="post", color=c, lw=1.3,
                        ls="-" if buyer == "qa" else "--")
            p.text(left+380, y-27, f"Frozen   {summary['frozen']}", 12, MUTED, "right", True)
    p.text(500, 684, "Training round", 13, INK, "center", True)
    p.text(34, 722, "Values change only at this offer. Positive favors signing. Cases were selected by frozen outcome.")
    p.save("buyers", "Buyer-specific post-update value of signing minus refusing over 8,000 rounds. "
           "The upper and lower traces in each column face the same offers but learn from independent choices.")


def suppliers():
    p = Plate(604, 9, "Supplier learning", "How does a supplier value the three focal deals?",
              "Block 0   /   Supplier 0   /   Both live arms")
    colors = [BLUE, ICE, AMBER]
    for i, k in enumerate(FOCAL):
        p.key(34+168*i, 128, colors[i], money(k))
    p.text(966, 128, "Vertical axis     Estimated profit", 13, INK, "right")
    trace = {"A": [], "B": []}
    for r in rows("supplier_visits.csv.gz"):
        trace[r["arm"]].append(r)
    ymax = 200*np.ceil((max(float(r[f"q{k}"]) for data in trace.values()
                             for r in data for k in FOCAL)+20)/200)
    ticks = MaxNLocator(5, steps=[1, 2, 5, 10]).tick_values(0, ymax)
    for i, (label, data) in enumerate(trace.items()):
        if [int(r["round"]) for r in data] != list(range(1, T+1)):
            raise ValueError("missing supplier update")
        x = 84+483*i
        ax = training_axis(p, x, 201, f"{label}    {LABEL[label]}", (0, ymax), ticks[ticks <= ymax])
        p.text(x, 407, "Offer", 12, MUTED, bold=True)
        p.text(x+228, 407, "Times chosen", 12, MUTED, "right", True)
        p.text(x+380, 407, "Final estimate", 12, MUTED, "right", True)
        for j, k in enumerate(FOCAL):
            y = 446+31*j
            vals = [0]+[float(r[f"q{k}"]) for r in data]
            ax.step(range(T+1), vals, where="post", color=colors[j], lw=1.3)
            p.text(x, y, money(k), 13, colors[j], bold=True)
            p.text(x+228, y, f"{sum(int(r['offer']) == k for r in data):,}", 13, INK, "right")
            p.text(x+380, y, f"{vals[-1]:.2f}", 13, INK, "right")
    p.line(34, 535, 966, 535)
    p.text(34, 572, "Horizontal axis gives training round. Realized profit updates only the chosen offer’s estimate.")
    p.save("suppliers", "Post-update estimates for supplier zero across both live arms of block zero. "
           "Supplier identity stays fixed in the plot even as it moves among buyer pairs in arm B.")


def histories(cases):
    p = Plate(726, 12, "Matched histories", "The same offers can lead to different decisions",
              "Selected examples   /   Simultaneous actions")
    p.key(34, 129, ICE, "Both refuse")
    p.key(201, 129, AMBER, "Both sign")
    p.key(357, 129, BLUE, "One signs")
    p.text(966, 129, "Each bar spans 400 training rounds", 12, MUTED, "right")
    for idx, pair in enumerate(cases):
        y = 179+242*idx
        p.text(34, y, identify(pair[0][0]), 14, INK, bold=True)
        p.text(966, y, f"{len(pair[0][1]):,} visits in each arm", 13, INK, "right", True)
        for x, title in [(704, "First RR"), (803, "First AA"), (917, "Frozen")]:
            p.text(x, y+38, title, 12, MUTED, "center", True)
        p.text(388, y+38, "Action shares among visits to the deal", 12, MUTED, "center", True)
        for i, (r, data) in enumerate(pair):
            row_y = y+88+61*i
            p.text(34, row_y, f"{r['arm']}    {'Live' if i == 0 else 'Replay'}", 13, INK, bold=True)
            bins = np.zeros((20, 3), int)
            for item in data:
                bins[(int(item["round"])-1)//400, int(item["a"])+int(item["b"])] += 1
            for j, counts in enumerate(bins):
                x, bottom = 142+25*j, row_y+24
                if counts.sum() == 0:
                    p.text(x+11, row_y, "–", 11, MUTED, "center")
                else:
                    for count, color in zip(counts, [ICE, BLUE, AMBER]):
                        height = 48*count/counts.sum()
                        if count:
                            p.box(x, bottom-height, 22, height, color)
                        bottom -= height
            for x, field in [(704, "first_rr"), (803, "first_aa"), (917, "frozen")]:
                p.text(x, row_y, r[field] or "–", 13, INK, "center", field == "frozen")
        for j in range(5):
            p.text(141+j*125, y+196, str(j*2000), 11, MUTED, "center")
    p.line(34, 640, 966, 640)
    p.text(34, 671, "First RR or AA marks 20 visits preferring refusal or signing together, with at least 18 matching outcomes.")
    p.text(34, 701, "A dash marks an empty bin or absent window. Cases selected by outcome cannot establish frequency.")
    p.save("histories", "Observed joint actions on two selected schedules, by 400-round window. RR means "
           "joint refusal and AA means joint signing. Donor and replay have identical visit times.")


def main():
    stats, effects_by_block, offers = estimates()
    anchor, cases = examples()
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "svg.hashsalt": "divide-and-rule-m3", "svg.fonttype": "path"}):
        feedback(anchor)
        design()
        primary(stats)
        effects(stats)
        distributions(effects_by_block)
        vulnerability(offers)
        contributions(stats, offers)
        buyers(cases)
        suppliers()
        robustness(stats)
        economics(stats)
        histories(cases)


if __name__ == "__main__":
    main()
