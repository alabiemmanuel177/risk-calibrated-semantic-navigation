# Shift families

Six single-family shifts, each with a clean level 0 and three frozen severity levels.

Run single-family shifts for the confirmatory analysis. Reserve combined shifts for a
clearly labelled stress-test appendix; otherwise the source of failure is impossible to
identify.

Every `null` must be replaced with a concrete value chosen on validation maps. A family
remains `status: candidate` while those checks run and becomes `status: frozen` only
after its perturbation has been demonstrated. The manifest generator refuses to emit a
real campaign while values are unresolved or a requested family is not frozen.
