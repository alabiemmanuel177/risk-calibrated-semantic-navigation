# Matched qualitative case studies

These cases were selected after confirmatory analysis for explanation, not inference.
They are illustrative and cannot replace the prespecified aggregate models.

## Case A: a favorable S3 discordance

Condition: `test_00 / test_00_r2 / novelty / severity 1 / seed 4`.

S0, S1, and S2 collided. S3 succeeded in 23.62 s with SPL 0.945, mean mutual information
0.00183, and median inference latency 13.99 ms. This is the clearest observed case
consistent with the intended mechanism, but it is one matched stratum and the successful
S3 bag was not retained under the frozen bag-sampling policy. The result summary is
immutable and auditable; no trajectory reconstruction is claimed.

## Case B: a counterexample

Condition: `test_01 / test_01_r5 / novelty / severity 1 / seed 2`.

S1 and S2 succeeded, while S0 and S3 collided. S3 median inference latency was 14.08 ms.
Its retained failure bag makes this a suitable target for future trajectory-level failure
analysis. The case prevents a misleading narrative that uncertainty-aware cost is uniformly
beneficial.

## Case C: routine agreement

Condition: `test_00 / test_00_r0 / camera / severity 1 / seed 0`.

All four systems succeeded. This represents the dominant practical pattern in many mild
shift cells: component differences exist, yet the shared planner/controller still reaches
the goal. It also explains why calibration improvements need not translate into a large
terminal-outcome difference.

## Interpretation boundary

Across the full campaign, raw S3 collision frequency was slightly lower than S0-S2, but
the prespecified standardized S3-S1 risk difference was only -0.00079 with a 95% interval
from -0.01006 to 0.00948. Case A is therefore a possible mechanism illustration, not
evidence that H2 passed. Case B is not proof of harm. The balanced, originally eligible,
and execution-integrity analyses, rather than selected episodes, govern the claims.
