# Research status

2026-12-23 11:01 UTC · **M4 · prospective protocol**

## Question and hypotheses

Does supplier credit for repeated sales amplify an initial preference for signing? H6 predicts the opposite. A first sale can attract high-exploration encounters and help buyers escape. The sole primary comparison uses active minus masked credit through round 1,000 on final AA.

## Verified evidence

The [baseline audit](docs/lab/baseline.md) and seven new development tests passed, including separate scalar learning, timing invariance, restart and worker equivalence. See the [protocol](docs/lab/m4_protocol.md) and [research memory](docs/lab/memory.json).

## Execution

Production 0/1,000 blocks. 64 development blocks ran twice with identical hashes. Estimated generation 3–9 minutes, plus roughly 20–35 minutes for scalar validation at three workers. No M5 or M6 data.

## Obstacles

No open technical blocker. The forced first event limits generalization to later encounters. The study separates timing from the total effect of the credit intervention.

## Next steps and recovery

After verifying the public tag `m4-protocol-v1`, run `.venv/bin/python -m lab resume m4 --workers 3`. Publish `results/lab/m4/seal.json` and its shards before `.venv/bin/python -m lab analyze m4`, then run `.venv/bin/python -m lab validate m4 --deep`. Review the evidence before choosing M5.
