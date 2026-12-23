# Research status

2026-12-23 12:03 UTC · **M5 · prospective protocol v1, awaiting verified publication**

## Question and hypotheses

Which part of training makes feedback more valuable under fixed assignment than under rotation? H7 predicts a larger fixed advantage when buyers influence the supplier in the middle 4,000 rounds than when they influence it in the outer 4,000. Early selection, persistent sorting, and history-only explanations compete.

## Verified evidence

M4 [release](https://github.com/ReloadLightly/divide-and-rule/releases/tag/m4-v1.0) verified. All 1,764 endpoints agree for 64 M5 development blocks. Independent from-zero replay of a complete pilot block, role-switch, identity, prefix isolation, seed and recovery tests passed. See the [design and competing predictions](docs/lab/m5_protocol.md).

## Execution

Production 0/2,000. Projected 0.16-point primary half-width. About 6–12 minutes for generation on three workers, plus sealing, analysis and 40–90 minutes for full scalar replay. No M6 data.

## Obstacles

No current blocker. Switching leaves learned values intact. The matched exploration calculation balances a reference probability, not realized visits.

## Next steps and recovery

Verify remote main and peeled `m5-protocol-v1` match. Only then execute `.venv/bin/python -u -m lab resume m5 --workers 3`. Monitor progress only until publication of the complete training seal. Publish scoring and independent audit separately. See [operations](docs/lab/operations.md).
