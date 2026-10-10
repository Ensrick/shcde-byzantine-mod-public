# R85 state-check failure and bounded correction

The first build stopped before saving: exact saber object-state equality failed.
Its script and logs are retained here. No game/native source was altered.

Reproduced on the **unedited original scene** in `../state_regression.py`:
state at frame1 differs from frame73 for the keyed saber and hidden lance, even
though the whole idle loops. Comparing the original after returning to frame1
matches exactly. This establishes a phase-mismatched audit defect, rather than
evidence that the scale material moved the arm or weapon.

Correction: return to the recorded frame1 before comparing original object state.
No equality tolerance or preservation condition is weakened. The independent
five sampled equipped pose/surface comparisons remain matched phase by phase.
Saved/reopened candidate verification uses the same corrected comparison.
See `../state_regression.json` for the original RED/GREEN and actual differences.

Self-audit by the authoring agent. Numerical preservation is separate from
the pending eight-facing visual review and author verdict. No integration.
