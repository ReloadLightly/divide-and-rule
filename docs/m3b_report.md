# When repeated offers help buyers refuse

**M3b · A controlled test of vulnerability reversal in independent multi-agent learning**

Two buyers who both prefer to sign can get stuck in an agreement that leaves each worse off. What happens if they face the same tempting offer more often? We restored their exact learned values after 1,000 markets and trained the same buyers under three offer schedules. Adding 140 early presentations increased the probability of ending with both buyers preferring refusal from **12.95% to 39.15%**. Moving those additional presentations later produced only **14.79%** refusal. Most initially vulnerable cases still favored signing even after early repetition.

[Protocol at publication](https://github.com/ReloadLightly/divide-and-rule/tree/d80e66cc1a39402236b4c979e3ce36cb1b1d7870) · [Statistical specification](m3b_statistics.md) · [Independent audit](../scripts/check_m3b.py) · [Estimates](../results/m3b/summary.csv) · [Offline explorer](../results/m3b/explorer.html) · [Reproduction](m3b_reproduction.md)

![The primary result and the two timing contrasts with paired block intervals](../figures/m3b/primary.svg)

## Why intervene on exposure?

In the [foundational experiment](../README.md#foundational-study), a supplier trained after buyers had frozen could still find a profitable offer whenever one existed. Discovery alone can sustain exploitation. In [M2](h3_report.md), training with rotating suppliers reduced cooperation against unfamiliar suppliers. [M3](m3_report.md) recorded the exact offers and gave them to independent buyers. The fixed-to-rotating penalty in held-out refusal was 4.44 percentage points larger in live learning than under replay. The largest difference was a benefit associated with fixed live learning.

We [reconstructed M3 retrospectively](m3_retrospective.md) before the new study. The two orientations of 650/800 had accounted for 83.4% of the live generalization penalty. For those offers we counted changes from both buyers strictly favoring signing (AA) at round 1,000 to both strictly favoring refusal (RR) at 8,000.

| M3 learning history | Initially AA | Later RR | Fraction |
|---|---:|---:|---:|
| Fixed live | 4,228 | 2,522 | 59.65% |
| Rotating live | 4,542 | 586 | 12.90% |
| Fixed replay | 4,427 | 739 | 16.69% |
| Rotating replay | 4,668 | 503 | 10.78% |

In fixed live training, none of 8,471 initially RR observations ended AA. Late in training, suppliers disproportionately returned to profitable deals. Among initially AA fixed live cases, those that ended AA saw a median 588.5 presentations during rounds 3,001–4,000. Those ending RR saw only 32. If buyers stop signing, their supplier has a reason to try something else. The association is consistent with suppliers responding to buyers. Treating it as evidence that repetition entrenches signing would reverse a possible direction of causation.

![Historical joint preferences and the complete transition matrices](../figures/m3b/transitions.svg)

![M3 vulnerability at five reconstructed checkpoints](../figures/m3b/evolution.svg)

### The mechanism

The exclusion externality comes from the [Landeo–Spier game](https://doi.org/10.1257/aer.99.5.1850). Mandatory sharing, the learning agents and the training interventions are computational extensions. In the [half-sharing game](game_theory.md) joint refusal preserves 1,000 for each buyer. A single signature eliminates that outside option for both, and accepted payments are split equally. At 650/800, joint signing pays each buyer 725 and leaves 500 for the supplier. Joint signing and joint refusal are both strict equilibria. When the partner signs, refusing alone pays just 325 or 400. Aligning economic interests leaves a coordination problem.

Independent learners keep separate estimates of the return from signing and refusing at every ordered offer. They act simultaneously and update only the chosen action using $Q\gets Q+0.08(r-Q)$. Exploration allows a chance joint refusal to raise two estimates at once. A lone signer's disappointing reward can also lower the value assigned to signing. The paired estimates then affect what the other learner will experience next. Repeated successes can reinforce signing as well.

Independent learning in coordination games makes sensitivity to exploration plausible [as Claus and Boutilier showed](https://cdn.aaai.org/AAAI/1998/AAAI98-106.pdf). The order intervention connects to [curriculum learning](https://icml.cc/2009/papers/119.pdf), although these tables have no transfer across offers. Unlike [opponent-learning awareness](https://arxiv.org/abs/1709.04326), the live supplier here estimates only its own profit. The [theory and literature review](m3b_theory.md) derives the margin update, distinguishes offer and calendar time, and gives a constructive counterexample to order invariance with declining exploration.

## Design and identification

We published the [prospective Git protocol](https://github.com/ReloadLightly/divide-and-rule/tree/m3b-protocol-v1) and verified its target before generating 800 new independent blocks. We published and verified the [raw training seal](https://github.com/ReloadLightly/divide-and-rule/commit/d0339a062cc01e84b773402af1b4174dfa7e1898) before calculating the primary estimate. This project-controlled public record carries no external registration. Forty disjoint development blocks projected a 95% half-width of about 1.41 points.

![Identical initial values, matched windows and continuation](../figures/m3b/design.svg)

Each block contains eight permanent pairs. Each pair first learns with one adaptive supplier. We save all values, clocks and random-stream positions just after round 1,000. Classify each focal orientation separately by both buyers' strict value preferences. Keep ties separate. Continue the live trio unchanged for a descriptive reference.

For each orientation, separately restore the same two buyer tables into matched schedules. The recipient buyers learn from their own new decisions. An independent live trio supplies the background offers. Two shuffled intervention windows set exact exposure. The rest of each schedule follows that donor at the original times. No response in any branch can change its subsequent offers.

| Schedule | Rounds 1,001–2,000 | Rounds 3,001–4,000 |
|---|---:|---:|
| Control C | 40 | 40 |
| Early E | 180 | 40 |
| Late L | 40 | 180 |

The [dose check](m3_retrospective.md) placed 180 close to the historical early fixed median of 182. Forty was unusual early and common late. The same 140 nonfocal replacements are available for substitution in both windows. E and L therefore match on the entire 15-offer count vector. Between windows, eligible observations saw a median 40 focal presentations. In the shared final 4,000 rounds the median was 63, interquartile range 47–141 and range 27–3,430. The long upper tail raised the mean to 446. These [descriptive counts](../results/m3b/background.csv) verify continued opportunities to change preference after treatment.

For each buyer, offer and visit number since the fork, share the same random inputs across matched branches. Separate streams govern exploration, action draws and ties. The standard exploration probability declines from 0.60 toward 0.02 with all decisions. The only way calendar time enters a focal update given its visit index is through this probability. Under constant exploration, induction on each offer's visits gives identical actions, rewards and updates at each common visit number. Equal complete counts then imply exact terminal equality. High exploration and constant exploration apply only after the shared prefix.

The [budget](../results/m3b/primary.json) totals **960 million markets**. Live recipients, independent donors and independent evaluation trios contributed 51.2 million each. The two orientations × three schedules × three exploration conditions contributed 806.4 million further markets. Each continuation represents 8,000 decisions per buyer including its shared prefix. We froze 121,600 buyer-pair policy records and evaluated them in 972,800 held-out matches and 1,824,000 full-menu probes. All eight suppliers in each block's test panel were retained, including identical choices.

### What the comparison identifies

The intervention changes the number and timing of presentations of a particular offer after fixed live learning. Buyers never see each other's simultaneous actions before deciding. The focal row depends only on its own prior visits, its matched random draws and the global exploration clock. This isolates the effect of changing focal exposure for that row. For whole-policy outcomes, the displaced offers also matter. All branches preserve the same decision budget. These are paired potential outcomes in this simulator, conditional on its checkpoint distribution, exogenous schedules and continuation law.

The sole confirmatory comparison uses **the same initially AA observations** under E and C. Sum paired strict RR differences across observations and divide by the total eligible count. Resample 800 whole blocks with replacement 20,000 times, recomputing both sums. This keeps paired buyers, both orientations, branches and common panel together. Two blocks had no eligible observations and stayed in the sampling frame. No resample had an empty primary denominator. Intervals below are two-sided 95% percentile intervals. All secondary intervals are pointwise and unadjusted for multiplicity.

## Results

| Initially AA at round 1,000 | Strict RR at 8,000 | Rate [95% interval] | Difference from C, points |
|---|---:|---:|---:|
| C | 570 / 4,401 | 12.95% [11.99, 13.93] | — |
| E | 1,723 / 4,401 | 39.15% [37.71, 40.56] | **+26.20 [24.86, 27.54]** |
| L | 651 / 4,401 | 14.79% [13.77, 15.84] | +1.84 [1.45, 2.26] |

**H5 received support.** The numerator was 1,153 additional RR endpoints on net. The block influence SD was 19.37 points and Monte Carlo SE 0.685 points. The diagnostic normal interval was [24.86, 27.54] points. By orientation the early effect was +26.30 [24.47, 28.13] for 650/800 (2,190 eligible) and +26.10 [24.24, 27.95] for 800/650 (2,211). The same two buyers can contribute both orientations. Their dependence is retained in the [block ledger](../results/m3b/primary_blocks.csv).

**Timing mattered at equal total exposure.** E exceeded L by **24.36 points [23.00, 25.72]**. Within the untouched live reference, 2,602 of the 4,401 cases (59.12%) ended RR. Live offers respond to sales, and live buyers continue on their original random streams. Its higher rate cannot be attributed to a single exposure contrast.

![Exposure and RR as a function of training round](../figures/m3b/timing.svg)

### Persistence, reversal and creation

Among eligible observations the terminal alternatives were entirely AA and RR under standard exploration. AA persisted in 87.05% under C, 60.85% under E and 85.21% under L. A [post-seal cross-tabulation](../results/m3b/paired_endpoints.csv) shows 1,162 cases with AA under C and RR under E. Nine went the other way. The paired average need not describe any particular buyer pair. These discordance counts depend on the specified coupling of random draws.

The fraction preferring RR at round 2,000 was 32.20% under E and 4.52% under C and L. At round 3,000 it was 38.06% versus 11.66%. By round 4,000, E and L had the same offer counts and the RR rates were 38.95% versus 14.59%. The common final 4,000 rounds preserved most of the difference. See the [complete trajectories](../results/m3b/trajectories.csv).

We defined sustained refusal by 20 consecutive focal visits with post-update strict RR, timed at the closing visit. In standard C, E and L the shares reaching that criterion matched terminal RR rates among initially AA observations. None returned to strict AA after reaching it on the standard schedules. Under high exploration with early repetition, five of 4,401 eligible observations did return to strict AA after meeting the criterion. Mean time from the checkpoint, assigning 7,000 rounds when the event never occurred, fell from 6,297 under C to 4,593 under E, a difference of −1,704 rounds [−1,784, −1,624]. This measure combines attainment and speed. The intervention itself supplies more early opportunities to meet the visit threshold.

All 8,285 initially RR cases ended RR under each standard schedule. There was a single RR-to-AA change under high-exploration control. No endpoint count of zero establishes impossibility. Of 59 initial AR cases, 44, 49 and 44 ended RR under C, E and L. For the 55 RA cases the counts were 39, 44 and 40. There were no checkpoint ties, so tie-conditional estimates are undefined. [Transition matrices](../results/m3b/transitions.csv) retain every category and empty stratum.

![Persistence, creation and the sustained refusal criterion](../figures/m3b/reversals.svg)

### What changed in the tables?

Among initially AA observations, mean terminal sign-minus-refuse margins were +150.63 and +151.19 for the two buyers under C. Under E they fell to −60.57 and −61.19. The respective paired changes were −211.20 [−221.66, −200.75] and −212.38 [−222.90, −201.89]. The mean can favor refusal even when a majority still prefer signing because the magnitudes differ.

At 650/800 in block 0, pair 4, the buyers reached the checkpoint with their signing values above their refusal values by about 165 and 304. In E they refused together in round 1,658, after which only the first preferred refusal. In round 1,659 the second buyer signed alone. Each earned 400. The second buyer's signing estimate fell from 636.54 to 617.61, just below its refusal estimate of 619.12. **Both now favored refusal after a market in which someone signed.** The preference broke on the next focal visit. The first sustained run closed at round 1,864. The matched C and L branches ended AA.

At the same offer in block 40, pair 0, control reached sustained RR at round 2,830 and early repetition ended AA. These cases follow the [prospective selection rule](m3b_protocol.md#precision-and-illustrations). Explore the [visit records](../results/m3b/case_visits.csv.gz) or use the [offline viewer](../results/m3b/explorer.html) to inspect any pair. An action during exploration and the current preferred action answer different questions.

![Both buyers' Q values on contrasting matched histories](../figures/m3b/trajectories.svg)

### Dependence on exploration

| Post-checkpoint exploration | Control RR | Early RR | Late RR | E minus C, points [95% interval] | E minus L, points [95% interval] |
|---|---:|---:|---:|---:|---:|
| Standard decline | 12.95% | 39.15% | 14.79% | +26.20 [24.86, 27.54] | +24.36 [23.00, 25.72] |
| High decline | 86.41% | 99.89% | 94.86% | +13.47 [12.50, 14.45] | +5.02 [4.38, 5.69] |
| Constant 0.27375 | 0.50% | 0.57% | 0.57% | +0.07 [0.00, 0.16] | 0 exactly |

High exploration reduced the early effect by 12.72 points [10.94, 14.53] and the timing contrast by 19.34 points [17.73, 20.94]. This sensitivity condition jumps to a higher exploration rate after a standard prefix. It leaves little room to improve on high-exploration control. The low constant level also changes the initial post-checkpoint rate. Comparing these levels alone cannot isolate schedule shape.

All **12,800 constant-exploration early/late comparisons** matched across the complete terminal tables and frozen decisions. The exact equality is a consequence of the update rule and paired inputs. It is an implementation check. It does not imply that a different model will be insensitive to order.

![Pathwise invariance under constant exploration](../figures/m3b/invariance.svg)

### How far does the improvement generalize?

The next table uses **all 12,800 pair-orientation cases**, including those already refusing. Each branch changes exposure to one orientation. The held-out panel tests a distribution of suppliers. The best response tests what a supplier with perfect knowledge of each frozen policy could extract.

| Outcome | C | E | L | E minus C [95% interval] |
|---|---:|---:|---:|---:|
| Held-out refusal | 62.09% | 63.06% | 62.16% | +0.97 points [0.86, 1.09] |
| Uniform refusal | 81.07% | 81.57% | 81.10% | +0.50 points [0.46, 0.54] |
| Refuse all 15 | 2.30% | 2.55% | 2.30% | +0.25 points [0.13, 0.37] |
| Exploitable offers | 2.839 | 2.764 | 2.835 | −0.075 [−0.081, −0.069] |
| Buyers combined, held out | 1,873.07 | 1,878.59 | 1,873.45 | +5.53 [4.96, 6.12] |
| Supplier, held out | 107.98 | 102.94 | 107.63 | −5.04 [−5.58, −4.53] |
| Maximum supplier profit | 388.45 | 375.17 | 387.71 | −13.28 [−14.70, −11.84] |

Equal sharing makes each buyer's return half the combined value. Among the initially AA subgroup alone, the early gain in held-out refusal was +3.10 points [2.82, 3.40]. The corresponding change in maximum supplier profit was −45.42 [−48.97, −41.93] in payoff units. Many panel members can choose other deals, and a best responder can exploit any remaining weakness. Removing one vulnerability rarely made a coalition immune.

![Held-out refusal, buyer welfare and supplier profit](../figures/m3b/welfare.svg)

## What the sequence of studies establishes

![Four experiments with different comparisons and target populations](../figures/m3b/synthesis.svg)

* **Discovery is sufficient for familiar exploitation in M1.** A newly trained supplier can find a pre-existing weakness against frozen buyers.
* **Opponent assignment affects generalization in M2.** A diverse set of supplier identities can produce less diverse final policies. With standard exploration, rotation hurt unfamiliar-supplier performance despite weakening specialization.
* **Reciprocal learning matters in M3.** Matching a buyer's learning to the history it helped generate changed the relative effect of rotation. The retrospective transition counts suggest a particular place to look.
* **Early exposure can reverse an existing vulnerability in M3b.** Under these intervention schedules, repeated offers during higher exploration gave buyers more chances to change the equilibrium they preferred. Equal-count timing effects follow through the global exploration clock. The fixed-live advantage in M3 is consistent with this pathway. M3b did not randomize rotation or restore all aspects of live feedback, so it cannot estimate how much of M3 this pathway explains.

The strongest conclusion concerns this simulator's repeated decisions. Every offer was available during training. The learners have independent, offer-specific values, permanent partnerships and no memory beyond those values and the exploration clock. Sharing is perfectly enforceable. No supplier models future learning or chooses to educate its opponents. The exogenous treatment repeats an offer, while actual exploitation requires a signature. The study does not identify the effect of forcing a sale, and intervals quantify simulation uncertainty under the specified design.

For political science the analogy is a coalition repeatedly facing inducements that could destroy a shared outside option. Resistance at one negotiation and resilience to a different menu are separate questions. Real coalitions can communicate, make commitments, face enforcement costs and experience changing stakes. Neither the learning schedules nor the simulated payoffs measure states' responses to coercion. The next useful experiment would compare costless communication with enforceable joint commitments while matching exposure and keeping the held-out and full-menu tests separate.

## Evidence and reproducibility

The [numerical source manifest](../configs/m3b-lock.json), [training seal](../results/m3b/training-lock.json), [primary result](../results/m3b/primary.json), [individual outcomes](../results/m3b/outcomes.csv.gz) and [figure exports](../figures/m3b/) support independent inspection. The [reproduction guide](m3b_reproduction.md) covers clean execution, recovery and the independent Python and offline JavaScript checks. The descriptive donor support and concordance tables were added after sealing. They do not enter the locked endpoint.
