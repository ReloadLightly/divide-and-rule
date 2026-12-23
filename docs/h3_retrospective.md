# Where did H3's 2,507 additional failures occur?

**Retrospective, exploratory extension of M2.** This analysis followed inspection of H3. It informs M3's secondary offer comparisons. It leaves the original H3 analysis, protocol and release unchanged.

[Reconstruct the ledger](../scripts/h3_offer_audit.py) with `python scripts/h3_offer_audit.py`. The [15-row table](../results/h3-retrospective/offers.csv) compares B (rotating) with A (fixed) under standard exploration. It retains all panel multiplicities and checks the archived action codes and every held-out matrix cell against the [frozen policies](../results/h3/policies.jsonl.gz). There were zero unilateral signatures. Both treatments faced identical offers within each block.

| Ordered offer | Panel presentations per arm | Change in panel refusals | Change in uniform-menu refusals |
|---|---:|---:|---:|
| 650/650 | 312 | −43 | −1,092 |
| 650/800 | 6,000 | −1,074 | −1,099 |
| 800/650 | 6,024 | −1,042 | −1,108 |
| Remaining 12 combined | 38,864 | −348 | −150 |
| Total | 51,200 | −2,507 | −3,449 |

**2,116 of the net 2,507 lost panel refusals (84.4%)** came from 650/800 and 800/650. This ratio is a signed contribution to a net effect, so positive and negative terms can offset one another. Even 650/650, signed jointly by 22 of 6,400 fixed pairs versus 1,114 rotating pairs, had little panel weight. The menu and the test distribution answer different questions.

For each offer, `rr`, `single`, `both` and `profit` give counts or profit totals. The two sets of columns use all observed panel presentations or one presentation per pair. Each `delta` is a raw B−A numerator. Divide by **51,200** or **96,000** to obtain the corresponding contribution. The script checks sums exactly against the original [block contrasts](../results/h3/contrasts.csv) by recovering their integer numerators. Aggregate supplier profit rose by 1,209,250 / 51,200 = 23.6182 units for the panel and 1,865,500 / 96,000 = 19.4323 units for the uniform menu. This accounting identifies no learning mechanism.
