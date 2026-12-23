"""M3 matched inference. The CLI consumes only sealed production blocks."""

import argparse
import json
import math
import os
from pathlib import Path
from statistics import NormalDist

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np

from .game import OFFERS
from .h3_analysis import bootstrap as resample, export, writer, zipped_text
from .m3_design import M3, N, T
from .m3_eval import ARMS, M, TOTALS, evaluate

CONTRASTS = ("live", "replay", "fixed", "rotating", "feedback")
LABELS = (*ARMS, *CONTRASTS)
OFFER_FIELDS = ("rr", "single", "both", "profit", "qdiff_A", "qdiff_B",
                "heldout_contribution", "uniform_contribution",
                "heldout_profit_contribution", "uniform_profit_contribution")


def contrasts(a, b, c, d):
    """Works elementwise for block scores and offer arrays. Live minus replay."""
    live, replay = b-a, d-c
    return live, replay, a-c, b-d, live-replay


def decision(lo, hi):
    if hi < 0:
        return "support"
    if lo > 0:
        return "opposite"
    return "inconclusive"


def bootstrap(values, draws=M3["bootstrap_draws"], seed=M3["bootstrap_seed"], batch=250):
    """Use identical whole-block draws for every outcome and every offer."""
    # Reset the generator to the same seed per slice to bound memory.
    chunks = [resample(values[:, i:i+192], draws=draws, seed=seed, batch=batch)
              for i in range(0, values.shape[1], 192)]
    return np.hstack(chunks)


def summarize(values, keys, **options):
    """Rows are blocks and every column uses the same indices in the bootstrap."""
    lo, hi = bootstrap(values, **options)
    mean, sd = values.mean(0), values.std(0, ddof=1)
    mcse = sd / math.sqrt(len(values))
    error = NormalDist().inv_cdf(.975) * mcse
    return [dict(key, mean=m, lo=l, hi=h, sd=s, mcse=e, normal_lo=m-z, normal_hi=m+z)
            for key, m, l, h, s, e, z in zip(keys, mean, lo, hi, sd, mcse, error, strict=True)]


def offer_key(k):
    x, y = OFFERS[k]
    return dict(offer=k, x=x, y=y)


def counts(vector):
    return {key: val if key.startswith("qsum") else int(val)
            for key, val in zip(TOTALS, vector, strict=True)}


def per_offer(totals):
    """Normalize counts before bootstrapping. Last axis follows TOTALS."""
    columns = dict(zip(TOTALS, np.moveaxis(totals, -1, 0), strict=True))
    return np.stack([
        columns["menu_rr"]/N, columns["menu_single"]/N, columns["menu_both"]/N,
        columns["menu_profit"]/N, columns["qsum_A"]/N, columns["qsum_B"]/N,
        columns["heldout_rr"]/(N*N), columns["menu_rr"]/(N*M),
        columns["heldout_profit"]/(N*N), columns["menu_profit"]/(N*M)
    ], axis=-1)


def report_offers(output, totals, means, **options):
    # axes: blocks x arms x offers x fields. Contrast all four arms within block.
    original = totals.transpose(1, 0, 2, 3)
    all_totals = np.stack([*original, *contrasts(*original)], axis=1)
    values = per_offer(all_totals)
    # Presentations describe the common panel and remain a shared denominator
    # on contrast rows. The signed outcome numerators change with treatment.
    sums = all_totals.sum(0)
    averages = values.mean(0)
    rows, keys = [], []
    for i, label in enumerate(LABELS):
        for k in range(M):
            info = dict(comparison=label, **offer_key(k))
            row = dict(info, **counts(sums[i, k]), **dict(zip(OFFER_FIELDS, averages[i, k])))
            row["presentations"] = int(sums[0, k, 0])
            rows.append(row)
            keys.extend(dict(info, metric=metric) for metric in OFFER_FIELDS)
        for metric in ("heldout", "uniform", "heldout_profit", "uniform_profit"):
            field = OFFER_FIELDS.index(metric+"_contribution")
            if not np.allclose(values[:, i, :, field].sum(1), means[label, metric], rtol=0, atol=1e-11):
                raise ArithmeticError(f"offer contributions disagree for {label}/{metric}")
    export(output/"offers.csv", rows)
    export(output/"offer_summary.csv", summarize(values.reshape(len(values), -1), keys, **options))


def analyze(iterator, output, *, expected=M3["blocks"], **options):
    """Stream complete matched blocks, including immutable donor offer tapes."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    blocks, effects, offers = [], [], []
    menu = heldout = 0
    with (zipped_text(output/"pairs.csv.gz") as pairs,
          zipped_text(output/"matches.jsonl.gz") as matches,
          zipped_text(output/"offer_blocks.csv.gz") as details):
        offer_rows = writer(details, ["block", "arm", "offer", "x", "y", *TOTALS])
        for block, (record, histories) in enumerate(iterator):
            if block != record["block"] or block >= expected:
                raise ValueError("missing, repeated or unordered block")
            for label in "ABCDH":
                if record["arms"][label]["decisions"] != [[T]*N]*(2 if label in "CD" else 3):
                    raise ValueError("agent decision budget mismatch")
            means, per_pair, totals, extra = evaluate(record, histories)
            if block == 0:
                pair_rows = writer(pairs, ["block", *per_pair[0]])
            for row in per_pair:
                pair_rows.writerow(dict(block=block, **row))
            matches.write(json.dumps(extra, separators=(",", ":"), allow_nan=False)+"\n")
            offers.append(np.stack([totals[arm] for arm in ARMS]))
            for arm in ARMS:
                blocks.append(dict(block=block, arm=arm, **means[arm]))
                for k, row in enumerate(totals[arm]):
                    offer_rows.writerow(dict(block=block, arm=arm, **offer_key(k), **counts(row)))
                detail = extra["arms"][arm]
                heldout += sum(map(len, detail["heldout"]))
                menu += sum(map(len, detail["menu"]))
            diffs = {metric: contrasts(*(means[arm][metric] for arm in ARMS)) for metric in means["A"]}
            for j, label in enumerate(CONTRASTS):
                effects.append(dict(block=block, comparison=label, **{k: v[j] for k, v in diffs.items()}))

    if (len(offers), heldout, menu) != (expected, expected*4*N*N, expected*4*N*M):
        raise ValueError("incomplete evaluation")
    export(output/"blocks.csv", blocks)
    export(output/"contrasts.csv", effects)
    # Keep rows ordered by block and contrast, never by an observed effect.
    metrics = list(blocks[0])[2:]
    columns = {(arm, key): [r[key] for r in blocks[j::4]] for j, arm in enumerate(ARMS) for key in metrics}
    columns.update({(label, key): [r[key] for r in effects[j::len(CONTRASTS)]]
                    for j, label in enumerate(CONTRASTS) for key in metrics})
    keys = [dict(comparison=label, metric=metric) for label, metric in columns]
    rows = summarize(np.column_stack(list(columns.values())), keys, **options)
    export(output/"summary.csv", rows)
    report_offers(output, np.stack(offers), columns, **options)
    primary = next(r for r in rows if r["comparison"] == "feedback" and r["metric"] == "heldout")
    n = expected*N*T
    budget = dict(blocks=expected, live_markets=2*n, replay_markets=2*n, holdout_markets=n,
                  total_markets=5*n, heldout_matches=heldout, full_menu=menu)
    result = dict(budget=budget, primary=dict(primary, verdict=decision(primary["lo"], primary["hi"])))
    (output/"primary.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


if __name__ == "__main__":
    from .m3_run import ROOT, iter_blocks

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(iter_blocks(args.root), args.output or args.root), indent=2))
