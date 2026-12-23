# Research status

2026-12-23 10:54 UTC · **M4 · development and precision planning**

## Question and hypotheses

Does a supplier learning from early sales entrench or reverse joint signing? Compare active and masked profit feedback, then isolate timing and the first joint action.

## Verified evidence

[Baseline verification](docs/lab/baseline.md) passed through M3b, including all historical viewers and the 960-million-market study's deep audit. The new integer recount independently recovered M3's −4.4375 point interaction.

## Execution

64/64 disjoint development blocks complete. Estimated 98.33% half-width 0.72 points at 1,000 blocks. M4 production 0/1,000, approximately nine minutes at the measured three-worker rate, excluding verification. M5 and M6 await new results.

## Obstacles

No baseline defects. Remote Git requires network access outside the sandbox. Limited RAM favors three workers.

## Next steps and recovery

Recount with `.venv/bin/python scripts/lab_baseline.py`. Complete the independent simulator, test recovery and publish M4's prospective specification and implementation. Do not launch on production seeds before checking the remote tag.
