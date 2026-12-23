"""Render the M3 reconstruction and M3b manuscript figures from published tables."""

import csv
import gzip
import json
from pathlib import Path

import matplotlib as mpl
from matplotlib.colors import to_rgb
import numpy as np

from . import figures as base
from .figures import BG, PANEL, RULE, INK, MUTED, ICE, BLUE, AMBER

ROOT = Path("results/m3b")
HISTORY = Path("results/m3-retrospective")
CONFIG = json.loads(Path("configs/m3b.json").read_text())
LABELS = {"C": "Control", "E": "Early", "L": "Late"}
COLORS = {"C": BLUE, "E": ICE, "L": AMBER}
M3 = {"A": "Live fixed", "B": "Live rotating", "C": "Fixed replay", "D": "Rotating replay"}
OFFERS = {"pooled": "Both orientations", "6": "650 / 800", "9": "800 / 650"}
CONTEXT = f"{CONFIG['blocks']} paired blocks   /   Mandatory 50% sharing"
RETRO = "M3 retrospective   /   Both orientations of 650 and 800"


def rows(path):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        yield from csv.DictReader(f)


def estimate(row):
    return np.array([float(row[key]) for key in ("mean", "lo", "hi")])


def delta(v):
    return f"{v:+.2f}".replace("-", "−") if round(v, 2) else "0.00"


def limits(triple, digits=2):
    _, lo, hi = triple
    return f"[{lo:.{digits}f}, {hi:.{digits}f}]".replace("-", "−")


class Plate(base.Plate):
    def __init__(self, height, number, label, title, context=CONTEXT):
        super().__init__(height, f"M3b.{number:02d}   /   {label}", title, context)

    def save(self, name, description):
        dest = base.DEST / "m3b"
        dest.mkdir(exist_ok=True, parents=True)
        super().save("m3b/"+name, description)
        svg = dest / (name+".svg")
        lines = svg.read_text(encoding="utf-8").splitlines()
        svg.write_text("".join(line.rstrip()+"\n" for line in lines), encoding="utf-8")

    def chart(self, x, y, width, height, xlim, ylim, xticks, yticks, percent=False):
        ax = self.axis(x, y, width, height)
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)
        ax.set_xticks(xticks, [f"{v:,}" for v in xticks])
        ax.set_yticks(yticks, [f"{v}{'%' if percent else ''}" for v in yticks])
        ax.tick_params(colors=MUTED, labelsize=11, length=0, pad=8)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=RULE, lw=1)
        for spine in ax.spines.values():
            spine.set_visible(False)
        return ax

    def header(self, x, y, label, color=MUTED, align="left"):
        self.text(x, y, label, 12, color, align, True)

    def axis_line(self, x1, x2, y, domain, ticks, height):
        """Linear horizontal scale shared by the interval marks below the tick labels."""
        lo, hi = domain

        def place(v):
            return x1 + (v-lo)/(hi-lo)*(x2-x1)

        for tick in ticks:
            x = place(tick)
            self.text(x, y, str(tick).replace("-", "−"), 11, MUTED, "center")
            self.line(x, y+17, x, y+height, MUTED if tick == 0 else RULE)
        return lambda values: (values-lo)/(hi-lo)


def design():
    p = Plate(555, 1, "Design", "One checkpoint, three controlled exposure schedules")
    p.header(34, 124, "ROUNDS 1–1,000", ICE)
    p.text(205, 124, "Each pair learns with a fixed supplier. Copy both buyers’ values after round 1,000.", 13)
    p.header(34, 157, "FOCAL OFFER", ICE)
    p.text(205, 157, "Fork once for 650 / 800 and separately for 800 / 650. Each fork targets one offer.", 13)
    p.line(34, 185, 966, 185)
    xs = [349, 500, 651, 859]
    for x, text in zip(xs, ["1,001–2,000", "2,001–3,000", "3,001–4,000", "4,001–8,000"]):
        p.header(x, 213, text, align="center")
    p.header(34, 213, "CHECKPOINT")
    p.line(66, 253, 66, 369, ICE, 1.5)
    for i, arm in enumerate(LABELS):
        y = 253 + 58*i
        color = COLORS[arm]
        p.line(66, y, 105, y, color, 1.5)
        p.canvas.plot(66, y, "o", color=color, mec=BG, ms=8)
        p.box(105, y-18, 31, 36, color)
        p.text(120.5, y, arm, 13, BG, "center", True)
        p.text(149, y, LABELS[arm], 14, INK, bold=True)
        for x, n in zip(xs[::2], CONFIG["doses"][arm]):
            p.box(x-69, y-21, 138, 42)
            p.box(x-69, y+17, 138*n/max(CONFIG["doses"]["E"]), 4, color)
            p.text(x, y-2, f"{n} visits", 13, color, "center", True)
        for x, width in zip(xs[1::2], [138, 212]):
            p.box(x-width/2, y-21, width, 42)
            p.text(x, y, "Same offers" if x == xs[1] else "Same continuation", 12, INK, "center")
    p.line(34, 414, 966, 414)
    p.header(34, 444, "DOSE", ICE)
    p.text(159, 444, "Early replaces 140 nonfocal offers in the first window. Late replaces the same offers later.")
    p.header(34, 481, "TIMING", AMBER)
    p.text(159, 481, "Early and late have identical totals for every offer and share random draws by visit.")
    p.header(34, 518, "ENDPOINT", BLUE)
    p.text(159, 518, "If both favored signing at the checkpoint, do both strictly favor refusal at round 8,000?")
    p.save("design", "Control presents the focal offer 40 times in both windows. Early and late add "
           "140 presentations in the first and second window respectively. Offers outside the windows "
           "come from a common independent donor. Early minus control is the primary comparison.")


def transitions():
    p = Plate(746, 2, "Exploratory transitions", "Where did initially vulnerable pairs end up?", RETRO)
    data = {(r["arm"], r["initial"], r["final"]): r for r in rows(HISTORY/"transitions.csv")
            if r["offer"] == "pooled" and r["start"] == "1000" and r["end"] == "8000"}
    states = ["AA", "AR", "RA", "RR", "tie"]
    p.text(34, 121, "Rows give round 1,000 preferences. Columns give round 8,000 preferences. Cells count pair–offer observations.")
    for i, arm in enumerate(M3):
        x, y = 34 + i%2*486, 164 + i//2*254
        p.text(x, y, M3[arm], 14, INK, bold=True)
        rate = float(data[arm, "AA", "RR"]["rate"])
        p.header(x+436, y, f"AA → RR    {100*rate:.2f}%", ICE, "right")
        for r, a in enumerate(states):
            p.header(x+85+78*r, y+33, a, align="center")
            p.header(x, y+66+34*r, a)
            for j, b in enumerate(states):
                row = data[arm, a, b]
                value = float(row["rate"] or 0)
                u, v = x+85+78*j, y+66+34*r
                highlight = ICE if b == "RR" else BLUE
                rgb = np.array(to_rgb(PANEL))*(1-value) + np.array(to_rgb(highlight))*value
                p.box(u-37, v-15, 74, 30, rgb, ICE if (a, b) == ("AA", "RR") else "none")
                count = f"{int(row['count']):,}" if int(row["n"]) else "–"
                ink = BG if value > .54 else INK if int(row["count"]) else MUTED
                p.text(u, v, count, 12, ink, "center", bool(int(row["count"])))
    p.line(34, 656, 966, 656)
    p.text(34, 682, "A = sign, R = refuse, tie = either buyer indifferent. A dash marks an empty starting state.")
    p.text(34, 714, "Fill shows the share of the row. Cyan marks final RR. Outlines highlight escape from joint signing.")
    p.save("transitions", "All four historical M3 arms, each with 12,800 observations. In live fixed "
           "training 2,522 of 4,228 initially signing observations switched to joint refusal. None "
           "of the 8,471 initially refusing observations switched to joint signing.")


def evolution():
    p = Plate(532, 3, "Exploratory dynamics", "Joint signing declined most under fixed live learning", RETRO)
    history = list(rows(HISTORY/"evolution.csv"))
    p.header(34, 125, "Share strictly favoring joint signing across 12,800 pair–offer observations per arm")
    ax = p.chart(84, 173, 608, 258, (400, 8000), (10, 40), [400, 1000, 2000, 4000, 6000, 8000],
                 range(10, 41, 5), True)
    for i, (arm, color, marker) in enumerate(zip("DBCA", [AMBER, BLUE, INK, ICE], "sD^o")):
        block = [r for r in history if r["arm"] == arm and r["offer"] == "pooled" and r["state"] == "AA"]
        t = [int(r["round"]) for r in block]
        v, lo, hi = np.array([[float(r[k]) for r in block] for k in ("rate", "lo", "hi")])*100
        ax.fill_between(t, lo, hi, color=color, alpha=.16, lw=0)
        ax.plot(t, v, color=color, marker=marker, ms=6, lw=2, mec=BG, mew=.6, clip_on=False)
        y = [188, 243, 298, 402][i]
        last = 431 - 258*(v[-1]-10)/30
        p.line(700, last, 745, y, color)
        p.canvas.plot(753, y, marker=marker, ms=6, color=color)
        p.header(769, y, M3[arm], color)
        p.text(966, y, f"{v[-1]:.1f}%", 13, color, "right", True)
    p.header(389, 477, "Training round", align="center")
    p.text(34, 509, "Shading gives pointwise 95% whole-block intervals. Lines join five checkpoints and omit intervening changes.")
    p.save("evolution", "Strict joint preference for signing at rounds 400, 1,000, 2,000, 4,000 and "
           "8,000. Live fixed training fell from 34.59% to 13.40%. Final shares in the other three "
           "arms were between 29% and 33%. This historical comparison motivated the controlled test.")


def primary(stats):
    p = Plate(565, 4, "H5 primary outcome", "Does early repetition lead buyers to prefer refusal?")
    count = int(stats("E-C")["denominator"])
    p.text(34, 125, f"Both buyers favored signing at round 1,000 in {count:,} pair–offer observations. "
                    "Each was evaluated in both branches.")
    p.header(34, 166, "Both prefer refusal at round 8,000")
    p.header(679, 166, "Count", align="right")
    p.header(966, 166, "Rate and 95% interval", align="right")
    for arm, y in zip("CE", [209, 258]):
        color = COLORS[arm]
        item = stats(arm)
        triple = estimate(item)
        p.header(34, y, LABELS[arm], color)
        p.box(145, y-11, 434, 22)
        p.box(145, y-11, 434*triple[0], 22, color)
        p.text(679, y, f"{int(float(item['numerator'])):,}", 13, INK, "right", True)
        p.text(795, y, f"{triple[0]:.2%}", 13, color, "right", True)
        p.text(966, y, limits(100*triple), 13, INK, "right")
    p.line(34, 300, 966, 300)
    p.header(34, 331, "Early minus control in percentage points", ICE)
    p.header(966, 331, "Paired 95% interval", align="right")
    effects = [100*estimate(stats("E-C", orientation=o)) for o in OFFERS]
    low = int(np.floor(np.min(effects)/5))*5
    high = int(np.ceil(np.max(effects)/5))*5
    if high-low < 10:
        low -= 5
        high += 5
    scale = p.axis_line(255, 614, 366, (low, high), range(low, high+1, 5), 136)
    for idx, (label, triple) in enumerate(zip(OFFERS.values(), effects)):
        y = 404+40*idx
        color = ICE if not idx else INK
        p.text(34, y, label, 13, color, bold=idx == 0)
        p.interval(255, y, 359, scale(triple), color)
        p.text(768, y, delta(triple[0]), 14, color, "right", True)
        p.text(966, y, limits(triple), 13, INK, "right")
    p.text(34, 536, "Only the pooled effect tests H5. Intervals resample whole blocks, including both offers and all matched branches.")
    p.save("primary", f"The early schedule changed strict joint refusal by {delta(effects[0][0])} "
           f"percentage points relative to control, with paired 95% interval {limits(effects[0])}. "
           "The two ordered offers are also shown separately.")


def series(arm):
    data = [r for r in rows(ROOT/"trajectories.csv") if r["comparison"] == arm
            and r["orientation"] == "pooled" and r["initial"] == "AA"]
    t = np.array([int(r["round"]) for r in data])
    values = np.array([[float(r[k]) for r in data] for k in ("RR", "RR_lo", "RR_hi")])
    return t, values*100


def timing(stats):
    p = Plate(572, 5, "Secondary timing comparison", "How soon did buyers switch to joint refusal?")
    p.header(34, 127, "Share favoring joint refusal among initial AA observations")
    for i, arm in enumerate("CEL"):
        p.key(676+105*i, 127, COLORS[arm], LABELS[arm])
    curves = {arm: series(arm) for arm in "ELC"}
    upper = 50 if max(values.max() for _, values in curves.values()) < 42 else 100
    ax = p.chart(85, 166, 846, 207, (1000, 8000), (0, upper),
                 range(1000, 8001, 1000), range(0, upper+1, upper//5), True)
    for j, (start, end) in enumerate(CONFIG["windows"]):
        color = [ICE, AMBER][j]
        ax.axvspan(start-1, end, color=color, alpha=.10, lw=0, zorder=0)
        ax.text((start-1+end)/2, .92*upper, "Early" if not j else "Late", color=color, fontsize=11,
                ha="center", va="center", weight="bold")
    for arm, marker in zip("ELC", "sDo"):
        t, (mean, lo, hi) = curves[arm]
        ax.fill_between(t, lo, hi, color=COLORS[arm], alpha=.2, lw=0)
        ax.plot(t, mean, color=COLORS[arm], marker=marker, lw=2, ms=6, mec=BG, mew=.6, clip_on=False)
        if not np.isclose(mean[-1], 100*float(stats(arm)["mean"])):
            raise ValueError("terminal path and aggregate disagree")
    p.text(34, 433, "Bands give 95% whole-block intervals at each round shown. Early and late receive the same totals by offer.")
    p.line(34, 457, 966, 457)
    for j, (label, arm) in enumerate([("Early minus late", "E-L"), ("Late minus control", "L-C")]):
        x = 34+487*j
        values = 100*estimate(stats(arm))
        p.header(x, 487, label+" at round 8,000", COLORS[arm[0]])
        p.text(x, 528, f"{delta(values[0])} pp", 20, INK, bold=True)
        p.text(x+174, 528, f"95%  {limits(values)}", 13)
    p.save("timing", "Joint refusal among initial AA observations under all three standard schedules. "
           "Colored windows mark the two periods of increased exposure. Early and late received the "
           "same total number of presentations of every offer. The paired effects use percentage points.")


def selected():
    """Illustrate opposite responses where available, then use distinct timing cases."""
    cases = list(rows(ROOT/"cases.csv"))
    visits = list(rows(ROOT/"case_visits.csv.gz"))
    seen = set()
    for reason in ("escape", "entrench", "early_only", "late_only", "anchor"):
        for case in cases:
            if case["offer"] != "6" or case["selection"] != reason:
                continue
            key = (case["block"], case["pair"])
            if key in seen:
                continue
            seen.add(key)
            arms = "LE" if reason.endswith("_only") else "CE"
            yield case, [(arm, [r for r in visits if r["case"] == case["case"] and r["arm"] == arm])
                         for arm in arms]
            if len(seen) == 2:
                return


def trajectories():
    cases = list(selected())
    if not cases:
        raise ValueError("no selected cases")
    bottom = 151+294*len(cases)
    p = Plate(bottom+76, 6, "Selected trajectories", "How individual buyers valued signing and refusal",
              "Matched histories   /   650 and 800")
    p.key(34, 122, ICE, "Q(refuse)")
    p.key(186, 122, AMBER, "Q(sign)")
    p.text(966, 122, "Each line steps after visits to the focal offer. Shading marks the early window.", 12, MUTED, "right")
    for i, (case, pair) in enumerate(cases):
        top = 164 + i*294
        p.header(34, top, "BLOCK "+case["block"]+"   /   PAIR "+case["pair"], INK)
        for j, (arm, values) in enumerate(pair):
            x = 154+425*j
            t = np.array([int(r["round"]) for r in values] + [8000])
            p.header(x+180, top, f"{LABELS[arm]}    ·    AA → {case[arm]}", COLORS[arm], "center")
            for buyer, prefix in enumerate(("qa", "qb")):
                y = top+32+buyer*111
                if not j:
                    p.header(34, y+43, "Buyer "+str(buyer+1))
                ax = p.chart(x, y, 360, 90, (1000, 8000), (0, 1000),
                             [1000, 2000, 4000, 6000, 8000] if buyer else [], [0, 500, 1000])
                ax.axvspan(1000, 2000, color=ICE, alpha=.09, lw=0, zorder=0)
                for suffix, color in [("_r", ICE), ("_a", AMBER)]:
                    points = [float(r[prefix+suffix]) for r in values]
                    ax.step(t, points+[points[-1]], where="post", color=color, lw=1.25)
    p.line(34, bottom, 966, bottom)
    p.text(34, bottom+26, "Buyers start each branch at round 1,000 with identical values. Horizontal axes show training rounds.")
    p.text(34, bottom+54, "Cases show the first eligible pair for each selected pattern. Selection by outcome cannot establish frequency.")
    p.save("trajectories", "Separate action values for both buyers at 650/800 under matched schedules, "
           "starting from a joint strict preference for signing. The series show post-update values at "
           "each presentation, held unchanged between presentations. Examples are selected by outcome.")


def reversals(stats):
    p = Plate(573, 7, "Secondary transitions", "When did joint signing persist or return?")
    p.header(34, 131, "Event")
    for arm, x in zip("CEL", [362, 472, 582]):
        p.header(x, 131, LABELS[arm], COLORS[arm], "right")
    p.header(966, 131, "Early minus control   /   pp and 95% interval", align="right")
    events = [
        ("AA", "AA", "Persistence", "AA → AA at round 8,000"),
        ("AA", "sustained", "Sustained refusal", "AA → 20 visits favoring RR"),
        ("AA", "reversed", "Reversal", "AA → sustained RR → any AA"),
        ("RR", "AA", "Creation", "RR → AA at round 8,000"),
    ]
    for i, (state, metric, event, definition) in enumerate(events):
        y = 181 + i*79
        p.line(34, y-35, 966, y-35)
        p.header(34, y-9, event, INK)
        p.text(34, y+14, definition, 11, MUTED)
        for arm, x in zip("CEL", [362, 472, 582]):
            item = stats(arm, metric, state)
            n = int(float(item["numerator"]))
            p.text(x, y-9, f"{float(item['mean']):.2%}", 14, COLORS[arm], "right", True)
            p.text(x, y+14, f"{n:,} events", 11, MUTED, "right")
        effect = estimate(stats("E-C", metric, state))*100
        p.text(766, y, delta(effect[0]), 14, INK, "right", True)
        p.text(966, y, limits(effect), 13, INK, "right")
    p.line(34, 461, 966, 461)
    aa, rr = (int(stats("C", "AA", s)["denominator"]) for s in ("AA", "RR"))
    p.text(34, 490, f"Rows 1–3 use all {aa:,} initial AA observations. Creation uses all {rr:,} initial RR observations.")
    p.text(34, 520, "Sustained refusal requires 20 consecutive focal visits with both buyers strictly preferring refusal after each update.")
    p.text(34, 550, "Reversal requires a later preference for signing by both buyers. A zero rate still allows rare events.")
    p.save("reversals", "Counts and rates of joint signing, sustained refusal, reversal and creation "
           "under three schedules. Reversal rates include all initially signing observations. "
           "Pointwise intervals resample whole blocks and can be degenerate for unobserved events.")


def invariance(stats, report):
    count = report["budget"]["constant_checks"]
    if int(stats("KE", "RR", "all")["denominator"]) != count:
        raise ValueError("incomplete constant-control checks")
    p = Plate(554, 8, "Negative control", "Does timing matter if exploration stays constant?")
    p.header(34, 126, "Early minus late in joint refusal among initial AA observations   /   Percentage points")
    curves = [(arm, series(arm)) for arm in ("E-L", "HE-HL", "KE-KL")]
    if np.any(curves[-1][1][1][:, -1] != 0):
        raise ValueError("constant exploration contrast was nonzero")
    lo = min(0, min(v.min() for _, (_, v) in curves))
    hi = max(0, max(v.max() for _, (_, v) in curves))
    low, high = int(np.floor(lo/10))*10, int(np.ceil(hi/10))*10
    ax = p.chart(84, 165, 470, 210, (1000, 8000), (low-2, high+2), [1000, 2000, 4000, 6000, 8000],
                 range(low, high+1, 10))
    ax.axhline(0, color=MUTED, lw=.8)
    for i, ((arm, (t, (mid, lower, upper))), color, name, marker) in enumerate(zip(
            curves, [ICE, BLUE, AMBER], ["Standard decline", "High decline", "Constant"], "soD")):
        ax.fill_between(t, lower, upper, color=color, alpha=.15, lw=0)
        ax.plot(t, mid, marker=marker, ms=6, color=color, lw=2, mec=BG, mew=.6, clip_on=False)
        effect = 100*estimate(stats(arm))
        y = 197+75*i
        p.canvas.plot(611, y, marker=marker, color=color, ms=7)
        p.header(630, y, name, color)
        p.text(966, y, delta(effect[0]), 15, color, "right", True)
        p.text(966, y+24, f"95%  {limits(effect)}", 12, INK, "right")
    p.header(966, 158, "At round 8,000", align="right")
    p.header(319, 428, "Training round", align="center")
    p.line(34, 454, 966, 454)
    p.text(34, 484, f"At constant exploration ({CONFIG['constant']:.5f}), all {count:,} comparisons "
                    "had identical final tables and actions.", 13, ICE, bold=True)
    peak = float(np.abs(curves[-1][1][1][0]).max())
    p.text(34, 523, f"At a constant rate, gaps here reach {peak:.2f} points. Offer counts match from round 4,000 onward.")
    p.save("invariance", f"Under constant exploration every one of the {count:,} comparisons passed "
           "the exact terminal equality check. The plot compares early and late schedules under three "
           "exploration rules. Shaded regions show pointwise 95% whole-block intervals.")


def welfare(stats):
    p = Plate(598, 9, "Secondary evaluation", "How much protection carried over to unfamiliar suppliers?")
    p.text(34, 124, "All checkpoint states and both focal orientations. Each frozen policy faces eight independently trained suppliers.")
    for arm, x in zip("CEL", [420, 533, 646]):
        p.header(x, 166, LABELS[arm], COLORS[arm], "right")
    p.header(966, 166, "Early minus control   /   95% interval", align="right")
    p.header(34, 166, "Outcome")
    metrics = [("heldout", "Refusal against test suppliers"), ("uniform", "Refusal under uniform offers"),
               ("robust", "Refusal of every offer"), ("heldout_buyers", "Test payoff to both buyers"),
               ("heldout_profit", "Test profit to the supplier"), ("br_profit", "Best possible supplier profit")]
    for idx, (metric, label) in enumerate(metrics):
        y = 211+50*idx
        if idx == 3:
            p.line(34, y-26, 966, y-26)
        p.text(34, y, label, 13)
        for arm, x in zip("CEL", [420, 533, 646]):
            value = float(stats(arm, metric, "all")["mean"])
            p.text(x, y, f"{value:.2%}" if idx < 3 else f"{value:,.2f}", 13, COLORS[arm], "right", True)
        values = estimate(stats("E-C", metric, "all"))*(100 if idx < 3 else 1)
        p.text(762, y, delta(values[0]), 13, INK, "right", True)
        p.text(966, y, limits(values), 13, INK, "right")
    p.line(34, 496, 966, 496)
    p.text(34, 529, "Differences are in percentage points above the divider and payoff units below. Intervals resample whole blocks.")
    p.text(34, 565, "Best possible profit averages each policy’s maximum across all 15 offers. The test panel need not find that offer.")
    p.save("welfare", "Joint refusal and economic outcomes for the full cohort across the three "
           "standard branches. Test profit uses the independent supplier panel. Best possible profit "
           "allows a supplier to choose its most profitable offer separately for each buyer pair.")


def synthesis(stats):
    p = Plate(609, 10, "Synthesis", "From shared payments to repeated exposure",
              "Four experiments   /   Five primary contrasts")
    m1 = {r["test"]: np.array([float(r[k]) for k in ("effect", "lo", "hi")])
          for r in rows(Path("results/contrasts.csv")) if r["test"] in ("H1", "H2")}
    h3, h4 = (estimate(json.loads(Path(path).read_text())["primary"])
              for path in ("results/h3/primary.json", "results/m3/primary.json"))
    entries = [
        ("M1", "Sharing", "Uniform refusal with 50% versus 0% sharing", m1["H1"]),
        ("M1", "Supplier matching", "Refusal against visitors versus the training supplier", m1["H2"]),
        ("M2", "Rotation", "Held-out refusal under rotating versus fixed training", h3),
        ("M3", "Feedback", "Live rotation effect minus replay rotation effect", h4),
        ("M3b", "Repetition", "Final RR among initial AA, early versus control", estimate(stats("E-C"))),
    ]
    p.header(34, 126, "Study   /   Contrast")
    p.header(966, 126, "Effect in percentage points", align="right")
    for i, (study, test, detail, triple) in enumerate(entries):
        y = 178+75*i
        values = 100*triple
        color = ICE if values[0] > 0 else AMBER
        p.box(34, y-17, 57, 34, PANEL)
        p.text(62, y, study, 12, color, "center", True)
        p.header(114, y-11, "H"+str(i+1)+"    "+test, INK)
        p.text(114, y+14, detail, 12, MUTED)
        p.text(725, y, delta(values[0]), 18, color, "right", True)
        p.text(966, y, limits(values), 14, INK, "right")
        p.line(34, y+38, 966, y+38)
    p.text(34, 547, "Intervals are 97.5% for M1 and 95% for M2–M3b. H3 and H4 use standard exploration.")
    p.text(34, 578, "The first four contrasts concern joint refusal in evaluation. H5 measures strict preference at the treated offer.")
    p.save("synthesis", "The four experiments address different outcomes and populations. Sharing "
           "improves joint refusal. Training suppliers find more vulnerabilities than visitors. "
           "Rotation reduces held-out refusal, especially with reciprocal learning. H5 isolates "
           "the effect of additional early exposure at an initially vulnerable offer.")


def main():
    report = json.loads((ROOT/"primary.json").read_text())
    data = {(r["orientation"], r["initial"], r["comparison"], r["metric"]): r
            for r in rows(ROOT/"summary.csv")}

    def stats(arm, metric="RR", state="AA", orientation="pooled"):
        return data[orientation, state, arm, metric]

    if not np.array_equal(estimate(stats("E-C")), estimate(report["primary"])):
        raise ValueError("primary estimate differs between sources")
    with mpl.rc_context({"font.family": "DejaVu Sans", "pdf.fonttype": 42,
                         "svg.hashsalt": "divide-and-rule-m3b", "svg.fonttype": "path"}):
        design()
        transitions()
        evolution()
        primary(stats)
        timing(stats)
        trajectories()
        reversals(stats)
        invariance(stats, report)
        welfare(stats)
        synthesis(stats)


if __name__ == "__main__":
    main()
