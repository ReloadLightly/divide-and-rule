# Running the laboratory

Use the pinned environment from [M3b reproduction](../m3b_reproduction.md). From the root of the checkout set `export OPENBLAS_NUM_THREADS=1`. Use Linux, little-endian binary64, Python 3.10, Node 24 and Make. The numerical studies need no API, credentials, paid service or network. Only remote publication needs GitHub access.

## Scientific responsibility

Start with the [current state](../../RESEARCH_STATUS.md), [evidence graph](memory.json) and [literature review](literature.md). An AI researcher or human investigator does the searching, reads papers and code, assesses which questions are identifiable, derives predictions, compares candidate designs and selects one. Write down negative and positive evidence and the most serious alternative. Ask what observation under a changed assumption could refute the mechanism. Explicitly assess information, feasibility, uncertainty and scope. Numerical code cannot make those judgments.

The Python CLI handles commitments, deterministic process scheduling, checksums, paired inference, independent reconstruction and numerical report generation. Node executes the inner markets using the historical M3 generator. An independently written scalar Python simulator verifies learning, including the original draw order for panels. The researcher approves interpretations only after seeing the audit, appraises the results from the six disciplinary perspectives, updates the paper and records a successor question. There is no hypothesis catalog or automatic decision about research direction.

## Commands

```bash
.venv/bin/python -m lab status
.venv/bin/python -m lab --help
.venv/bin/python -m lab inspect m4
.venv/bin/python -m lab analyze m4
.venv/bin/python -m lab validate m4
.venv/bin/python -m lab validate m4 --deep --workers 3
.venv/bin/python -m lab report m4
```

Replace the study ID for later cycles. Inspect verifies the complete seal without evaluating. Analyze re-creates the paired ledgers and refuses to replace differing bytes. Validate recalculates all reported series, including primary uncertainty by direct indexing. Deep mode also simulates the complete training record from seeds and checks against stored states. A worker receipt records the exact audit-source and input hashes. Reuse is allowed only on an exact match. Use a new work directory for an independent run. Timing and progress files are operational evidence. They are never inputs to the scores.

For a clean numerical rebuild, keep the printed temporary path for resumption.

```bash
study=m4
d=$(mktemp -d)
echo "$d"
for stage in run inspect analyze validate; do
    .venv/bin/python -m lab "$stage" "$study" --root "$d/out" --work "$d/work" --workers 3 || break
done
.venv/bin/python -m lab validate "$study" --deep --root "$d/out" --work "$d/work" --workers 3
for file in seal.json analysis.json audit.json summary.csv; do
    cmp "$d/out/$file" "results/lab/$study/$file"
done
```

If interrupted, repeat the same command, using `resume` in place of `run` if preferred. An existing seal is read, never retrained in place. Without a seal the command validates every available block and trains the rest. Use one supervisor per directory on a filesystem that supports atomic links. Quarantine a damaged file before retrying. Byte equality of compressed streams may depend on software versions. Check decompressed per-block hashes when diagnosing differences. Never change a historical lock to make a mismatch disappear.

## Registering a new investigation

1. Assign a fresh ID and disjoint seed ranges. Create a design JSON in `configs/lab`, a JavaScript module exposing `block(cfg,b,development,hash)`, a Python module exposing `check`, `markets` and `endpoints`, and a separate `lab/check_ID.py` exposing `verify(record,deep=False)`. See the M4 modules. Supply an independent derivation and tests, including an adversarial fixture. If the [common methods](method.md) or interfaces must change, create another version alongside them. Keep the old code executable.
2. Run `.venv/bin/python -m lab pilot ID --count 64` with a chosen development size at most the planned block count. Store the resulting `.lab-work/dev-ID/pilot.csv` as `configs/lab/ID.pilot.csv`. Record all data-dependent planning decisions and the variance-based sample calculation in `docs/lab/ID_protocol.md`. Include every additional numerical dependency in `sources`, additional worker code in `kernels`, and any additional independent audit modules in `auditors`. Verify earlier seed reservations and the new implementation's interpretation of those reservations.
3. Run `.venv/bin/python -m lab register ID`. This writes a non-overwriting local lock only. Commit the protocol, lock, implementation, tests and research status. Publish an annotated protocol tag on the same commit. Verify the remote branch and peeled tag before the first production run. The local CLI does not attest to public registration.
4. Execute `run`, monitoring only progress and structural checks. Publish the ordered raw shards and seal, verify the remote commit, then use `analyze`. Commit the analysis before `validate --deep`. Preserve the validation result separately. Keep the versioned public record of defects and amendments if needed.
5. Update the evidence graph, human report, figures, offline explorer, manuscript and frontier after review. Extend the presentation layer for new outcomes without changing the numerical sources. At meaningful milestones and approximately every 30 minutes during long runs, update, commit, push and remotely verify the root status. A cycle remains open while validation, interpretation or publication is outstanding.

## Machine-readable evidence

* `configs/lab/ID.lock.json` commits to file hashes and half-open integer reservations. `results/lab/ID/seal.json` holds the lock digest, ordered decompressed line hashes, compressed shard hashes, total logical markets and number of blocks. Each gzip file contains up to 25 JSON lines, one per independent block.
* M4 stores each pair in `data`, with focal offer `k` and branch map `a`. A policy is a 15-character vector of twice the left action plus the right. Zero means RR. The digest hashes 30 left, 30 right and 15 supplier binary64 values in little-endian order. Buyer rows store refusal then signing. Exogenous branches use an empty zero-valued supplier table and choice −1. The focal vector `v` stores four buyer values then the supplier value. `path` gives cumulative count and strict preference code (−1 for any tie) at the registered landmarks. `n` gives all menu counts. Sales and joint signatures refer to the focal row, profit to the entire history. First is the closing round of the first 20-visit RR run, or zero. Again indicates a later strict AA. The independent panel is a separate array. Full trajectories are losslessly reproducible from the allocation and code.
* `numerators.csv.gz` and `denominators.csv.gz` contain one row per block in order. Each column after the ID gives a sufficient statistic for the named endpoint. `summary.csv` carries all estimates, pointwise or primary limits and degeneracy flags. `analysis.json` binds these to the training seal. `audit.json` binds the analysis to independent code after deep replay. The scalar verifier imports neither the numerical engine nor the production analysis.
