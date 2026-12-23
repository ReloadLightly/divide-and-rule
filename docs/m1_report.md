# Foundational study

![Joint rejection against six supplier policies at required 50% sharing, with whole-group intervals](../figures/opponents.svg)

[Foundational results](../results/summary.csv) · [Download the original offline explorer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/explorer.html) · [Reproduction guide](reproduction.md)

We recorded the [analysis protocol](protocol.md) in [commit 096732b](https://github.com/ReloadLightly/divide-and-rule/commit/096732b) after replaying the historical baseline and before fresh training. This prospective specification was informed by the baseline. It was not externally preregistered.

## What each agent learns

Each buyer separately estimates the value of signing and refusing for every public pact state and ordered offer. In voluntary conditions, each also learns two values for opting in or out before seeing any offer. The supplier learns profits for 15 offers per pact state. No policy receives an identity, previous market history, another agent's values, a team reward or a cooperation bonus.

Every table starts at zero. In episode $t=0,\ldots,T-1$, each decision explores uniformly with probability $\epsilon_t=0.02+0.58(1-t/T)$ and otherwise selects a maximum, breaking ties randomly. Each visited entry moves 8% of the way toward that agent's own final payoff. This is constant-step tabular Monte Carlo control. For the Q-learning comparator the preliminary vote instead targets the maximum of the buyer's two next-state values before their update, with discount one. Supplier and acceptance choices are terminal for their respective policies, so their Q and Monte Carlo targets coincide.

| Study | Independent trios per condition | Conditions | Episodes per trio | Training markets |
|---|---:|---:|---:|---:|
| Python replay, Mulberry32 seeds 1–300 | 300 | 22 | 8,000 | 52,800,000 |
| Fresh replication, Python MT19937 seeds 100001–100300 | 300 | 22 | 8,000 | 52,800,000 |
| Sensitivity and Q-learning | 300 | 7 | 2,000–32,000 | 22,200,000 |
| Fresh suppliers with frozen buyers | 300 suppliers | 1 | 8,000 | 2,400,000 |

Both full studies cross the two agreement regimes with 0% through 50% in five-point increments. Each setting starts afresh and reuses its cohort's seed indices. The independent replication changes randomness and retains the Python implementation. Sensitivity runs reuse replication indices. The [configuration](../configs/study.json) fixes all budgets.

## Evaluation and uncertainty

We freeze one greedy action per state, resolving ties once. Each buyer pair keeps its original partnership and votes. We evaluate every offer, both split orientations, the original supplier and all 299 visitors from the same condition. Each visitor sees the **host's** agreement flag. An analytical supplier selects the offer maximizing profit against that pair's frozen actions. Every signature is profitable on this menu, so refusing that best response is equivalent to resisting every offer.

A statistical unit is one independently trained trio. **89,700 visiting matches reuse just 300 trios.** We bootstrap 4,000 samples of whole trios, rebuilding the cross-play comparison on both axes and pairing seed indices across conditions. The two primary effects use 97.5% percentile intervals for a family error target of 5%. Other intervals are descriptive 95% intervals. [Estimation details and caveats](reproduction.md#estimation) include Wilson intervals for boundary proportions.

## Did the original finding survive?

Yes. The Node replay matched the archived [JSON](../results/baseline.json) and [SVG](../results/rejection.svg) byte for byte. Python matched every historical aggregate, including offer-specific counts. The fresh experiment reproduced the scale and direction of the gap.

| Required 50% sharing | Historical rejection | Fresh rejection | Fresh count |
|---|---:|---:|---:|
| 1,100/100 in both orders | 100.00% | 100.00% | 600 / 600 |
| All offers weighted equally | 83.93% | 83.53% | 3,759 / 4,500 |
| Every visiting supplier | 66.64% | 65.09% | 58,390 / 89,700 |
| Original supplier | 4.67% | 4.00% | 12 / 300 |
| Resistant to every offer | 4.67% | 4.00% | 12 / 300 |

**H2.** The fresh visitor advantage in joint rejection was **61.09 percentage points** (97.5% interval 57.94–63.58). Each supplier appears equally often among visitors under this required institution. Swapping changes the match between a supplier's chosen deal and a pair's responses while preserving the marginal mix of offers.

![All 90,000 frozen matches per cohort, sorted identically on both axes](../figures/crossplay.svg)

## What did sharing protect?

**H1.** Under uniform exposure the increase from 29.98% to 83.53% was **53.56 points** (97.5% interval 52.27–54.78). Against visitors the increase was 28.09 points. Against the original supplier it was just 4.00 points (95% interval 2.00–6.33). Even there, combined buyer income increased from 1,011 to 1,651. The institution made successful exclusion more expensive.

![Joint refusal against original, visiting and uniformly random suppliers across both institutions](../figures/sharing.svg)

The visitor curve is nonmonotonic. At required 15%, 296 of 300 suppliers chose one of the two 1,100/100 splits. Visitors met refusal only 4.35% of the time, even though uniform refusal was 40.78%. Changing the institution also changes the offers buyers face.

At voluntary 50%, 100 of 300 pairs activated the pact. Only three resisted their own supplier. Under voluntary zero, 28 pairs opted in despite zero transfers. Comparisons between entrants and nonentrants reflect selection as well as the institution.

![Distribution of exploitable offers per pair by required sharing and voluntary participation](../figures/distribution.svg)

## What did the supplier learn?

In the fresh equal-sharing condition, every one of the 4,500 pair–offer responses was either joint acceptance or joint refusal. There were **no unilateral signatures**. Each response was a Nash equilibrium of its acceptance subgame. Every original supplier chose a profit maximizer given those continuations. All 300 frozen profiles therefore passed the pure subgame-perfect equilibrium check, even though 288 pairs signed with their own supplier.

| Frozen test at required 50% | Joint refusal | Both sign | Buyer A | Buyer B | Combined | Supplier |
|---|---:|---:|---:|---:|---:|---:|
| 1,100/100, both orders | 100.0% | 0.0% | 1,000 | 1,000 | 2,000 | 0 |
| Uniform offers | 83.5% | 16.5% | 978.40 | 978.40 | 1,956.80 | 34.97 |
| Visiting suppliers | 65.1% | 34.9% | 943.89 | 943.89 | 1,887.78 | 94.77 |
| Fixed 800/800 | 55.0% | 45.0% | 910 | 910 | 1,820 | 157.50 |
| Original supplier | 4.0% | 96.0% | 825.50 | 825.50 | 1,651 | 301 |
| New supplier trained with frozen buyers | 4.0% | 96.0% | 825.50 | 825.50 | 1,651 | 301 |
| Exact best response | 4.0% | 96.0% | 825.50 | 825.50 | 1,651 | 301 |

The original supplier earned **206.23 more** than a visitor on average (95% interval 193.85–216.60). It found a sale in 288/288 vulnerable pairs (95% Wilson interval 98.68–100%). A new supplier trained from zero against each already frozen pair did just as well. Existing vulnerabilities suffice for the observed exploitation. We cannot tell from this test whether the original supplier helped create them.

![Suppliers' frozen choices at zero and equal sharing](../figures/selection.svg)

A supplier has just **one reachable state** under mandatory sharing. It can learn one profitable offer through repeated interaction. It cannot recognize a buyer or adapt during a frozen match. A post-protocol [menu check](../results/diagnostics.csv) found that even the best single offer for this whole sample, 800/800, secured only 135 sales. No buyer-independent lottery over the same offers can exceed that sample maximum.

![Offer-level vulnerabilities at required zero and equal sharing](../figures/vulnerability.svg)

The mean pair had 2.47 exploitable offers. Some responses depended sharply on the offer. In 45 pairs both buyers signed one deal and refused another paying strictly more to **each** buyer. This additional descriptive check was motivated by inspecting frozen policies. Separate tabular rows allow different coordination outcomes on neighboring offers.

![Two actual frozen evaluations of buyer seed 100001, facing its own supplier and visitor 100006](../figures/episodes.svg)

## Could limited exploration explain the result?

Every offer was visited at least 132 times by every fresh mandatory 50% trio. Still, the offer eventually chosen by the supplier averaged 3,228 visits versus 341 per other offer. Frequencies depend on past rewards. This association cannot establish whether repeated visits cause signing or signing attracts visits. The learning curves include exploration, which is absent during evaluation.

![Training outcomes in 400-episode bins under both 50% regimes](../figures/learning.svg)

The visitor gap stayed positive in all six one-factor checks. Its magnitude and all-offer resistance changed substantially. With 32,000 episodes, 43/300 pairs resisted every offer. With gain 0.20, 92/300 did. With exploration declining from 0.90 toward 0.10, **126/300** resisted everything while **211/300** refused their original supplier. In the remaining 85 refusals the supplier missed an available sale. This intervention changes exploration for all three agents together.

![Full-menu resistance and visitor gap under alternative schedules, episode counts and gains](../figures/sensitivity.svg)

Under voluntary 50% sharing, Q-learning reduced pact activation from 33.33% to 16.00% and uniform refusal from 49.58% to 38.18%. The change against the original supplier was inconclusive at −0.33 points (95% interval −1.33 to 0.67). The [contrasts](../results/contrasts.csv) and [group outcomes](../results/groups.csv.gz) include these negative and uncertain results.
