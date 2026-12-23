# Reproducing H3

The [original design](h3.md) and [operational definitions](h3_protocol.md) describe the study. The numerical implementation was published in [a24486d](https://github.com/ReloadLightly/divide-and-rule/commit/a24486dac72cb1faeaa81d4723a7ab9538cdcf82) under annotated Git tag [h3-protocol-v1](https://github.com/ReloadLightly/divide-and-rule/tree/h3-protocol-v1). The [protocol lock](../configs/h3-lock.json) lists file hashes. It covers the original numerical dependencies too. The tag is a public prospective Git record without third-party registration.

## Clean checkout

Use CPython 3.10 on Linux, Node.js 20+ for the viewer and historical tests, Make and GNU coreutils. The study used Python 3.10.12, Node 24.20.0 and the same [pinned packages](../requirements.txt) as the foundational study. Training itself uses only the standard library.

```bash
git clone https://github.com/ReloadLightly/divide-and-rule.git
cd divide-and-rule
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make verify
make h3-verify
```

`make test` includes all 800 assignment schedules, agent-level RNG and table checks against a separate implementation, synthetic evaluation, development-only checkpoint recovery, worker invariance and the planned 20,000-draw bootstrap. It also checks the viewer's reconstruction of 51.2 million assignments against all 800 precommitted hashes. These tests can take a minute. `make verify` reruns Node in a temporary directory, verifies all 22 historical cells and checks the original 86 files. `make h3-verify` checks H3 hashes and runs the independent [post-analysis audit](../scripts/check_h3.py).

To rebuild tables, figures and the offline HTML from the published checkpoints, run `make h3-rebuild`. This verifies and reuses the training seal if present. `make h3-figures` only renders the visuals. The release manifest never regenerates as part of these checks. Rebuilding overwrites derived files. Use a clean checkout to avoid modifying local work.

## Fresh training and resumption

Use a separate output directory. Run the entire experiment without sampling any release policies as training subjects.

```bash
source .venv/bin/activate
run=$(mktemp -d)
echo "$run"
python -u -m divide_rule.h3_run --work "$run/checkpoints" --root "$run/release" --workers 5
python -m divide_rule.h3_analysis --root "$run/release"
python scripts/check_h3.py --root "$run/release"
for f in policies.jsonl.gz training-lock.json blocks.csv pairs.csv.gz contrasts.csv matches.jsonl.gz summary.csv associations.csv primary.json
do
    cmp "results/h3/$f" "$run/release/$f"
done
```

Keep the value of `run`. After an interruption rerun the same training command with the same paths. Use one writer, a local filesystem with hard links and any positive worker count. A worker simulates all five populations in one block, verifies allocation and decision counts, flushes a temporary file and installs the checkpoint atomically without replacing an existing file. An interrupted block is repeated from the same streams. Checkpoint validation rejects a changed source lock, malformed policies, wrong seed allocation or incomplete block. A failed validation calls for diagnosis and a same-seed rerun in a clean location per the protocol. A different completion order has no statistical effect.

Progress reports only counts, elapsed time, throughput, ETA and approximate aggregate resident memory, which double-counts shared pages. The final pass seals all 800 ordered checkpoints into a compressed policy file and a separate digest record. Analysis requires the corresponding source hashes and archive checksum, then verifies each decoded block's digest. This is a reproducibility and sequencing check. Files are ordinary local files and the process does not provide cryptographic blinding.

The numerical study is tied to the published allocation and implementation. The per-block digests use canonical UTF-8 JSON with sorted keys, compact separators and a trailing newline. Gzip bytes can vary across Python or zlib versions. For such differences compare the uncompressed JSON records, per-block hashes and numeric tables before drawing conclusions. BLAS, font and Matplotlib versions can also affect binary rendering. Use the pinned environment for release comparisons.

## Data dictionary

Files below are in [results/h3](../results/h3/). Block IDs run from 0 to 799. Pair and supplier IDs run from 0 to 7. A–D are fixed-standard, rotating-standard, fixed-high and rotating-high. H denotes the independent standard fixed panel. A and B in payoff suffixes instead denote the first and second buyer. Rates use the unit interval, differences use signed fractions and payoffs use game units.

| File | Unit and contents |
|---|---|
| `manifest.json` | Protocol and training commit identifiers, execution counts and SHA-256 inventory for the H3 release. |
| `logs/training.log`, `logs/analysis.log`, `logs/audit.log` | Execution times, training resources, the original primary decision and the independent audit trace. |
| `training-lock.json` | Ordered block digests and compressed policy digest before evaluation. |
| `policies.jsonl.gz` | One record per block, including all four treatment arms and H. These are sufficient to reproduce every frozen evaluation. |
| `matches.jsonl.gz` | One record per block. Includes the eight panel choices, both 8×8 RR matrices per arm, 8×15 action codes, best-response indices, the separate dot-product check and empirical distributions. |
| `pairs.csv.gz` | 25,600 arm–pair records. The primary sampling unit remains the block. |
| `blocks.csv` | 3,200 block–arm means. |
| `contrasts.csv` | 2,400 signed within-block differences. `standard` = B−A, `high` = D−C, `interaction` = (D−C)−(B−A). |
| `summary.csv` | Means, paired whole-block percentile limits, sample SD, Monte Carlo SE and normal diagnostic limits by arm or contrast. |
| `primary.json` | Prespecified decision, small-effect flag, effect, interval, diagnostics and budget. |
| `associations.csv` | Within-arm Pearson correlations of block summaries. Blank means undefined because a variable is constant. |
| `explorer.html` | Self-contained viewer. Download and open locally. No dependency, server or network needed. |

### Policy and assignment records

Read `arms[label]` in a policy record. The arrays `a` and `b` store each buyer's 15 frozen binary decisions at the active flag. One denotes signing. `choices[j]` is supplier j's greedy offer index. `last[i]` is the final assigned supplier ID for pair i. `encounters[i][j]` counts contacts. `visits[i]` and `recent[i]` give ordered offer counts throughout training and in its last 800 rounds. `decisions` stores three eight-element clock vectors in buyer A, buyer B and supplier order. Twenty `curve` rows give the mean RR indicator, supplier profit and combined buyer reward in consecutive groups of 400 rounds. These include exploratory actions. The complete assignment path is exactly recoverable via `rotations(block)`. The [precommitted allocation hashes](../configs/h3-allocations.csv) cover every round.

Ordered menu indices follow [OFFERS](../divide_rule/game.py). A's amount varies slowest and 1,100/1,100 is omitted. In a match record, `panel` indexes the eight H suppliers in order, retaining duplicate offers. For each treatment `arms[label].menu[i][k]` stores 2a+b, giving RR, RA, AR and AA as 0, 1, 2 and 3. The `heldout` and `training` matrices store 1 for RR and 0 otherwise, with pairs in rows and supplier IDs in columns. Look up `menu[i][panel[j]]` to recover the precise action code for a held-out match. `br[i]` gives the first profit-maximizing index.

### Metric names

The bare prefixes `heldout`, `training`, `final`, `original`, `uniform`, `targeted` and `br` measure RR. They refer to the held-out suppliers, all eight in-block suppliers, final assigned supplier, original fixed supplier, uniform menu, two split orientations and exact best response. The `original` columns are intentionally blank for rotating arms and omitted from contrasts. Suffixes `_single`, `_both`, `_A`, `_B`, `_buyers` and `_profit` give one signature, two signatures, individual and combined returns and supplier profit.

`robust` means RR on all offers. `split_both` requires RR on both split orientations. `holes` counts offers eliciting any signature. `non_ne` gives the fraction of offers with a unilateral signature. `min_buyers` is the lowest combined buyer payoff across the menu. `final_miss` is the share of all pairs vulnerable to some offer but refusing their last assigned supplier's greedy offer. `final_optimal` includes profit ties, including all offers when the pair is robust. `final_regret` subtracts achieved profit from the pair-specific maximum.

`identities` counts distinct opponents encountered. `all_` and `recent_` summarize the two training windows. `frozen_` gives one vote to the final greedy offer of each encountered ID. `population_` instead uses all eight supplier policies, even in fixed arms. This last measure is common to all eight pairs within an arm. Suffixes `entropy`, `effective`, `distinct`, `hhi` and `top` are Shannon entropy in nats, its exponential, number of positive-frequency offers, sum of squared frequencies and largest frequency. In the match record, `exposure` stores paired and pooled counts, frequencies and pooled statistics. Applying a nonlinear measure to pooled counts generally differs from averaging it across the eight pairs.

## Example audit from frozen decisions

```python
from collections import Counter
from divide_rule.h3_run import iter_blocks

block = next(iter_blocks())
panel = block["arms"]["H"]["choices"]
for label in "ABCD":
    arm = block["arms"][label]
    rr = [[int(not (a or b)) for a, b in zip(x, y)]
          for x, y in zip(arm["a"], arm["b"])]
    direct = sum(row[k] for row in rr for k in panel)
    weighted = sum(n * sum(row[k] for row in rr) for k, n in Counter(panel).items())
    assert direct == weighted
    print(block["block"], label, direct / 64)
```

The independent audit uses a separate payout ledger, evaluates both panels and every menu, and recomputes the contrasts without importing any project module. It directly indexes the 800 block observations for 20,000 fresh draws of the specified bootstrap stream and checks 56 intervals including the primary endpoint. It never treats the 204,800 matches as independent.

## Reading the offer examples

The [report](h3_report.md) also counts unanimous supplier populations and gives two descriptive examples of offers that elicited signatures. These are direct counts of the archived greedy decisions.

```python
from collections import Counter
from divide_rule.game import OFFERS
from divide_rule.h3_run import iter_blocks

unanimous = Counter()
signatures = Counter()
panel_offers = Counter()
for block in iter_blocks():
    panel_offers.update(OFFERS[k] for k in block["arms"]["H"]["choices"])
    for label in "ABCD":
        arm = block["arms"][label]
        unanimous[label] += len(set(arm["choices"])) == 1
        for j, offer in enumerate(OFFERS):
            signatures[label, offer] += sum(a[j] and b[j] for a, b in zip(arm["a"], arm["b"]))

print([unanimous[label] for label in "ABCD"])
for offer in [(650, 650), (800, 650)]:
    print(offer, [signatures[label, offer] for label in "ABCD"], panel_offers[offer])
```
