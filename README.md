# Divide and Rule

**Can two learning agents resist a supplier that learns which deal will split them?**

In this exploratory three-agent experiment, buyers who shared payments equally rejected the most obvious unequal deal in every test. Against the supplier they trained with, only **14 of 300 pairs** held out. Changing the supplier while keeping the buyers together raised joint rejection from **4.7% to 66.6%**.

![Joint rejection rates by sharing fraction and supplier under required and voluntary agreements](results/rejection.svg)

[Reference implementation](reference/divide-and-rule.mjs) · [Results for all 22 settings](results/baseline.json) · [Figure generator](reference/figure.mjs)

## The game

Two buyers can each earn 1,000 if both reject an incumbent supplier's exclusive deals. If either accepts, the alternative disappears. Each signer receives the offered payment, and the supplier keeps 1,950 minus the payments it makes.

The supplier chooses an ordered pair of offers from 100, 650, 800 and 1,100, subject to a combined budget of 1,950. Both buyers see both offers and decide simultaneously. Consider an offer of 1,100 to the first buyer and 100 to the second, before introducing any sharing.

| First buyer | Second buyer | First payoff | Second payoff | Supplier payoff |
|---|---|---:|---:|---:|
| Reject | Reject | 1,000 | 1,000 | 0 |
| Accept | Reject | 1,100 | 0 | 850 |
| Reject | Accept | 0 | 100 | 1,850 |
| Accept | Accept | 1,100 | 100 | 750 |

We adapt the offer menu and payoffs from Claudia M. Landeo and Kathryn E. Spier (2009), [*Naked Exclusion: An Experimental Study of Contracts with Externalities*](https://doi.org/10.1257/aer.99.5.1850), *American Economic Review*, 99(5), 1850–1877. The project adds a sharing agreement, learning agents and opponent swaps. The human experiment and its treatment effects are outside the scope of this baseline.

## What the agents learn

A buyer transfers a fixed share of any signing payment to the other buyer, even when only one signs. In the **required** condition this happens automatically. In the **voluntary** condition both buyers must opt in before seeing the offers. The supplier observes whether the agreement is active. Each agent learns from its own realized payoff.

At 50% sharing, signing the 1,100 and 100 deals together gives each buyer 600. Both could earn 1,000 by refusing. Yet if one signs, the other can also gain by signing. Shared interests still leave a coordination problem.

The [reference program](reference/divide-and-rule.mjs) trains independent tabular agents with constant-step Monte Carlo updates. It starts from zero action values, uses a step size of 0.08 and decreases exploration from 0.60 toward 0.02. Each episode is a new market. The policies have no explicit memory of earlier encounters or opponent identities.

We ran 300 seeds per setting for 8,000 episodes each, crossing two agreement rules with 11 transfer rates from 0% to 50%. The same seed indices are used across settings, with fresh learning tables for every run. This gives 52.8 million training episodes.

## What changes when we swap suppliers?

After training, we freeze greedy policies, resolve ties once per decision state and keep the two buyers together. The table reports the fraction of tests in which **both buyers reject**, with required 50% sharing.

| Test | Joint rejections | Rate |
|---|---:|---:|
| Offer 1,100 and 100 in both orders | 600 / 600 | 100.0% |
| Give all 15 feasible offer pairs equal weight | 3,777 / 4,500 | 83.9% |
| Face each of the other 299 trained suppliers | 59,777 / 89,700 | 66.6% |
| Face the supplier from training | 14 / 300 | 4.7% |

Only 14 pairs resisted every feasible offer. Those same 14 pairs were the only ones to resist their original supplier. With voluntary 50% sharing, 116 of 300 pairs activated the agreement and just one pair rejected both offers from its original supplier.

**Interpretation.** The supplier from training picked an offer that elicited at least one acceptance whenever such an offer existed in this setting. That observation is compatible with several learning dynamics. The supplier has only one relevant decision state under required sharing, so it can learn a single successful offer without identifying either buyer. The 89,700 swapped matches reuse the same 300 training runs and cannot be treated as independent samples.

**Next question.** Does training against a diverse set of suppliers increase the fraction of pairs that reject every offer? A comparison needs equal training budgets, fresh seeds and evaluation of both individual payoffs and joint refusal. This baseline compares opponents at evaluation time only.

## Reproduce the baseline

From the repository root, use Node.js 20 or later. No package installation is needed. The reference run used Node.js 24.24.0.

```bash
replay=$(mktemp)
node reference/divide-and-rule.mjs --json > "$replay"
cmp results/baseline.json "$replay"
rm -- "$replay"
node reference/figure.mjs
git diff --exit-code -- results/rejection.svg
```

The reference program also prints a summary table when run without `--json`. Leave `SEEDS`, `ROUNDS` and `GAIN` unset for the published settings. The archived JSON contains aggregate counts and rates. Per-run trajectories and uncertainty estimates remain future work.
