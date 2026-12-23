# Research status

2026-12-23 12:14 UTC · **M5 · scoring the published archive**

## Question and hypotheses

Which part of training makes feedback more valuable under fixed assignment than under rotation? H7 predicts a larger fixed advantage when buyers influence the supplier in the middle 4,000 rounds than when they influence it in the outer 4,000. Early selection, persistent sorting, and history-only explanations compete.

## Verified evidence

Protocol `200dd4f` and training seal `4f63ac1` verified on GitHub in order. The [additional panel check](docs/lab/m5_sensitivity.md) was designed after registration, before inspecting confirmation estimates. It is exploratory. All original decisions stand.

## Execution

Production and seal 2,000/2,000 blocks. Registered analysis launched at 12:12 UTC. A clean two-worker reconstruction has passed 180/2,000 blocks with roughly nine minutes left. Independent Python replay is next.

## Obstacles

No current blocker. The exact timing balance concerns joint exploration under a reference preference, while the natural training process remains adaptive.

## Next steps and recovery

If interrupted resume scoring via `.venv/bin/python -m lab analyze m5`. Publish it, then use `.venv/bin/python -m lab validate m5 --deep --workers 4`. The extra reconstruction uses `--root .lab-work/reproduce-m5/out --work .lab-work/reproduce-m5/checkpoints --workers 2` with `lab resume m5`.
