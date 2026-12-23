# Research status

2026-12-23 11:55 UTC · **M5 · selecting and implementing the feedback intervention**

## Question and hypotheses

Which part of training makes feedback more valuable under fixed assignment than under rotation? H7 predicts a larger fixed advantage when buyers influence the supplier in the middle 4,000 rounds than when they influence it in the outer 4,000. Early selection, persistent sorting, and history-only explanations compete.

## Verified evidence

M4 is complete. All 1,000 blocks, 1,320 series and the alternate worker reconstruction agree. [Release](https://github.com/ReloadLightly/divide-and-rule/releases/tag/m4-v1.0) tag `d19664e` and three uploaded digests verified. M4 corrected the interpretation of visit totals. More early exposure can lead to fewer total visits. The new [theory](docs/lab/experience.md) motivates balancing opportunities for joint exploration.

## Execution

M5 production 0 blocks. Sample size and runtime await disjoint development benchmarks. M6 awaits M5. No active jobs.

## Obstacles

M4's tied first trial and selected offers limit transport. M5 will use an unrestricted menu and matched populations. Carryover can persist indefinitely, so retain the full state across switches.

## Next steps and recovery

Implement all feedback histories across three epochs and both assignment regimes. Verify the exposure and prefix identities and original-learner endpoints. Pilot, specify and publish before production. Resume with `.venv/bin/python -m lab status` and [the operating guide](docs/lab/operations.md).
