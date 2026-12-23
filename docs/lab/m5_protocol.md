# M5 · When is it useful to let the supplier learn from you?

Version 1. [Common prospective methods](method.md) · [Allocation](../../configs/lab/m5.json) · [Development record](../../configs/lab/m5.pilot.csv) · [Training](../../lab/m5.js) · [Estimands](../../lab/m5.py) · [Independent simulator](../../lab/check_m5.py)

## Scientific choice after M4

The M4 [report](m4_report.md) and [audit](../../results/lab/m4/audit.json) are complete. Crediting an early joint sale decreased terminal joint signing by 20.425 points at the two selected asymmetric offers but improved refusal against unfamiliar suppliers by only 2.35. The supplier offered the focal deal more often early and less often overall. Shifting visits earlier with matched total counts could even harm panel performance after initial refusal. M4 begins when profits face no established competitor and deliberately excludes most first transactions. The largest open issue is whether a supplier's feedback reaches a particular pair at a useful time under natural, menu-wide competition.

The [M3 retrospective](../m3_retrospective.md) found that the mixed-offer AA share in live fixed training fell from 33.03% to 13.42% between rounds 1,000 and 4,000. Much smaller declines occurred under rotation and replay. This timing is observational. M4 shows why later counts can be misleading. The matching argument below lets us manipulate which buyers shape the entire menu without assuming that all early sampling is beneficial.

| Candidate | Expected information, relation to previous results and feasibility |
|---|---|
| Switch the source of the supplier's feedback | Directly tests early sorting against feedback during correction. Simulating both sides keeps every treatment's complementary history exactly balanced. Distinct from cutting paths after an endogenous donor history as in M3. Requires coordinated population simulation but no additional information or model fitting. Selected. |
| Insert another isolated successful sale when the supplier already has competitors | Strong local identification conditional on the prefix. Addresses transport of the M4 shock but cannot establish which periods produce the whole-menu penalty. Cheap, narrow follow-up. |
| Give buyers forgone payoffs for the action they skipped | The [experience restriction](experience.md) suggests this could matter. Informative for intervention design but changes the learner, its effective gain and information together. Hard to attribute any change to the existing supplier mechanism. Similarly cheap. |
| Learn a long-horizon policy that anticipates buyer adaptation | Important for adverse selection by a sophisticated principal. Existing opponent-shaping methods target such objectives. More optimization uncertainty, weaker isolation of the current finding, higher cost and less transparent replication. |

The [literature](literature.md#m5--switching-whose-profit-counts) motivates distinguishing carryover from anticipation. No finite memory, stationarity, reset at switches or sequence of independent periods is assumed. This is an application of coupled potential outcomes with a switch in routing. No priority claim for switch experiments or population training.

## Intervention

Use 2,000 independent blocks. Each has two cohorts of eight buyer pairs and eight suppliers. Match lane $i$ in the first cohort to lane $i$ in the second, $i=0,\ldots,7$. Pairs keep their two members and separate learning tables. Train **all eight routes** for each assignment regime from the identical population, cloning at epoch boundaries. Everyone starts at zero. No focal offer or decision is forced. All 15 offers, unilateral purchases, ties and failed sales are included.

At every decision, each supplier makes one ordinary offer. Both pairs at its assigned lane see it. Each plays a complete market with its own two buyers and each buyer receives its ordinary realized reward. Only one pair generates the profit that updates the supplier. The other is an independent replay recipient at that moment. There is no sum of payoffs across two simultaneous transactions. Each supplier makes 8,000 decisions and receives 8,000 updates in every branch. The buyers observe neither routing nor one another across cohorts. There is no reset when the credited cohort changes. Tapes for both buyers, values, counts and the supplier's memory all continue.

A three-bit mask $m$ in a recipient's coordinates gives the epochs when **its cohort** supplies the profit (1) versus the other cohort (0). The two cohorts always have complementary masks. We apply each schedule globally, including across lanes, because a rotating supplier can transmit changes from one lane to another. Pair slots 0–7 are the first cohort and 8–15 the second. For every mask on the first, also run its complement. Thus every physical pair receives every route. There is no randomized subset of arms. Randomization is over independent initial draw tapes and the assignment schedule. All treatment paths and eligibility are determined before seeing any outcomes.

* F uses supplier $i$ at lane $i$ throughout.
* R uses a balanced, shuffled cyclic assignment. For each successive group of eight rounds independently shuffle positions, labels and shifts. With shift $s$ use supplier $\mathrm{label}[(\mathrm{position}[i]+s)\bmod 8]$. Each round is a bijection and every lane meets every supplier once per group. This has M3's assignment law. Fisher–Yates using random uniforms replaces Python sample for this new allocation. Use the same rotating assignments in all R branches.

In rounds 1–1,552 the first bit selects the cohort, in 1,553–5,552 the second, and in 5,553–8,000 the third. All switches coincide with completed rotation cycles. Neither plans for future assignments nor future profits enter decisions.

## Why these epoch boundaries?

Under strict AA the probability of exploring into joint refusal at decision $t$ is $h_t=(\epsilon_t/2)^2$. A joint refusal experience is necessary for strict RR somewhere along a history. It can later be followed by further AA. Thus $h_t$ is a **reference opportunity**, not the unconditional switching probability. For start offset $a$ in positive multiples of eight below 4,000, choose the one minimizing

$$
 \left|\sum_{t=a}^{a+3999}h_t \big/ \sum_{t=0}^{7999} h_t - 1/2 \right|.
$$

This gives $a=1552$. The sums for the three epochs are 115.1381, 124.3257 and 8.8478. The middle half contains 50.0684% of this mass and exactly half of all supplier decisions. This gives a stronger comparison than placing all high-exploration opportunities in the first arm. It does not match the two calendars pointwise, single-agent exploration mass (685.03 versus 555.11), realized opportunities at a particular offer or preceding learned states. Those are potential mechanisms. The middle is consecutive and the outside is interrupted.

## Identification and competing predictions

For fixed assignment type $g$ and block, averaging a statistic of **offer histories alone** over pairs with route $m$ gives exactly the same result as averaging it for $\bar m$, its bitwise complement. Pair every first-cohort path with its lane mate in the same simulation, then do the same for the reversed roles. The full sequence is identical for each such match. This also holds for the supplier identity sequence. An independently drawn spectator with a common tape would have the same outcome in either labeling. A difference between recipients on complementary routes must involve how those offers are joined to their own learning. The seller can change offers in response to buyers. We have balanced the distribution of histories across labels, without fixing a single buyer's entire offer sequence across treatments.

For 111 the other cohort has no effect on training, so the linked population has the ordinary M3 live law. For 000, conditional on the linked histories, the learners have independent inputs as in M3 replay. The contrast of those endpoints therefore repeats M3's feedback interaction with a reversed sign and different coupling. No state pooling is introduced. In particular, using the same recipient tape on every route preserves marginal decision probabilities because new draws are indexed by visit, supplier turn and purpose. Shuffling roles of two independent populations limits Monte Carlo variation. Individual path switches are coupling dependent.

Let $Y_{g,m}$ be the block mean of frozen joint refusal on the eight independent test offers over all 16 recipients, and $D_m=Y_{F,m}-Y_{R,m}$. Positive means a fixed advantage. The sole primary estimand is

$$
 \theta_5=\mathbb E[D_{010}-D_{101}].
$$

For any realized block, assign a contribution to the middle link by averaging $D_{010}-D_{000}$ and $D_{111}-D_{101}$, and to the outside link by averaging $D_{101}-D_{000}$ and $D_{111}-D_{010}$. These sum to $D_{111}-D_{000}$ and differ by the primary contrast. This two-order accounting shares any interaction equally. It is an algebraic convention. Interpret the ordered contrasts directly where they differ. Avoid dividing by a noisy total.

* **H7, correction during the middle.** Feedback from the recipient during the middle should increase the fixed advantage more than the outer periods combined. Predict $\theta_5>0$. In particular, among routes with an identical first epoch, linking the middle should move visits toward offers the pair previously preferred to sign and increase transitions from AA to RR. Check the older asymmetric rows separately.
* **Early selection or latest targeting.** Persistent sorting or a strong role for the last supplier state favors 101. Distinguish via 100 versus 000 and 001 versus 000, and via their counterparts when the other periods are already linked. A late shift in targeting without a policy effect is possible.
* **Continuity.** If the seller needs sustained information, the middle in isolation may be ineffective while adding it to the outside helps. The descriptive interaction is $D_{111}-D_{101}-D_{010}+D_{000}$. Interrupting information is then consequential even at matched total duration.
* **Marginal exposure or total opportunity alone.** If all effects are caused by different offer distributions alone, complementary masks have equal expected outcomes. If the relevant quantity is only the available time or aggregate joint exploration opportunity, expect a small 010 versus 101 contrast. A large shared gain of both over 000 could coexist with a zero primary contrast.

A primary interval strictly below zero contradicts H7. One spanning zero is inconclusive. Judge substantive size against **0.5 percentage point**, approximately one ninth of the earlier M3 interaction. A signed estimate can be precisely measured and still be small. Do not interpret a positive difference as a share of a positive fixed advantage without checking the endpoint levels. Other mechanisms are descriptive tests and may coexist.

## Measurement and scale

[Common inference](method.md) applies with base 500,000,000, development base 600,000,000 and bootstrap seed 590,000,000. For block $b$ reserve 8,192 slots as before. Buyers use pair slots 0–15, with their first visit at index zero. Suppliers use slots 16–23, offsets 60–75 by turn, including the freeze turn. Slot 16 offset 80 drives the three permutations per rotation cycle. Independent evaluation uses slots 24–31 and the historical sequential learner. There is no learning or selection at evaluation. The two orders 650/800 and 800/650 are used for illustration and prior-study diagnostics. They never affect assignment. Episodes are 8,000 markets per agent.

For each F, R and F minus R level and the 13 contrasts in the endpoint builder, report panel and uniform refusal, all-offer resistance, worst profit, panel profit, mean profit and realized RR during training for the recipient's own hypothetical market, joint AA at 650/650, and panel contributions of the two mixed rows, 650/650 and the remaining menu. For each epoch end measure strict AA and RR fractions over the menu, and AA over the mixed rows. In epochs two and three, measure the fraction of visits to rows in strict AA at the preceding boundary, the fraction of all 15 rows going from AA to RR and the reverse, and AA to RR per two mixed rows. Transitions always use **all** assigned rows, including zeros. The status at an earlier boundary is itself affected by earlier treatments. Compare response to a new link conditional on identical assigned prefixes, with no exclusion based on the realized response. Practice and transition effects are joint diagnostics, never estimates of a mediated fraction.

Use 20,000 whole-block resamples as specified. All paired contrasts have denominator 16 in each block. All 2,000 blocks enter, including those with no discordance. Ties count toward neither strict outcome. A degenerate interval cannot rule out rare changes. A failure of exact controls is grounds to investigate implementation, never to remove a block. The family, effect direction and decision rule are unchanged. Independent verification repeats all eight routes from zero without reusing prefix tables.

The unblinded 64-block pilot gave +0.549 points and an SD of 3.020 for the proposed primary. It also suggested appreciable late targeting with very little change in panel refusal. The hypothesis and boundaries follow from M4, the M3 retrospective and the analytical clock. With 2,000 blocks the projected primary half-width is 0.162 points, just under 0.20 even if SD is 20% larger. The pilot took 11.5 seconds for training on three workers. Allow roughly 6–12 minutes for production, additional time for archiving and inference and about 40–90 minutes for scalar verification (one development block took 4.8 seconds). There are 4.224 billion logical buyer-pair markets including panels, 4,096,000 panel matches and 7,680,000 full-menu probes. Prefix reuse gives $2(1552)+4(4000)+8(2448)=38688$ actual training rounds per assignment per block over the tree, for **2,604,032,000** newly simulated pair markets including panels. Two markets share one supplier decision in training.

[Tests](../../tests/test_lab_m5.py) include exact equality for cloned cohort draws, noninterference by uncredited buyers, a constructed two-round response, a check of the clock optimum, branch reversal, altered future records, panel perturbation, independent replay and interrupted multi-worker recovery. Check every offer history hash for equality between linked partners. Compare all archived actions via digests, preferences, counts and profit summaries by epoch, terminal value digests and frozen policies. Publish the seal before evaluation. No production data enter design.
