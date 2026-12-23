# Research status

2026-12-23 11:40 UTC · **M4 · testing the limits of the proposed mechanism**

## Question and hypotheses

Does a supplier that learns from early profits entrench or reverse the first sale? H6 predicts fewer terminal joint signing preferences under immediate credit than under a temporary block on focal updates. The registered timing and first-action contrasts test other explanations.

## Verified evidence

A new [proof](docs/lab/experience.md) shows that strict joint refusal requires a joint refusal experience. Under equal sharing the signing analogue holds too. [Independent checks](scripts/check_m4_accounting.py) cover all 240,000 M4 terminal focal states. The [tests](tests/test_lab_integrity.py) enumerate short histories, verify a boundary with unequal sharing and match all updates in an untouched M3 development panel.

## Execution

1,000/1,000 M4 blocks scored, at least 790/1,000 independently replayed. About eight minutes of replay remaining. M5 and M6 await review.

## Obstacles

Two process terminations left 168 and then 600 valid receipts. Rechecked sources, ledgers and receipt keys on resumption. The ETA in the log counts reused blocks. Estimates here use only recent throughput.

## Next steps and recovery

Resume with `.venv/bin/python -m lab validate m4 --deep --workers 4` if interrupted. Finish the release checks and paper section, then assess successor hypotheses. Protocol `d68dce3`, seal `76702eb`, scoring `2dab5b7` and exploratory accounting `9c9d20c` remain unchanged.
