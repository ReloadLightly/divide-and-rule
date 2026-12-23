"""Post-protocol descriptive checks on mandatory equal sharing."""

import csv
from pathlib import Path

import numpy as np

from .evaluate import outcomes
from .game import OFFERS
from .study import load_runs


def inspect(runs):
    table = outcomes(runs, 50)
    sale = 1-table[:, :, 0]
    profit = table[:, :, -1]
    i = np.arange(len(runs))
    own = [r["choice"][1] for r in runs]
    x, y = np.asarray(OFFERS).T
    higher = (x[:, None] < x) & (y[:, None] < y)
    # For some k,l do both sign k while both reject l, where l > k in BOTH amounts?
    reversal = ((table[:, :, 2] @ higher) * table[:, :, 0]).any(axis=1)
    coverage = np.array([r["visits"] for r in runs])
    return {
        "pairs": len(runs),
        "both_sign_lower_reject_higher": reversal.sum(),
        "min_visits": coverage.min(),
        "own_sales": int(sale[i, own].sum()),
        "best_fixed_sales": int(sale.sum(0).max()),
        "sales_offer_index": sale.sum(0).argmax(),
        "own_profit": profit[i, own].mean(),
        "best_fixed_profit": profit.mean(0).max(),
        "profit_offer_index": profit.mean(0).argmax(),
        "unexploitable": int((sale.sum(1) == 0).sum()),
        "missed": int(((sale.sum(1) > 0) & (sale[i, own] == 0)).sum()),
    }


def main():
    rows = [dict(study=study, **inspect(load_runs(study, "required", 50)))
            for study in ("parity", "replication", "short", "long", "slow", "fast",
                          "low_explore", "high_explore")]
    with Path("results/diagnostics.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
