# Divide and Rule: Adversarial Adaptation and the Generalization of Cooperation in Multi-Agent Reinforcement Learning

**Can two buyers learn to resist a supplier that learns which deal they will sign?**

With mandatory equal sharing, all 300 newly trained buyer pairs refused the obvious 1,100/100 split in both directions. Only **12 pairs** refused every offer. The original supplier found a profitable deal with **all 288** remaining pairs.

![Joint rejection against six supplier policies at required 50% sharing, with whole-group intervals](figures/opponents.svg)

[Download the offline explorer](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/explorer.html) · [Full results](results/summary.csv) · [Game theory](docs/game_theory.md) · [Sources](docs/source_audit.md) · [Reproduce the study](docs/reproduction.md) · [H3 protocol](docs/h3.md)

## Abstract

We study a three-agent exclusion game. A supplier can eliminate a valuable outside option by persuading either of two buyers to sign. We ask how much protection the buyers gain by sharing payments and how well that protection survives a change of opponent. We reproduced the exploratory JavaScript experiment in Python across 22 conditions and repeated it with fresh seeds and a different random number generator. Each study trained 300 independent trios per condition, with seed indices paired across settings.

Under mandatory 50% sharing, fresh pairs jointly refused 83.5% of uniformly weighted offers, up from 30.0% without transfers. Refusal fell to 65.1% against suppliers trained elsewhere and **4.0% against the supplier from training**. Every frozen trio in this condition satisfied the pure subgame-perfect equilibrium checks. The buyers sometimes coordinated on signing even when both would earn more by refusing. A new supplier trained against each already frozen pair matched the original supplier's profit. These findings support protection under fixed exposure and a large advantage from training with the same buyers. Whether exposure to diverse adversaries during training improves generalization remains open.

## Research question and motivation

**Can training against diverse adversaries make cooperative multi-agent systems more resilient to strategic exploitation?** The first step is to separate protection against a known tactic from protection against an opponent free to change tactics.

The model adapts [Landeo and Spier's exclusion game](https://doi.org/10.1257/aer.99.5.1850). One buyer's signature removes the alternative for both, so a supplier can buy off one participant to change the other's incentives. Our historical experiment added enforceable sharing, learning and supplier swaps. We reproduce that computational experiment. We make no inference about the behavior of human participants.

The game also suggests a question for international relations. Could middle powers pool the benefits of separate deals to reduce incentives to leave a coalition? In economic coercion, observing only the deals a powerful actor chooses to offer may conceal how many alternatives a coalition could have resisted. [Research on weaponized interdependence](https://doi.org/10.1162/ISEC_a_00351) examines how control over network hubs can confer leverage. Here leverage comes from one signature eliminating a shared option. There is no network, sanctions process, domestic politics or enforcement cost. This is a theoretical analogy, with no empirical validation for states or policy recommendations.

### Related literature

[Haupt et al.](https://arxiv.org/abs/2208.10469) study voluntary, binding, contingent transfers. Our one-parameter rule cannot punish every profitable deviation. [Zhu et al.](https://proceedings.mlr.press/v258/zhu25b.html) let agents commit to future actions. Our buyers retain their choice of whether to sign. [Claus and Boutilier](https://cdn.aaai.org/AAAI/1998/AAAI98-106.pdf) motivate studying independent learning in games with multiple equilibria. [Lanctot et al.](https://proceedings.neurips.cc/paper_files/paper/2017/file/3323fe11e9595c09af38fe67567a9394-Paper.pdf) compare policies across training runs. We keep the cooperating pair intact and swap its adversary. [Vinitsky et al.](https://arxiv.org/abs/2008.01825) motivate the next intervention with populations of adversaries.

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
| **H3 · Adversarial diversity** | Train with rotating versus fixed suppliers and evaluate against the same unseen panel | Reserved for the [next experiment](docs/h3.md). |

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

## Results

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

## Interpretation and limitations

Cooperation emerged across many offers. Very few pairs were protected against a supplier free to choose their weakest offer. Under equal sharing the failure usually took the form of coordination on a worse equilibrium for both buyers. The supplier's training advantage is consistent with specialization, including joint adaptation by all three agents. These experiments do not establish intentional manipulation, convergence, or robustness to new action spaces.

The environment is small, transfers are enforceable, policies are memoryless at evaluation and all buyers know both amounts. A fixed learning rate and continuing exploration can sustain transient behavior. The intervals describe variation across training seeds conditional on these choices. They exclude model uncertainty and cannot establish a geopolitical effect.

## Next milestone

[H3 proposes a matched population experiment](docs/h3.md). Keep each buyer pair together. Give it either one supplier throughout training or a balanced rotation through eight learning suppliers. Match every agent's episode budget, repeat under two exploration schedules and test both arms against the same held-out panel. The critical comparison is whether exposure to diverse suppliers improves performance against unseen suppliers **and** reduces the number of deals that can break cooperation. Only the first is the primary endpoint.

## Reproduce and explore

Use Python 3.10 and Node.js 20 or later from the repository root. These commands check the archived studies, replay the original JavaScript in a temporary directory and rebuild the analyses. The analysis step trains the 300 fresh suppliers used in the frozen-buyer probe.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m divide_rule.verify --node
python -m unittest discover -s tests -v
python -m divide_rule.analysis
python -m divide_rule.diagnostics
python -m divide_rule.theory
python -m divide_rule.figures
python -m divide_rule.explorer
```

For a complete **new training run**, use an empty checkpoint directory. Repeat the same command after an interruption.

```bash
python -m divide_rule.study --root /tmp/divide-rule-run --workers 3
python -m divide_rule.analysis --root /tmp/divide-rule-run --output /tmp/divide-rule-analysis
```

Open [results/explorer.html](results/explorer.html) locally without a server. It contains all 13,200 main-study policies at their realized pact states. See the [reproduction guide and data dictionary](docs/reproduction.md), [PettingZoo example](docs/game_theory.md#verification-and-interfaces), [SVG and vector PDF exports](figures/) and [historical README](https://github.com/ReloadLightly/divide-and-rule/blob/77fa116e9815461e2597a4be5387564b68d83ad4/README.md).

## References

* Landeo, C. M. and K. E. Spier (2009). [Naked Exclusion: An Experimental Study of Contracts with Externalities](https://doi.org/10.1257/aer.99.5.1850). *American Economic Review* 99(5), 1850–1877. [Working manuscript](https://www.law.upenn.edu/live/files/1149-spierpdf#page=1).
* Haupt, A., P. J. K. Christoffersen, M. Damani and D. Hadfield-Menell. [Formal Contracts Mitigate Social Dilemmas in Multi-Agent RL](https://arxiv.org/abs/2208.10469), version 4.
* Zhu, S., B. Wang, G. A. Subramanian and P. Poupart (2025). [Learning to Negotiate via Voluntary Commitment](https://proceedings.mlr.press/v258/zhu25b.html). *AISTATS*, 1459–1467.
* [Annotated bibliography and source audit](docs/source_audit.md), including the implementation revisions and international-relations references.
