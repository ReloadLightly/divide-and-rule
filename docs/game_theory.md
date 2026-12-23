# The one-market game

**Joint rejection becomes a Nash equilibrium of the 1,100/100 offer at a transfer rate of $1/11$. It becomes risk dominant only above $1/6$.** Even at 50% sharing, joint acceptance remains a strict equilibrium of every offer. These statements concern the decision after the offer has been announced. They do not specify which offer the supplier makes or which agreement the buyers choose.

The [complete exact tables](../results/game_theory.csv) give payoffs, unilateral gains, equilibria and supplier comparisons for every offer at all eleven effective rates plus both analytical boundaries. They use the reconstruction in [game.py](../divide_rule/game.py). The [source audit](source_audit.md) distinguishes the economic model from the added transfer institution.

## Timing and information

A market is a finite game with public offers and simultaneous moves at each buyer stage. The institution and specified transfer rate $s_0 \in [0,1/2]$ are common knowledge.

1. Under voluntary sharing the two buyers separately choose In or Out. Only two In votes activate sharing. The public flag $h$ reports the result, without revealing the individual votes. Under mandatory sharing $h=1$ automatically. Without an institution $h=0$. The effective rate is $s=h s_0$. Mandatory zero and voluntary zero have the same terminal payoff rule, but only the latter has a vote and two reachable public flags.
2. The supplier sees $h$ and chooses $(x,y)$ from $\{100,650,800,1100\}^2$ subject to $x+y\le1950$. Only $(1100,1100)$ is infeasible.
3. Both buyers see $h$ and the ordered pair $(x,y)$. Each decides whether to accept (A) or reject (R) without seeing the other decision. Transfers are automatic after these decisions, including payments to a rejecting buyer. The market terminates.

The theoretical exercise holds monetary preferences fixed, assumes risk neutrality and treats one encounter in isolation. Repeated training updates action values across encounters. The formal analysis does not impose an equilibrium on those updates.

## Acceptance subgame

Set $r_A=(1-s)x$, $r_B=(1-s)y$, $t_A=sx$ and $t_B=sy$. In each cell the payoffs are ordered as buyer A, buyer B, supplier. In an action code such as AR the first letter gives buyer A's decision.

| A acts by row, B by column | Reject | Accept |
|---|---|---|
| **Reject** | $(1000,1000,0)$ | $(t_B,r_B,1950-y)$ |
| **Accept** | $(r_A,t_A,1950-x)$ | $(r_A+t_B,r_B+t_A,1950-x-y)$ |

The sum over the three agents is 2,000 for RR and 1,950 otherwise. RR uniquely maximizes both that sum and combined buyer income, since even the highest feasible pair pays only 1,900. These are modeled totals. They omit any surplus accruing to parties outside this game. The supplier strictly prefers any realized acceptance to RR. One buyer can also individually prefer signing, so the aggregate optimum need not be a Pareto improvement.

### Individual deviations and pure equilibria

Against rejection, the gain to buyer $i$ from accepting is $r_i-1000$. Against acceptance it is $r_i>0$ because the incoming transfer is the same either way. If the other buyer accepts with probability $q$, this gives

$$
\Delta_i(q) = r_i-1000(1-q).
$$

Accept for a positive gain, reject for a negative gain, and either action or any mixture at zero.

* When $r_i>1000$, acceptance strictly dominates rejection. At equality it weakly dominates rejection. When $r_i<1000$, neither action dominates. Rejection never dominates acceptance on this menu.
* AA is always a strict Nash equilibrium. In AR or RA the rejecter can profitably sign too, so neither is an equilibrium.
* RR is a Nash equilibrium exactly when $\max(r_A,r_B)\le1000$. It is strict if the inequality is strict. If either retention exceeds 1,000, iterated best response to the dominant action leaves AA as the unique equilibrium.

### Randomized decisions

Let $p_A,p_B$ denote independent probabilities of acceptance. Each buyer's indifference condition pins down the **other** buyer's probability. When both retentions are below 1,000 the unique interior equilibrium is

$$
(p_A,p_B)=\left(1-\frac{r_B}{1000},1-\frac{r_A}{1000}\right).
$$

Both numbers lie strictly between zero and one. There is no additional partially mixed equilibrium in this region because a pure opponent induces a strict preference. A strictly dominant action also rules out mixing.

If $r_A=1000$, then $r_B<1000$ on this menu. In addition to AA there is a whole segment of equilibria with $p_B=0$ and $0\le p_A\le1-r_B/1000$. Buyer A is indifferent while B still weakly prefers rejection. Swap letters for the reversed case. RR is the endpoint at zero. Eliminating weakly dominated strategies would discard these equilibria, so the classification retains them.

### Risk dominance and the asymmetric offer

For two strict coordinating equilibria, compare the products of unilateral deviation losses, the asymmetric two-player risk-dominance test described by [Goeree and Holt, 2005, footnote 3](https://econweb.ucsd.edu/~jandreon/Econ264/papers/Holt%20Goeree%20GEB%202005.pdf#page=3). RR has the larger product exactly when

$$
(1000-r_A)(1000-r_B)>r_A r_B
\quad\Longleftrightarrow\quad
(1-s)(x+y)<1000.
$$

Equality is a tie. The reverse strict inequality favors AA. We leave this comparison undefined with a weak or missing RR equilibrium. At 50% every feasible pair has retained sum at most 950, so RR is then risk dominant everywhere. This criterion does not imply that either learning agent will select it.

For $(x,y)=(1100,100)$, the matrix specializes to the following.

| Action | Buyer A | Buyer B | Supplier |
|---|---:|---:|---:|
| RR | 1000 | 1000 | 0 |
| AR | $1100(1-s)$ | $1100s$ | 850 |
| RA | $100s$ | $100(1-s)$ | 1850 |
| AA | $1100-1000s$ | $100+1000s$ | 750 |

Three different comparisons matter.

| Comparison | Equation for equality | Implication |
|---|---|---|
| Incentive to sign alone | $1100(1-s)=1000$ | At $s=1/11$, RR becomes a weak equilibrium. Above it RR is strict. |
| Buyer Pareto ranking of RR and AA | $1100-1000s=1000$ | At $s=1/10$ the high buyer is indifferent between these two outcomes. Above it both prefer RR. |
| Product of deviation losses | $1200(1-s)=1000$ | At $s=1/6$ the products tie. Above it RR is risk dominant. |

At $1/11$ the segment runs from $(0,0)$ to $(10/11,0)$. At $1/6$ the interior probabilities are $(11/12,1/12)$. The five-point experimental grid brackets both candidate thresholds. It cannot measure their exact locations. The tests separately recover the two roots from payoff differences and verify their signs on either side with rational arithmetic.

## Supplier decision

Fix the observed flag and a continuation for each offer $k=(x,y)$. Under independent buyer decisions with conditional acceptance probabilities $(p_k,q_k)$, expected profit is

$$
\pi_k=1950(p_k+q_k-p_k q_k)-x p_k-y q_k.
$$

The supplier can mix arbitrarily among the maximizers. For correlated actions replace $p_k q_k$ by the joint acceptance probability. A deterministic frozen pair is a special case. Rank all offers eliciting a signature by the sum of **accepted** payments, smallest first. Every such offer yields positive profit because even the maximum feasible payment is below 1,950. If the pair always refuses, all offers tie at zero. Discovering any exploitable offer is therefore weaker than finding a profit maximizer. A profit maximizer against a frozen pair can exploit a unilateral signature even though that outcome would fail a buyer equilibrium test.

No offer dominates another against unrestricted contingent responses. For either candidate it is possible to induce acceptance there and refusal elsewhere. Under equilibrium continuations there are additional restrictions.

* If every continuation plays AA, the supplier uniquely selects $(100,100)$ for profit 1,750.
* If buyers play RR wherever it is an equilibrium and AA elsewhere, below $1/11$ every offer containing 1,100 forces AA. The cheapest such offers are the two orientations of 1,100/100 for profit 750. At or above $1/11$, all continuations can play RR and every offer then earns zero.
* More generally, restricting to pure buyer equilibria, the second rule minimizes supplier profit offer by offer. Its maximum gives a lower bound on equilibrium supplier profit. A candidate AA outcome can be supported precisely when its profit clears or ties this bound. Choose that continuation there and the minimizing rule elsewhere. Below $1/11$ this requires $x+y\le1200$ and no RR outcome can be supported at the supplier stage. At or above the threshold **every** offer can be supported with either AA or RR. A supportable path only requires one credible equilibrium continuation for each alternative offer.

These are conditional on a given institution. For a profile containing mixed continuations, use the same maximization of $\pi_k$ after inserting each chosen equilibrium's probabilities. The supplier observes the public agreement state and has no buyer identity signal. Knowing a particular frozen pair's full contingent policy for an analytical best response gives the analyst more information than a trained supplier receives.

## Voluntary agreement

Fix continuation strategies that depend only on the public flag and the offer, as in the reference. Write $V_i^0,V_i^1$ for buyer $i$'s continuation values at each flag after accounting for the supplier's choice and any mixing. Three vote profiles yield $V_i^0$ and only (In, In) yields $V_i^1$. If the other buyer enters with probability $u_j$, the gain from entering is

$$
u_j (V_i^1-V_i^0).
$$

This gives the full best-response test, including mixed votes. A positive gain requires entry, a negative gain requires staying out, and at zero any entry probability is optimal. In particular, (Out, Out) is always an equilibrium. (In, In) is an equilibrium if both differences are nonnegative. With only one entrant, the nonentrant's difference must be nonpositive. Fully interior voting requires both differences to vanish.

For instance, under RR wherever possible and AA elsewhere, a pact above $1/11$ can lead to 1,000 each while the inactive supplier selects a split. If both split orientations are equally likely, each inactive buyer expects 600 and both favor activation given an entering partner. If the inactive supplier always favors A, that buyer instead expects 1,100 and can veto. Zero transfers can still produce different learned continuations across flags. The vote calculation assumes the specified public continuations, including after deviations. It makes no uniqueness claim for richer strategies conditioned on remembered private votes.

## Verification and interfaces

Run these commands at the repository root with the project environment active.

~~~bash
python -m divide_rule.theory
python -m unittest discover -s tests -p 'test_game*.py' -v
~~~

[theory.py](../divide_rule/theory.py) uses exact fractions. In the CSV, payoffs use an action code followed by the recipient. The gains are for switching from rejection to acceptance. In rows labeled **segment_from_RR**, the probability columns give the far endpoint of the segment. The two **BR** columns indicate maximizing offers for the stated continuation rules. The **supportable** columns refer to pure equilibrium continuations at the supplier stage. Inactive institutions use the zero-rate rows.

The lightweight API submits both buyer actions in a single call. With a 50% pact and only the first buyer signing, both receive 550.

~~~python
from divide_rule.game import BUYERS, OFFERS, SUPPLIER, Game

market = Game(share=0.5, regime="optional")
market.step(dict.fromkeys(BUYERS, 1))
market.step({SUPPLIER: OFFERS.index((1100, 100))})
market.step({BUYERS[0]: 1, BUYERS[1]: 0})
assert tuple(market.rewards.values()) == (550, 550, 850)
~~~

[The PettingZoo AEC adapter](../divide_rule/env.py) uses the same transitions. Each agent observes an integer vector containing the stage (0 vote, 1 offer, 2 acceptance, 3 terminal), active flag and both amounts. Unknown entries are −1. The supplier action is a zero-based offer index. Buyer action 1 enters or signs and 0 declines. The adapter buffers simultaneous submissions privately. No observation, rendered state, reward or information field exposes the first submission while the other is pending. Each agent receives its terminal reward before removal.

~~~python
from divide_rule.env import env

market = env(share=0.5, regime="optional")
market.reset(seed=42)
for agent in market.agent_iter():
    obs, reward, done, truncated, info = market.last()
    action = None if done or truncated else market.action_space(agent).sample()
    market.step(action)
market.close()
~~~
