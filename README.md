# Divide and Rule: Adversarial Adaptation and the Generalization of Cooperation in Multi-Agent Reinforcement Learning

**Does an adaptive supplier discover a weakness in cooperation, or help create it?**

Training against rotating suppliers made two buyers less likely to refuse deals from unfamiliar suppliers. We recorded every offer, then replayed those exact sequences to independent buyers. The rotation penalty was **4.96 percentage points in live training** and **0.52 points in replay**. The difference came mainly from a benefit of learning with one fixed supplier.

![The estimated feedback interaction and its paired confidence interval](figures/m3/primary.svg)

[M3 report](docs/m3_report.md) · [Versioned data release](https://github.com/ReloadLightly/divide-and-rule/releases/tag/m3-v1.0) · [Download the offline trajectory explorer](https://github.com/ReloadLightly/divide-and-rule/releases/download/m3-v1.0/M3-explorer.html) · [Reproduce M3](docs/m3_reproduction.md) · [M2 report](docs/h3_report.md) · [Foundational study](#foundational-study) · [Game theory](docs/game_theory.md) · [Sources](docs/source_audit.md)

## Abstract

A supplier can eliminate a valuable outside option by persuading either of two buyers to sign. We study when the buyers learn to refuse together. We first reproduced a 22-condition JavaScript experiment in Python and replicated it with fresh seeds and a different random number generator. Mandatory equal sharing raised joint refusal under uniformly sampled offers from 30.0% to 83.5%. Yet buyers refused only 4.0% of the time against their own supplier, compared with 65.1% against suppliers trained elsewhere.

We then varied supplier assignment and exploration across 800 matched blocks and 256 million training markets. Under standard exploration, rotating suppliers reduced joint refusal against an independent test panel from 66.19% to 61.29% (paired difference −4.90 points, 95% interval −5.78 to −4.02). Fewer buyer pairs resisted every offer. Under high exploration, both arms refused about 92.6% of the panel and the rotation effect was inconclusive. Rotation broadened the mix of offers buyers faced during learning. At standard exploration the suppliers themselves ended up choosing fewer distinct deals within a population. Evaluating only against the last training opponent would have reversed the primary conclusion.

In 800 further independent blocks we compared live training with replay of the same chronological offers to fresh buyers. The live rotation penalty replicated. It was 4.44 points larger than the penalty under replay (95% interval for live minus replay −5.62 to −3.30). Live fixed pairs outperformed fixed replay pairs, while live rotating pairs scored close to rotating replay pairs. This identifies a difference in the role of feedback across assignments. It leaves open whether a supplier first discovered a vulnerability or helped reinforce it.

## Research question and motivation

**Can training against diverse adversaries make cooperative multi-agent systems more resilient to strategic exploitation?** The first step is to separate protection against a known tactic from protection against an opponent free to change tactics.

The model adapts [Landeo and Spier's exclusion game](https://doi.org/10.1257/aer.99.5.1850). One buyer's signature removes the alternative for both, so a supplier can buy off one participant to change the other's incentives. Our historical experiment added enforceable sharing, learning and supplier swaps. We reproduce that computational experiment. We make no inference about the behavior of human participants.

The game also suggests a question for international relations. Could middle powers pool the benefits of separate deals to reduce incentives to leave a coalition? In economic coercion, observing only the deals a powerful actor chooses to offer may conceal how many alternatives a coalition could have resisted. [Research on weaponized interdependence](https://doi.org/10.1162/ISEC_a_00351) examines how control over network hubs can confer leverage. Here leverage comes from one signature eliminating a shared option. There is no network, sanctions process, domestic politics or enforcement cost. This is a theoretical analogy, with no empirical validation for states or policy recommendations.

### Related literature

[Haupt et al.](https://arxiv.org/abs/2208.10469) study voluntary, binding, contingent transfers. Our one-parameter rule cannot punish every profitable deviation. [Zhu et al.](https://proceedings.mlr.press/v258/zhu25b.html) let agents commit to future actions. Our buyers retain their choice of whether to sign. [Claus and Boutilier](https://cdn.aaai.org/AAAI/1998/AAAI98-106.pdf) motivate studying independent learning in games with multiple equilibria. [Lanctot et al.](https://proceedings.neurips.cc/paper_files/paper/2017/file/3323fe11e9595c09af38fe67567a9394-Paper.pdf) compare policies across training runs. We keep the cooperating pair intact and swap its adversary. [Vinitsky et al.](https://arxiv.org/abs/2008.01825) motivate the H3 test of training against a population of adversaries.

[Foerster et al.](https://arxiv.org/abs/1709.04326) model how a learner can anticipate another agent's update. Our suppliers have no such machinery. M3 borrows the idea of a yoked experimental control to measure what ordinary reward feedback can do. The [M3 literature note](docs/m3_literature.md) relates this comparison to opponent shaping, replay and learning dynamics.

The [source audit](docs/source_audit.md) traces the economic treatments, both contracting codebases, opponent-aware learning, cooperative AI and population training. It separates inherited choices from extensions in this study.

## Game

![Agreement, public offers, simultaneous decisions and terminal payoffs](figures/game.svg)

The incumbent offers $(x,y)$ from $\{100,650,800,1100\}^2$ with $x+y\le1950$. Fifteen ordered pairs are feasible. Both buyers observe both amounts and decide simultaneously. Write $a,b$ for their respective acceptance indicators.

* If both refuse, each gets 1,000 and the supplier gets zero.
* Otherwise, at effective transfer rate $s$, buyer A receives $(1-s)ax+sby$, buyer B receives $(1-s)by+sax$, and the supplier earns $1950-ax-by$. A nonsigner still receives the transfer from a signer.

Each market ends here. With **required** sharing, the transfer rule applies automatically. With **voluntary** sharing, both buyers must opt in simultaneously before the supplier moves. The supplier observes whether the pact is active. No one observes the other buyer's pending decision. The institution-free game has no vote and no transfers. Required zero uses an active pact with zero transfers. Voluntary zero retains the vote and two possible public states.

![Payoffs and pure Nash equilibria for the asymmetric offer with zero and equal sharing](figures/payoffs.svg)

### Why 1/11 and 1/6 mean different things

Let $r_i$ be the buyer's own offer after deducting the share transferred out. If the other buyer signs with probability $q$, the gain from signing is $r_i-1000(1-q)$. A buyer facing a certain signature therefore always prefers to sign. **Joint signing remains a strict equilibrium of every offer.**

For 1,100/100, joint refusal first becomes an equilibrium when $1100(1-s)\le1000$, or $s\ge1/11$. At equality the high buyer is indifferent against rejection. When both equilibria are strict, joint refusal risk-dominates signing if its product of unilateral deviation losses is larger. This reduces to $1200(1-s)<1000$, or $s>1/6$. Equality is a tie. Neither threshold guarantees learned refusal.

![Risk dominance by offer total and transfer rate](figures/equilibria.svg)

At equal sharing, joint refusal is risk dominant at all 15 offers. It maximizes combined buyer income and total modeled surplus, 2,000 versus 1,950 after any signature. The [derivations](docs/game_theory.md) and [exact tables](results/game_theory.csv) also cover dominance, mixing, boundary continua, supplier best responses and the prior decision to enter the pact.

## Hypotheses and design

| Hypothesis | Prespecified comparison | Finding |
|---|---|---|
| **H1 · Institutional protection** | Joint refusal under uniform offers, required 50% minus required 0% | Supported under fixed exposure. Protection against the training supplier was much smaller. |
| **H2 · Opponent-specific adaptation** | Joint refusal against other suppliers minus the original supplier, required 50% | Supported as a matching advantage. The direction of co-adaptation remains unresolved. |
| **H3 · Adversarial diversity** | Train with rotating versus fixed suppliers and evaluate against the same unseen panel | Evidence of harm under standard exploration. The high-exploration comparison was inconclusive. See the [H3 report](docs/h3_report.md). |
| **H4 · Feedback-dependent vulnerability** | Live rotation effect minus replay rotation effect in held-out refusal | Supported. The largest live–replay difference was in fixed training. See the [M3 report](docs/m3_report.md). |

## Foundational study

![Joint rejection against six supplier policies at required 50% sharing, with whole-group intervals](figures/opponents.svg)

[Foundational results](results/summary.csv) · [Download the original offline explorer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/explorer.html) · [Reproduction guide](docs/reproduction.md)

We recorded the [analysis protocol](docs/protocol.md) in [commit 096732b](https://github.com/ReloadLightly/divide-and-rule/commit/096732b) after replaying the historical baseline and before fresh training. This prospective specification was informed by the baseline. It was not externally preregistered.

### What each agent learns

Each buyer separately estimates the value of signing and refusing for every public pact state and ordered offer. In voluntary conditions, each also learns two values for opting in or out before seeing any offer. The supplier learns profits for 15 offers per pact state. No policy receives an identity, previous market history, another agent's values, a team reward or a cooperation bonus.

Every table starts at zero. In episode $t=0,\ldots,T-1$, each decision explores uniformly with probability $\epsilon_t=0.02+0.58(1-t/T)$ and otherwise selects a maximum, breaking ties randomly. Each visited entry moves 8% of the way toward that agent's own final payoff. This is constant-step tabular Monte Carlo control. For the Q-learning comparator the preliminary vote instead targets the maximum of the buyer's two next-state values before their update, with discount one. Supplier and acceptance choices are terminal for their respective policies, so their Q and Monte Carlo targets coincide.

| Study | Independent trios per condition | Conditions | Episodes per trio | Training markets |
|---|---:|---:|---:|---:|
| Python replay, Mulberry32 seeds 1–300 | 300 | 22 | 8,000 | 52,800,000 |
| Fresh replication, Python MT19937 seeds 100001–100300 | 300 | 22 | 8,000 | 52,800,000 |
| Sensitivity and Q-learning | 300 | 7 | 2,000–32,000 | 22,200,000 |
| Fresh suppliers with frozen buyers | 300 suppliers | 1 | 8,000 | 2,400,000 |

Both full studies cross the two agreement regimes with 0% through 50% in five-point increments. Each setting starts afresh and reuses its cohort's seed indices. The independent replication changes randomness and retains the Python implementation. Sensitivity runs reuse replication indices. The [configuration](configs/study.json) fixes all budgets.

### Evaluation and uncertainty

We freeze one greedy action per state, resolving ties once. Each buyer pair keeps its original partnership and votes. We evaluate every offer, both split orientations, the original supplier and all 299 visitors from the same condition. Each visitor sees the **host's** agreement flag. An analytical supplier selects the offer maximizing profit against that pair's frozen actions. Every signature is profitable on this menu, so refusing that best response is equivalent to resisting every offer.

A statistical unit is one independently trained trio. **89,700 visiting matches reuse just 300 trios.** We bootstrap 4,000 samples of whole trios, rebuilding the cross-play comparison on both axes and pairing seed indices across conditions. The two primary effects use 97.5% percentile intervals for a family error target of 5%. Other intervals are descriptive 95% intervals. [Estimation details and caveats](docs/reproduction.md#estimation) include Wilson intervals for boundary proportions.

### Did the original finding survive?

Yes. The Node replay matched the archived [JSON](results/baseline.json) and [SVG](results/rejection.svg) byte for byte. Python matched every historical aggregate, including offer-specific counts. The fresh experiment reproduced the scale and direction of the gap.

| Required 50% sharing | Historical rejection | Fresh rejection | Fresh count |
|---|---:|---:|---:|
| 1,100/100 in both orders | 100.00% | 100.00% | 600 / 600 |
| All offers weighted equally | 83.93% | 83.53% | 3,759 / 4,500 |
| Every visiting supplier | 66.64% | 65.09% | 58,390 / 89,700 |
| Original supplier | 4.67% | 4.00% | 12 / 300 |
| Resistant to every offer | 4.67% | 4.00% | 12 / 300 |

**H2.** The fresh visitor advantage in joint rejection was **61.09 percentage points** (97.5% interval 57.94–63.58). Each supplier appears equally often among visitors under this required institution. Swapping changes the match between a supplier's chosen deal and a pair's responses while preserving the marginal mix of offers.

![All 90,000 frozen matches per cohort, sorted identically on both axes](figures/crossplay.svg)

### What did sharing protect?

**H1.** Under uniform exposure the increase from 29.98% to 83.53% was **53.56 points** (97.5% interval 52.27–54.78). Against visitors the increase was 28.09 points. Against the original supplier it was just 4.00 points (95% interval 2.00–6.33). Even there, combined buyer income increased from 1,011 to 1,651. The institution made successful exclusion more expensive.

![Joint refusal against original, visiting and uniformly random suppliers across both institutions](figures/sharing.svg)

The visitor curve is nonmonotonic. At required 15%, 296 of 300 suppliers chose one of the two 1,100/100 splits. Visitors met refusal only 4.35% of the time, even though uniform refusal was 40.78%. Changing the institution also changes the offers buyers face.

At voluntary 50%, 100 of 300 pairs activated the pact. Only three resisted their own supplier. Under voluntary zero, 28 pairs opted in despite zero transfers. Comparisons between entrants and nonentrants reflect selection as well as the institution.

![Distribution of exploitable offers per pair by required sharing and voluntary participation](figures/distribution.svg)

### What did the supplier learn?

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

![Suppliers' frozen choices at zero and equal sharing](figures/selection.svg)

A supplier has just **one reachable state** under mandatory sharing. It can learn one profitable offer through repeated interaction. It cannot recognize a buyer or adapt during a frozen match. A post-protocol [menu check](results/diagnostics.csv) found that even the best single offer for this whole sample, 800/800, secured only 135 sales. No buyer-independent lottery over the same offers can exceed that sample maximum.

![Offer-level vulnerabilities at required zero and equal sharing](figures/vulnerability.svg)

The mean pair had 2.47 exploitable offers. Some responses depended sharply on the offer. In 45 pairs both buyers signed one deal and refused another paying strictly more to **each** buyer. This additional descriptive check was motivated by inspecting frozen policies. Separate tabular rows allow different coordination outcomes on neighboring offers.

![Two actual frozen evaluations of buyer seed 100001, facing its own supplier and visitor 100006](figures/episodes.svg)

### Could limited exploration explain the result?

Every offer was visited at least 132 times by every fresh mandatory 50% trio. Still, the offer eventually chosen by the supplier averaged 3,228 visits versus 341 per other offer. Frequencies depend on past rewards. This association cannot establish whether repeated visits cause signing or signing attracts visits. The learning curves include exploration, which is absent during evaluation.

![Training outcomes in 400-episode bins under both 50% regimes](figures/learning.svg)

The visitor gap stayed positive in all six one-factor checks. Its magnitude and all-offer resistance changed substantially. With 32,000 episodes, 43/300 pairs resisted every offer. With gain 0.20, 92/300 did. With exploration declining from 0.90 toward 0.10, **126/300** resisted everything while **211/300** refused their original supplier. In the remaining 85 refusals the supplier missed an available sale. This intervention changes exploration for all three agents together.

![Full-menu resistance and visitor gap under alternative schedules, episode counts and gains](figures/sensitivity.svg)

Under voluntary 50% sharing, Q-learning reduced pact activation from 33.33% to 16.00% and uniform refusal from 49.58% to 38.18%. The change against the original supplier was inconclusive at −0.33 points (95% interval −1.33 to 0.67). The [contrasts](results/contrasts.csv) and [group outcomes](results/groups.csv.gz) include these negative and uncertain results.

## M2 · Adversarial diversity and the generalization of cooperation

The foundational result left two ways to look stronger against a training opponent. Buyers could learn to reject more deals, or the supplier could have more trouble finding the deals they would sign. We changed who trained with whom and tested the resulting policies on common opponents.

### Prospective experiment

On 23 December 2026 we published the [numerical implementation and protocol](https://github.com/ReloadLightly/divide-and-rule/commit/a24486dac72cb1faeaa81d4723a7ab9538cdcf82) and annotated tag [h3-protocol-v1](https://github.com/ReloadLightly/divide-and-rule/tree/h3-protocol-v1) before production training. We then published the [frozen policies and training hashes](https://github.com/ReloadLightly/divide-and-rule/commit/4ed09b81b93734d07908746477da11ccad8fb8cb) before evaluation. This was a public prospective GitHub record without third-party preregistration. The [original proposal](docs/h3.md) retains its historical wording. The [implementation record](docs/h3_protocol.md) fixes the operational definitions.

![Four treatments and the independent test panel](figures/h3/design.svg)

Each of **800 independent blocks** contains four matched training populations and eight separate test trios. Each treatment has eight permanent buyer pairs and eight suppliers. The game uses mandatory 50% sharing throughout. In fixed arms, each supplier always faces the same pair. Under rotation, each pair meets each supplier once per eight-round cycle. A supplier keeps its table, exploration clock and random stream wherever it goes. Every agent plays 8,000 markets.

All agents use the same independent Monte Carlo update with gain 0.08. Standard exploration declines linearly from 0.60 toward 0.02. High exploration declines from 0.90 toward 0.10 for buyers and suppliers together. H3 gives every agent a persistent random stream. The foundational experiment used a shared stream per trio. Corresponding roles start with matched seeds in A–D, both rotating arms use identical schedules and the test trios use separate seeds. No policy sees an opponent identity.

Within a block, eight additional suppliers learn with their own fixed buyers under standard exploration. After freezing, each treatment faces all eight of these independent suppliers, including those making the same offer. This gives 64 held-out matches per arm per block. We checked every result by enumeration and by weighting the buyers' 15 responses by the panel's offer frequencies.

### Generalization to unfamiliar suppliers

The sole primary effect is the average of the 800 within-block differences in held-out refusal, **B minus A**. We used 20,000 paired resamples of complete blocks with a common draw for every contrast. The 95% interval uses linear percentile interpolation. The matches within a block share opponents and are dependent.

| Training treatment | Held-out refusal | Last assigned supplier refused | Refused all 15 offers | Maximum profit against a pair, mean |
|---|---:|---:|---:|---:|
| A · Fixed, standard | 66.19% | 4.75% | 4.64% | 290.94 |
| B · Rotating, standard | 61.29% | 50.52% | 2.48% | 419.45 |
| C · Fixed, high | 92.65% | 69.39% | 39.64% | 61.12 |
| D · Rotating, high | 92.63% | 92.08% | 39.59% | 66.11 |

**H3 was contradicted under standard exploration.** The entire primary interval lies below zero. The −4.8965 point estimate qualifies as small under the planned five-point rule, though the interval includes larger losses. Rotation did better in 252 blocks, tied in 36 and did worse in 512.

![Paired differences across the 800 standard-exploration blocks](figures/h3/differences.svg)

At high exploration, the rotation effect was −0.023 points [−0.443, +0.393]. The difference between high and standard rotation effects was +4.873 points [+3.898, +5.857]. These secondary intervals are descriptive. The primary harm did not persist clearly under high exploration.

### Specialization, vulnerability and welfare

In A the last supplier found the maximum available profit in 99.89% of pairs. In B it did so in 33.20%. That decline helps explain the apparent gain against the last training opponent. Yet the same independent panel earned **more** from B than A, 110.53 versus 86.92 units, and combined buyer income fell from 1,896.18 to 1,870.11. The average number of exploitable deals rose from 2.43 to 2.96. Even at high exploration, where about 93% of panel matches ended in refusal, about 60% of pairs still had a weakness somewhere in the menu.

All 25,600 pairs refused both orientations of the 1,100/100 split. Across 384,000 frozen offer probes, the buyers always agreed. Every failure was joint signing, a strict equilibrium that paid both buyers less than joint refusal.

![Effective offer diversity in training and across the final supplier population](figures/h3/diversity.svg)

Rotation under standard exploration made the training distribution more even. Per pair, the effective number of offers rose from 8.73 to 11.48 over training. But the eight suppliers within a block finished with an average of just **1.91 distinct greedy offers**, down from 4.78 in the fixed arm. In 301 rotating blocks all eight chose the same offer. Counting supplier identities alone would miss this concentration.

The [detailed report](docs/h3_report.md) covers all panels, best responses, individual payoffs, descriptive associations, the prespecified example and uncertainty. [Explore each block offline](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/h3/explorer.html) or inspect the [pair data](results/h3/pairs.csv.gz), [block means](results/h3/blocks.csv), [contrasts](results/h3/contrasts.csv) and [SVG and PDF figures](figures/h3/).

## M3 · Do adaptive adversaries discover or create strategic vulnerabilities?

A supplier may learn which offer will break an existing coalition. It may also change the coalition by returning with the same offer. How can we distinguish those explanations when buyers and suppliers learn together?

A [retrospective audit of H3](docs/h3_retrospective.md) showed that just two offers, 650/800 and 800/650, accounted for 2,116 of the 2,507 net refusals lost under standard rotation. At 650/650 the number of pairs signing together rose from 22 to 1,114, although that offer was rare on the test panel. We specified these three offers as secondary comparisons in a fresh experiment.

### Give independent buyers the same history

![A live decision can influence the next offer. Replay preserves the offer sequence for a second pair.](figures/m3/feedback.svg)

The original [Landeo and Spier working manuscript, footnote 40](https://www.law.upenn.edu/live/files/1149-spierpdf#page=13) describes matching computer-generated offers to an earlier session's sequence. Our adaptation uses a **yoked control**. For every pair trained with learning suppliers, a fresh pair receives exactly the same 8,000 offers in the same order. The replay buyers choose independently, earn rewards from their own decisions and update their own estimates. Their responses cannot change the next offer. Both buyer partners continue learning.

In each of 800 new blocks we trained eight pairs with fixed suppliers (A) and eight with the balanced rotation (B). We replayed their histories to independent pairs in C and D respectively. Buyer seeds match within A/B and within C/D, with complete separation between donors, replay recipients and the held-out population. We kept equal sharing, the 15 offers, independent tabular Monte Carlo updates and standard exploration unchanged. We froze all policies before testing each arm against all eight suppliers trained in separate fixed trios in the block.

The [prospective GitHub record](https://github.com/ReloadLightly/divide-and-rule/commit/6301bd04cddc51483b6aef0dbc54b9e74b113aa9) and [annotated tag](https://github.com/ReloadLightly/divide-and-rule/tree/m3-protocol-v1) preceded training. The [training seal](https://github.com/ReloadLightly/divide-and-rule/commit/4406ad4e7894235cbc47600a50bc01d612cec572) preceded evaluation. This was a public prospective protocol without third-party preregistration. The budget was 102.4 million live markets, 102.4 million replay markets and 51.2 million held-out training markets. Validation and reconstruction runs are separate.

### H4 · Does reciprocal feedback change the rotation effect?

| How the buyers trained | Fixed history | Rotating history | Rotation effect, points [95% interval] |
|---|---:|---:|---:|
| Live | A · 66.11% | B · 61.15% | −4.96 [−5.79, −4.13] |
| Independent replay | C · 61.62% | D · 61.10% | −0.52 [−1.35, +0.30] |

The sole primary outcome was the difference between these two rotation effects on held-out joint refusal. We computed $(B-A)-(D-C)$ in each block and resampled 800 complete blocks with replacement 20,000 times. Every donor history, replay recipient and held-out supplier stayed with its block.

**H4 received support.** The interaction was **−4.44 percentage points** [−5.62, −3.30]. The live penalty replicated M2. The replay contrast was inconclusive. Its interval allows modest harm, and the estimate does not establish equivalence.

![Live rotation, replay rotation and the two constituent comparisons](figures/m3/effects.svg)

**The largest difference came from the fixed arm.** Live fixed pairs refused 4.49 points more often than independent recipients of their offer histories. The live–replay difference under rotation was only +0.06 points [−0.85, +0.95]. In other words, rotation largely erased a benefit associated with fixed reciprocal learning. We found no clear evidence that live rotating suppliers made their buyers worse against the panel than the rotating histories alone.

### What the buyers accepted

A free choice of any offer reveals more than the common panel. Live rotation increased the supplier's mean maximum attainable profit from 291.02 to 422.90. Under replay, those means were 430.95 and 431.40. Fewer than 5% of pairs in every arm refused the whole menu. Among 384,000 frozen probes, 21 produced unilateral signing. All other failures were joint signing. The buyers usually agreed on which action to take, even when it cost both of them money.

The 650/800 and 800/650 offers accounted for 83.4% of the live loss and 74.4% of the net feedback interaction. At 650/650, joint signing was rare in live fixed training (26 of 6,400 pairs) and common in fixed replay (1,439). The many rarely tested vulnerabilities help explain why a supplier with full knowledge could earn much more than a typical unfamiliar supplier.

![Offer-level contributions to changes in generalization](figures/m3/contributions.svg)

At 650/800, block 0 pair 1 in B and its D counterpart both faced the offer 531 times. On the first visit just one buyer in each pair signed. Each buyer received 400. By the end, both live buyers preferred signing, worth 725 each together. Both replay buyers preferred refusal, worth 1,000 each together. Another matched history, pair 7, went the other way. The [selection rules](docs/m3_protocol.md#descriptive-dynamics) deliberately include both directions. These examples illustrate how trajectories diverge, without measuring how common each path is.

![Buyer action estimates on the prespecified matched histories](figures/m3/buyers.svg)

[Detailed report](docs/m3_report.md) · [Interactive trajectories](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/m3/explorer.html) · [Literature and identification](docs/m3_literature.md) · [Statistical specification](docs/m3_statistics.md) · [All estimates](results/m3/summary.csv) · [SVGs and PDFs](figures/m3/)

## Interpretation and limitations

Across the three studies, the ability to exploit a familiar pair and the ability of those buyers to cooperate against new adversaries can move in opposite directions. M1 showed that a supplier can discover a weakness after the buyers stop learning. M2 showed that rotation can reduce specialization while leaving the buyers vulnerable to more offers. M3 showed that the relationship between a buyer pair's own responses and its future offers matters for the size of the rotation penalty.

Replay leaves all consequences of the donor population's learning embedded in the sequence. It changes whose learning generated that sequence. If we also restore the original buyer streams, exact self-replay reproduces every update. A fixed supplier may repeatedly exploit a particular vulnerability while other offers remain unattractive. Rotation exposes each pair to offers shaped by seven other pairs as well. The data cannot isolate which repetition created a weakness, whether timing or frequency mattered more, or whether a particular vulnerability already existed. Suppliers simply learn from profit. They neither anticipate opponent gradients nor observe identities.

The game is small, sharing is enforceable and greedy policies are memoryless. Every test offer was available during training. The panel samples one distribution of frozen suppliers. The results need not extend to unseen actions, opponents that keep adapting, other institutions or longer horizons. Intervals measure simulation uncertainty conditional on the design.

For international relations, this suggests a distinction between blunting one actor's ability to target a coalition and making members consistently unwilling to accept separate deals. Repeated inducements could reflect an existing vulnerability or influence which deals appear attractive. The model supplies no empirical evidence that a particular negotiation strategy protects middle powers against economic coercion.

**Next research question.** Would changing the timing of a repeated offer immediately after an early signature change the persistence of joint signing? A randomized intervention at a prespecified learning checkpoint could help distinguish discovery from reinforcement. The present experiment leaves that question open.

## Reproduce and explore

Use Python 3.10, Node.js 20 or later and Make on Linux. From the repository root run

```bash
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make verify
make h3-verify
make m3-verify
```

The checks replay the original JavaScript in a temporary directory, verify the historical release and independently reconstruct the two population studies.

**M3.** Run `make m3-rebuild` to regenerate analysis tables, selected trajectories, report, figures and the [offline explorer](results/m3/explorer.html) from the sealed training release. Run `make m3-check-viewer` to recompute the full study independently in JavaScript and compare all chronological offers, final values and decisions. To retrain from zero use

```bash
run=$(mktemp -d)
echo "$run"
python -u -m divide_rule.m3_run --work "$run/checkpoints" --root "$run/release" --workers 5
python -m divide_rule.m3_analysis --root "$run/release"
python -m divide_rule.m3_dynamics --root "$run/release"
python scripts/check_m3.py --root "$run/release"
```

The [M3 reproduction guide](docs/m3_reproduction.md) covers resuming, the archive schema and the independent checks. The [training commitments](configs/m3-allocations.csv) and [release manifest](results/m3/manifest.json) are tracked with the code.

**M2.** To **rebuild H3** from the sealed policies run `make h3-rebuild`. To **retrain all 256 million H3 markets** in a separate directory run

```bash
run=$(mktemp -d)
echo "$run"
python -u -m divide_rule.h3_run --work "$run/checkpoints" --root "$run/release" --workers 5
python -m divide_rule.h3_analysis --root "$run/release"
python scripts/check_h3.py --root "$run/release"
```

Keep the same directory to resume. The [H3 reproduction guide](docs/h3_reproduction.md) explains the release manifest, file formats and byte comparisons. Open [results/h3/explorer.html](results/h3/explorer.html) locally to inspect individual learned strategies and assignments without a server.

For the **foundational study**, `make rebuild` reuses valid cells, regenerates analyses and figures, then runs tests. The analysis step trains 300 fresh suppliers against frozen buyers.

To retrain the foundational study use an empty checkpoint directory. Repeat the same command after an interruption.

```bash
python -m divide_rule.study --root /tmp/divide-rule-run --workers 3
python -m divide_rule.analysis --root /tmp/divide-rule-run --output /tmp/divide-rule-analysis
```

Open [results/explorer.html](results/explorer.html) locally without a server. It contains all 13,200 main-study policies at their realized pact states. See the [reproduction guide and data dictionary](docs/reproduction.md), [PettingZoo example](docs/game_theory.md#verification-and-interfaces), [SVG and vector PDF exports](figures/) and [historical README](https://github.com/ReloadLightly/divide-and-rule/blob/77fa116e9815461e2597a4be5387564b68d83ad4/README.md).

## References

* Landeo, C. M. and K. E. Spier (2009). [Naked Exclusion: An Experimental Study of Contracts with Externalities](https://doi.org/10.1257/aer.99.5.1850). *American Economic Review* 99(5), 1850–1877. [Working manuscript](https://www.law.upenn.edu/live/files/1149-spierpdf#page=1).
* Haupt, A., P. J. K. Christoffersen, M. Damani and D. Hadfield-Menell. [Formal Contracts Mitigate Social Dilemmas in Multi-Agent RL](https://arxiv.org/abs/2208.10469), version 4.
* Zhu, S., B. Wang, G. A. Subramanian and P. Poupart (2025). [Learning to Negotiate via Voluntary Commitment](https://proceedings.mlr.press/v258/zhu25b.html). *AISTATS*, 1459–1467.
* Foerster, J. N. et al. (2018). [Learning with Opponent-Learning Awareness](https://arxiv.org/abs/1709.04326). *AAMAS*.
* [M3 literature and identification note](docs/m3_literature.md), including yoked controls, replay and the opponent-shaping implementation audit.
* [Annotated bibliography and source audit](docs/source_audit.md), including the implementation revisions and international-relations references.
