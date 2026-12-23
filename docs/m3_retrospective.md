# Which buyer preferences changed during M3?

**Retrospective exploration before M3b.** We replayed the four historical treatment populations at [M3 v1.0](https://github.com/ReloadLightly/divide-and-rule/tree/m3-v1.0) using their archived offers. We examined both orientations of 650/800 because they contributed strongly to the M3 rotation contrast. This analysis cannot identify a causal effect of repetition. The design of the next experiment was informed by these observations.

## Reconstruction

The [Python reconstruction](../divide_rule/m3_retrospective.py) reads the sealed M3 histories and uses the original buyer seeds, simultaneous decision rules, exploration schedule, individual payouts and updates. Each pair's two streams are independent of all suppliers and other pairs. The recorded 8,000 offers therefore suffice to recover its complete tables from zero. A and C use identical offers. B and D share the other sequence. Each recipient uses its own original replay seeds.

We copied the two 30-entry buyer tables after rounds 400, 1,000, 2,000, 4,000 and 8,000 without drawing random numbers. These are post-update snapshots of all 15 offers. A strict preference for signing means Q(sign) > Q(refuse), with the reverse inequality for refusal. AA, AR, RA and RR list the two strict preferences in buyer order. The fifth category, tie, covers equality for either buyer. These are preferences, not exploratory actions. Only after the last snapshot did we use the continuing streams to reproduce M3's frozen decisions.

Each arm contributes 6,400 pairs × 2 ordered offers. The same pair can contribute twice. Blocks are independent, whereas comparisons within one block are dependent. For each conditional transition probability we sum the event counts over blocks and divide by the summed number starting in that state. The [analysis](../divide_rule/m3_retrospective_tables.py) uses 20,000 common resamples of 800 whole blocks with replacement (NumPy default_rng seed 32000000). Within each resample we recompute both totals. Intervals are descriptive two-sided 95% percentile ranges with linear interpolation. If a stratum is absent its estimate is blank. A missing denominator in any bootstrap replicate suppresses the interval and is counted in `empty_draws`. A degenerate interval for a never-observed event is a feature of empirical resampling and gives no population upper bound.

## Changes from round 1,000 to round 8,000

| Arm | Initially AA | AA → AA | AA → RR | AA → RR rate and 95% interval | RR → AA / initially RR |
|---|---:|---:|---:|---:|---:|
| A · Live fixed | 4,228 | 1,706 | 2,522 | 59.65% [58.19, 61.14] | 0 / 8,471 |
| B · Live rotating | 4,542 | 3,956 | 586 | 12.90% [11.92, 13.89] | 0 / 8,054 |
| C · Fixed replay | 4,427 | 3,688 | 739 | 16.69% [15.59, 17.79] | 0 / 8,083 |
| D · Rotating replay | 4,668 | 4,165 | 503 | 10.78% [9.88, 11.70] | 1 / 7,920 |

The requested counts all reproduce exactly. In live fixed training the two orientations changed similarly, 1,267/2,127 for 650/800 and 1,255/2,101 for 800/650. Each of the 8,471 live fixed observations with strict RR at round 1,000 was RR at round 8,000. This endpoint comparison cannot rule out intervening reversals. Of the remaining 101 live fixed observations (56 AR and 45 RA), 92 ended RR and nine AA. Neither focal offer had a tied preference at round 1,000. These comparisons condition on states produced by training and the eligible sets differ across arms.

| Share of all 12,800 observations strictly AA | 400 | 1,000 | 2,000 | 4,000 | 8,000 |
|---|---:|---:|---:|---:|---:|
| A | 34.59% | 33.03% | 20.11% | 13.42% | 13.40% |
| B | 34.84% | 35.48% | 33.45% | 31.30% | 31.24% |
| C | 34.73% | 34.59% | 30.81% | 29.27% | 29.30% |
| D | 35.75% | 36.47% | 34.77% | 32.91% | 32.88% |

The four arms already differed by round 1,000. The large decline in AA under fixed live training occurred mostly between rounds 1,000 and 4,000. Such transitions concern what each pair would prefer at an offer, regardless of whether that offer was made at the checkpoint.

## Exposure and M3b dose choice

For a buyer pair and a **single** focal orientation with strict AA at round 1,000, count subsequent presentations of that orientation. Pool the resulting counts across the two orientations. The table gives empirical frequencies and unweighted observation quantiles for M3 live training.

| Assignment and window | Minimum | Q1 | Median | Q3 | Maximum | At most 40 | At least 180 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed, 1,001–2,000 | 21 | 119 | 182 | 256 | 503 | 1.47% | 50.85% |
| Fixed, 3,001–4,000 | 11 | 29 | 60 | 563 | 705 | 39.07% | 39.81% |
| Rotating, 1,001–2,000 | 17 | 53 | 66 | 82 | 196 | 4.76% | 0.20% |
| Rotating, 3,001–4,000 | 19 | 71.25 | 100 | 148 | 486 | 2.91% | 14.38% |

**40 and 180 presentations in 1,000 decisions are both within the observed ranges.** They deliberately contrast a low dose with exposure near the fixed early median. Forty is unusual early in fixed training. The late fixed distribution is very broad, so 180 is well below its upper quartile. These manipulations would not reproduce the distribution of naturally occurring exposure, and the rotating groups supply context rather than a dose-matched comparison. The fixed eligible observations saw a median of 127 additional presentations over 4,001–8,000 (Q1 54, Q3 3,305, minimum 26). Continued exposure is a material feature of the historical setting.

The observation that motivated a controlled test is especially vulnerable to reverse causation. In A, late exposure had a median of 32 among AA → RR observations versus 588.5 for AA → AA. A supplier that keeps earning money on a particular deal has a reason to return to it. A supplier that fails may change offers. This selection alone makes large exposure informative about buyer preferences. The historical comparison cannot determine what additional presentations would have done to a given pair.

## Archive and checks

All 204,800,000 historical buyer markets were replayed from the recorded offers. All 1,536,000 terminal buyer action values and 768,000 frozen decisions agreed exactly. An [independent JavaScript calculation](../scripts/m3_retrospective_check.cjs) reused the M3 browser stream generator and independently applied buyer updates to the historical offer bytes. It matched all 4,000 full-table digests across 800 blocks and five checkpoints.

Run from the repository root using the [M3 environment](m3_reproduction.md).

```bash
.venv/bin/python -m divide_rule.m3_retrospective --workers 3
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m divide_rule.m3_retrospective_tables
node scripts/m3_retrospective_check.cjs
.venv/bin/python -m unittest tests.test_m3_retrospective -v
```

The first two commands regenerate only [results/m3-retrospective](../results/m3-retrospective/). The reconstruction makes no new M3b observations.

* [Full table hashes](../results/m3-retrospective/table_hashes.csv) cover all 15 offers. Each digest covers one block and checkpoint in A, B, C, D order, pair 0–7 and left then right buyer. Each table is 30 little-endian binary64 values, refuse then sign by ordered menu index.
* [Focal snapshots](../results/m3-retrospective/snapshots.csv.gz) retain both buyers' Q entries at each checkpoint for menu index 6 (650/800) and 9 (800/650), their strict state and cumulative visits. Five exposure windows are repeated on each checkpoint row for that pair and orientation. The first four windows are consecutive 1,000-round periods, followed by rounds 4,001–8,000.
* [Transitions](../results/m3-retrospective/transitions.csv) and [evolution](../results/m3-retrospective/evolution.csv) include all categories, all ten forward pairs of checkpoints and the five snapshots, separately and pooled. The rate is count / n. Block counts and uncertainty accompany every estimable row.
* [Exposure distributions](../results/m3-retrospective/exposure.csv) give window-specific quantiles, means with whole-block intervals and fractions at or beyond the proposed doses. Strata are round-1,000 preference or the indicated 1,000-to-8,000 transition.
* [Eligibility by block](../results/m3-retrospective/eligibility.csv) reports historical AA counts and subsequent RR counts. Fixed live blocks contained 5.285 eligible observations on average (sample SD 1.881, range 1–12). This denominator supports prospective precision calculations without access to new outcomes.
