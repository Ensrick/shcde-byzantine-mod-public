# Active Mameluke design branch — 2026-10-03

The author now permits design work before Cataphract/Border Rider animation
completion: "I hope we can branch the Cataphract and maybe work on the design now
so we don't fall too far behind."

- Branch: `art/mameluke-design`, latest partial design commit `8e6005b3` (R1: `6f169a25`).
- Separate checkout: `C:/Users/danjo/source/repos/shcde-mameluke-design`.
- Current notes: `art/mameluke/design_r2/README.md` in that checkout.
- Material preview: `art/mameluke/design_r2/review/leather_sash_review.jpg`.
- Sabre fitting preview: `art/mameluke/design_r2/review/sabre_review.jpg`.
- Local editable scene: `art/mameluke/design_r2/_work/Mameluke_Scale_Leather_R2.blend`.

The static draft uses a hash-frozen Cataphract R26 assembly with original body,
fists, mounted pose and horse. R2 changes the scale field to brown leather relief,
enlarges the sash with modeled folds and cloth grain, and fits the downloaded
Mameluke sabre in the native hand grip, hiding the mace. All 95 R1 mesh
geometry/UV/weight fingerprints, both rigs and 97 original mesh/rig world
transforms passed preservation checks; images are packed/reachable.

Latest direction is separate lamellar and scale appearance variants, scale
first. **Equipment unresolved:** the author rejected the oversized eagle helmet
and current shield and requested the other helmet and Seljuk shield. An asset
identification question is pending. R2 still retains those rejected placeholders;
do not deploy it or treat those fittings as approved. Static material/sabre
review is pending too. Final weapon pool remains saber/lance 50/50.

The original `DESIGN_BRIEF.md` waiting rule is relaxed for isolated appearance
work only. New Mameluke animations, complete action fitting and game integration
still wait for the final mounted baseline. No Cataphract/Border Rider source
files or runtime are changed. Do not merge the branch blindly over either unit's
current work; adapt the appearance to their final body and review it again.
