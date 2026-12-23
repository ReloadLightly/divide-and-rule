# Reproducing M3

Read the [prospective protocol](m3_protocol.md) and [statistical definitions](m3_statistics.md) alongside the [report](m3_report.md). All commands start at the repository root. The numerical implementation was published at [6301bd0](https://github.com/ReloadLightly/divide-and-rule/commit/6301bd04cddc51483b6aef0dbc54b9e74b113aa9) before production. The annotated tag [m3-protocol-v1](https://github.com/ReloadLightly/divide-and-rule/tree/m3-protocol-v1) identifies that revision. Use the current release for archived outcomes and display tools.

## Check the release

Use Linux with Make and GNU coreutils, CPython 3.10, and Node.js 20 or later. The run used Python 3.10.12 and Node 24.20.0. Analysis and figures use the original [pinned requirements](../requirements.txt). The training loop only needs the standard library.

```bash
git clone https://github.com/ReloadLightly/divide-and-rule.git
cd divide-and-rule
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make test
make verify
make h3-verify
make m3-verify
make m3-check-viewer
```

* `make test` includes full-size **development** runs on separate seeds. It checks exact self-replay, equivalence to the H3 learner without instrumentation, all production allocations, immutable replays, held-out isolation, recovery, worker invariance, analytical payoffs, paired inference and corruption detection.
* `make verify` and `make h3-verify` cover the two previous releases. Run `python scripts/h3_offer_audit.py` to recompute the separate retrospective H3 offer ledger.
* `make m3-verify` checks the prospective numerical lock and release inventory. An [independent Python audit](../scripts/check_m3.py) then reads the offers and frozen policies without importing any project module. It checks chronological digests and exposure counts, evaluates decisions against the full menu and repeated panel identities, and reconstructs the interaction and uncertainty using direct bootstrap indexing.
* `make m3-check-viewer` runs the independent [JavaScript implementation](../divide_rule/m3_engine.js) across every block. It compares each recorded offer byte and every terminal value and action, including the held-out population. This is an additional computational validation of the same markets. It supplies no new statistical observations.

To regenerate the numerical tables, selected visit histories, report, figures and offline explorer from the archived policies, use `make m3-rebuild`. This rechecks the seal and reuses completed blocks. It does not regenerate the release manifest or execution logs. The display and report generators write to the published paths, so use a separate checkout if you have local edits.

## Fresh training

Use an empty output location. On this 8-thread laptop five workers left room for other tasks. A worker runs one complete block at a time. A single worker gets the same result.

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1
run=$(mktemp -d)
echo "$run"
python -u -m divide_rule.m3_run --work "$run/checkpoints" --root "$run/release" --workers 5
python -m divide_rule.m3_analysis --root "$run/release"
python -m divide_rule.m3_dynamics --root "$run/release"
python scripts/check_m3.py --root "$run/release"
node scripts/check_m3_viewer.cjs "$run/release"
```

Keep the printed directory. After interruption repeat the same training command using the same paths. It validates completed checkpoints and runs missing blocks, including any in-flight block that never reached the disk. Use a local filesystem with hard links and one supervisor. A checkpoint is flushed and linked atomically without replacing an existing path. An invalid checkpoint or inconsistent archive raises an error. Diagnose before retrying in a fresh location using identical inputs. If the final training seal exists, the command validates the release and exits without training.

The training log records market counts, completion rate, time, ETA, approximate aggregate process RSS, and compressed checkpoint storage. RSS can count shared pages multiple times. The three throughput components are the budget shares of completed blocks per elapsed second. They are not separate speed benchmarks. The training process never computes a held-out score. Ordinary local files provide an auditable sequence of publication, without access control or cryptographic blinding.

For a byte-level comparison from the same environment run

```bash
for path in "$run"/release/* "$run"/release/histories/*; do
    test -f "$path" || continue
    cmp "$path" "results/m3/${path#"$run/release/"}"
done
```

Compressed streams, BLAS reductions, fonts and vector output can depend on installed versions. For transport differences compare decoded records and the uncompressed per-block digests. The study uses little-endian Linux and binary64 arithmetic. Eligibility for the analysis is enforced by the original numerical [file hashes](../configs/m3-lock.json) and the [per-block seed and schedule hashes](../configs/m3-allocations.csv).

## Data dictionary

All paths below are in [results/m3](../results/m3/). IDs are zero based for blocks (0–799), pairs and suppliers (0–7), and offers (0–14). Rounds and focal visit numbers in the exported dynamics and viewer begin at one. Assignment index t in the algorithm begins at zero.

| Path | Contents |
|---|---|
| `manifest.json` | Release inventory with the protocol commit, training publication and file checksums |
| `logs/` | Original execution and verification traces |
| `training-lock.json` | Numerical lock hash, 800 ordered checkpoint digests, total markets and SHA-256 hashes of the compressed training archives |
| `histories/0000.bin.gz` through `0700.bin.gz` | Eight 100-block shards named by first block. Each decompressed block has 128,000 bytes, A then B. Each byte is one offer index. |
| `policies.jsonl.gz` | One JSON record per block, carrying all five populations, seed map commitment and numerical source hash |
| `primary.json` | Budget, planned estimate, interval, diagnostics and decision |
| `blocks.csv`, `contrasts.csv`, `summary.csv` | Block-arm scores, within-block contrasts and across-block estimates |
| `offers.csv`, `offer_summary.csv`, `offer_blocks.csv.gz` | Signed offer contributions, intervals and per-arm block ledgers for all 15 deals |
| `pairs.csv.gz`, `matches.jsonl.gz` | Pair-level results and complete panel and menu outcomes |
| `cases.csv`, `case_visits.csv.gz` | Selected cases, persistence diagnostics and every presentation of the focal deal in each case |
| `supplier_visits.csv.gz` | Every round for supplier 0 of block 0 in A and B, with its post-update values for offers 5, 6, 9 |
| `explorer.html` | Self-contained viewer for all 800 blocks with CSV export |

The [statistical specification](m3_statistics.md#machine-readable-output) describes field names, weighting and units. The byte encoding follows [OFFERS](../divide_rule/game.py). In policy records `arms[label]` has two arrays `a`, `b` of 8 × 15 frozen buyer choices, with one for signing. In `qa` and `qb` row i contains 30 values in the order refuse, sign for each offer. `visits` gives pair-level offer counts, `decisions` gives per-agent clocks, and `curve` contains 20 means of joint refusal, supplier profit and combined buyer return in consecutive 400-round windows. A, B and H have `choices` and `qs` for eight supplier choices and their 15-entry tables. C and D have no supplier learner. Their training profit is the profit implied by their own actions. The H population supplies the retained test offers. Its training histories can be reconstructed from seeds.

Each per-block digest covers a canonical JSON line (sorted keys, compact separators and newline) followed by the 128,000 offer bytes. A and C have identical `history_sha256` fields, as do B and D. Reconstruct B's assignments with `rotations(b)[t][i]` in [m3_design.py](../divide_rule/m3_design.py).

### Read a buyer's exact sequence

```python
import gzip
from pathlib import Path
from divide_rule.game import OFFERS

b, pair = 17, 3
first = (b // 100) * 100
path = Path(f"results/m3/histories/{first:04d}.bin.gz")
with gzip.open(path) as f:
    f.seek((b-first)*128000 + 64000)  # B and D. Omit 64000 for A and C.
    sequence = f.read(64000)[pair::8]
assert len(sequence) == 8000
print([OFFERS[k] for k in sequence[:10]])
```

### Offline viewer

Download [explorer.html](https://raw.githubusercontent.com/ReloadLightly/divide-and-rule/main/results/m3/explorer.html) and open it locally. It embeds the common panels and frozen decisions. For a selected block and assignment it reconstructs the chronological interactions from the original integer seeds, and checks reconstructed greedy choices against the embedded policies. Change the pair or round, choose a deal to follow its successive appearances, inspect both decisions and their updated estimates, or download all 8,000 rounds. Exploration dots label random action draws, which may coincide with a greedy choice. The two colored value lines average the two Q gaps for display. Each buyer acts on its own table.
