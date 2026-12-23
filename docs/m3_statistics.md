# M3 prospective statistical specification

The [design](../configs/m3.json), [frozen evaluation](../divide_rule/m3_eval.py) and [analysis](../divide_rule/m3_analysis.py) implement this specification. The [retrospective H3 decomposition](h3_retrospective.md) motivates three secondary offers. No H3 observation enters an M3 estimate.

## Primary effect

One observation is an independent block of eight permanent buyer pairs per arm, both live suppliers' populations, the resulting two sets of offer sequences, their independent replay recipients and one fresh test panel. Every complete block receives weight 1/800. The four populations in a block are dependent. No buyer, supplier, offer or match counts as an independent replicate.

Let $r_{bti}(k)$ equal one if both frozen buyers of pair $i$ in treatment $t$ of block $b$ refuse ordered offer $k$, and zero otherwise. Let $K_{bj}$ be the offer of frozen held-out supplier $j$. Evaluate all 64 cells per arm and independently verify each row via the empirical offer frequencies $w_{bk}$ of that block's eight suppliers.

$$
R_{bt}=\frac{1}{64}\sum_{i,j} r_{bti}(K_{bj})
      =\sum_k w_{bk}\frac{1}{8}\sum_i r_{bti}(k).
$$

The weights retain all duplicate offers. All four arms share the panel. Neither equations nor evaluations feed information back to training. Calculate the following differences separately within each block.

| Key | Difference | Meaning |
|---|---|---|
| `live` | B − A | Live rotation penalty or gain |
| `replay` | D − C | Rotation effect carried by the donor histories to independent learners |
| `fixed` | A − C | Live minus replay for fixed assignments |
| `rotating` | B − D | Live minus replay for rotating assignments |
| **`feedback`** | **(B − A) − (D − C)** | Difference in the two rotation effects, equivalently rotating minus fixed live–replay differences |

**H4 concerns only the mean of the 800 feedback differences in held-out joint refusal.** The target expectation averages over the complete seed-generating design, including donor and panel learning. A negative effect means a more adverse rotation contrast in live learning than for independent buyers replaying the same histories. A positive effect means attenuation. The same histories are necessarily endogenous to the donors' behavior. Only the donor's random stream is coupled to the production of its own history. A replay preserves exposure including the responses induced by someone else's behavior. A difference can result from stream–history dependence and how this changes under rotation. It cannot demonstrate intentional shaping, identify an individual supplier's causal contribution or separate timing from other properties of exposure.

## Uncertainty and decision

Use NumPy `default_rng(31000000)`. Draw 20,000 samples in row order, each of 800 block indices with replacement from 0 through 799 using `integers(0, 800)`. Keep all arms, panel memberships and donor–recipient links together. Use identical indices for every variable and contrast. For memory efficiency, draw batches of 250, compress each draw to block multiplicities, and restart the identical stream for successive slices of 192 columns. The [bootstrap helper](../divide_rule/h3_analysis.py) accepts the M3 seed and draw count explicitly. The [test](../tests/test_m3_analysis.py) also checks direct indexing.

Report the mean, linear 2.5th and 97.5th percentiles of bootstrap means, sample block SD with divisor 799, Monte Carlo SE equal to SD divided by $\sqrt{800}$, and the diagnostic normal interval given by the mean plus or minus $\Phi^{-1}(0.975)$ times this SE. Rates are fractions on disk. Multiply rate estimates and limits by 100 for percentage points.

* Upper endpoint strictly negative supports H4.
* Lower endpoint strictly positive gives evidence in the opposite direction.
* An interval touching or spanning zero is inconclusive. This does not establish equivalence.

Apply this decision once, using the unrounded bootstrap limits. All other intervals are pointwise descriptive 95% intervals, with no simultaneous error guarantee. They do not decide H4. Retain all blocks. Do not extrapolate beyond the prespecified learner, intervention and distribution of frozen test suppliers.

## Secondary measures

For every pair evaluate each of the 15 ordered offers once. The panel, targeted offers and best response all index this same table. For each evaluation mode save joint refusal, unilateral and bilateral signing, each buyer's return, their sum and supplier profit. Average within pair first, then over the eight pairs.

| Mode or metric | Definition |
|---|---|
| `heldout` | Mean over the eight independent suppliers |
| `uniform` | Equal weights over all 15 offers |
| `targeted` | Equal weights on 1,100/100 and 100/1,100 |
| `br` | Offer maximizing supplier profit against that pair, using the first menu index on a tie |
| `robust`, `split_both` | Refuses every offer or both targeted orientations respectively |
| `holes` | Number of offers with a signature |
| `min_buyers` | Minimum combined buyer payoff over all offers |
| `non_ne` | Uniform fraction of offers with a unilateral signature |
| `inferior` | Uniform fraction with joint signing, a strict equilibrium Pareto-inferior to refusal for the **buyers** |
| `qdiff_A`, `qdiff_B` | For the respective buyer, mean across offers of the final value for signing minus that for refusing |

The four mode names alone denote refusal. Suffixes `_single`, `_both`, `_A`, `_B`, `_buyers`, `_profit` give one signature, two signatures, first and second buyer payoffs, combined return and supplier profit. The suffixes A and B denote buyer roles regardless of arm. At 50% sharing both joint actions are strict equilibria at every offer, so the unilateral count exhausts pure acceptance equilibrium violations. The supplier receives positive profit on every sale. Refusing its exact best response therefore coincides with all-offer resistance. The Q differences are learned estimates under the observed history, distinct from the true payoff gain from a unilateral deviation.

## Secondary offer decomposition

For all 15 menu entries, with particular attention to **650/650, 650/800 and 800/650**, apply every contrast above to the fraction of pairs jointly signing at that offer. This tests descriptively how often feedback changes selection of the inferior buyer equilibrium. Compute the same contrasts for joint refusal, unilateral signing, profit and each buyer's value difference. The menu denominator is always eight pairs per arm per block, including blocks whose test panel never presents the offer.

For each block and arm, the additive contribution of offer $k$ to held-out refusal is $w_{bk}$ times its refusal fraction among eight pairs. For uniform refusal use weight $1/15$. Replace refusal by profit for the profit decomposition. Apply the within-block contrasts to these contributions before averaging. A negative contribution to the primary difference indicates fewer joint refusals attributable arithmetically to that offer in the interaction. The sum across offers recovers the corresponding total contrast. Weight **within** block to preserve the panel and its matches. No ratio is defined conditional on presenting a rare offer.

## Machine-readable output

* `primary.json` reports the budget, sole primary result and decision. `summary.csv` reports all arm and contrast estimates with `mean,lo,hi,sd,mcse,normal_lo,normal_hi`.
* `blocks.csv` and `contrasts.csv` preserve empirical distributions at block level. `pairs.csv.gz` retains the pair scores. `matches.jsonl.gz` records the panel and each arm's 8×8 joint-refusal matrix, reweighted score, 8×15 menu decisions (twice the first buyer action plus the second) and best-response indices.
* `offer_blocks.csv.gz` gives within-block arm totals. `offers.csv` aggregates these with signed contrasts. `presentations` always reports the common number of held-out buyer-pair matches for that offer, including on contrast rows. The prefixes `heldout_` and `menu_` on `rr,single,both,profit` indicate counts or profit sums under that exposure. `qsum_A` and `qsum_B` sum value differences over pairs.
* In `offers.csv` the unprefixed `rr,single,both,profit,qdiff_A,qdiff_B` are pair means for one offer. Fields ending in `_contribution` are additive terms in the corresponding aggregate rate or profit. `offer_summary.csv` gives the same ten means and their paired uncertainty by offer and comparison. Menu indices follow [OFFERS](../divide_rule/game.py).
