# M5 · Sensitivity to the panel distribution

Exploratory analysis devised **after registration**, while production and scoring were in progress. The pilot was known. There is no change to H7, no exclusion and no new independent experimental unit. Use this supplement to challenge generalization after the primary analysis and full replay.

## Panel reuse

For each contrast below let $x_{bk}$ denote the change in refusal at offer $k$ within block $b$ averaged over 16 recipients. Let $w_{bk}$ be that block's offer frequencies among its eight independent test suppliers. The registered panel difference averages $x_b^\top w_b$. In expectation this agrees with $\bar x^\top\bar w$ because panel learning is independent of every recipient. The latter weights every learned pair by the same pooled distribution. Their difference equals the trace of the empirical cross covariance with divisor $B$. Estimate uncertainty in the pooled quantity by deleting each original block once, including its panel, and taking the usual jackknife SE with factor $(B-1)/B$ on the sum of squared deviations of the deleted estimates. All cross-products reuse the same training and evaluation agents.

Check the fixed advantage for 111, 000, all versus none, middle versus outside, middle alone versus none and late alone versus none. Compare their estimates on the pooled and uniform distributions and examine all 15 rows, including those rarely visited by test suppliers.

## Moving test probability

Holding estimated policies fixed, how much would the test weights have to change to bring an observed difference to zero? This is a local sensitivity analysis. A deliberately reweighted distribution need not be obtainable by training the original supplier.

Let $z_k$ be the empirical mean row difference times the sign of the original pooled effect. Set $p=\bar w$. Minimize total variation $\tfrac12\sum_k |q_k-p_k|$ over probability vectors $q$ satisfying $q^\top z\leq0$. Move probability from the highest $z$ rows first to a minimum row. Ties use menu index. This is optimal since at fixed mass moved, the largest reduction uses the smallest available recipient value and the largest available donor values. A zero contrast needs no shift. If every $z_k$ is positive, no feasible shift exists.

As an independent lower bound, for any $h>\min z$,

$$
p^\top z-q^\top z \leq \sum_k p_k(z_k-h)_+ + (h-\min z)\operatorname{TV}(p,q).
$$

The first term allows all reductions above $h$, and the second bounds the remaining reduction per unit of displaced probability. Taking $h$ equal to the last donor's value makes the lower bound on required total variation sharp.

The threshold is optimized on this archive, so it can overstate sensitivity. Also use just the first half of the independent blocks to choose weights, moving up to 0.05 total variation (one offer in twenty) in the most adverse direction for the first-half estimate. Compare the same original and shifted first-half distributions on the remaining blocks. This split is diagnostic, since all blocks enter the main analysis. It creates no new confirmatory evidence.
