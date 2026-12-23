# Does rotating suppliers help two buyers cooperate?

**M2 · Adversarial diversity and the generalization of cooperation**

Rotation made the buyers much more likely to refuse their last training supplier. Against an unfamiliar supplier, the result reversed. Under standard exploration the buyers refused **61.29%** of offers from a common held-out panel after rotation and **66.19%** after fixed training. The planned test gives **evidence of harm to generalization**. The point estimate is small by the protocol's rule. With more exploration there was no clear rotation effect on this endpoint.

[Primary decision](../results/h3/primary.json) · [Estimates and intervals](../results/h3/summary.csv) · [Interactive block viewer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/h3/explorer.html) · [Reproduce and inspect the data](h3_reproduction.md) · [Vector figures](../figures/h3/)

## Why rotate the opponent?

In the [foundational study](../README.md#foundational-study), a pair could refuse the familiar 1,100/100 split in both directions yet accept a different deal. The supplier that learned with the pair could find such a deal. Switching suppliers at test time diagnosed how much the outcome depended on the match. H3 changes **who learns with whom** before testing.

The buyers' task is to preserve an outside option worth 1,000 to each. The supplier selects one of 15 public ordered offers. If either buyer signs, the outside option disappears. Each buyer gets half the sum of accepted offers and the supplier gets 1,950 minus that sum. Both decisions are simultaneous. Joint signing and joint refusal are strict equilibria at every offer in this institution. Joint refusal is risk dominant throughout. [The game-theory analysis](game_theory.md) explains why the better joint outcome need not be selected.

The uncertainty is whether repeated exposure to eight learning suppliers makes buyers more resistant to an independent supplier. An apparent improvement against the last training opponent could instead reflect a supplier that has become less specialized. We therefore compare the arms on one common test distribution and on the complete offer menu.

## Prospective design

The [original proposal](h3.md) and [operational definitions](h3_protocol.md) specify one primary endpoint. On 23 December 2026 the training, evaluation and inference implementation was committed at [a24486d](https://github.com/ReloadLightly/divide-and-rule/commit/a24486dac72cb1faeaa81d4723a7ab9538cdcf82) at 08:15:30 UTC. The annotated [h3-protocol-v1 tag](https://github.com/ReloadLightly/divide-and-rule/tree/h3-protocol-v1) is timestamped 08:15:35 UTC. We verified both remote references before the [training log](../results/h3/logs/training.log) began at 08:15:44 UTC. These are Git and host timestamps. This public prospective record has no external registration identifier.

The design matches 800 independent blocks. Each contains four separately initialized populations and a fifth, independent test population. No trial from the earlier study enters H3. Each treatment contains 16 independent buyers in eight permanent pairs and eight independent suppliers.

![Four matched treatments and a common held-out supplier panel](../figures/h3/design.svg)

* **A and C** use one supplier per pair, fixed throughout. **B and D** use the same sequence of 1,000 balanced eight-round cycles within each block. Each supplier sees every pair exactly once in each cycle. All 24 agents in a treatment make exactly one decision per round.
* **A and B** use standard exploration, from 0.60 toward 0.02. **C and D** use high exploration, from 0.90 toward 0.10. The high schedule was selected based on the foundational study, before H3.
* **H** consists of eight additional fixed trios trained with standard exploration on disjoint streams. Retain all eight suppliers, including repeated greedy offers. Every treatment faces the same H suppliers inside a block. No holdout agent influences treatment training.

![First cycle of assignments in block zero, tracking supplier zero](../figures/h3/rotation.svg)

Every agent starts at zero with its own Python Random stream, decision clock and action values. The supplier has one reachable decision state. Each buyer has a separate binary choice at each offer. Policy inputs omit identities and all prior interactions. When a supplier rotates, its values, clock and RNG move with it. Corresponding roles in matched treatments start with the same seeds. Their draws can subsequently diverge. Separate agent streams are a planned change from the original per-trio stream, so the fixed arms are fresh controls.

For market index t from 0 through 7,999 an agent explores uniformly with probability floor + (start − floor) × (1 − t/8000). Otherwise it chooses a greedy action with random tie-breaking. For its own realized reward r each agent updates only the selected entry, Q ← Q + 0.08(r − Q). There are no extra rewards or parameter transfers. Ties are resolved once at freezing. Neither cross-play nor full-menu evaluation updates the policies.

## Statistical unit and decision

In each block and arm, joint rejection is averaged over eight buyer pairs crossed with eight held-out suppliers. We also check the same quantity independently by weighting each offer's rejection frequency across pairs by its frequency in the held-out panel. The two calculations must coincide for every pair and every block. Repeated columns are expected when different suppliers select the same offer.

The primary effect is the mean of the 800 within-block differences **B minus A**. Positive means more resistance. Resample 800 complete blocks with replacement 20,000 times using NumPy default_rng(8000000), sharing every index vector across treatments and outcomes. Use the linear 2.5th and 97.5th percentiles. Only a strictly positive lower bound supports H3. A negative upper bound indicates harm and an interval touching zero is inconclusive. The protocol labels absolute effects below five percentage points small. Sample variability, standard errors and the parallel normal approximation use the 800 block observations. Statistical uncertainty covers training and test-panel variation for this design.

The high-exploration contrast D−C and interaction (D−C)−(B−A) are secondary. All further intervals are descriptive, pointwise 95% intervals. Neither matches within a panel nor dyads that shared training opponents count as independent replicates.

## Execution and integrity

The seed base is 1,000,000 + 64b for block b, starting at zero. Offsets 0–7, 8–15 and 16–23 index the two buyer roles and the supplier. Offsets 24–47 cover the same roles in H. Offset 48 generates assignments. Development tests used synthetic cases and a separate range starting nine million above these seeds. The [allocation commitments](../configs/h3-allocations.csv) bind the seed maps and every round. The [numerical file hashes](../configs/h3-lock.json) include the original proposed design, which retains its pre-execution wording.

| Completed work | Calculation | Count |
|---|---:|---:|
| A–D training markets | 800 × 4 × 8 × 8,000 | 204,800,000 |
| H training markets | 800 × 8 × 8,000 | 51,200,000 |
| Total training markets | 800 × 5 × 8 × 8,000 | **256,000,000** |
| Held-out matches | 800 × 4 × 8 × 8 | 204,800 |
| In-block matches | 800 × 4 × 8 × 8 | 204,800 |
| Full-menu probes | 800 × 4 × 8 × 15 | 384,000 |

All 800 blocks entered analysis. The [frozen policies and training seal](https://github.com/ReloadLightly/divide-and-rule/commit/4ed09b81b93734d07908746477da11ccad8fb8cb) were committed at 08:24:47 UTC and pushed before [evaluation started](../results/h3/logs/analysis.log) at 08:25:02 UTC. We verified agent clocks and the full budget, the ordered training hashes and the two independent panel scores. There were no amendments or outcome-based exclusions.

The [post-analysis audit](../scripts/check_h3.py) imports no project code. It reconstructs the payoff ledger from frozen actions, checks the block means and contrasts for 511 summary series and recomputes 56 intervals including the primary one by indexing the sampled blocks directly. [Audit output](../results/h3/logs/audit.log) and the [release manifest](../results/h3/manifest.json) allow independent checks.

## 1 · Did protection generalize?

![Held-out refusal rates with block intervals](../figures/h3/heldout.svg)

| Treatment | Joint refusals / 51,200 | Mean refusal | 95% interval |
|---|---:|---:|---:|
| A · Fixed, standard | 33,890 | 66.19% | 65.51–66.88% |
| B · Rotating, standard | 31,383 | 61.29% | 60.63–61.95% |
| C · Fixed, high | 47,438 | 92.65% | 92.27–93.03% |
| D · Rotating, high | 47,426 | 92.63% | 92.25–93.00% |

**H3 receives no support.** At standard exploration, rotation cost 2,507 joint refusals in the matched tests. The primary effect was **−4.8965 percentage points** with a 95% paired bootstrap interval of **[−5.7813, −4.0176]**. The upper limit is below zero, meeting the rule for harm. The absolute point estimate falls just under five points and therefore gets the small-effect flag. The interval includes magnitudes above five. The sample SD of block differences was 12.768 points and the Monte Carlo standard error was 0.4514 points. The normal diagnostic interval was [−5.7812, −4.0118] points. See the [unrounded result](../results/h3/primary.json).

![Histogram of all 800 paired block differences](../figures/h3/differences.svg)

Outcomes varied across training runs. Rotation did better in 252 blocks, tied in 36 and did worse in 512. The median difference was −4.69 points. The middle half ran from −12.89 to +3.13 points. The [individual differences](../results/h3/contrasts.csv) preserve the pairing within each block.

![Interaction of assignment and exploration](../figures/h3/interaction.svg)

With **high exploration**, rotation changed held-out rejection by −0.023 points [−0.443, +0.393]. This estimate is close to zero and inconclusive. The interaction was +4.873 points [+3.898, +5.857]. Increasing exploration for every learner attenuated the disadvantage of rotation. Both high arms outperformed the two standard arms on this panel. The experiment does not isolate whose exploration drove that pattern.

## 2 · Did buyers become robust to every deal?

![Uniform, all-offer and asymmetric split resistance](../figures/h3/robustness.svg)

| Frozen buyer measure | A | B | C | D |
|---|---:|---:|---:|---:|
| Refused both 1,100/100 orientations | 100% | 100% | 100% | 100% |
| Uniform menu refusal | 83.83% | 80.23% | 94.64% | 94.67% |
| Pairs resisting all 15 out of 6,400 | 297 | 159 | 2,537 | 2,534 |
| All-offer resistance | 4.64% | 2.48% | 39.64% | 39.59% |
| Exploitable offers per pair | 2.426 | 2.965 | 0.804 | 0.800 |
| Mean maximum supplier profit | 290.94 | 419.45 | 61.12 | 66.11 |
| Mean minimum combined buyer payoff | 1,661.38 | 1,531.80 | 1,908.70 | 1,903.69 |

At standard exploration rotation reduced all-offer resistance by **2.16 points** [−2.81, −1.52] and uniform refusal by 3.59 points [−3.88, −3.31]. The average number of deals that broke cooperation increased by 0.539 [0.496, 0.581]. Both arms faced exactly the same menu. The difference in generalization therefore extends beyond how often test suppliers choose particular offers.

![Distribution of the number of profitable offers by arm](../figures/h3/exposure.svg)

At high exploration the all-offer effect was −0.05 points [−1.66, +1.55]. Almost 93% rejection against H coexisted with about 60% of pairs signing at least one possible deal. An adaptive supplier with precise knowledge of a pair can target a weakness even if the panel rarely tests it.

The exact best response maximizes monetary profit separately for each frozen pair. Every sale is profitable. Refusing the best response is therefore equivalent to refusing all offers. The mean maximum profit rose under rotation by **128.51** [122.93, 134.02] at standard exploration and **4.99** [1.84, 8.20] at high exploration. Even when the number of vulnerabilities hardly changes, their cost can change. The minimum combined payoff is evaluated separately. It falls by 129.59 and 5.02 units respectively. A refusal leaves a total surplus of 2,000, while a sale splits 1,950 among the three parties.

Across all 384,000 menu probes there were **zero unilateral signatures** and therefore zero violations of pure acceptance-subgame Nash equilibrium. Every failure of joint refusal involved both buyers signing. Under equal sharing that can be a strict equilibrium even though both would prefer joint refusal. This check concerns the acceptance subgame only. A supplier still has to find a profit-maximizing offer for the relevant pair.

## 3 · Who earned more?

| Held-out panel | Both sign | Exactly one signs | Buyer 1 | Buyer 2 | Combined | Supplier |
|---|---:|---:|---:|---:|---:|---:|
| A · Fixed, standard | 33.81% | 0% | 948.09 | 948.09 | 1,896.18 | 86.92 |
| B · Rotating, standard | 38.71% | 0% | 935.06 | 935.06 | 1,870.11 | 110.53 |
| C · Fixed, high | 7.35% | 0% | 992.87 | 992.87 | 1,985.74 | 10.59 |
| D · Rotating, high | 7.37% | 0% | 992.40 | 992.40 | 1,984.81 | 11.51 |

Equal sharing makes the buyers' realized rewards identical. Each learns separately from its own payoff. Columns are rounded independently. At standard exploration combined buyer income against H fell by 26.07 units [−29.45, −22.69] with rotation. Held-out supplier profit rose by 23.62 [20.64, 26.60]. The balance reflects the 50-unit surplus lost on every additional sale. At high exploration both changes were inconclusive, −0.93 [−2.17, +0.28] for the buyers together and +0.92 [−0.11, +1.96] for the supplier.

### Specialization depends on the comparison

![Profit of the final assigned supplier compared with the exact best response](../figures/h3/profit.svg)

| Frozen training suppliers | A | B | C | D |
|---|---:|---:|---:|---:|
| Refusal against all eight | 59.29% | 50.20% | 89.14% | 92.17% |
| Profit across all eight | 110.76 | 203.42 | 11.64 | 10.32 |
| Refusal against last assigned supplier | 4.75% | 50.52% | 69.39% | 92.08% |
| Profit of last assigned supplier | 290.88 | 202.35 | 45.19 | 10.52 |
| Last assigned choice maximizes profit | 99.89% | 33.20% | 70.19% | 46.59% |
| Profitable deal exists but last supplier misses, per 6,400 | 7 | 3,074 | 1,904 | 3,359 |

“Last assigned” uses the final opponent's frozen choice. In A and C that opponent is also the original supplier and saw this pair 8,000 times. The other seven suppliers never saw it. In B and D each opponent saw it 1,000 times. All-eight scores include the last assigned match. Maximizers include ties and every choice against a fully resistant pair.

At standard exploration the last supplier's customers refused **45.77 points more** often under rotation [44.55, 47.00]. Its profit fell by 88.53 [−94.65, −82.45]. The fixed suppliers came within 0.05 units of the maximum for their own buyers on average. Rotating suppliers fell short by 217.09. In contrast, testing all eight suppliers against all eight pairs in the training population gave **9.10 points less** refusal under rotation [−10.18, −8.02]. The B supplier population earned more in that broader comparison. Opponent-specific success largely disappeared while buyers became vulnerable to more deals.

At high exploration, last-opponent refusal rose by 22.69 points [21.14, 23.98] and all-eight refusal rose by 3.03 points [2.38, 3.69]. The latter comparison also changes the supplier population being tested. The common independent panel showed little change. A high refusal rate against the training population alone is a poor guide to performance against new suppliers.

## 4 · Did rotation actually diversify behavior?

Define the effective count as the exponential of Shannon entropy, $e^{-\sum_k p_k \ln p_k}$, excluding zero-frequency terms. Two equally frequent deals count as two. Concentration on one of them brings the count toward one. The table averages counts at the level indicated. The trade-off between a pair's exposure and the variety of the whole supplier population is especially pronounced in B.

![Effective offer counts during training and among frozen populations](../figures/h3/diversity.svg)

| Diversity measure | A | B | C | D |
|---|---:|---:|---:|---:|
| Supplier identities per pair | 1 | 8 | 1 | 8 |
| Effective offers per pair over 8,000 rounds | 8.73 | 11.48 | 13.33 | 13.72 |
| Effective offers per pair over last 800 rounds | 2.00 | 2.90 | 9.06 | 13.70 |
| Distinct final offers among encountered suppliers | 1.00 | 1.91 | 1.00 | 6.17 |
| Distinct final offers among all eight suppliers | 4.78 | 1.91 | 6.25 | 6.17 |
| Effective final offers among all eight | 4.30 | 1.66 | 5.90 | 5.81 |
| Mean share of the most popular final offer | 37.95% | 80.17% | 27.05% | 27.98% |
| Mean sum of squared final shares | 0.274 | 0.738 | 0.188 | 0.196 |

All pairs encountered every offer during training. The standard rotation arm saw a more even mix across rounds, with 2.75 additional effective offers per pair [2.64, 2.85]. Yet the eight final suppliers in a block used 2.64 fewer effective offers [−2.72, −2.55]. In **301/800 B blocks**, all eight suppliers chose a single identical offer. This happened in zero blocks in A, C or D. Every such block remains in the analysis. High exploration narrowed the population difference to −0.09 effective offers [−0.20, +0.02].

![Offer frequency by period and arm](../figures/h3/frequency.svg)

A [descriptive look at the policies](h3_reproduction.md#reading-the-offer-examples) helps explain what a vulnerability means. At 650/650, both buyers signed in 22 of 6,400 fixed-standard pairs and 1,114 rotating-standard pairs. A supplier earning 650 on that sale has a strong opportunity even though only 39 of 6,400 held-out suppliers selected it. In the same arms, signing at 800/650 went from 915 to 2,023 pairs. These counts illustrate the distinction between the prevalence of an offer and the consequences of facing it. They are examples selected after analysis.

The [within-arm correlations](../results/h3/associations.csv) use 800 block means each. Correlations of effective exposure over training with all-offer resistance were +0.400, +0.121, +0.200 and −0.103 in A–D. Over the last 800 rounds they were +0.963, +0.064, +0.392 and +0.119. One plausible reverse pathway is that when fixed buyers refuse everything, many deals return zero and suppliers have little reason to concentrate. Learning changes both exposure and outcomes over time. These associations do not identify a causal effect of diversity.

![Learning trajectories from all four treatment arms](../figures/h3/learning.svg)

The training curves include exploration by all three participants. In the final 400 rounds mean refusal was 7.61% in A and 50.70% in B. This large difference during training would point in the wrong direction for the primary test. Freezing and exchanging opponents makes that discrepancy visible.

## What did individual agents learn?

![Individual frozen buyer decisions and the common panel for pair zero of block zero](../figures/h3/strategies.svg)

The prospective illustration uses block 0, pair 0. In A both buyers would sign only 1,100/650. Their own supplier chose exactly that offer. Two of the eight panel suppliers also chose it, so the pair refused six. In B both buyers would sign five deals, including 650/650 and 800/650. Their last supplier again offered 1,100/650. The panel found three sales. In C they signed only 650/1,100 and in D they refused everything. The four scores were 6, 5, 7 and 8 refusals out of eight. One matched example illustrates the mechanism without estimating the treatment effect.

Each buyer has a separate value for each action at each offer. The agents can coordinate on signing in some rows and refusing in others, with no common policy or inference across amounts. The supplier learns one ranking of fifteen actions. With fixed assignment its rewards come from one pair. With rotation they come from eight pairs. It has no input that would let it condition an offer on the current pair's identity. We observe strong specialization in the fixed matches and more similar final supplier choices under standard rotation. The design cannot apportion those changes between a supplier discovering a vulnerability and co-adaptation creating it.

## Scope and implications

The central lesson for multi-agent learning is that rematching changes **both sides of training**. A supplier can lose its advantage against a familiar pair while the buyers become less robust against other suppliers. A common held-out population distinguished those changes. The complete menu established the increased scope for profitable exploitation. Average profit, the chance of refusal and resistance to the worst deal answer different questions.

The test population is specific to independently trained fixed trios at standard exploration. All offers are familiar. We test neither novel actions nor continued supplier learning after deployment. There are only two permanent buyers, frictionless equal sharing, complete public offers, one payoff structure and one tabular learner. Variation across blocks measures simulation uncertainty conditional on this design. The secondary outcomes have many comparisons and provide descriptive evidence. The fixed step size and finite horizon need not produce convergence.

As a theoretical analogy for international relations, shifting negotiating partners might make it harder to tailor inducements to a particular coalition. A coalition might still be exposed to inexpensive deals from other actors. No state behavior, network leverage, enforcement costs or power distributions were estimated here. The analogy supplies a question about economic coercion and coalition stability, without testing a policy for middle powers.

The most informative next experiment would separate exposure to a controlled set of frozen supplier strategies from ongoing supplier adaptation. It would keep the offer frequencies and buyer learning budgets comparable, preserve the common independent panel and retain the worst-case menu check. That would help distinguish greater variety in offers from the feedback between learning opponents. It remains future work.

## Explore or reproduce

Download the [offline explorer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/h3/explorer.html) and open it locally. Select the same block and pair across arms, inspect all 15 responses and step through assignments. Repeated suppliers with the same offer each occupy a column. The [reproduction guide](h3_reproduction.md) covers rebuilding the figures, retraining all blocks, the full data dictionary and an independent numerical check.

[Block means](../results/h3/blocks.csv) · [Paired contrasts](../results/h3/contrasts.csv) · [Pair outcomes](../results/h3/pairs.csv.gz) · [Full tournaments](../results/h3/matches.jsonl.gz) · [Frozen policies](../results/h3/policies.jsonl.gz) · [All estimates](../results/h3/summary.csv) · [Main manuscript](../README.md)
