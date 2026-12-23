"""Render the manuscript plates from the analytic game and archived runs.

Run from the repository root with python -m divide_rule.figures.
Both exports are fully vector, including the 300 by 300 cross-play matrices.
"""

import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib as mpl
import numpy as np

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import PercentFormatter

from .evaluate import bootstrap_weights
from .game import AMOUNTS, OFFERS, payoffs
from .study import CONFIG, load_runs


BG, PANEL, RULE = "#0c1629", "#152640", "#2a405b"
INK, MUTED = "#f0f7ff", "#b4c9e1"
ICE, BLUE, AMBER = "#63e7fc", "#83abff", "#ffb17e"
CONTEXT = "Replication   /   Required 50% sharing"
DEST = Path("figures")


class Plate:
    """Lay out an illustration on a 1,000-unit canvas, with a shared type scale."""

    def __init__(self, height, label, title, context):
        self.height = height
        self.title = title
        self.fig = plt.figure(figsize=(12, 0.012 * height), facecolor=BG)
        self.canvas = self.axis(0, 0, 1000, height)
        self.canvas.set(xlim=(0, 1000), ylim=(height, 0))
        self.canvas.set_axis_off()
        self.text(34, 28, label.upper(), 11, ICE, bold=True)
        self.text(966, 28, context, 12, MUTED, "right")
        self.text(34, 65, title, 20, bold=True)
        self.line(34, 93, 966, 93)

    def axis(self, x, y, w, h):
        return self.fig.add_axes((x / 1000, 1 - (y+h)/self.height,
                                  w / 1000, h / self.height), facecolor="none")

    def text(self, x, y, label, size=12, color=INK, align="left", bold=False):
        self.canvas.text(x, y, label, ha=align, va="center", color=color, fontsize=size,
                         weight="bold" if bold else "normal")

    def line(self, x, y, x2, y2, color=RULE, width=1, zorder=2):
        self.canvas.plot([x, x2], [y, y2], color=color, lw=width, zorder=zorder,
                         solid_capstyle="butt")

    def box(self, x, y, w, h, fill=PANEL, border="none"):
        self.canvas.add_patch(Rectangle((x, y), w, h, fc=fill, ec=border, lw=1.4))

    def key(self, x, y, color, text):
        self.box(x, y-6, 12, 12, color)
        self.text(x+20, y, text)

    def interval(self, x, y, width, values, color):
        mean, lo, hi = values
        if lo < hi:
            self.line(x+width*lo, y, x+width*hi, y, color, 2)
            for endpoint in (lo, hi):
                tick = x+width*endpoint
                self.line(tick, y-5, tick, y+5, color, 1.1)
        self.canvas.plot(x+width*mean, y, marker="o", color=color, mec=BG, mew=.8, ms=6.5)

    def save(self, name, description):
        DEST.mkdir(exist_ok=True)
        svg = DEST / f"{name}.svg"
        self.fig.savefig(svg,
                         metadata={"Title": self.title, "Description": description, "Date": None})
        # Matplotlib stores descriptions only in RDF. Expose them to readers
        # that use the SVG accessibility tree, including when opened directly.
        data = svg.read_text(encoding="utf-8")
        data = data.replace("<svg ", '<svg role="img" aria-labelledby="title desc" ', 1)
        data = data.replace("<title>", '<title id="title">', 1)
        svg.write_text(data.replace("</title>", '</title>\n <desc id="desc">' +
                                    escape(description) + "</desc>", 1), encoding="utf-8")
        self.fig.savefig(DEST / f"{name}.pdf",
                         metadata={"Title": self.title, "Subject": description, "CreationDate": None})
        plt.close(self.fig)


def game():
    p = Plate(505, "01   /   Game sequence", "Who sees what, and when?",
              "One market   /   Three independent policies")
    actors = [(320, "Buyer A", ICE), (580, "Supplier", AMBER), (840, "Buyer B", BLUE)]
    for x, role, color in actors:
        p.text(x, 124, role, 14, color, "center", True)
        for y in (189, 255):
            p.line(x, y, x, y+22, RULE, 2.5)
    rows = [
        ("1    Agreement", "Opt in or out", "Sees pact status", 1),
        ("2    Offer", "Sees both offers", "Chooses one of 15 pairs", -1),
        ("3    Decision", "Accept or reject", "Waits for both", 0),
    ]
    for index, (stage, buyer, seller, direction) in enumerate(rows):
        y = 167 + 66*index
        p.text(34, y, stage, 13, MUTED, bold=True)
        for x, _, color in actors:
            p.box(x-107, y-22, 214, 44, PANEL)
            p.line(x-107, y-22, x-107, y+22, color, 2.5)
            p.text(x, y, seller if x == 580 else buyer, 12, INK, "center")
        if direction:
            for side in (-1, 1):
                x, dx = 580 + side*130, side*direction*19
                p.canvas.annotate("", (x-dx, y), (x+dx, y),
                                  arrowprops=dict(arrowstyle="-|>", color=INK, mutation_scale=14))
    p.text(34, 351, "Buyers act simultaneously at each shared decision. Required sharing skips the opt-in.", 13)
    p.line(34, 378, 966, 378)
    p.text(34, 410, "Both reject", 14, ICE, bold=True)
    p.text(220, 410, "Each buyer earns 1,000. The supplier earns zero.", 13)
    p.text(34, 452, "Anyone signs", 14, AMBER, bold=True)
    p.text(220, 452, "The supplier keeps 1,950 minus payments to signers. With an active pact,\n"
                     "each signer transfers a fixed share of its payment to the other buyer.", 13)
    p.save("game", "The supplier observes the pact state only. Buyers observe the same ordered "
                   "offers and cannot condition on each other's current decision.")


def payoffs_plate():
    p = Plate(423, "02   /   Payoffs", "Sharing changes the incentive to sign alone",
              "Offers   /   1,100 to A and 100 to B")
    for start, rate, title in [(34, 0, "No transfers"), (521, .5, "50% transfers")]:
        p.text(start, 125, title, 15, bold=True)
        for i, decision in enumerate(("rejects", "signs")):
            p.text(start+182+i*177, 164, "B "+decision, 12, BLUE, "center", True)
            p.text(start, 216+i*80, "A "+decision, 12, ICE, bold=True)
        matrix = {(a, b): payoffs((1100, 100), a, b, rate) for a in (0, 1) for b in (0, 1)}
        for (a, b), outcome in matrix.items():
            is_ne = outcome[0] >= matrix[1-a, b][0] and outcome[1] >= matrix[a, 1-b][1]
            x, y = start+182+177*b, 216+80*a
            p.box(x-85, y-36, 170, 72, PANEL, INK if is_ne else "none")
            for j, (value, color) in enumerate(zip(outcome, [ICE, BLUE, AMBER])):
                p.text(x+54*(j-1), y, f"{value:.0f}", 13, color, "center", True)
    p.line(34, 355, 966, 355)
    for x, color, label in [(34, ICE, "Buyer A"), (162, BLUE, "Buyer B"), (290, AMBER, "Supplier")]:
        p.key(x, 386, color, label)
    p.box(624, 379, 23, 14, PANEL, INK)
    p.text(658, 386, "Pure Nash equilibrium given the offers")
    p.save("payoffs", "Each cell gives A, B and supplier payoffs. Joint signing is always a pure "
                      "equilibrium. Joint rejection is also an equilibrium at 50% sharing.")


def equilibria():
    p = Plate(592, "03   /   Acceptance subgames", "When does joint rejection risk-dominate?",
              "Effective share transferred   /   Buyer order interchangeable")
    p.key(34, 125, AMBER, "Only joint signing")
    p.key(232, 125, "#507bc5", "Two strict equilibria, signing risk-dominates")
    p.key(609, 125, ICE, "Two strict equilibria, refusal risk-dominates")
    p.text(34, 169, "Offer pair", 12, MUTED, bold=True)
    p.text(966, 169, "Risk tie", 12, MUTED, "right", True)
    left, width = 185, 660
    for i, (x, y) in enumerate((a, b) for a, b in OFFERS if a <= b):
        top = 193 + 34*i
        # A joint-refusal equilibrium needs both retained amounts <= 1,000.
        # Risk dominance compares the products of unilateral deviation losses.
        unique_end = max(0, 1 - 1000/max(x, y))
        tie = 1 - 1000/(x+y)
        p.text(34, top+11, f"{x:,}  /  {y:,}", 13)
        for start, end, color in [(0, unique_end, AMBER), (unique_end, max(tie, 0), "#507bc5"),
                                  (max(0, tie), .5, ICE)]:
            p.box(left + 2*width*start, top, 2*width*(end-start), 22, color)
        p.text(966, top+11, f"{tie:.2%}" if tie >= 0 else "None", 12, INK, "right")
    for i in range(6):
        x = left+i*width/5
        p.text(x, 169, f"{10*i}%", 12, MUTED, "center")
        p.line(x, 183, x, 493, (0.045, 0.1, 0.17, .35))
    p.line(34, 512, 966, 512)
    p.text(34, 537, "At 1/11 (9.09%), joint refusal first becomes a weak equilibrium for offers involving 1,100.", 13)
    p.text(34, 565, "For 100 and 1,100, the two products of deviation losses tie at 1/6 (16.67%).", 13)
    p.save("equilibria", "All nine feasible unordered pairs. A retained offer above 1,000 rules out "
                         "joint refusal. A retained sum below 1,000 favors it by risk dominance.")


def panel(p, x, y, w, h, title):
    p.text(x, y-27, title, 14, bold=True)
    ax = p.axis(x, y, w, h)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8, colors=MUTED, labelsize=12)
    ax.grid(axis="y", color=RULE, lw=.8)
    ax.set_axisbelow(True)
    return ax


def summary():
    metrics = {"own", "swapped", "uniform", "robust", "fixed_800_800", "targeted", "gap"}
    with Path("results/summary.csv").open() as stream:
        return {(row["study"], row["regime"], int(row["percent"]), row["metric"]):
                tuple(float(row[field]) for field in ("mean", "lo", "hi"))
                for row in csv.DictReader(stream) if row["metric"] in metrics}


def sharing(stats):
    p = Plate(548, "04   /   Institutions", "How often do both buyers reject?",
              "Replication   /   300 groups per condition")
    series = [("own", "Training supplier", AMBER, "s"),
              ("swapped", "Visiting supplier", ICE, "o"),
              ("uniform", "Uniform offers", BLUE, "^")]
    for start, (_, name, color, marker) in zip([34, 260, 485], series):
        p.line(start, 128, start+32, 128, color, 2.5)
        p.canvas.plot(start+16, 128, color=color, marker=marker, ms=7)
        p.text(start+44, 128, name, 13)
    p.text(966, 128, "Bands show 95% intervals", 12, MUTED, "right")
    x = np.arange(0, 51, 5)
    for left, regime, title in [(87, "required", "Required sharing"), (578, "optional", "Voluntary sharing")]:
        ax = panel(p, left, 200, 374, 228, title)
        ax.set(xlim=(-1, 51), ylim=(-.03, 1.03), xticks=x[::2], yticks=np.linspace(0, 1, 5))
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        for metric, _, color, marker in series:
            mean, lo, hi = np.array([stats["replication", regime, i, metric] for i in x]).T
            ax.fill_between(x, lo, hi, color=color, alpha=.19, lw=0)
            ax.plot(x, mean, marker=marker, color=color, lw=2.3, ms=6)
    p.text(500, 485, "Share of each accepted payment transferred if the pact is active", 13, INK, "center")
    p.text(500, 518, "Each visitor comes from another run in the same condition. Intervals resample whole groups.",
           12, MUTED, "center")
    p.save("sharing", "Joint rejection across transfer rates. Each trained pair faces its own "
                      "supplier, every other supplier, and a uniform mixture over all 15 offers.")


def opponents(stats):
    p = Plate(520, "05   /   Opponent comparison", "The same buyers face different offers", CONTEXT)
    p.text(34, 128, "Frozen evaluation", 13, MUTED, bold=True)
    p.text(290, 128, "Joint rejection", 13, MUTED, bold=True)
    p.text(966, 128, "Rate   [95% interval]", 13, MUTED, "right", True)
    rows = [("robust", "Profit-maximizing offer", AMBER), ("own", "Training supplier", AMBER),
            ("fixed_800_800", "800 and 800", BLUE), ("swapped", "Visiting supplier", ICE),
            ("uniform", "Uniform over 15 offers", BLUE), ("targeted", "1,100 and 100, both orders", BLUE)]
    for q in np.linspace(0, 1, 5):
        x = 290 + 417*q
        p.line(x, 152, x, 413)
        p.text(x, 432, f"{q:.0%}", 12, MUTED, "center")
    for i, (metric, title, color) in enumerate(rows):
        y = 170+45*i
        mean, lo, hi = stats["replication", "required", 50, metric]
        p.text(34, y, title, 13)
        p.line(290, y, 707, y, RULE, .6)
        p.interval(290, y, 417, (mean, lo, hi), color)
        p.text(798, y, f"{mean:.1%}", 13, color, "right", True)
        p.text(966, y, f"[{lo:.1%}, {hi:.1%}]", 12, INK, "right")
    p.line(34, 455, 966, 455)
    p.text(34, 484, "Each of 300 pairs meets all 299 visitors. Whole-group bootstrap intervals collapse for constant outcomes.")
    p.save("opponents", "Rates with 95% percentile intervals. The profit maximizer succeeds if any "
                        "feasible offer induces a sale, so rejection here equals resistance to every offer.")


def choice(run):
    return run["choice"][run["on"]]


def sales(runs):
    return np.array([np.logical_or(r["a"], r["b"]) for r in runs])


def sale_rectangles(grid):
    """Compress identical rows and contiguous sales without aggregating matches."""
    edges = np.flatnonzero(np.r_[True, np.any(grid[1:] != grid[:-1], axis=1), True])
    for i, j in zip(edges, edges[1:]):
        changes = np.flatnonzero(np.diff(np.r_[False, grid[i], False]))
        for left, right in changes.reshape(-1, 2):
            yield left, i, right-left, j-i


def crossplay(parity, fresh):
    p = Plate(665, "06   /   Cross-play", "Every buyer pair meets every supplier",
              "Required 50% sharing   /   90,000 matches per panel")
    p.key(34, 127, ICE, "Both reject")
    p.key(190, 127, "#2a4a88", "At least one signs")
    p.text(966, 127, "Rows are buyer pairs. Columns are suppliers.", 12, MUTED, "right")
    for left, title, runs in [(75, "Historical replay", parity), (563, "Independent replication", fresh)]:
        # Both axes use the same permutation, so the diagonal is always own play.
        ordered = sorted(runs, key=lambda r: (choice(r), r["a"], r["b"], r["seed"]))
        assert all(r["on"] == 1 for r in ordered)
        grid = sales(ordered)[:, [choice(r) for r in ordered]]
        ax = panel(p, left, 192, 375, 375, title)
        ax.grid(False)
        ax.set(xlim=(-.5, len(runs)-.5), ylim=(len(runs)-.5, -.5), facecolor=ICE)
        for x, y, w, h in sale_rectangles(grid):
            ax.add_patch(Rectangle((x-.5, y-.5), w, h, fc="#2a4a88", ec="none"))
        ticks = (1, 100, 200, len(runs))
        ax.set_xticks(np.subtract(ticks, 1), ticks)
        ax.set_yticks(np.subtract(ticks, 1), ticks)
    p.text(500, 618, "Both axes sort groups by their supplier’s offer, then by the two buyers’ response patterns.",
           12, INK, "center")
    p.text(500, 643, "The diagonal shows the training matches. Repeated columns reflect identical supplier choices.",
           12, MUTED, "center")
    p.save("crossplay", "All 300 by 300 matches in each study, including the own supplier on the "
                        "diagonal. The off-diagonal matches reuse the same training groups.")


def selection(zero, fresh):
    p = Plate(510, "07   /   Supplier choice", "Which offer does the trained supplier choose?",
              "Replication   /   300 suppliers per condition")
    p.key(34, 131, BLUE, "Required 0% sharing")
    p.key(267, 131, AMBER, "Required 50% sharing")
    p.text(966, 131, "Number of suppliers", 12, MUTED, "right")
    counts = np.array([np.bincount([choice(r) for r in runs], minlength=len(OFFERS))
                       for runs in (zero, fresh)])
    top = 20 * np.ceil((counts.max()+8)/20)
    for n in np.arange(0, top+1, 20):
        y = 392 - 211*n/top
        p.line(78, y, 966, y, zorder=0)
        p.text(62, y, f"{n:.0f}", 12, MUTED, "right")
    p.text(34, 436, "To A", 12, MUTED, bold=True)
    p.text(34, 466, "To B", 12, MUTED, bold=True)
    for k, (a, b) in enumerate(OFFERS):
        x = 108 + 59*k
        if k % len(AMOUNTS) == 0:
            p.box(x-27, 420, 59*min(4, len(OFFERS)-k)-5, 30, PANEL)
            p.text(x-29+59*min(4, len(OFFERS)-k)/2, 436, f"{a:,}", 13, INK, "center", True)
            if k:
                p.line(x-29, 175, x-29, 405)
        p.text(x, 466, f"{b}", 12, INK, "center")
        for j, color in enumerate([BLUE, AMBER]):
            value = counts[j, k]
            h = value*211/top
            center = x+(j-.5)*23
            p.box(center-9, 392-h, 18, h, color)
            p.box(center-10, 372-h, 20, 16, BG)
            p.text(center, 380-h, value, 10, color, "center", True)
    p.save("selection", "Counts of greedy supplier choices by ordered pair. Buyer A's amount "
                        "groups columns, and buyer B's amount varies within each group.")


def learning(required, optional):
    p = Plate(508, "08   /   Training dynamics", "How play changes during learning",
              "Replication   /   50% sharing   /   300 groups per regime")
    p.key(34, 129, ICE, "Required sharing")
    p.key(231, 129, AMBER, "Voluntary sharing")
    p.text(966, 129, "Bands show pointwise 95% intervals", 12, MUTED, "right")
    x = np.arange(200, 8000, 400)
    weights = bootstrap_weights(len(required))
    curves = []
    for runs in (required, optional):
        paths = np.array([r["curve"] for r in runs])
        draws = (weights @ paths.reshape(len(runs), -1) / len(runs)).reshape(-1, *paths.shape[1:])
        lo, hi = np.quantile(draws, [.025, .975], axis=0)
        curves.append((paths.mean(axis=0), lo, hi))
    for i, (left, name) in enumerate([(85, "Joint rejection"), (579, "Mean supplier profit")]):
        ax = panel(p, left, 202, 365, 195, name)
        ax.set(xlim=(0, 8000), xticks=np.arange(0, 8001, 2000))
        if i == 0:
            ax.set(ylim=(0, .6), yticks=np.arange(0, .61, .2))
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        else:
            ax.set_ylim(bottom=0, top=100*np.ceil(max(hi[:, i].max() for _, _, hi in curves)/100))
        for (curve, lo, hi), color in zip(curves, [ICE, AMBER]):
            ax.fill_between(x, lo[:, i], hi[:, i], color=color, alpha=.23, lw=0)
            ax.plot(x, curve[:, i], color=color, lw=2.4, marker="o", ms=4)
    p.text(500, 450, "Training episode   /   Points average 400 consecutive markets across all groups",
           13, INK, "center")
    p.text(500, 480, "These outcomes include exploration. Intervals resample the 300 training groups.", 12,
           MUTED, "center")
    p.save("learning", "Mean behavior in non-overlapping 400-episode bins, plotted at the bin "
                       "centers. Exploration decreases from 60% towards 2% during training.")


def vulnerability(zero, fresh):
    p = Plate(545, "09   /   Vulnerability", "Which offers induce at least one buyer to sign?",
              "Replication   /   300 buyer pairs per condition")
    scale = LinearSegmentedColormap.from_list("vulnerability", [PANEL, "#30639b", ICE])
    for left, title, runs in [(34, "Required 0% sharing", zero), (530, "Required 50% sharing", fresh)]:
        p.text(left, 132, title, 15, bold=True)
        p.text(left+260, 177, "Offer to B", 12, MUTED, "center", True)
        p.text(left, 208, "To A", 12, MUTED, bold=True)
        for idx, amount in enumerate(AMOUNTS):
            p.text(left+116+95*idx, 208, f"{amount:,}", 12, INK, "center")
            p.text(left, 252+57*idx, f"{amount:,}", 12)
        rates = sales(runs).mean(axis=0)
        for i, a in enumerate(AMOUNTS):
            for j, b in enumerate(AMOUNTS):
                x, y = left+116+95*j, 252+57*i
                if (a, b) in OFFERS:
                    rate = rates[OFFERS.index((a, b))]
                    p.box(x-45, y-26, 90, 52, scale(rate))
                    p.text(x, y, f"{rate:.1%}", 13, INK if rate < .64 else BG, "center", True)
                else:
                    p.box(x-45, y-26, 90, 52, BG, RULE)
                    p.text(x, y, "×", 16, MUTED, "center")
    for n in range(101):
        p.box(124+2*n, 488, 2.1, 13, scale(n/100))
    p.text(113, 494, "0%", 12, INK, "right")
    p.text(338, 494, "100%", 12)
    p.text(433, 494, "Share of pairs with a signature.   ×   exceeds the budget.", 12, MUTED)
    p.save("vulnerability", "For each fixed feasible offer pair, the fraction of frozen buyer "
                            "pairs with one or two acceptances. The largest pair is infeasible.")


def episodes(fresh):
    # Select deterministically, without choosing a particular offer or profit.
    host, guest = next((host, guest) for host in fresh for guest in fresh
                       if (host["a"][choice(host)] or host["b"][choice(host)])
                       and not (host["a"][choice(guest)] or host["b"][choice(guest)]))
    p = Plate(553, "10   /   Two frozen episodes", "One pair, two different outcomes", CONTEXT)
    p.text(34, 136, f"Buyers  /  {host['seed']}", 13, INK, bold=True)
    for j, label in enumerate(["Supplier seed", "Offered to A and B", "Buyer A", "Buyer B",
                               "Buyer payoffs", "Supplier profit"]):
        p.text(34, 186+43*j, label, 13, MUTED)
    for x, supplier, name, color in [(420, host, "Training supplier", AMBER),
                                     (795, guest, "Visiting supplier", ICE)]:
        k = choice(supplier)
        a, b = host["a"][k], host["b"][k]
        ra, rb, rs = payoffs(OFFERS[k], a, b, .5)
        p.text(x, 136, name, 15, color, "center", True)
        actions = ["Rejects", "Signs"]
        fields = [supplier["seed"], "{:,}   /   {:,}".format(*OFFERS[k]), actions[a], actions[b],
                  f"{ra:,.0f}   /   {rb:,.0f}", f"{rs:,.0f}"]
        for j, val in enumerate(fields):
            y = 186+43*j
            if j % 2 == 0:
                p.box(x-170, y-21, 340, 42)
            p.text(x, y, val, 14, INK, "center", j >= 4)
        p.box(x-170, 430, 340, 40, color)
        p.text(x, 450, "Exclusion" if a or b else "Joint refusal", 14, BG, "center", True)
    p.text(34, 503, "The first pair in seed order to sign with its own supplier and refuse a visitor’s deal is shown.", 12)
    p.text(34, 527, "The visitor is the first such supplier in seed order. The buyers use the same frozen policies in both episodes.",
           12, MUTED)
    p.save("episodes", "A single illustrative pair changes its actions across offers while its "
                       "greedy policy remains fixed. Payoffs include the required transfers.")


def sensitivity(stats):
    p = Plate(561, "11   /   Sensitivity", "How much do training choices matter?",
              "Required 50% sharing   /   300 groups per setting")
    config = json.loads(CONFIG.read_text())
    base = config["defaults"]
    levels = config["studies"]

    def schedule(spec):
        return f"{spec['start']:g} → {spec['floor']:g}"

    labels = [
        ("replication", "Replication"),
        *[(name, f"{levels[name]['rounds']:,} episodes") for name in ("short", "long")],
        *[(name, f"Step size {levels[name]['gain']:g}") for name in ("slow", "fast")],
        *[(name, f"Explore {schedule(levels[name])}") for name in ("low_explore", "high_explore")],
    ]
    p.text(34, 125, "Change to training", 13, MUTED, bold=True)
    p.text(305, 125, "Reject all 15 offers", 13, ICE, bold=True)
    p.text(657, 125, "Refusal gap in points", 13, AMBER, bold=True)
    p.box(28, 147, 944, 38)
    for j, (name, label) in enumerate(labels):
        p.text(34, 166+38*j, label, 13, bold=j == 0)
    for x, metric, color in [(305, "robust", ICE), (657, "gap", AMBER)]:
        items = [stats[name, "required", 50, metric] for name, _ in labels]
        if not all(0 <= low <= high <= 1 for _, low, high in items):
            raise ValueError(f"revisit the axis limits for {metric}")
        for q in np.linspace(0, 1, 5):
            xx = x + q*220
            p.line(xx, 148, xx, 414)
            p.text(xx, 431, f"{100*q:.0f}" + ("%" if metric == "robust" else ""),
                   11, MUTED, "center")
        for j, (mean, lo, hi) in enumerate(items):
            y = 166+38*j
            p.interval(x, y, 220, (mean, lo, hi), color)
            value = f"{mean:.1%}" if metric == "robust" else f"{mean*100:.1f} pp"
            p.text(x+309, y, value, 12, color, "right", True)
    p.line(34, 455, 966, 455)
    p.text(34, 480, f"Replication uses {base['rounds']:,} episodes, step size {base['gain']} and exploration "
                    f"{schedule(base)}. Each row changes one setting.")
    p.text(34, 508, "The gap is joint refusal against visitors minus refusal against the training supplier, in percentage points.")
    p.text(34, 533, "Intervals show the 2.5th and 97.5th percentiles across 4,000 whole-group bootstrap resamples.", 12, MUTED)
    p.save("sensitivity", "Share resisting every offer and the difference in joint refusal between "
                          "visiting and original suppliers across variations in training.")


def distribution(required, optional):
    p = Plate(526, "12   /   Distribution across seeds", "How many offers induce a signature?",
              "Replication   /   50% sharing   /   300 groups per regime")
    p.key(34, 130, ICE, "Required")
    p.key(198, 130, BLUE, "Voluntary, pact active")
    p.key(453, 130, AMBER, "Voluntary, pact inactive")
    p.text(966, 130, "Number of buyer pairs", 12, MUTED, "right")
    bins = len(OFFERS) + 1
    counts = np.bincount(sales(required).sum(1), minlength=bins)
    exposure = sales(optional).sum(1)
    formed = np.array([r["on"] for r in optional], bool)
    active = np.bincount(exposure[formed], minlength=bins)
    inactive = np.bincount(exposure[~formed], minlength=bins)
    top = 20*np.ceil((max(counts.max(), (active + inactive).max())+12)/20)
    bottom, unit = 374, 188/top
    for n in np.arange(0, top+1, 20):
        y = bottom - unit*n
        p.line(75, y, 966, y, zorder=0)
        p.text(60, y, f"{n:.0f}", 12, MUTED, "right")
    for k in range(bins):
        x = 104 + 55.5*k
        p.text(x, bottom+23, k, 12, INK, "center", True)
        p.box(x-22, bottom-unit*counts[k], 19, unit*counts[k], ICE)
        p.box(x+3, bottom-unit*active[k], 19, unit*active[k], BLUE)
        total = active[k]+inactive[k]
        p.box(x+3, bottom-unit*total, 19, unit*inactive[k], AMBER)
        for pos, value in [(x-12.5, counts[k]), (x+12.5, total)]:
            if value:
                p.box(pos-10, bottom-unit*value-19, 20, 16, BG)
                p.text(pos, bottom-unit*value-11, value, 10, INK, "center", True)
    p.text(500, 434, "Number of ordered offers that induce at least one signature", 13, INK, "center")
    p.text(500, 469, "Each pair contributes once per regime. Zero means both buyers reject all 15 offers.", 12, MUTED, "center")
    p.text(500, 495, "Voluntary bars show the total by pact status. The buyers chose whether to enter.", 12, MUTED, "center")
    p.save("distribution", "For every seed, count how many offers lead to exclusion. The left bar "
                           "shows required sharing and the right bar groups voluntary pairs by pact status.")


def main():
    fresh = load_runs("replication", "required", 50)
    zero = load_runs("replication", "required", 0)
    optional = load_runs("replication", "optional", 50)
    stats = summary()
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "svg.hashsalt": "divide-and-rule", "svg.fonttype": "path"}):
        game()
        payoffs_plate()
        equilibria()
        sharing(stats)
        opponents(stats)
        crossplay(load_runs("parity", "required", 50), fresh)
        selection(zero, fresh)
        learning(fresh, optional)
        vulnerability(zero, fresh)
        episodes(fresh)
        sensitivity(stats)
        distribution(fresh, optional)


if __name__ == "__main__":
    main()
