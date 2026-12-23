# Reproducing M3b

Use a checkout of the completed study for the data, viewer and display tools. The annotated tag `m3b-protocol-v1` identifies the prospective design and numerical code. See the [protocol](m3b_protocol.md), [statistical plan](m3b_statistics.md) and [mechanism](m3b_theory.md).

## Clean checkout and integrity checks

Run from Bash on Linux with Git, GNU Make, GNU coreutils, CPython with `venv` and Node.js on `PATH`. The reference environment uses x86-64 Linux, CPython 3.10.12, Node 24.20.0, NumPy 1.26.4 and Matplotlib 3.9.4. All Python packages are [pinned](../requirements.txt). Training uses Node's built-in modules and a Python standard-library supervisor. No npm packages, GPU or model services are needed.

```bash
git clone https://github.com/ReloadLightly/divide-and-rule.git
cd divide-and-rule
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python --version
node --version
git rev-parse HEAD
git rev-parse refs/tags/m3b-protocol-v1 'refs/tags/m3b-protocol-v1^{}'
git ls-remote origin refs/tags/m3b-protocol-v1 'refs/tags/m3b-protocol-v1^{}'
make test
make verify
make h3-verify
make m3-verify
make m3-check-viewer
make m3b-verify
make m3b-audit
make m3b-check-viewer
```

Compare the tag object's hash and the commit it points to (the line ending in `^{}`) separately. The completed study has a later HEAD. Only the Git operations and initial package installation require network access.

* `make test` includes isolated development seeds, a Python reference learner, order and worker invariance, checkpoint restart and corruption tests, synthetic ratio estimates and direct-index bootstrap checks.
* `make m3b-verify` checks release hashes and runs the [independent Python reader](../scripts/check_m3b.py). It imports no project modules. It verifies the numerical lock and sealed shards, replays every live prefix from zero, reconstructs all schedules from archived donors and seeds, checks frozen preferences and the constant control, and compares eligible counts and strict AA→RR transitions to `primary_blocks.csv`. It computes the primary ratio and 20,000 paired bootstrap replicates by indexing blocks directly and checks them against `summary.csv`.
* `make m3b-audit` additionally relearns both buyers' focal Q entries for every orientation and branch using the independently generated schedules and draws. It checks the recorded terminal focal values, sustained-refusal times and reversals. Focal replay works because no other offer updates those entries.
* The same audit target runs [a separate outcome reader](../scripts/check_m3b_tables.py) added after the seal. It rebuilds secondary estimates, checks payoff accounting and compares 5,670 summary rows and 750 transition rows, including pointwise intervals.
* `make m3b-check-viewer` checks the offline reconstruction. Open [explorer.html](../results/m3b/explorer.html) from the local checkout in a browser. Select a block, pair and orientation to inspect matched time steps, actions, payoffs and value estimates.

## Regenerate analyses and figures

Run these commands in a clean checkout since they write generated files at the published paths.

```bash
make m3b-retrospective WORKERS=3
make m3b-rebuild
make m3b-verify
```

The [retrospective reconstruction](m3_retrospective.md) uses sealed **M3** data and writes `results/m3-retrospective/`. The prospective precision calculation can be repeated with `python -m divide_rule.m3b_precision`. It uses 40 development blocks and writes `configs/m3b-precision.csv`. Neither exercise adds observations to H5.

For individual stages use `make m3b-train WORKERS=3`, `make m3b-analyze`, `make m3b-figures` and `make m3b-viewer`. With `results/m3b/training-lock.json` present, training verifies the sealed archive and exits. The rebuild combines analysis, figures and the viewer. Figures are written to [figures/m3b](../figures/m3b/) in SVG and PDF. Display files and compressed streams can vary with fonts, rendering libraries and compression versions. Keep the published hashes intact and investigate any difference.

## Train every market again

Choose an empty directory on a local filesystem supporting hard links. Keep its path for recovery. The following commands reproduce the experiment and analysis separately from the published files.

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1
run=$(mktemp -d)
echo "$run"
df -h "$run"
python -u -m divide_rule.m3b_run --work "$run/work" --root "$run/release" --workers 3
python -m divide_rule.m3b_analysis --root "$run/release"
python -m divide_rule.m3b_cases --root "$run/release"
python scripts/check_m3b.py --root "$run/release" --workers 3 --deep
cmp "$run/release/primary_blocks.csv" results/m3b/primary_blocks.csv
cmp "$run/release/primary.json" results/m3b/primary.json
python - "$run/release" <<'PY'
from pathlib import Path
import json, sys

def lock(root):
    return json.loads((Path(root) / "training-lock.json").read_bytes())

fresh, published = lock(sys.argv[1]), lock("results/m3b")
for key in ("source", "blocks", "markets", "checkpoint_sha256"):
    assert fresh[key] == published[key], key
print("All 800 uncompressed checkpoint digests match.")
PY
```

Use one supervisor per work directory. Each worker completes one entire block at a time. A different positive worker count changes concurrency while preserving the seed map. Each completed checkpoint is flushed and published via a hard link. After interruption, restore `run` to the printed path and repeat the training command with the same directories. The supervisor validates completed checkpoints and computes missing blocks, then seals the shards in block order. Conflicting files stop the run. Preserve the failed directory for diagnosis and repeat with identical inputs in a new directory if necessary.

Progress includes completed blocks and markets, throughput since restart, elapsed time, ETA, approximate total process RSS and compressed checkpoint size. RSS can count shared pages multiple times. Allow disk space for both checkpoints and release shards. Each pair contributes three trios (live, donor and panel) at 8,000 markets apiece plus 18 branches at 7,000 markets apiece. Across 800 blocks of eight pairs this totals 960,000,000 markets. Evaluation uses 121,600 policies including each untouched live continuation once, yielding 972,800 panel matches and 1,824,000 menu evaluations. Reconstruction and audits repeat existing observations.

## Data dictionary

The [configuration](../configs/m3b.json) fixes the design and seed domains. [Allocation hashes](../configs/m3b-allocations.csv) cover each block's eight lists of four base seeds. [The source lock](../configs/m3b-lock.json) records SHA-256 file hashes. The [supervisor](../divide_rule/m3b_run.py) verifies both before releasing records to analysis. Paths below are relative to [results/m3b](../results/m3b/).

| File | Contents |
|---|---|
| `training-lock.json` | Hash of the source lock, block and market totals, ordered block digests and compressed shard hashes |
| `raw/0000.jsonl.gz` through `raw/0750.jsonl.gz` | Sixteen shards named by first block, each 50 newline-terminated JSON records. Each block digest covers the exact uncompressed line including its newline. |
| `primary.json` and `primary_blocks.csv` | Budget, H5 estimate, uncertainty, verdict and matched block numerators and denominators |
| `outcomes.csv.gz` | Scores for every block, pair, orientation and arm. Both orientations reference the same live policy. |
| `summary.csv` and `transitions.csv` | Paired ratios, contrasts, intervals and five-state transition matrices |
| `trajectories.csv` | Landmark strict preferences, Q margins and exposure counts |
| `background.csv` and `paired_endpoints.csv` | Descriptive support of donor exposure and joint standard C, E and L endpoint counts among initially AA cases, added after the seal |
| `cases.csv` and `case_visits.csv.gz` | Illustrative selection labels and every focal visit for each selected schedule, including the common prefix |
| `explorer.html` | Self-contained browser explorer |

Block, pair, buyer and offer indices start at zero. Rounds and visit numbers start at one. Each block contains eight `pairs` and a `panel` of eight held-out supplier offers in identity order, including duplicates. Each pair has four base `keys` in live, donor, panel and fork order. `history` and `donor` are 8,000 hexadecimal characters each, one [ordered menu index](../divide_rule/game.py) per market. `checkpoint` stores all three Q tables, seed and draw-count cursors, the clock and both strict initial states. Each buyer's 30 values in `qa` and `qb` alternate refuse and sign for the 15 ordered offers. Frozen `a` and `b` actions use 1 for signing. `qs` stores supplier values. `panelValues` and `panelChoice` are the independent supplier's table and frozen offer.

`forks["6"]` targets 650/800 and `forks["9"]` targets 800/650. C, E and L denote control, early and late. Prefixes K and H select constant and high exploration. `schedules` records the counts of all offers and the SHA-256 digest of each 7,000-byte post-checkpoint schedule, one numeric offer index per byte. `track.path` rows give the round, first and second buyer sign-minus-refuse margins and cumulative post-checkpoint visits. `first` is zero when no run of 20 strict RR visits completes. `reversed` records later strict AA. The [statistical specification](m3b_statistics.md) defines conditioning and censoring.

To reconstruct a particular chronological schedule from a shard, run the independent reader's functions from the repository root.

```python
import gzip, json
from scripts.check_m3b import positions, schedules, tape, MENU

b, i, k = 17, 3, 6
first = b // 50 * 50
with gzip.open(f"results/m3b/raw/{first:04d}.jsonl.gz", "rt") as f:
    block = next(json.loads(line) for j, line in enumerate(f, first) if j == b)
p = block["pairs"][i]
seed = p["keys"][0]
seq = schedules(seed, tape(p["donor"]), positions(seed), k, p["schedules"][str(k)])
early = tape(p["history"])[:1000] + bytes(seq["E"])
assert len(early) == 8000
print([MENU[j] for j in early[995:1005]])
```
