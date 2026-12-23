# Research status

2026-12-23 12:11 UTC · **M5 · training sealed**

## Question and hypotheses

Which part of training makes feedback more valuable under fixed assignment than under rotation? H7 predicts a larger fixed advantage when buyers influence the supplier in the middle 4,000 rounds than when they influence it in the outer 4,000. Early selection, persistent sorting, and history-only explanations compete.

## Verified evidence

Protocol `200dd4f` verified remotely before production. The [training seal](results/lab/m5/seal.json) passed structural verification including 2,000 distinct record hashes, 80 ordered shards, identical offers across lane counterparts and unchanged prefixes. Development browser checks passed.

## Execution

2,000/2,000 trained and sealed, 4.224 billion logical markets including panels. Generation took 417 seconds. Total wall time with archiving and readback was 468 seconds. No outcomes inspected or scored. Scoring time still to be measured.

## Obstacles

No current blocker. The 135 MiB compressed numerical archive uses 80 small Git files. All M4 release references continue to match.

## Next steps and recovery

Verify the published seal commit. Check with `.venv/bin/python -m lab inspect m5`, then run `.venv/bin/python -m lab analyze m5`. Publish the analysis before `.venv/bin/python -m lab validate m5 --deep --workers 3`. Do not interpret the study until the independent checks and six-perspective review are complete.
