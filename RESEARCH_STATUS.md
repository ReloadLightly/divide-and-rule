# Research status

2026-12-23 11:49 UTC · **M4 · independent numerical audit complete**

## Question and hypotheses

Does a supplier that learns from early profits entrench or reverse the first sale? H6 predicts fewer terminal joint signing preferences under immediate credit than under a temporary block on focal updates. The registered timing and first-action contrasts test other explanations.

## Verified evidence

[Full replay](results/lab/m4/audit.json) recovered every block, table digest, frozen policy, panel, landmark, schedule result, and all 1,320 series and bootstrap intervals. H6 is supported. Credit reduced strict AA by 20.425 points [19.644, 21.219 in magnitude]. Protocol `d68dce3`, training `76702eb`, scoring `2dab5b7`.

## Execution

Training, analysis and independent replay each complete for 1,000/1,000 blocks. A separate clean two-worker rebuild has passed 640/1,000, about 2–3 minutes to go. Reports and browser checks in progress.

## Obstacles

The two interrupted replay attempts resumed with 168 and 600 validated receipts. Replay finished without numerical differences. No change to design or exclusions.

## Next steps and recovery

If needed, resume the worker comparison with `.venv/bin/python -m lab resume m4 --root .lab-work/reproduce-m4/out --work .lab-work/reproduce-m4/checkpoints --workers 2` and compare the seal. Then `make lab-report lab-check-viewer STUDY=m4` and `make paper`. Complete the scientific review and release before choosing M5.
