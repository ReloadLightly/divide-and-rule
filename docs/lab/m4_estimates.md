# M4 · Estimates from the verified archive

[Protocol](m4_protocol.md) · [All estimates](../../results/lab/m4/summary.csv) · [Verification](../../results/lab/m4/audit.json)

The primary interval has 98⅓% coverage. Other intervals are descriptive 95% intervals. All estimates use entire independent blocks.

## First action and feedback

Both orientations of 650/800, 16 distinct pairs per block. AA is a strict preference. Panel and menu outcomes use frozen actions. Visits are cumulative means.

| Branch | AA (%) | Visits at 1,000 | Visits at 8,000 | Panel refusal (%) | Refuse all (%) |
|---|---:|---:|---:|---:|---:|
| active | 24.51 | 95.62 | 1296.18 | 65.01 | 3.92 |
| blind | 44.94 | 38.60 | 2063.93 | 62.66 | 2.92 |
| once | 29.12 | 73.56 | 1465.48 | 64.38 | 3.72 |
| refusal | 1.18 | 43.09 | 293.95 | 68.63 | 5.20 |
| blindR | 1.89 | 38.60 | 312.91 | 68.58 | 5.20 |
| base | 70.83 | 40.96 | 480.77 | 57.94 | 0.97 |
| early | 31.44 | 180.82 | 620.77 | 62.39 | 2.24 |
| late | 69.45 | 40.96 | 620.77 | 58.10 | 0.98 |
| earlyR | 1.27 | 180.82 | 620.77 | 66.20 | 3.02 |
| lateR | 2.81 | 40.96 | 620.77 | 66.49 | 3.18 |
| flatE | 43.54 | 180.82 | 620.77 | 63.61 | 2.79 |
| flatL | 43.54 | 40.96 | 620.77 | 63.61 | 2.79 |

## Paired effects

All differences are in percentage points.

| Comparison | AA | Panel refusal | Refuse all |
|---|---:|---:|---:|
| Credit all vs mask through 1,000 | −20.425 [−21.219, −19.644] | 2.35 [2.19, 2.52] | 1.00 [0.83, 1.18] |
| Credit all vs omit first sale | −4.61 [−4.98, −4.24] | 0.63 [0.54, 0.72] | 0.20 [0.11, 0.30] |
| First sale vs first refusal, live | 23.33 [22.68, 23.99] | −3.62 [−3.81, −3.44] | −1.28 [−1.47, −1.10] |
| Early vs base after sale | −39.39 [−40.11, −38.65] | 4.45 [4.21, 4.68] | 1.27 [1.08, 1.46] |
| Late vs base after sale | −1.38 [−1.57, −1.20] | 0.15 [0.12, 0.19] | 0.01 [−0.02, 0.04] |
| Early vs late after sale | −38.01 [−38.74, −37.26] | 4.29 [4.06, 4.52] | 1.26 [1.08, 1.45] |
| Early vs late after refusal | −1.54 [−1.74, −1.34] | −0.29 [−0.37, −0.21] | −0.16 [−0.26, −0.06] |
| Early vs late, flat exploration | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Credit × first action | −19.71 [−20.36, −19.08] | 2.30 [2.14, 2.46] | 1.00 [0.83, 1.18] |
| Timing × first action | −36.47 [−37.21, −35.73] | 4.58 [4.37, 4.79] | 1.42 [1.24, 1.61] |

## Manipulation check

Probabilities after an initial joint signature. The second outcome requires both a return to the focal offer in round two and a switch to strict RR at that visit.

| Credit rule | Return, theory (%) | Observed (%) | Return and RR, theory (%) | Observed (%) |
|---|---:|---:|---:|---:|
| active | 44.01 | 44.62 [43.87, 45.37] | 3.96 | 3.94 [3.64, 4.24] |
| blind | 6.67 | 6.63 [6.25, 7.03] | 0.60 | 0.54 [0.43, 0.66] |

## Exploratory first-return bound

The envelope includes all pairs that would reverse on a first return at the largest possible exploration threshold. Each contribution uses all 16,000 assigned pairs in its denominator, including zeros. The last interval here is descriptive. Use the primary interval above for the decision.

| Set | Sum | Contribution to active minus blind AA (points) |
|---|---:|---:|
| Inside | -59 | -0.369 [-0.462, -0.275] |
| Outside | -3209 | -20.056 [-20.706, -19.425] |
| All pairs | -3268 | -20.425 [-21.075, -19.787] |
