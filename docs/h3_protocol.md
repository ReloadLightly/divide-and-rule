# H3 prospective implementation record · v1

Prepared 2026-12-23 UTC before any study training. The annotated Git tag [h3-protocol-v1](https://github.com/ReloadLightly/divide-and-rule/tree/h3-protocol-v1) records the timestamp, commit, design and analysis code publicly on GitHub. This is a prospective repository record. There is no third-party preregistration or external registration identifier. The release report will cite the permanent commit SHA, which cannot be included in the commit itself.

The [original protocol](h3.md), [configuration](../configs/h3.json) and [allocation generator](../divide_rule/allocation.py) at [472566a](https://github.com/ReloadLightly/divide-and-rule/tree/472566aa36ea7e8dba897bc84cc2ff9e147f61b9) govern this experiment. They retain their original proposed status for provenance. This addendum fixes operational choices before outcomes. No change to the primary endpoint, population, budget or decision rule.

## Lock and execution order

1. Test in-memory fixtures and disjoint development blocks. Development adds 9,000,000 to the seed map, including the assignment seed, with synthetic balanced shifts. Only seed maps and assignment schedules may be generated in advance for production. The [allocation commitments](../configs/h3-allocations.csv) are SHA-256 of each sorted, compact JSON role-seed map without newline followed by 64,000 raw assignment bytes in chronological, pair-major order within each round. The [source lock](../configs/h3-lock.json) includes those commitments, the protocol, dependencies and all numerical implementations.
2. Push the protocol commit and annotated tag, verify their remote targets, then start all 800 production blocks. No pilot from this sample. `python -m divide_rule.h3_run` only trains and checks structure, counts and hashes. Never open checkpoints for performance inspection during training. The study has no held-out evaluations until all blocks have been written and the ordered checkpoint hashes and compressed policy archive have been sealed together. Publish this seal before running the evaluation.
3. `python -m divide_rule.h3_analysis` verifies the full seal and numerical source lock, then evaluates every block once, without learning. Use every pair and supplier regardless of redundancy, outcome or exposure. A mismatch or nonfinite value is a failure. Follow the original repair and disclosure rule. No changing this implementation in response to results. Figures, report, independent audit and reader tools may be built after the lock.

## Exact implementation

| Arm | Pairing | Exploration start → limit |
|---|---|---|
| A | Fixed | .60 → .02 |
| B | Rotating | .60 → .02 |
| C | Fixed | .90 → .10 |
| D | Rotating | .90 → .10 |
| H | Independent fixed holdout trios | .60 → .02 |

Each arm gets fresh, separate tables and per-agent Python 3.10 Random instances. Corresponding A–D roles restart with the same seeds. H uses only its reserved offsets. Both rotating arms consume the same immutable schedule. Pair and supplier labels are bookkeeping only. A supplier's state, draws and clock follow it between pairs. The only reachable state for the supplier is an active mandatory pact. Buyer states are the ordered offers under that pact. At step t of an agent, use floor + (start − floor) × (1 − t/8000), t from 0 through 7999. Follow the historical binary and reservoir tie rules, including a draw at zero exploration. Resolve each reachable greedy action once at freeze, visiting offers in menu order per buyer, using that agent's continuing stream. No votes or inactive-state rows are needed.

The training curve uses 20 consecutive bins of 400 rounds, averaging observed RR, supplier profit and combined buyer return across all eight matches per round, including exploration. Keep the vote-free institution and payoff functions unchanged.

## Estimation and reporting

Write $Y_{bt}$ for the fraction of 64 held-out matches ending in joint rejection in block b, arm t. Each panel ID gets weight 1/8 even when several choose the same offer. Verify each arm and pair both by enumeration and by the inner product with the panel's empirical offer probabilities. The sole primary statistic is the mean of $Y_{bB}-Y_{bA}$ over 800 blocks. The high contrast is D−C. The interaction is (D−C)−(B−A). Positive values denote more of the named metric under rotation. All contrasts use block means with equal block weight.

Draw 20,000 rows of 800 integer indices with NumPy default_rng(8000000), in row order and batches of 250. Use the same row for every arm, variable and contrast. Compress indices to multiplicities only after drawing them. Report linear percentile limits at 2.5% and 97.5%, sample SD with divisor 799, MCSE = SD/√800, and mean ± Φ⁻¹(.975) × MCSE. For the sole primary endpoint, lower limit above zero supports H3, upper limit below zero indicates harm, otherwise inconclusive. Flag absolute effect below .05 as small. Other intervals are pointwise and descriptive. No seed, pair or match is a substitute for a block.

* `training` includes all eight final training suppliers for both regimes. `final` uses the ID assigned in the last round, with its **frozen** action. `original` uses i for pair i in fixed arms only, where it must equal final. These are distinct from the last exploratory action. The common independent panel is always `heldout`.
* `targeted` weights both 1,100/100 orientations equally. `split_both` requires refusal of both. `uniform` gives each of the 15 offers equal weight. `robust` requires refusing every one. `holes` counts offers inducing a signature. `br` maximizes supplier profit, breaking reporting ties by first menu index. `min_buyers` minimizes combined payoff independently. `non_ne` is the menu fraction with a unilateral signature, the only violation of pure acceptance equilibrium here. `final_miss` is the unconditional incidence of an assigned supplier failing against a vulnerable host. `final_regret` and `final_optimal` use all hosts, with every profit tie optimal.
* For each panel report joint refusal, unilateral and bilateral signing, A, B, combined returns and profit. For diversity use observed counts over all 8,000 and last 800 rounds, plus one frozen choice for each distinct encountered identity. Also measure all eight frozen suppliers together for like-for-like population comparisons. Use natural-log Shannon entropy with zero terms omitted, its exponential, distinct actions, the sum of squared shares and maximum share. Save both pair-level and pooled distributions. Arm means average pair-level measures. Entropy of a pooled distribution is a separate calculation.
* Within each arm, report Pearson correlations over independent blocks between mean full, recent and frozen effective counts or population effective and distinct counts and the block's all-offer resistance, held-out RR, exploitable count and maximum profit. Leave correlations undefined for constants. These descriptive associations cannot identify causal mediation. Use block 0, pair 0 as a prespecified illustration. Novel suppliers can still make familiar offers.

The four arms contribute 204,800,000 training markets and H contributes 51,200,000. Evaluation has 204,800 held-out matches, another 204,800 in-block matches and 384,000 distinct menu probes, with subpanels, the final and original suppliers and best responses selected from these arrays.
