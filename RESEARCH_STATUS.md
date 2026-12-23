# Research status

2026-12-23 11:05 UTC · **M4 · training sealed**

## Question and hypotheses

Does a supplier that learns from early profits entrench or reverse the first sale? H6 predicts fewer terminal joint signing preferences under immediate credit than under a temporary block on focal updates. The registered timing and first-action contrasts test other explanations.

## Verified evidence

Remote main and peeled `m4-protocol-v1` matched `d68dce3` before production. All 1,000 allocated blocks passed structural verification, including the flat-clock checks. See the [protocol](docs/lab/m4_protocol.md).

## Execution

1,000/1,000 blocks sealed in 40 shards. The 1.984 billion logical markets took about four minutes. No production scoring yet. Estimated scalar replay 20–35 minutes.

## Obstacles

No open technical obstacle. Identifying a total feedback effect does not identify the contribution of each later offer.

## Next steps and recovery

Verify the published seal commit. Check with `.venv/bin/python -m lab inspect m4`, then run `.venv/bin/python -m lab analyze m4`. Publish the analysis before `.venv/bin/python -m lab validate m4 --deep --workers 3`. Do not interpret the study until the independent checks and six-perspective review are complete.
