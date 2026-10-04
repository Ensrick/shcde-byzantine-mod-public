# Active Mameluke design branch — 2026-10-03

The author now permits design work before Cataphract/Border Rider animation
completion: "I hope we can branch the Cataphract and maybe work on the design now
so we don't fall too far behind."

- Branch: `art/mameluke-design`, latest material review commit `7e5f9bd6` (R2: `8e6005b3`, R1: `6f169a25`).
- Separate checkout: `C:/Users/danjo/source/repos/shcde-mameluke-design`.
- Current notes: `art/mameluke/design_r3/README.md` in that checkout.
- Material preview: `art/mameluke/design_r3/review/original_armor_dark_leather.jpg`.
- Quarter/rear preview: `art/mameluke/design_r3/review/dark_leather_other_views.jpg`.
- Sabre fitting preview: `art/mameluke/design_r2/review/sabre_review.jpg`.
- Local editable scene: `art/mameluke/design_r3/_work/Mameluke_Original_Lamellar_Dark_Leather_R3.blend`.

The static draft uses a hash-frozen Cataphract R26 assembly with original body,
fists, mounted pose and horse. R2 changes the scale field to brown leather relief,
enlarges the sash with modeled folds and cloth grain, and fits the downloaded
Mameluke sabre in the native hand grip, hiding the mace. All 95 R1 mesh
geometry/UV/weight fingerprints, both rigs and 97 original mesh/rig world
transforms passed preservation checks; images are packed/reachable.

**Latest correction supersedes R2 scale:** use the original Cataphract body armor,
make it darker leather but shiny. R3 restores the original donor's lamellar plate
pattern/albedo detail and original normal, with dark polished nonmetallic leather
only on verified torso/shoulder fields. R2 sash and sabre stay. Saved checks
preserve all 97 baseline mesh geometry/UV/weight fingerprints, both rigs and 99
original world transforms; original donor material/normal detail retained.
Static author material review is pending; no export or deployment.

Separate armor variants remain a later plan; current review is original lamellar.
**Equipment unresolved:** the author rejected the oversized eagle helmet
and current shield and requested the other helmet and Seljuk shield. An asset
identification question is pending. R2 still retains those rejected placeholders;
do not deploy it or treat those fittings as approved. Static material/sabre
review is pending too. Final weapon pool remains saber/lance 50/50.

The original `DESIGN_BRIEF.md` waiting rule is relaxed for isolated appearance
work only. New Mameluke animations, complete action fitting and game integration
still wait for the final mounted baseline. No Cataphract/Border Rider source
files or runtime are changed. Do not merge the branch blindly over either unit's
current work; adapt the appearance to their final body and review it again.
