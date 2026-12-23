# Research status

2026-12-23 12:16 UTC · **M5 · registered analysis, pending independent verification**

## Question and hypotheses

Which part of training makes feedback more valuable under fixed assignment than under rotation? H7 predicts a larger fixed advantage when buyers influence the supplier in the middle 4,000 rounds than when they influence it in the outer 4,000. Early selection, persistent sorting, and history-only explanations compete.

## Verified evidence

Scoring followed the verified public [seal](results/lab/m5/seal.json) at `4f63ac1`. [H7](results/lab/m5/analysis.json) is inconclusive under the registered rule. The gap difference is +0.13984 points [−0.00078, +0.27695]. The lower limit is two net panel decisions below zero. Keep this decision and check bootstrap numerical sensitivity separately.

## Execution

2,000/2,000 M5 blocks trained and scored. 1,764 series, 20,000 common block resamples. Independent scalar replay 0/2,000. Two-worker reproduction past 520/2,000, about 8 minutes to completion at recent throughput.

## Obstacles

No technical blocker. The lower percentile is close to zero. Neither a sign claim nor a formal equivalence claim is justified. Additional checks are exploratory.

## Next steps and recovery

Run `.venv/bin/python -m lab validate m5 --deep --workers 3` to check every estimate and replay all blocks from seeds. Repeat for resumable validation. Review the identification, numerical controls and limitations before manuscript integration and selection of the next question.
