# When do learners need to experience a joint action?

Analytical observation made during review after the M4 analysis. It is independent of the sampled sign of the credit effect.

## A restriction on attainable states

Fix an ordered offer. Let $Q_i(A)$ and $Q_i(R)$ be the two action values for buyer $i$ on that row. Both start at zero. The agents update only the actions taken, with the same gain $\alpha\in(0,1]$. Offers and actions may be selected by any rules. Assume an effective transfer share $s$ fixed in $[0,1/2]$ and no transfer of values between offer rows.

Consider the cross-buyer difference $D_i = Q_i(A)-Q_{-i}(R)$. Its sum with $D_{-i}$ equals the sum of the two **own** signing margins.

* When $i$ alone signs for $x_i$, both entries are updated. Thus $D_i'=(1-\alpha)D_i+\alpha(1-2s)x_i$.
* When only the other signs, neither entry changes.
* When both sign, only the first entry changes. It cannot decrease, since the reward from both signing is the maximum that this agent has ever been able to receive for signing. Values are convex combinations of zero and past rewards.
* When both refuse, only the second entry changes. It cannot decrease since the largest unilateral transfer is 550 and joint refusal pays 1,000.

Without any joint refusal, both differences remain nonnegative. Strict preference for refusal by both would give a strictly negative sum. Thus **strict RR requires at least one realized RR** at that offer, for every admissible share. Under equal sharing the additive term in the first case is zero. Without joint signing, both differences then remain nonpositive, so **strict AA requires at least one realized AA** as well.

This is a necessary condition. It neither predicts the final equilibrium from a particular joint event nor requires the last switching visit to contain that event. The result concerns strict values, so a frozen policy using a random tie can differ. The proof is in real arithmetic. The [enumeration](../../tests/test_lab_integrity.py) and [M4 checks](../../scripts/check_m4_accounting.py) separately test the implications in binary64.

## Why equal sharing matters

Start with zero values and have the left buyer sign alone, then the right alone. Neither joint action has occurred. The margins are

$$
  \alpha((1-s)x-sy), \qquad \alpha((1-s)y-sx).
$$

These are both positive precisely for $s<\min(x,y)/(x+y)$. At 650/650 every share below one half permits strict AA on this two-visit path. At one half both tie. At 650/800 the threshold on this path is $13/29$. The [rational test](../../tests/test_lab_integrity.py) checks all 15 offers and 51 transfer rates. Other histories can have different thresholds. This is a counterexample to extending one implication beyond equal sharing, without a prediction of an aggregate discontinuity.

## What this says about repetition

While both buyers strictly favor signing and exploration is independent, the probability of an actual joint refusal at that visit is $(\epsilon_t/2)^2$. At market two this is nearly 9%. At market 8,000 it is about 0.0101%. Conditional on an unchanging strict AA preference and a fixed calendar of encounters, this gives a tempting waiting-time calculation. Care is needed. The preference can change before joint refusal, and the future visit dates themselves depend on actions. A product of survival probabilities evaluated at the realized adaptive dates need not give a valid causal probability.

A more limited argument is exact. After an initial AA at the selected M4 offers, both signing estimates exceed what a single unilateral refusal can put in a zero-valued refusal entry. They are below 80. Both agents therefore switch to RR at the next visit if and only if both explore and refuse. No other offer can affect the four entries before that visit. The decreasing exploration clock and matched first-visit draws give the [upper bound](../../results/lab/m4/first_return.json) used in the M4 review.
