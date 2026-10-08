# R138 export incidents

2026-10-08, Sol self-review. Source scenes and game files were untouched.

Preflight failed before `inputs.json` was written: the bow-selected source is
named `selected_receipt.json`, and forward standing shooting is
`standing_shot_receipt.json`, unlike the other relative-aim receipts. The first
attempt assumed uniform names. The dependent smoke render also ran despite the
preflight failure and correctly refused missing inputs. Original scripts/logs
are preserved under ignored `_work/failed_preflight/`. Reviewed
ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md before correction. Actual
receipt inventory supplies explicit aliases now; successful preflight must
complete before Blender launches. No source or acceptance guard was weakened.
