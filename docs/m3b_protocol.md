# M3b prospective protocol · Can repeated offers undo a vulnerability?

The annotated [m3b-protocol-v1 tag](https://github.com/ReloadLightly/divide-and-rule/tree/m3b-protocol-v1) records the public prospective Git protocol, tests, [configuration](../configs/m3b.json), [analysis plan](m3b_statistics.md), [theoretical derivation](m3b_theory.md) and [numerical source hashes](../configs/m3b-lock.json). This is a project-controlled time record without third-party registration.

## Question and target population

The [retrospective M3 analysis](m3_retrospective.md) found markedly different changes from joint preference for signing (AA) to joint preference for refusal (RR) across assignments. A sale can induce further offers and refusal can stop them. Consequently a comparison of high and low observed exposure mixes cause and response. Here the simulator supplies both counterfactual continuations from the same state.

**H5** predicts a positive effect of **early repetition versus control** on the probability of strict RR at round 8,000 among pair-offer observations with strict AA at round 1,000. Pool the two ordered offers 650/800 and 800/650. This is the sole confirmatory endpoint. Estimate the ratio of total paired RR differences to total eligible observations. The [statistical specification](m3b_statistics.md) governs inference, including 20,000 whole-block resamples, recomputing the denominator, and treatment of missing or sparse cells, ties and multiplicity. An entirely positive 95% percentile interval supports escape, an entirely negative interval supports entrenchment and other estimable intervals are inconclusive. No optional stopping.

Use 800 fresh independent blocks of eight permanent pairs. For each pair generate three mutually independent fixed-supplier trios from zero, each with separate independent learners.

* **Recipient** learns live. Save the complete state just after round 1,000, including each Q table, decision clock, seeds and random draw cursors. Record the two focal preferences without a random draw. Continue the original trio untouched through round 8,000 as an ecological reference only.
* **Donor** learns live for 8,000 rounds. Its ordered offer history supplies the background. No donor responses, rewards or policy parameters enter the recipients' decisions.
* **Panel member** learns live for 8,000 rounds. Retain all eight suppliers in the block as a common unfamiliar panel after freezing, including duplicates. Evaluation cannot affect eligibility, training or choice of examples.

Use the [original 15-offer game](game_theory.md) with mandatory half sharing and budget 1,950. Both buyers see the offer pair and decide simultaneously. If no buyer signs, each earns 1,000 and the supplier earns zero. Otherwise each buyer earns half of accepted payments and the supplier keeps the unspent budget. Each learner updates its selected action estimate by 0.08 times its own reward prediction error. Live agents follow [M3](m3_protocol.md), including uniform exploration, binary buyer ties and reservoir sampling among tied supplier maxima. Greedy live freezing uses continuing streams once. No histories or opponent identifiers are observed.

## Intervention

Fork **separately** for each ordered focal offer from the same two buyer tables and clock. All branches learn from their own actions and payoffs on every round. Future offers in a fork are independent of recipient responses. For each orientation use these three schedules, with inclusive one-based windows.

| Schedule | 1,001–2,000 | 3,001–4,000 |
|---|---:|---:|
| C · control | 40 | 40 |
| E · early | 180 | 40 |
| L · late | 40 | 180 |

Among historical M3 fixed-live observations eligible at round 1,000, early counts ranged from 21 to 503 with median 182. Late counts ranged from 11 to 705 with median 60. Early exposure of 40 or fewer occurred in only 1.47%, versus 39.07% late. The proposed 40 and 180 contrast a low exposure with a value near the early median. This is a controlled perturbation within observed ranges. It does not sample natural doses proportionally.

1. Start with the independent donor's same-round offer at each post-checkpoint time. Preserve rounds 2,001–3,000 and 4,001–8,000 exactly. The latter period historically had a median 127 focal presentations among eligible fixed recipients. New donor exploration alone gives each orientation a positive chance each round. Report realized continuation support without filtering.
2. Independently shuffle the 1,000 positions within each window by descending Fisher–Yates, choosing `floor(n U)` among n remaining positions. Use common positions across orientations. First 40 positions always receive the focal offer. The next 140 receive a matched vector of nonfocal replacements drawn uniformly with replacement from the other 14 offers. Reuse this vector by shuffled rank across windows. For the remaining positions retain the donor offer unless focal, in which case substitute an independent uniform nonfocal offer.
3. This gives C. Replace the 140 matched positions with focal presentations in the first window for E or the second for L. E and L have identical whole-menu counts. All changes are made before recipient learning. Exposure can displace other learning opportunities, relevant for whole-policy outcomes.

Cross each schedule with three post-checkpoint exploration rules. For zero-based global decision t use $f+(s-f)(1-t/8000)$ with $(s,f)=(0.60,0.02)$ throughout standard learning. H uses $(0.90,0.10)$ after the fork, a deliberate upward jump for sensitivity analysis. K holds exploration fixed at 0.27375, the midpoint of the standard schedule at t = 1,000 and its limiting floor. The common live prefix always uses standard exploration. **KE and KL must agree exactly on every final buyer Q entry and frozen action** by the [within-offer induction](m3b_theory.md). Treat any violation as an error.

## Randomness and accounting

Use CPython-compatible MT19937 `random()` draws implemented in the [M3 stream](../divide_rule/m3_engine.js). Let $j=8b+i$ for block b = 0…799 and pair i = 0…7. Each [block commitment](../configs/m3b-allocations.csv) hashes its eight ordered vectors of the four bases below as compact JSON plus LF.

| Stream family | Base | Offsets |
|---|---|---|
| Recipient and schedule | 40,000,000 + 64j | 0, 1 buyers, 2 supplier, 3 and 4 window shuffles, 5 and 6 nonfocal fills, 7 and 8 replacement vectors in orientation order 6, 9 |
| Donor | 50,000,000 + 64j | 0, 1 buyers and 2 supplier |
| Evaluation | 60,000,000 + 64j | 0, 1 buyers and 2 supplier |
| Fork draws | 70,000,000 + 128j | $4(15u+k)+p$ for buyer u = 0, 1 and actual menu index k = 0…14 |

Draw purposes p = 0, 1, 2 supply exploration gate, uniform action and training tie on **every within-offer visit since the checkpoint**, including unused draws. Purpose 3 supplies one terminal tie draw per row. Use common banks for both orientation experiments and all branches. Corresponding visit numbers therefore receive the same draws even after different actions. Development adds 100,000,000 to the four bases. Inference uses NumPy `default_rng(91000000)`. All are disjoint from earlier study subjects.

Each recipient contributes 3 × 8,000 live markets across the three trios and 2 × 9 × 7,000 fork markets. Count the shared prefix once. The total is 960,000,000 markets. Score 6,400 × 19 unique policy records against eight panel members and all 15 offers for 972,800 matches and 1,824,000 menu probes. The untouched continuation is scored once per pair. Reconstruction, development and validation are separate.

## Precision and illustrations

The fixed sample size follows M3. [Forty development blocks](../configs/m3b-precision.csv) yielded 208 eligible observations. The sample SD of the block influence values defined in the statistical plan was 0.203. Assuming comparable dispersion, 800 blocks give a Monte Carlo SE of 0.717 percentage points, approximate 95% half-width of 1.405 points and a two-sided 80% power benchmark of 2.007 points (2.8 SE). This is a planning scenario. The [precision calculation](../divide_rule/m3b_precision.py) uses no production observations.

For illustrated histories, use the lexicographically first eligible (block, pair) per orientation, plus the first eligible case of each discordance (C AA and E RR, C RR and E AA, L AA and E RR, L RR and E AA) under standard exploration. Allow repeats across labels and omit absent cases. Archive focal visits including the prefix. These selected examples illustrate possible paths and cannot estimate frequencies.

## Publication sequence

1. Test against disjoint fixtures and independent Python calculations. Commit and push the numerical record and annotated tag. Verify both remote targets before starting production.
2. Run every assigned block. Resume only validated checkpoints. Archive ordered raw records and policies with block and file hashes. Publish and verify the remote training seal before scoring or calculating treatment estimates.
3. Run the locked analysis, reconstruct the result independently and report all findings. On failure stop and diagnose. Recover identical inputs, with no exclusions or seed replacements. Any consequential change requires a dated public amendment and disclosure of prior data access.
