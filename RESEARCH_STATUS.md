# Research status

2026-12-23 10:46 UTC · **M4 · baseline audit and design**

## Question and hypotheses

Can a supplier's response to an initial sale entrench joint signing, or does early repetition help the buyers escape? Separate the buyers' experience from the supplier's profit update and the calendar of opportunities.

## Verified evidence

Started from clean GitHub main at `4c44a23`, including M3b and both releases. All 84 existing tests and M1–M3 archive audits passed. The M3 audit recovered the −4.438 point interaction across 800 blocks. M3b already studied exogenous exposure after 1,000 rounds.

## Execution

M3 and M3b reconstruction checks in progress. No new production data. M4 has 0 blocks, sample size and runtime pending development measurements. M5 and M6 await evidence.

## Obstacles

GitHub requires network access outside the local sandbox. Remote inspection succeeded with the existing Git credentials. TeX tools downloaded for a local build.

## Next steps and recovery

Run `make test verify h3-verify m3-verify m3-check-viewer m3b-verify m3b-audit m3b-check-viewer` for the complete baseline. Finish the literature review, derive timing controls, benchmark disjoint seeds and publish the protocol before training. Keep each study sealed through production, then analyze, verify, critique and integrate.
