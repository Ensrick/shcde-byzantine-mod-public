# Approval row template incident, 2026-10-07

The R116 verdict recorder failed at the approval-table lookup: replacing
“attentive idle” inside “attentive idles” produced “walks”, while the authoritative
R116 table row is “Reduced-count walk”. The original recorder had already written
the exact author verdict and matching CURRENT entries before the failed lookup.
No saved scene, render, sprite, installed file or game behavior changed.

Read both mandatory failed-change reviews before correction. Retained the failed
recorder in `approve_walk_failed.py`. `fix_approval_template.py` reproduces zero
plural matches and exactly one singular match, with a machine-readable receipt.
Correct only the title and add an exact-row preflight before any metadata write.
Rerun the actual corrected approval recorder, then delivery-board validation.
Keep R116 source approval separate from R117 pending review and native/game work.

Self-audit by Sol: this checks metadata mutation boundaries only, not animation
quality or gameplay. No deployment or live acceptance is involved.
