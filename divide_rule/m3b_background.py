"""Post-seal descriptions of unmodified donor exposure and paired endpoints."""
import csv
from collections import Counter, defaultdict

import numpy as np

from .m3b_run import ROOT, iter_blocks


def main():
    samples = defaultdict(list)
    endpoints = Counter()
    for record in iter_blocks():
        for pair in record["pairs"]:
            for j, k in enumerate((6, 9)):
                groups = ["all"]
                if pair["checkpoint"]["initial"][j] == "AA":
                    groups.append("AA")
                    def state(arm):
                        profile = pair["forks"][str(k)][arm]
                        rows = [profile[role][2*k:2*k+2] for role in ("qa", "qb")]
                        if any(r == a for r, a in rows):
                            return "tie"
                        return "".join("R" if r > a else "A" for r, a in rows)
                    endpoints[tuple(state(a) for a in "CEL")] += 1
                for start, end in ((2001, 3000), (4001, 8000)):
                    n = pair["donor"][start-1:end].count(str(k))
                    for group in groups:
                        for orientation in ("pooled", str(k)):
                            samples[group, orientation, start, end].append(n)
    with (ROOT/"background.csv").open("w", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow("initial orientation start end n min q1 median q3 max mean".split())
        for key, values in sorted(samples.items()):
            out.writerow([*key, len(values), *np.percentile(values,[0,25,50,75,100]), np.mean(values)])
    with (ROOT/"paired_endpoints.csv").open("w", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["C", "E", "L", "initially_AA"])
        for key, count in sorted(endpoints.items()):
            out.writerow([*key, count])


if __name__ == "__main__":
    main()
