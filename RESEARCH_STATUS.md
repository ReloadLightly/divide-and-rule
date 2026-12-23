# Research status

2026-12-23 11:10 UTC · **M4 · statistical reconstruction complete, scalar replay running**

## Question and hypotheses

Does a supplier that learns from early profits entrench or reverse the first sale? H6 predicts fewer terminal joint signing preferences under immediate credit than under a temporary block on focal updates. The registered timing and first-action contrasts test other explanations.

## Verified evidence

The [analysis](results/lab/m4/analysis.json) at `2dab5b7` followed public protocol `d68dce3` and training seal `76702eb`. Independent code reconstructed all 1,320 estimates and uncertainty intervals, including the −20.425 point primary difference. [Literature](docs/lab/literature.md) and [operating guide](docs/lab/operations.md) added.

## Execution

1,000/1,000 blocks scored. At least 60/1,000 independently simulated again. Estimated 40 minutes of replay remaining at the observed rate. No M5 or M6 production.

## Obstacles

Full scalar replay is slower than the development timing under sustained load. Four workers fit local memory. A post-analysis decomposition suggests costs on other offers, pending additional verification.

## Next steps and recovery

If interrupted run `.venv/bin/python -m lab validate m4 --deep --workers 4`. It checks all ledgers before resuming matched replay receipts. Review the statistical and behavioral evidence separately, finish the report, then select M5.
