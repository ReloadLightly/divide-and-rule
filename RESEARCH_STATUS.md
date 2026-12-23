# Research status

2026-12-23 12:07 UTC · **M5 · production in progress**

## Question and hypotheses

Which part of training makes feedback more valuable under fixed assignment than under rotation? H7 predicts a larger fixed advantage when buyers influence the supplier in the middle 4,000 rounds than when they influence it in the outer 4,000. Early selection, persistent sorting, and history-only explanations compete.

## Verified evidence

Protocol commit `200dd4f` and annotated `m5-protocol-v1` were checked remotely before execution. M4 is complete. The M5 development reader matched all 256 frozen policies and replayed 48 full trajectories, including both sources of profit.

## Execution

1,020/2,000 training blocks completed. About 3.5 minutes of generation left, then compression and seal checks. No outcome inspection. No M6 data.

## Obstacles

Memory is sufficient for three bounded workers. Browser testing waits until training finishes. The feedback schedules balance duration and a reference joint exploration probability while allowing prior states and individual exploration rates to vary.

## Next steps and recovery

If interrupted run `.venv/bin/python -u -m lab resume m5 --workers 3`. Verify the seal and publish all ordered training shards before scoring with `.venv/bin/python -m lab analyze m5`. See [methods](docs/lab/m5_protocol.md).
