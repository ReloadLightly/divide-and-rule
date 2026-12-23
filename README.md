# Divide and Rule: Adversarial Adaptation and the Generalization of Cooperation in Multi-Agent Reinforcement Learning

**Can two buyers learn to resist a deal by facing it more often?** In a controlled learning experiment, adding 140 early presentations of a tempting offer raised the share of initially vulnerable cases that ended in coordinated refusal from **12.95% to 39.15%**. Giving the same extra presentations later raised it to **14.79%**. The improvement against unfamiliar suppliers across the whole population was much smaller, at **0.97 percentage points**.

[M3b paper](docs/m3b_report.md) · [Download the offline explorer](https://github.com/ReloadLightly/divide-and-rule/releases/download/m3b-v1.0/M3b-explorer.html) · [Data and figures](https://github.com/ReloadLightly/divide-and-rule/releases/tag/m3b-v1.0) · [Prospective protocol](docs/m3b_protocol.md) · [Reproduce the study](docs/m3b_reproduction.md)

![Four studies on sharing, adversarial rotation, reciprocal feedback and controlled repetition](figures/m3b/synthesis.svg)

## Abstract

Does training with diverse adversaries make cooperation more resilient to exploitation? We study an exclusion game in which either buyer can sign away a valuable outside option for both. Equal sharing aligns incentives and improves refusal against a uniform menu. Yet a familiar supplier usually finds a deal both buyers accept. Rotating suppliers during training reduced their ability to specialize while also **reducing** buyers' cooperation against unfamiliar suppliers. Replaying the same offers to independent buyers largely removed this rotation penalty. We then intervened directly on offer exposure. Repetition early in training helped buyers escape an inferior equilibrium. The effect of timing vanished exactly under constant exploration, as predicted by the learning rule. These are computational findings about independent tabular learners.

## Game and learning

The supplier publicly offers each buyer 100, 650, 800 or 1,100 subject to a combined budget of 1,950. There are 15 ordered offers. Both buyers decide simultaneously. Joint refusal pays each 1,000 and the supplier zero. Otherwise the supplier keeps 1,950 less accepted payments. Each signer transfers a share of its payment to the other buyer. M1 varies that share and compares mandatory rules with bilateral agreements made before offers. Later studies require 50% sharing.

At **650/800**, signing together earns each buyer 725. Refusing alone earns only 325 or 400. Both joint signing and joint refusal are strict Nash equilibria. The buyers agree about which outcome is better, yet switching alone can be costly. The [game-theory derivation](docs/game_theory.md) also explains why the 1,100/100 split permits joint refusal at a share of 1/11 and makes it risk dominant above 1/6.

All three agents start with separate zero-valued tables. Each updates its selected action by $Q\gets Q+0.08(r-Q)$ using its own final reward. Buyers learn a separate sign and refuse value for each offer. Suppliers learn offer profits. No agent observes opponent identity, private values or pending actions. Standard exploration declines from 0.60 toward 0.02 over 8,000 markets. Evaluation freezes greedy policies. The focal preference analysis classifies ties separately.

## Foundational study

**H1 · Institutional protection.** Python reproduced every aggregate of the historical 22-condition [JavaScript experiment](reference/divide-and-rule.mjs). In fresh training with 300 trios per condition, mandatory equal sharing raised uniform-menu refusal from 29.98% to 83.53%, a gain of **53.56 points** [52.27, 54.78].

**H2 · Opponent-specific adaptation.** Under equal sharing, buyers refused 65.09% of unfamiliar suppliers and 4.00% of original suppliers, a **61.09-point gap** [57.94, 63.58]. The historical rates were 66.64% and 4.67%. New suppliers trained after buyers froze found every exploitable pair. Discovery alone can explain sales against a fixed policy. These two primary intervals use 97.5% coverage and whole-trio resampling.

[Full M1 results and sensitivity analyses](docs/m1_report.md) · [Original protocol](docs/protocol.md) · [Reproduction](docs/reproduction.md)

## M2 and M3 · What changes when suppliers rotate?

Each study used 800 new independent blocks, eight permanent buyer pairs per treatment and an independent panel of eight frozen suppliers per block. Fixed pairs kept one supplier. Rotating pairs met every supplier once per eight rounds. Each study ran 256 million training markets. Intervals from M2 onward resample whole blocks 20,000 times at 95% coverage.

| Held-out joint refusal | Fixed | Rotating | Rotation effect in points [95% interval] |
|---|---:|---:|---:|
| M2 standard exploration | 66.19% | 61.29% | −4.90 [−5.78, −4.02] |
| M2 high exploration | 92.65% | 92.63% | −0.02 [−0.44, +0.39] |
| M3 live | 66.11% | 61.15% | −4.96 [−5.79, −4.13] |
| M3 independent replay | 61.62% | 61.10% | −0.52 [−1.35, +0.30] |

**H3 · Adversarial diversity.** Rotation harmed generalization under standard exploration. The high-exploration result was inconclusive. Under standard exploration, refusal against the last training supplier rose from 4.75% to 50.52%, yet resistance to every offer fell from 4.64% to 2.48%. In 301 rotating blocks all eight suppliers ended with the same preferred offer.

**H4 · Reciprocal feedback.** M3 replayed exact live offer histories to buyers with independent random streams. The live rotation effect minus the replay effect was **−4.44 points** [−5.62, −3.30]. Fixed live learning outperformed fixed replay by 4.49 points. Rotating live learning exceeded rotating replay by just 0.06 points. This supports H4. The replay histories themselves still reflect adaptive learning.

[M2 report](docs/h3_report.md) · [M3 report](docs/m3_report.md) · [Retrospective M3 transitions](docs/m3_retrospective.md) · [Earlier integrated manuscript](https://github.com/ReloadLightly/divide-and-rule/blob/a372822ab032cca3cd2d940ec6714fd5293939ec/README.md)

## M3b · Does repetition reverse a vulnerability?

The [retrospective reconstruction](docs/m3_retrospective.md) found that 59.65% of vulnerable fixed-live cases at round 1,000 ended in coordinated refusal, compared with 12.90% under rotation. Suppliers can return to deals that work and abandon those that fail. Observed frequencies therefore cannot tell us what additional exposure would do.

![The matched exposure schedules and the common continuation](figures/m3b/design.svg)

We trained 6,400 new pairs in 800 blocks, saved their round-1,000 states and ran separate experiments for 650/800 and 800/650. The schedules were independent of later buyer actions. The 4,401 cases where both buyers strictly preferred signing formed the common eligible population. We measured whether both strictly preferred refusal at round 8,000.

**H5 · Early repetition.** The sole primary contrast was **+26.20 percentage points** [24.86, 27.54] versus control. Early exceeded late repetition by **24.36 points** [23.00, 25.72] with identical total counts for every offer. Among all cases, just 2.55% of early policies resisted every offer, up from 2.30% under control.

![The primary result and secondary exposure comparisons](figures/m3b/primary.svg)

The mechanism turns on two clocks. Only visits to a particular offer change its action values. Exploration falls with **all** decisions. Presenting the offer earlier can change which actions buyers try. Under constant exploration, matching draws by buyer, offer and visit number forces identical terminal values at equal counts. All 12,800 comparisons matched exactly. See the [proof and counterexample](docs/m3b_theory.md).

The [public protocol commit](https://github.com/ReloadLightly/divide-and-rule/commit/d80e66cc1a39402236b4c979e3ce36cb1b1d7870) preceded production. The [training seal](https://github.com/ReloadLightly/divide-and-rule/commit/d0339a062cc01e84b773402af1b4174dfa7e1898) preceded analysis. This is a prospective Git record without external registration. The [report](docs/m3b_report.md) covers 960 million markets, 972,800 panel matches and 1,824,000 full-menu evaluations.

## Interpretation and limitations

The experiment establishes the effect of scheduled offers under these learning rules. It does not isolate the effect of a completed sale, measure deliberate opponent shaping or quantify how much of M3 the mechanism explains. Every offer was available during training. The test panel covers one supplier population. Constant gain, independent tables, enforceable transfers and permanent partnerships restrict generalization.

In international relations, the model suggests asking whether a coalition of middle powers can resist one familiar inducement yet remain exposed to other forms of economic coercion. The model lacks network control, enforcement costs and domestic politics. It supplies no empirical evidence about states. The next experiment should compare communication with credible joint commitments while matching exposure and testing unfamiliar suppliers and exact best responses separately.

## Reproduce and explore

Use Linux, Python 3.10, Node.js 24 and Make. From the repository root run

```bash
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make verify h3-verify m3-verify m3-check-viewer
make m3b-verify m3b-audit m3b-check-viewer
make m3b-rebuild
```

[Fresh M3b training and archive schema](docs/m3b_reproduction.md) · [M3](docs/m3_reproduction.md) · [M2](docs/h3_reproduction.md) · [M1](docs/reproduction.md) · [Figures in SVG and PDF](figures/m3b/) · [Complete estimates](results/m3b/summary.csv)

## Related research

The economic starting point is [Landeo and Spier (2009)](https://doi.org/10.1257/aer.99.5.1850). We reproduce a computational extension, without claiming a replication of human behavior. The [source audit](docs/source_audit.md) traces the game and relates its institutions to [formal contracts](https://arxiv.org/abs/2208.10469) and [voluntary commitment](https://proceedings.mlr.press/v258/zhu25b.html). The [M3 literature review](docs/m3_literature.md) covers opponent shaping and replay. The [M3b review](docs/m3b_theory.md) connects independent learning, equilibrium selection, exploration schedules and curriculum learning.
