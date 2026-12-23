# M3b prospective statistical specification

This plan accompanies the [protocol](m3b_protocol.md), [configuration](../configs/m3b.json), [frozen-policy scoring](../divide_rule/m3b_eval.py) and [analysis](../divide_rule/m3b_analysis.py). The earlier [M3 transitions](m3_retrospective.md) motivate the experiment and remain exploratory.

## The one confirmatory test

**H5** predicts that early repetition increases final strict joint preference for refusal among initially vulnerable observations. One observation is a pair and an ordered offer, either 650/800 (index 6) or 800/650 (index 9). At the end of round 1,000, compute each buyer's margin $Q(\mathrm{sign})-Q(\mathrm{refuse})$ on each offer from the shared checkpoint. Positive means A and negative means R, in first and second buyer order. Any exact zero places the observation in a separate tie category. No tie-breaking draw or tolerance enters this classification. Apply the same rule after the last update at round 8,000.

Within block $b$, let $I_{bio}$ indicate strict AA at the checkpoint for pair $i$ and orientation $o$. Let $Y_{bio}(z)$ indicate terminal strict RR under schedule $z$. The standard exploration comparison uses early repetition E and control C. Set

$$
N_b=\sum_{i,o} I_{bio},\qquad
D_b=\sum_{i,o} I_{bio}\{Y_{bio}(E)-Y_{bio}(C)\},\qquad
\widehat{\theta}=\frac{\sum_b D_b}{\sum_b N_b}.
$$

The population target is $\mathbb{E}[D_b]/\mathbb{E}[N_b]$ over independent blocks of this simulator. Each eligible pair-offer has equal weight. Both orientations can qualify for one pair. All final states except RR score zero, including ties. Terminal AA persistence and asymmetric outcomes are measured separately. Multiply probability contrasts by 100 for percentage points.

The same checkpoint, common background and coupled offer-specific draws expose each eligible observation to both schedules. The effect concerns replacing 140 nonfocal slots in rounds 1,001–2,000 under this design. The focal tables update only on focal visits, whereas changes in full-menu outcomes can also arise from displaced offers. The untreated live continuation is a descriptive reference with adaptive suppliers.

## Independent units and uncertainty

Each of 800 independent blocks contains eight pairs. Preserve all pairs, orientations, checkpoints, donor histories, branches and the shared evaluation panel within a block. Generate 20,000 vectors of 800 uniform block indices with replacement using NumPy `default_rng(91000000).integers(0, 800, size=(250, 800))` in 80 consecutive batches from one generator. Retain index multiplicities and use the same resamples for every interval. In each replicate sum **both** $D_b$ and $N_b$ including repeated blocks and divide anew. Blocks with no eligible observations contribute two zeros and remain in the sampling frame.

Use the two-sided 95% percentile interval at 0.025 and 0.975 with linear quantile interpolation. A strictly positive interval supports escape (H5), a strictly negative interval supports entrenchment relative to C, and any interval containing zero is inconclusive. No equivalence test is planned. Only the pooled standard E−C estimate conditional on AA and measured at round 8,000 determines this verdict.

For diagnostics the block influence values are $(D_b-\widehat\theta N_b)/\overline{N}$. Report their sample standard deviation, its value divided by $\sqrt{800}$ as the Monte Carlo standard error across simulated blocks, and a normal interval using the standard normal 97.5th percentile. Use the corresponding numerator and denominator for every other ratio or contrast.

When the original denominator vanishes, leave the estimate undefined. If any bootstrap replicate has a zero denominator, report the number of such replicates, withhold the entire percentile interval for that stratum and issue no decision for an unavailable primary interval. Sparse strata or zero observed events may yield degenerate bootstrap intervals. These cannot establish zero population risk. Fail closed on missing, duplicate, corrupt or invalid blocks. Restore the exact allocated seeds and verify the entire archive before analysis. No imputation, seed replacement or selective exclusion is allowed.

## Secondary and descriptive results

All secondary intervals use pointwise coverage without a multiplicity adjustment. They characterize mechanisms and sensitivity. No additional confirmatory claims follow from them.

* Estimate all five terminal probabilities conditional on each of AA, RR, AR, RA and tie. AA→AA measures persistence and RR→AA measures creation of strict joint signing. Also summarize all observations regardless of checkpoint status. Report both orientations individually and pooled.
* For the full cohort and pre-intervention AA stratum, report each buyer's terminal Q margin and post-checkpoint visit count. Measure sustained refusal at the **closing visit** of the first run of 20 consecutive post-checkpoint focal visits with strict RR immediately after each update. Other offers leave this streak unchanged. Report attainment by the horizon and mean elapsed rounds from the checkpoint to attainment, restricted to 7,000 for an uncompleted run. A reversal requires subsequent strict AA at any later focal visit. Its incidence includes everyone in the baseline stratum, scoring zero for never attaining. Timing depends in part on opportunities to observe the offer.
* At rounds 1,000, 1,500, 2,000, 2,500, 3,000, 3,500, 4,000, 5,000, 6,000, 7,000 and 8,000 report state probabilities, both margins and mean cumulative post-checkpoint visits. Include pointwise intervals for RR among initially AA observations. These trajectories describe exposure and learning over time.
* Score the saved greedy policies with their frozen tie decisions. Across all 15 offers report the number with at least one signature (`holes`), refusal against every offer (`robust`) and minimum combined buyer return. Evaluate refusal, unilateral and bilateral signing, each buyer's return, total buyer return and supplier profit under uniform menu weights, all eight independent held-out suppliers with repetitions, and an exact profit-maximizing supplier choosing the lowest index on ties. Verify held-out refusal separately using empirical offer weights. Score each unique live policy once, reusing its scores for its two checkpoint strata.
* Report E−C, L−C and E−L under standard, high (`H`) and constant (`K`) post-checkpoint schedules. E−L compares early and late timing at equal whole-menu counts. Report the high minus standard change for E−C and E−L. Constant-exploration KE and KL must match exactly on every terminal Q entry and frozen action across all 12,800 comparisons. Any mismatch is an implementation failure. Interim margins and event times can differ.

## Machine-readable record

`primary.json` contains the primary estimate, verdict and budget. `primary_blocks.csv` records eligible counts, arm-specific AA→RR counts and E−C differences. `outcomes.csv.gz` contains pair-offer-arm scores. `summary.csv` provides estimates, paired contrasts and intervals in raw probability, count, round or payoff units. `transitions.csv` contains the complete transition matrices and `trajectories.csv` the landmark summaries. Blank cells denote unavailable or unscheduled quantities.
