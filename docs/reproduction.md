# Reproduction and data dictionary

Run commands from the repository root. The recorded environment was Linux on WSL2, CPython 3.10.12, Node.js 24.20.0, NumPy 1.26.4, Gymnasium 0.29.1, PettingZoo 1.24.3 and Matplotlib 3.9.4. [requirements.txt](../requirements.txt) pins direct and transitive dependencies for this environment. The game, theory, training, checkpointing and JS comparisons use the Python standard library. The PettingZoo interface, analysis and figures require the corresponding libraries. All computation is local on CPU.

## Three ways to reproduce

### Check the release without retraining

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make verify
```

The [tests](../tests/) include PettingZoo's API test, exhaustive histories and payoffs, exact rational boundaries, JS action values and draw order, checkpoint resumption, resampled tournaments with duplicate groups, archive integrity and H3 allocation. Node 20+ is needed. `make verify` copies the historical sources into a temporary directory, runs Node without overrides and compares both output files byte for byte. It then compares every JS aggregate to the Python replay and checks [release hashes](../results/SHA256SUMS) with GNU sha256sum. These hashes cover the two reference programs, both reference outputs, all frozen-policy archives, derived data and publication files. Logs contain timing and are excluded.

### Rebuild from the frozen policies

```bash
make rebuild
```

This checks 51 existing archives and resumes training only if any are missing. It regenerates theory, group and aggregate outcomes, confidence intervals, post-protocol checks, figures and interactive HTML, then runs the tests. Reanalysis includes 2.4 million supplier-only training markets against frozen buyers. No checkpoint is needed for this short probe. Use `make figures` alone to rebuild just the graphics and HTML, or the individual commands in the [README](../README.md#reproduce-and-explore).

### Train every group from scratch without changing the release

Use a new output path. Keep it to resume an interruption. To run only the historical study, append `--study parity` to the training command. Analysis expects all studies.

```bash
source .venv/bin/activate
run=$(mktemp -d)
echo "$run"
python -m divide_rule.study --root "$run/study" --workers 3
python -m divide_rule.analysis --root "$run/study" --output "$run/analysis"
diff -rq -x .batches results/study "$run/study"
for f in summary.csv groups.csv.gz contrasts.csv probe.csv
do
    cmp "results/$f" "$run/analysis/$f"
done
```

Each worker owns complete trios. The number of workers changes wall time only. At the default 15 groups per batch, a worker writes a gzip checkpoint to a temporary file, then atomically renames it. Completed cells consolidate the batches in seed order and remove only their own redundant batch files. A restart checks metadata, the SHA-256 digest of `learning.py` followed by `game.py`, and ordered seeds. Mismatches fail visibly. Start a separate root after a change in code or parameters. Use only one writer per root. The published `results/study` directory doubles as a read-only input for the release analysis. A rerun with that default root and intact files will report zero training episodes pending.

To create a distinct study, use a separate checkout and change [the design](../configs/study.json). The manuscript analysis, tests, explorer and figures target the published 300-group design. They intentionally assume specific conditions and labels. Exact binary hashes across systems also depend on line endings, library versions, numeric routines, fonts and compression. For other platforms compare parsed policy decisions and numerical outputs as well.

## Implementation

The [finite game](../divide_rule/game.py) has no agent state. The [AEC interface](../divide_rule/env.py) submits buyer moves sequentially through the API while buffering them privately until both arrive. See [usage and action codes](game_theory.md#verification-and-interfaces). The [training loop](../divide_rule/learning.py) specializes these stages for throughput, looking up terminal outcomes computed from the same payoff function. There is no fitting to archive values.

For each market the original sampler consumes any two vote decisions, the supplier choice, then buyer A and B decisions. The same per-trio stream covers all decisions. A binary choice always consumes an exploration draw, with a second draw on exploration or a tie. The supplier's greedy scan draws on each equal current maximum, including intermediate ties. Updates touch each visited action once and use only that agent's return. No memory is added to the observations. The final exploration probability is slightly above the schedule's lower endpoint because the final index is T−1.

At freeze time we sample the votes if relevant, supplier choices at the realized and then opposite flag, and the two buyers' actions in menu order at the realized flag. Only **after** that sequence do we resolve buyer actions at the other flag for completeness. Unreachable rows may be arbitrary ties. A visitor can use a flag it rarely experienced in voluntary training. No reoptimization or random tie resolution occurs inside a tournament.

The original JavaScript and quick parity checks remain independent of the analytical study code. The tests instrument the JS return value in memory to check intermediate action tables on short runs. The full archive only contains historical aggregates. Exact equality of those aggregates does not by itself establish a unique historical policy vector.

## Data dictionary

All paths below are under [results](../results/). Rates are proportions except where a file explicitly uses percentages. Buyer positions are never reordered in an offer. Indices 0–14 follow [OFFERS](../divide_rule/game.py), with A's amount changing slowest and the infeasible pair omitted.

| Path | Contents |
|---|---|
| `baseline.json` and `rejection.svg` | Original JS output and original plot, left unchanged. Shares and rates in this JSON are percentages. |
| `game_theory.csv` | 195 exact rational offer–rate rows with all four outcomes, deviation gains, equilibria and equilibrium-continuation checks. |
| `study/<study>/<regime>-<percent>.json.gz` | One cell with `meta` and 300 ordered `runs`. Full designs are `parity` and `replication`. Additional names follow the [configuration](../configs/study.json). |
| `groups.csv.gz` | 15,300 per-seed rows for all 51 cells. Visitors are averaged within each host. Blank discovery means no vulnerability. Use the policy files to reconstruct fixed-offer or individual visitor outcomes. |
| `summary.csv` | One row per cell and metric, with mean, pointwise 95% percentile limits, number of contributing groups and Wilson limits for selected binary metrics. |
| `contrasts.csv` | Primary and secondary effects. Subtract the named comparison cell if present. Otherwise the metric already encodes the contrast. The level column is the confidence level. |
| `probe.csv` | Each replication buyer seed, its newly trained supplier seed and the frozen supplier's chosen offer. Join to mandatory 50% replication policies to recover outcomes. |
| `diagnostics.csv` | Additional descriptive checks on mandatory 50% after seeing outcomes. Counts of sign-low/refuse-high pairs, minimum visits, fixed-offer maxima, robust pairs and missed sales. The best common offer is selected in sample, separately for profit and frequency, using the first maximizing index. |
| `explorer.html` | Standalone viewer of the two main designs. Open the downloaded file in a browser. Group 1 corresponds to seed 1 or 100001. The default visitor is the one in the episode illustration. |

Each run contains the seed and the following arrays.

* `joins` records A and B opt-ins. Automatic membership is represented by ones. `on` is the realized public bit. `choice` holds the two frozen supplier indices in **off, on** order.
* `a` and `b` hold 15 binary decisions at the realized flag. `other_a` and `other_b` use the opposite flag. One means accept. These are learned greedy policies, sufficient for every frozen counterfactual. To inspect the underlying real-valued tables, rerun `train` with the matching configuration and `return_values=True`.
* `visits` holds 15 offer counts across states. `visits_on` is the subset with an active pact. `curve` contains 20 consecutive equal-length bins of exploration-inclusive joint refusal, average supplier profit and agreement frequency.

### Metric names

`own`, `swapped`, `uniform`, `targeted`, `fixed_X_Y`, `br` and `probe` denote the training supplier, other suppliers, all 15 offers, both asymmetric splits, a named deal, a profit maximizer and the supplier-only retraining test. The unsuffixed metric is joint rejection. Suffixes `_single` and `_both` give exactly one and two signatures. `_A`, `_B`, `_buyers` and `_profit` give individual, combined and supplier returns. A best-response tie uses the first maximizing offer for reporting payoffs. A learned supplier earns full optimality credit for any maximizer.

`active` is pact activation. `gap` is swapped minus own refusal. `profit_edge` is own minus swapped profit. `robust` means zero exploitable offers. `holes` counts exploitable offers. `min_buyers` is the minimum combined return over offers. `regret` is best-response profit minus own profit. `optimal` records zero regret, including robust hosts. `discovery` measures original-supplier success among vulnerable hosts. `probe_optimal` and `probe_discovery` apply the same checks to fresh suppliers trained against frozen responses.

`own_visits`, `other_visits` and `unvisited` count visits to the chosen offer, average visits per alternative and numbers of offers never observed, all at the host's frozen pact state. `non_ne` is the fraction of the 15 acceptance profiles violating a pure Nash condition. `own_non_ne` checks only the actual deal. `continuation_ne` requires every offer's response to be a pure equilibrium and the supplier to maximize profit. For voluntary sharing this checks only the continuation at the realized public state, omitting the preliminary votes and other state.

## Estimation

For n independent groups let $Y_{ij}$ denote a score for host i and supplier j, evaluated at host i's flag. The own mean uses the diagonal. The swapped mean sums all off-diagonal scores and divides by $n(n-1)$. Treatment comparisons use the same hosts. No visitor match is an independent replicate.

For a bootstrap draw let $w_i$ count copies of trio i in n draws with replacement. The resampled visitor score is

$$
\frac{\sum_{i,j} w_i w_j Y_{ij} - \sum_i w_i Y_{ii}}{n(n-1)}.
$$

The subtraction removes each resampled position's own match. Distinct copies of an original group can meet, so the expected resampled visitor score is shifted toward the own mean by one n-th of the gap. This is about 0.20 percentage points at mandatory 50% in the replication. [The implementation](../divide_rule/evaluate.py) factors the numerator by public flag and chosen offer, and [tests](../tests/test_evaluation.py) compare it to explicit tournaments including repeated indices. Group row averages alone would omit supplier-side variation.

Use NumPy default_rng(628013) and 4,000 multinomial weight vectors, each summing to 300. Draws align across paired cells. Report linear percentiles, using the 1.25th and 98.75th for the two primary comparisons, 2.5th and 97.5th otherwise. Conditional discovery recomputes both numerator and denominator in every draw. Suppress undefined replicates if there are no vulnerable hosts. A constant sample gives a zero-width percentile interval, which cannot establish a population probability of zero or one. Consult Wilson score limits for the selected binary outcomes. For example, 12/300 robust pairs gives a 95% Wilson interval of 2.30–6.86%. The charts use pointwise bootstrap intervals throughout.

### Reconstruct a tournament

```python
from divide_rule.study import load_runs
from divide_rule.evaluate import outcomes, crossplay

runs = load_runs("replication", "required", 50)
matches = crossplay(runs, outcomes(runs, 50))
rr = matches[:, :, 0]
assert rr.shape == (300, 300)
assert rr.trace() == 12
assert rr.sum() - rr.trace() == 58390
```

The seven components are joint refusal, one signature, two signatures, A return, B return, combined buyer return and profit. The [cross-play plate](../figures/crossplay.svg) applies the same permutation to both axes, sorting by supplier choice, A's decisions, B's decisions and seed. It retains every cell.

## Execution record

The recorded laptop had 3.7 GiB RAM, about 1.1 GiB available at inspection, eight visible logical CPUs and 871 GiB free disk. Four workers ran CPU-only. The initial Node replay took about 27 seconds. The host interrupted Python training after 11 complete conditions and four complete batches of the next cell. The [training log](../results/logs/training.log) restarts the clock with 100,920,000 episodes pending. The resumed run validated the existing 26,880,000 markets and finished the remaining batches in about 348 seconds. Progress counts completed batches, so unfinished work can be repeated without counting a group twice. [Analysis timing](../results/logs/analysis.log) includes the supplier-only probe. The full Python budget was 127.8 million three-agent markets and 2.4 million supplier-only markets. The historical Node replay is separate.

We verified the original files against Git revision `77fa116`, repeated analysis into a separate directory, compared the four resulting data files byte for byte and checked the vector exports across repeated renders. Two additional checks, fixed-offer sample maxima and signing a strictly smaller deal while rejecting a larger one, were added after seeing results. They are descriptive and do not change the [prospective endpoints](protocol.md).
