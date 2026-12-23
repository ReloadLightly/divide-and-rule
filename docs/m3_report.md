# Do adaptive adversaries discover or create strategic vulnerabilities?

**M3 · Reciprocal learning and the generalization of cooperation**

**H4 received support, with an important qualification.** In fresh training, rotating suppliers cost buyers 4.96 percentage points of joint refusal against unfamiliar suppliers. Replaying the same offers to independent buyers gave a much smaller, inconclusive loss of 0.52 points. The difference was **−4.44 points** [−5.62, −3.30]. The largest change occurred in the fixed arm. Its live buyers resisted unfamiliar suppliers better than independent buyers trained on their recorded offers. Under rotation there was little detectable live–replay difference on this endpoint.

[Primary result](../results/m3/primary.json) · [Estimates and intervals](../results/m3/summary.csv) · [Download the offline explorer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/m3/explorer.html) · [Reproduce M3](m3_reproduction.md) · [Vector figures](../figures/m3/)

## The experiment behind the question

In the [foundational study](../README.md#foundational-study), a new supplier trained with a pair whose decisions were already frozen could find a profitable offer whenever one existed. Discovery was sufficient for that exploitation. The result left open whether live suppliers had also changed what the buyers learned to accept.

In [M2](h3_report.md) rotating suppliers reduced buyer resistance against unfamiliar suppliers by 4.90 percentage points under standard exploration. Rotation made each buyer pair encounter a broader mix of offers. It also changed the suppliers' incentives to specialize. In a [retrospective calculation](h3_retrospective.md) the deals 650/800 and 800/650 accounted for 2,116 of the 2,507 lost refusals. These findings motivated an experiment that preserves every offer at its original time while removing the recipient buyers' influence on future offers.

![The live and replay paths, with feedback to the supplier only on the live side](../figures/m3/feedback.svg)

The economic precedent is unusually close. In [Landeo and Spier's working manuscript, footnote 40](https://www.law.upenn.edu/live/files/1149-spierpdf#page=13), the exogenous seller treatment preserved offer histories from earlier sessions. Here buyer partnerships stay fixed, payments are shared equally, and the agents have no observation indicating how offers were produced. This is a computational study of learning dynamics. It does not reproduce human behavior.

In this [game](game_theory.md) both buyers receive 1,000 if they both refuse. Otherwise they split all accepted payments equally. The supplier earns 1,950 less those payments on a sale and zero otherwise. At each of the 15 ordered offers the buyers can sustain two strict equilibria. Joint rejection (RR) is better for both buyers and risk dominant. Joint signing (AA) remains individually optimal against a signing partner. Which equilibrium emerges can depend on experiences early in learning.

A supplier that gets paid after the buyers sign increases the estimated value of that deal if profit exceeds its estimate. That can make the deal recur. Repetition changes which buyer estimates get updated, when, and under which exploration probability. This feedback requires no intention, planning or prediction of another policy update. The supplier uses a single table of 15 profits. It cannot recognize buyers, and it never computes the opponent derivatives used by [LOLA](https://arxiv.org/abs/1709.04326). The [literature and theory note](m3_literature.md) covers yoked controls, replay, co-adaptation, opponent shaping and related code.

## Prospectively specified design

![Four matched arms and the separate supplier panel](../figures/m3/design.svg)

Each of **800 fresh blocks** contains four treatment arms and an independent test panel. Eight permanent buyer pairs per arm make simultaneous decisions after observing both offers. All live agents start at zero and use independent tabular Monte Carlo control with gain 0.08 and exploration declining linearly from 0.60 toward 0.02 over 8,000 rounds. Each agent has its own stream, table and decision clock. The same buyer algorithm applies in replay. Every agent learns solely from its own realized reward.

| Arm | Source of offers | Buyer randomness |
|---|---|---|
| A · Live fixed | One permanent learning supplier per pair | Matched to B |
| B · Live rotating | All eight learning suppliers, once per balanced cycle of eight rounds | Matched to A |
| C · Fixed replay | Every A offer, same pair position and round | Fresh, matched to D |
| D · Rotating replay | Every B offer, same pair position and round | Fresh, matched to C |

No donor actions, rewards or value estimates were copied to the replay buyers. Their ongoing choices affect one another's rewards. Their choices cannot change future offers. In each block eight additional suppliers learned with their own fixed buyers using separate seeds. After freezing, every arm faced that same panel. Duplicate offers retained their actual frequency.

**What is identified?** The replay rotation contrast measures how different histories affect independent recipients. It includes differences in timing, counts, sequence and the adaptations embodied in each history. For a given assignment, the live-minus-replay contrast measures the effect of coupling a history to the buyers whose behavior helped generate it. This relies on exchangeable independent recipient streams, no extra policy inputs, identical updates given the same inputs, independent panels and separation between blocks. Rotation allows spillovers among pairs inside a block.

If we held both the offer tape and buyer randomness fixed, we would reproduce exactly the original buyers' actions. The self-replay validation checked that identity. Comparing a live buyer to an independent recipient instead changes the dependence between the history and the learner. A particular live/replay disagreement can arise from randomness alone. Only averages over matched blocks speak to the proposed mechanisms.

### Chronology and safeguards

We published [the protocol and numerical code](https://github.com/ReloadLightly/divide-and-rule/commit/6301bd04cddc51483b6aef0dbc54b9e74b113aa9) and verified the annotated tag [m3-protocol-v1](https://github.com/ReloadLightly/divide-and-rule/tree/m3-protocol-v1) before training. On 23 December 2026 the commit and tag were timestamped 08:57:30 and 08:57:42 UTC. The [training log](../results/m3/logs/training.log) starts at 08:57:56 UTC. These are Git and host timestamps. This is a public prospective repository record without external preregistration.

The [training seal](https://github.com/ReloadLightly/divide-and-rule/commit/4406ad4e7894235cbc47600a50bc01d612cec572) was committed at 09:06:12 UTC and verified on GitHub before [evaluation began](../results/m3/logs/analysis.log) at 09:06:50 UTC. All 800 blocks entered the analysis. No amendment, reallocation or outcome-based exclusion was required.

| Completed work | Markets or probes |
|---|---:|
| Live treatment training | 102,400,000 |
| Independent replay training | 102,400,000 |
| Held-out trio training | 51,200,000 |
| **Total training and replay** | **256,000,000** |
| Held-out matches | 204,800 |
| Deterministic menu evaluations | 384,000 |

The [independent Python audit](../scripts/check_m3.py) checked the archived policies, chronological digests, visits, payoffs and contributions. It verified 1,674 summary series and [75 intervals by direct block indexing](../results/m3/logs/audit.log). Every panel result also matched the dot product of offer frequencies with frozen rejection probabilities.

**Validation is outside the budget.** Each exact self-replay test uses 128,000 disjoint development markets as donors, 128,000 reference markets with the H3 learner and 128,000 self-replayed markets. The [trajectory reconstruction](../results/m3/logs/dynamics.log) reran 384,000 selected study markets for diagnostics. An independent [JavaScript replay of all five populations](../results/m3/logs/viewer.log) recalculated the 256 million study markets from the same seeds, matching all 102.4 million recorded offer bytes, final action values and greedy decisions. These checks provide no additional independent replicates.

## Did feedback make rotation more harmful?

For each block let $R_t$ be the fraction of its 64 test matches in arm $t$ ending in joint rejection. H4 predicts a negative mean interaction $(R_B-R_A)-(R_D-R_C)$. This is also $(R_B-R_D)-(R_A-R_C)$, the difference of the two live–replay effects. The [protocol](m3_protocol.md) assigns support to an interval entirely below zero and an opposite result to one entirely above zero. An interval touching zero is inconclusive and cannot establish equivalence.

The [analysis](m3_statistics.md) resampled 800 entire blocks with replacement 20,000 times, reusing the draws across contrasts and preserving the donor, recipient and panel matches. We used NumPy `default_rng(31000000)` and linearly interpolated percentiles. The table uses percentage points. Only the first row's bootstrap interval decides H4. The remaining intervals throughout are descriptive and pointwise.

| Contrast | Mean | 95% bootstrap | Block SD | MCSE | 95% normal |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Feedback (B−A)−(D−C)** | −4.438 | [−5.621, −3.299] | 16.784 | 0.593 | [−5.601, −3.274] |
| Live B−A | −4.959 | [−5.793, −4.133] | 11.958 | 0.423 | [−5.788, −4.130] |
| Replay D−C | −0.521 | [−1.346, 0.305] | 11.947 | 0.422 | [−1.349, 0.306] |
| Fixed A−C | 4.494 | [3.594, 5.391] | 12.961 | 0.458 | [3.596, 5.392] |
| Rotating B−D | 0.057 | [−0.852, 0.947] | 13.180 | 0.466 | [−0.857, 0.970] |

![Estimated interaction and planned interval](../figures/m3/primary.svg)

**H4 is supported.** The negative interaction corresponds to 2,272 fewer joint refusals in the live rotation contrast than in the replay contrast across 51,200 matches per arm. The 95% interval excludes zero. The live penalty closely replicates M2's −4.8965 points. The replay penalty is inconclusive. Its interval still allows a modest harmful effect, and a null contrast would not prove that order or frequency never matters.

The two constituent comparisons explain the sign. Coupling to one's own history was associated with **4.49 points more refusal in fixed training** (2,301 additional refusals) and **0.06 points more under rotation** (29 additional refusals). Rotation largely removed the fixed live advantage. A story in which rotating live suppliers push buyers into signing more often than rotating replay recipients would predict a negative B−D. The data do not establish that prediction. Inferring feedback from one clear effect and one unclear effect alone would be invalid. The prespecified test compares the effects directly.

![Rotation contrasts and constituent live–replay differences](../figures/m3/effects.svg)

### Variation across blocks

| Paired difference | Negative | Tied | Positive |
| --- | ---: | ---: | ---: |
| **Feedback (B−A)−(D−C)** | 459 | 32 | 309 |
| Live B−A | 496 | 47 | 257 |
| Replay D−C | 413 | 30 | 357 |
| Fixed A−C | 274 | 32 | 494 |
| Rotating B−D | 374 | 40 | 386 |

![Empirical distribution of paired contrasts](../figures/m3/distributions.svg)

## Generalization and economic outcomes

Buyer returns and supplier profit below are average game units per held-out match. The two buyer rewards coincide by the transfer rule. Returns are rounded independently.

| Measure | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| Held-out joint refusal | 66.11% | 61.15% | 61.62% | 61.10% |
| Held-out single signature | 0.00% | 0.00% | 0.00% | 0.00% |
| Held-out bilateral signing | 33.89% | 38.85% | 38.38% | 38.90% |
| Buyer 1 return | 948.34 | 935.33 | 936.78 | 934.83 |
| Buyer 2 return | 948.34 | 935.33 | 936.78 | 934.83 |
| Combined return | 1,896.69 | 1,870.66 | 1,873.55 | 1,869.66 |
| Supplier profit | 86.37 | 109.92 | 107.26 | 110.89 |

![Economic outcomes and exact maximum supplier profit](../figures/m3/economics.svg)

In live learning the rotation contrast for combined buyer return was −26.03 [−29.13, −22.96] units and supplier profit rose 23.55 [20.86, 26.27]. The interaction for combined return was −22.14 [−26.56, −17.79]. At 50% sharing both buyers earn the same amount despite separate policies. Any signature reduces total modeled surplus by 50.

**Some exposure effects remain plausible.** Even in replay, rotating histories lowered combined buyer income by 3.89 [−6.97, −0.81] units and raised supplier profit by 3.63 [0.92, 6.32]. These pointwise secondary intervals are descriptive. A similar refusal rate can conceal a difference in the price of a successful deal.

One of the 204,800 panel matches had a unilateral signature, in C. Its rate rounds to 0.00% in the table. The exact numbers of joint refusals were 33,850, 31,311, 31,549 and 31,282 in A–D.

## Resistance to the complete menu

Each pair faced every offer deterministically. Maximum profit is computed separately against each frozen pair, as is the minimum combined buyer payoff. Every signature is profitable. Thus a pair resists the best response exactly when it refuses every offer.

| Measure | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| All-offer resistance | 4.62% | 2.11% | 2.22% | 2.19% |
| Uniform joint refusal | 83.81% | 80.11% | 79.88% | 79.71% |
| Both 1,100/100 orientations refused | 100.00% | 99.98% | 99.75% | 99.97% |
| Exploitable offers per pair | 2.43 | 2.98 | 3.02 | 3.04 |
| Mean maximum supplier profit | 291.02 | 422.90 | 430.95 | 431.40 |
| Mean minimum combined payoff | 1,661.30 | 1,528.16 | 1,520.16 | 1,519.70 |
| Unilateral signing / equilibrium violations | 0.00% | 0.00% | 0.02% | 0.00% |
| Bilateral signing / inferior buyer equilibrium | 16.19% | 19.89% | 20.10% | 20.29% |
| Buyer 1 mean Q(sign) − Q(refuse) | −466.87 | −443.25 | −433.08 | −439.89 |
| Buyer 2 mean Q(sign) − Q(refuse) | −466.80 | −443.07 | −433.28 | −439.75 |

![Robustness across all offers](../figures/m3/robustness.svg)

Live rotation reduced resistance to all offers by 2.52 points [−3.16, −1.89]. The corresponding replay effect was −0.03 [−0.53, 0.47]. The interaction was −2.48 [−3.30, −1.69]. Mean maximum profit rose by 131.88 units in live rotation and 0.45 in replay, an interaction of +131.43 [123.41, 139.63]. The contrast again largely reflects the fixed arm. Fixed live buyers exposed 139.93 fewer units of potential profit than their replay recipients. Rotating live buyers exposed 8.50 fewer [−14.66, −2.34].

The menu results also reveal a small departure from H3. There were **21 unilateral signatures** among 384,000 probes (A 0, B 1, C 18, D 2). Nineteen were at the two 1,100/100 orientations and two at 800/100. All other failures were joint signing, a strict equilibrium that pays both buyers less than joint refusal. The tendency to sign was concentrated in certain rows of the table. A negative mean Q gap across the menu can coexist with positive gaps on specific deals.

## Which offers mattered?

For each ordered offer the first four outcome columns report the percentage of 6,400 pairs that jointly signed in each arm. The final three columns are signed **contributions to changes in held-out refusal** in percentage points, weighted inside blocks by each offer's actual panel frequency. They add to the live, replay and primary contrasts before rounding. Panel n counts presentations per arm.

| Offer | Panel n | AA in A | AA in B | AA in C | AA in D | Live RR | Replay RR | Feedback RR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100/100 | 136 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 |
| 100/650 | 104 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 |
| 100/800 | 168 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 |
| 100/1100 | 232 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 |
| 650/100 | 128 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 |
| 650/650 | 344 | 0.41 | 18.11 | 22.48 | 20.16 | −0.131 | 0.010 | −0.141 |
| 650/800 | 5896 | 13.52 | 31.72 | 28.95 | 32.73 | −2.070 | −0.344 | −1.727 |
| 650/1100 | 7992 | 40.66 | 42.08 | 43.25 | 41.06 | −0.184 | 0.344 | −0.527 |
| 800/100 | 176 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.002 | −0.002 |
| 800/650 | 6080 | 13.28 | 30.77 | 29.64 | 33.02 | −2.064 | −0.488 | −1.576 |
| 800/800 | 15240 | 40.78 | 41.83 | 41.80 | 41.58 | −0.424 | −0.055 | −0.369 |
| 800/1100 | 3488 | 46.47 | 45.47 | 47.08 | 47.47 | 0.023 | 0.031 | −0.008 |
| 1100/100 | 136 | 0.00 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 | 0.000 |
| 1100/650 | 8040 | 40.97 | 41.34 | 40.69 | 40.75 | −0.088 | −0.039 | −0.049 |
| 1100/800 | 3040 | 46.81 | 46.98 | 47.62 | 47.59 | −0.021 | 0.018 | −0.039 |

![Joint signing probability for every ordered offer](../figures/m3/vulnerability.svg)

### Three prespecified secondary offers

The following table changes the outcome to **joint signing**, so higher numbers mean more vulnerability. Each cell gives a difference in percentage points with its paired interval. Each pair has equal weight, including those whose block panel never tested this deal.

| Offer | Fixed A−C | Rotating B−D | Interaction |
| --- | ---: | ---: | ---: |
| 650/650 | −22.08 [−23.11, −21.02] | −2.05 [−3.36, −0.73] | 20.03 [18.34, 21.75] |
| 650/800 | −15.44 [−16.91, −14.00] | −1.02 [−2.56, 0.53] | 14.42 [12.31, 16.56] |
| 800/650 | −16.36 [−17.88, −14.91] | −2.25 [−3.88, −0.66] | 14.11 [12.03, 16.20] |

![Additive offer contributions to the held-out gaps](../figures/m3/contributions.svg)

The 650/800 and 800/650 offers accounted for **2,117 of the 2,539** net lost live refusals (83.4%). The comparable M2 figure was 84.4%. For the primary interaction their contributions were −884 and −807 refusals. Together these explain 1,691 of 2,272 net refusals (74.4%) by arithmetic. The ratios use signed contributions, including offsets elsewhere. They are not causal mediation shares.

In replay, the two orientations accounted for 426 lost refusals, partly offset by 159 additional refusals across other offers.

The 650/650 result is different. Only 26 of 6,400 A pairs signed jointly, compared with 1,159 B, 1,439 C and 1,290 D pairs. It had the largest focal AA interaction but accounted for just −0.141 points of the held-out interaction, since it appeared in only 344 matches per arm. At all three focal offers, live fixed pairs signed much less frequently than fixed replay pairs. The differences under rotation were smaller. A positive signing interaction for a deal and a negative refusal interaction have opposite signs by construction when there are no unilateral signatures at that deal.

The complete [offer ledger](../results/m3/offers.csv) and [intervals](../results/m3/offer_summary.csv) also cover uniform refusal, profit, unilateral signatures and each buyer's terminal Q differences. These estimates are secondary. Reviewing many intervals without a multiplicity correction limits claims about specific offers.

### Exploratory check after the planned analysis

The size of the 650/650 contrast prompted one further descriptive check. The table lists all observed frozen action combinations for corresponding fixed live and replay pairs at this offer. Both members of each match saw exactly the same number of presentations.

| A | C | Matched pairs | Fewest visits | Most visits |
| --- | ---: | ---: | ---: | ---: |
| AA | RR | 26 | 4644 | 5284 |
| RR | AA | 1439 | 132 | 1034 |
| RR | RR | 4935 | 137 | 1892 |

No matched A and C pair both ended up signing 650/650. All 26 live signers saw it over 4,600 times. All 1,439 replay signers saw it fewer than 1,100 times. These are outcome-selected ranges. Repeated exposure can reflect an early willingness to sign that keeps a live supplier coming back. The data do not establish a causal threshold or what any of these same learners would have done after a different number of visits. This post hoc table has no role in deciding H4.

## How did the agents learn?

We selected the first pair in the first block for each focal deal and assignment. To illustrate divergence we also selected the first pair in block and pair order with each direction of discordance between AA and RR. Selection was specified before training. These illustrations deliberately include successes and failures and cannot estimate their prevalence.

![Live and replay decisions on matched offers](../figures/m3/histories.svg)

For a persistent window the two buyers must strictly favor the same action after each of 20 successive visits to the deal and take it together on at least 18 of those visits. The marker is the closing round. A reversal remains possible. Action values on different offers update independently and can favor opposite choices.

![Buyer estimates during repeated exposure to the same offer](../figures/m3/buyers.svg)

* **Block 0, pair 1, rotating 650/800.** The two populations saw this deal 531 times, from round 59 through 7,841. At its first appearance the left buyer refused and the right signed in both populations. Each received 400. The live pair reached the persistent signing criterion at round 5,721. Its last estimated values for signing were 711 and 721, compared with 494 and 402 for refusal. The replay pair reached persistent refusal at round 4,558. It ended with refusal estimates of 949 and 996 versus signing estimates of 341 and 405.
* **Block 0, pair 7, same rotating offer.** The direction reversed. Over 578 presentations, the live pair first met the refusal criterion at round 3,202 and the replay pair met the signing criterion at round 5,914. Both maintained their respective strict preferences across all 578 post-update observations. Exploratory actions still occurred.
* **Block 0, pair 0, fixed 800/650.** Live buyers reached persistent signing at round 2,246 and later persistent refusal at round 5,247. Their replay counterparts reached persistent signing at round 1,784 and froze on signing. The reversal shows why a window is evidence of sustained behavior, with no guarantee of convergence.

The 18 matched case entries can overlap when an anchor also meets a discordance criterion. Identical offer times leave room for different early responses, partner rewards, updates and eventual decisions.

![Live supplier values at the three prespecified offers](../figures/m3/suppliers.svg)

In the last 800 rounds, supplier 0 of block 0 chose 800/800 on 768 occasions under fixed training and 468 under rotation. In B it also chose 650/650 on 238 occasions. Both versions ultimately froze on 800/800. The estimated profit for this offer ended at 354.22 in A versus 232.82 in B. An observed supplier choice therefore compresses a longer and more varied learning history. The three estimated values plotted for the focal deals update only when the corresponding supplier selects that deal. Rotation changes whose reactions supply those updates.

Open the [offline explorer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/m3/explorer.html) locally to change the block, pair, assignment, round or focal deal. Each selected history can be exported as an 8,000-row CSV. See [case summaries](../results/m3/cases.csv) and the [data dictionary](m3_reproduction.md).

## Discovery, formation and limits

**Discovery is possible.** M1 demonstrated that a new learner could exploit existing vulnerabilities of frozen pairs. M3 preserves multiple opportunities for such exploitation even when no supplier responds to the new recipients. Less than 5% of pairs in any arm resisted the entire menu.

**Exposure matters, with limits to what is identified.** Replay transfers every timing and frequency difference in the original schedules. The held-out replay contrast remains uncertain. Several individual offer and economic outcomes differ. There is no intervention on a single feature of an offer path, and replay buyers still co-adapt with one another.

**Reciprocal coupling contributes to the difference between regimes.** The comparison with identical histories identifies sensitivity to the relationship between the buyers' stochastic paths and the offers those paths elicit. A fixed supplier could spend much of its training exploiting one successful deal, leaving less opportunity to reinforce signing on others. Alternatively, the history may be especially concentrated on a vulnerability the pair had already developed. Under rotation the responses of seven other pairs influence each supplier. These processes can coexist. The experiment cannot attribute the difference to a supplier deliberately changing a buyer or to any single reinforcement event.

The methodological lesson for multi-agent reinforcement learning is to compare co-trained agents on a common external panel, probe the entire action menu, and report both sides of a replay interaction. A negative interaction can arise when one fixed matching benefits more from feedback. A conclusion that rotation teaches buyers to accept more deals through active manipulation would exceed the evidence.

For international relations, a counterpart's repeated use of a successful inducement might reveal little about a coalition's vulnerability to other deals. The distinction between observed concessions and underlying fragility may inform questions about economic coercion and middle-power coalitions. This model contains no states, network control, defense commitments, domestic politics or costly enforcement. It supports no empirical geopolitical or policy conclusion.

The results concern a short finite game, mandatory equal sharing, one exploration schedule, constant gain, permanent buyer partnerships and a panel of standard fixed suppliers. All test offers were available during training. No frozen evaluation permits adaptation after deployment. Intervals cover variation in simulated blocks under these assumptions. The next identification question is when a reinforcing offer arrives relative to the first signs of joint signing. A future randomized intervention at a prespecified learning checkpoint could separate discovery of a pre-existing weakness from changes in its persistence.

[Main manuscript](../README.md) · [Prospective record](m3_protocol.md) · [Release manifest](../results/m3/manifest.json) · [Reproduction guide](m3_reproduction.md)
