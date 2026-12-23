# M3 · Do adaptive adversaries discover or create strategic vulnerabilities?

**Prospective protocol v1 · 23 December 2026 UTC.** This public Git record uses the annotated tag [m3-protocol-v1](https://github.com/ReloadLightly/divide-and-rule/tree/m3-protocol-v1). It has no external registration or third-party timestamp service. The final report will link the exact protocol and training commits. The [configuration](../configs/m3.json), [statistical specification](m3_statistics.md), [literature and identification note](m3_literature.md) and the numerical sources listed in the [lock](../configs/m3-lock.json) form a single specification.

## Why replay?

The fixed/rotating comparison in [M2](h3_report.md) changes both buyers' exposure and suppliers' opportunities to specialize. The [retrospective decomposition](h3_retrospective.md) identifies consequential deals but cannot distinguish feedback from exposure. A buyer pair's early choices may determine which offers the supplier repeats. Repetitions then arrive under a changing exploration schedule. Rotation can transmit the consequences of early choices from one pair to others.

**H4** predicts a more negative rotation effect on held-out joint refusal during live learning than under independent replay. For each block define $R_A,R_B,R_C,R_D$ as the four means of 64 frozen tests. The sole primary estimand is

$$
\Delta_{\rm feedback} = \mathbb{E}[(R_B-R_A)-(R_D-R_C)].
$$

A and B are live. C receives A's exact offer history, D receives B's. A and C use the history produced under fixed assignment. B and D use the rotating history. A negative value means that reciprocal coupling makes the rotation contrast more adverse. A positive value makes it more favorable. The [statistical specification](m3_statistics.md) fixes the interval, direction, decision, secondary comparisons and edge cases. A two-sided 95% interval entirely below zero supports H4. One entirely above zero gives evidence in the opposite direction. All other results are inconclusive. No equivalence claim follows from including zero.

For a fixed offer stream and fixed buyer random streams, induction over the 8,000 updates gives the same buyer policy whether a live supplier or a recorder delivers the stream. Experimentally we **break the dependence** between the history and the buyers who learn from it. A live history is still a product of adaptive learning. Replay recipients receive each offer at its original time, yet their actions never affect what comes next. The two buyers continue to influence each other. Live–replay differences include selection of a history by its donor buyers' random learning paths. The replay rotation effect bundles all differences between the two endogenous history distributions. This design does not separately randomize order, timing, frequency, initial beliefs or information. It identifies neither intention nor a direct psychological response to an adversary.

Interpretation requires interchangeable independent streams across donor and recipient roles, no information about assignment or the source of offers in buyer policies, the same learning transitions conditional on offers, common independent panel sampling and no interference **between** blocks. Within-block spillovers through rotating suppliers are part of the treatment. A zero interaction could coexist with common feedback effects in both regimes.

## Markets, learning and exposure

Use the [existing game](game_theory.md) with mandatory 50% sharing and the 15 ordered offers in [menu order](../divide_rule/game.py). There is no vote. The supplier observes only the active agreement and chooses once. Both buyers observe both offers, choose simultaneously and observe their own reward. Joint rejection (RR) pays 1,000 each and zero to the supplier. Otherwise the buyers split total accepted payments equally and the supplier earns 1,950 less those payments. In replay this last amount is an accounting quantity. Replay has no acting supplier.

In each of 800 entirely new independent blocks train the following populations from zero.

| Arm | Buyers | Supplier input | Markets per block |
|---|---|---|---:|
| A | Eight permanent pairs | Eight fixed learning suppliers, pair i meets supplier i | 64,000 |
| B | Eight permanent pairs | Eight learning suppliers rotated using the M2 algorithm | 64,000 |
| C | Eight new permanent pairs | Exact A sequence per corresponding pair | 64,000 |
| D | Eight new permanent pairs | Exact B sequence per corresponding pair | 64,000 |
| H | Eight further independent pairs | Eight further fixed learning suppliers for evaluation | 64,000 |

Each B cycle independently permutes pair positions, supplier labels and cyclic shifts. Exactly one shift is used per round and all eight are used once per cycle. This gives every pair 1,000 encounters with each supplier. The learner's table, stream and clock follow the supplier. Every active agent makes exactly 8,000 decisions. Corresponding arms reuse starting seeds only as specified below. They share no values. No historical experimental subject is reused.

Each agent uses the existing [tabular Monte Carlo functions](../divide_rule/learning.py) to update its own selected entry by $0.08(r-Q)$. The schedule is $0.02+(0.60-0.02)(1-t/8000)$ at own decision $t=0,\dots,7999$. Preserve Python binary64 arithmetic and draw order. With probability epsilon explore uniformly. Otherwise select a maximal estimate with a random binary tie or reservoir sampling among tied offers. Resolve one greedy action per reachable state once at freeze using the continuing stream, including the zero-epsilon draw, in menu order for each buyer. No evaluation updates. C and D read bytes alone. No donor actions, rewards, RNG states, votes or value estimates are inputs.

## Stream allocation

Use CPython 3.10 `random.Random` per agent. Block b, 0 to 799, uses base 20,000,000 + 128b and these offsets.

| Offsets | Role | Matching |
|---|---|---|
| 0–7, 8–15 | Left, right buyers | A and B |
| 16–23 | Suppliers | A and B |
| 24–31, 32–39 | Fresh left, right buyers | C and D |
| 40–47, 48–55, 56–63 | Held-out left, right, supplier | H only |
| 64 | Balanced assignment | B only |
| 65–127 | Unused | Reserved |

Development uses base 30,000,000 + 128b. Inference uses NumPy `default_rng(31000000)` with 20,000 common draws of 800 whole blocks. The ranges exclude M1, M2 and their development seeds. Each [allocation hash](../configs/m3-allocations.csv) covers a sorted compact JSON map without newline and the 64,000 raw bytes of round-major B supplier IDs, pairs 0–7 within each round. Only assignments and seeds are generated for study blocks before publication.

## Descriptive dynamics

Define the histories before inspecting any production behavior. For both A/C and B/D, and each of 650/650, 650/800 and 800/650, include block 0 pair 0. Separately include the first (block, pair) in lexicographic order for each of the two discordant frozen outcomes, live AA versus replay RR and the converse. If a stratum is empty leave it absent. Allow the same pair to illustrate multiple cases. These outcome-selected examples illustrate possible divergence. They have no inferential weight. For detailed figures prioritize the B/D 650/800 examples in the two directions, then available discordances, then anchors.

Reconstruct the selected markets from seeds and history after the seal, verifying equality of tapes, complete estimates and frozen policies. Log visits with one-based rounds, offer, supplier assignment if applicable, epsilon, decisions, rewards, both buyers' post-update values on both actions and the live supplier's updated offer value. Also log block 0 supplier 0's values for all three focal offers and chosen action, customer and profit in every A and B round. Summarize each arm's training behavior in 20 bins of 400 rounds including exploration.

* Label each visit RR or AA only when both post-update tables strictly prefer the corresponding action at that offer. Label any tie or disagreement mixed.
* Mark the first round **closing** 20 consecutive visits to this offer with that same strict preference and at least 18 matching realized joint actions, separately for RR and AA. Leave the marker blank if absent. A late final action alone is insufficient.
* Count transitions between consecutive strict joint preferences after dropping mixed visits. Report final uninterrupted preference run length in visits, including mixed if it ends mixed. Also report timing and counts of actual joint actions. A persistent window may later reverse. None of these diagnostics proves convergence.

## Execution, checks and publication order

1. Test synthetic data and disjoint development seeds. Compare live training against the uninstrumented H3 learner with the same streams and schedules. For implementation verification only, use the original buyer streams on both full development histories to reproduce all 128,000 buyer-pair decisions, rewards, updates, tables and greedy choices. This self-replay is separate from the experimental C and D arms.
2. Publish this record, numerical code, tests, commitments and source hashes to GitHub. Check the branch and annotated tag targets before the first production training call. Prepare visualization, reproduction aids and narrative separately. No tuning or changing statistical decisions after outcomes.
3. Run the full 256,000,000 markets. Save each completed block atomically and resume from validated checkpoints only. Each offer uses one unsigned byte (0–14), 64,000 per live arm, A before B in each block. Store the compressed offer shards, final Q tables, frozen choices, per-block hashes, and an ordered seal covering all 800 blocks. Verify actual counts, donor–recipient chronology and terminal policies structurally. No panel tournaments or performance inspection during training. Publish and verify the training seal before opening evaluation.
4. Use every frozen H supplier, including duplicates, in each arm. Verify all 204,800 panel matches by enumeration and distribution weighting. Run all 384,000 full-menu probes. Apply the [planned block bootstrap](m3_statistics.md). Check independently with [separate code](../scripts/check_m3.py) reading the policies and offer bytes. No subject exclusion or adaptive stopping. Reconstruction and validation markets never enter the sample size.
5. Stop on incomplete, nonfinite or inconsistent data. Diagnose before rerunning with identical seeds, with no selection on performance. A consequential numerical defect requires a public versioned amendment and regeneration of affected results. Publish all findings, including null and contrary findings, source hashes, data, analysis, figures and reproduction instructions.
