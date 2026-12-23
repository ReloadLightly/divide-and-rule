# Research status

2026-12-23 11:28 UTC · **M4 · halfway through independent scalar replication**

## Question and hypotheses

Does a supplier that learns from early profits entrench or reverse the first sale? H6 predicts fewer terminal joint signing preferences under immediate credit than under a temporary block on focal updates. The registered timing and first-action contrasts test other explanations.

## Verified evidence

Registered `d68dce3`, sealed `76702eb` and scored `2dab5b7`. Independent checks reproduce all 1,320 estimates and intervals. New [exploratory accounting](results/lab/m4/accounting.csv) identifies effects at alternative offers. A separate [first-return calculation](results/lab/m4/first_return.json) locates 3,209 of 3,268 net lost joint signing preferences outside the set that could have switched on the very next visit. Both calculations passed a second implementation.

## Execution

1,000/1,000 M4 blocks scored. 500/1,000 independently simulated again. About 19 minutes remaining at the recent rate. No M5 or M6 production.

## Obstacles

A terminated verification process left 168 completed receipts. Resumption checked the receipts and continued. The log ETA includes reused blocks and understates time remaining.

## Next steps and recovery

If interrupted run `.venv/bin/python -m lab validate m4 --deep --workers 4`. Recheck exploratory results with `.venv/bin/python scripts/check_m4_accounting.py`. Finish the review and paper section after replay, then weigh successor questions.
