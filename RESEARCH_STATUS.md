# Research status

2026-12-23 11:07 UTC · **M4 · registered analysis, pending independent verification**

## Question and hypotheses

Does a supplier that learns from early profits entrench or reverse the first sale? H6 predicts fewer terminal joint signing preferences under immediate credit than under a temporary block on focal updates. The registered timing and first-action contrasts test other explanations.

## Verified evidence

Remote [seal 76702eb](https://github.com/ReloadLightly/divide-and-rule/commit/76702eb19e5a35348c5838f9201a77d716561ece) verified before scoring. Registered analysis produced a net −3,268 AA endpoints over 16,000 paired trials. Treat this as pending audit.

## Execution

1,000/1,000 blocks sealed and scored, no new cycles started. Full independent replay 0/1,000. Estimated time 20–35 minutes, dependent on CPU load.

## Obstacles

No defects detected. A comparison of cumulative counts confounds the supplier's reasons to return with the buyers' changing responses.

## Next steps and recovery

Run `.venv/bin/python -m lab validate m4 --deep --workers 3` to check every estimate and replay all blocks from seeds. Repeat for resumable validation. Review the identification, numerical controls and limitations before manuscript integration and selection of the next question.
