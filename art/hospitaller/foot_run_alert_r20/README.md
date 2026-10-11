# Sprint And Sword-Up Alert Idle R20

X-ORDERS-03, two new private source-review animations. The author's shown R19
walk approval is recorded separately in author_verdict_r19.json. Its accepted
source/media are unchanged, and known cloth contacts/periodic seam are retained.

## Contract

- Sprint is the intended run animation, from original Quaternius Sprint_Loop.
  Complete full-body in-place cycle with restrained attached sword/shield carry.
  The complete source pose sequence is retimed to a1-second heavy-unit stride;
  original0.667-second knee changes were too abrupt for the unchanged gate.
  Runtime translation, native speed cadence and movement connectors are separate.
- Alert idle holds the sword up ready, shield supported clear of the helmet,
  subtle source-backed whole-body motion, original wrist/fist/gear attachment.
  Entry/exit and attack connectors remain separate actions.
- Each has complete six-angle cloak/mantle ON and OFF review media, original
  approved R16 material appearance, native game RGB and charcoal background.
- Fresh native cloth uses steady headwind6, actual equipped colliders and R19
  collar/clasp/light-support recipe. New initial seeds map from the original
  standing torso to the ready torso and fit near-helmet vertices once before
  simulation; originals remain unchanged. Raw caches are frozen verbatim, exact native
  absolute-key clocks verified, no live Cloth/Collision at final playback.
- Protected meshes, UVs, weights, materials, packed images, old actions, rest
  bones, native rotation modes/limits, original fists and prop sockets remain.

## Evidence Gates

Original source GLB stays immutable. Sprint's full9-phase and Sword_Idle's
full21-phase original five-angle donor media were opened before adaptation.
Neither donor has the exact shield/weapon loadout. Retain original fingers and
native grips; adapt body/carry separately, do not copy the donor's open hand.

Saved fractional pose/gear/sole/loop, actual equipped mesh and native negative
rollback checks precede final review. Body/gear clearance, cloth contacts,
cache/clock integrity, visual review and author verdict are different facts.
Read manifest.json and FAILURE_REVIEW.md for the actual selected scene hashes,
receipts, observed limitations, rejected trials and pending review state.
The general workbench check reports integrity_ok=true but readiness=false:
it requires combat-only phases even for movement/idle, and the real sampled
cloth contacts remain nonzero. Cycle evidence is labelled truthfully, not
renamed as attacks to satisfy that gate. No author approval is inferred.

## Reproduction

Use native Blender5.2 headlessly. run.py and alert.py take --source, --source-sha
and a fresh --out; source appearance hash is protected by their builders.
Run audit.py on the saved precloth body before promoting motion. cloth.py makes
new copied native garments; clock.py repairs the absolute native timestamps;
verify.py, audit.py --frozen, contacts.py and catch.py reopen the exact receipt.
Use cloth.py --align-seed --wind-strength6 for the corrected seed trial.
--seed-probe reports initial sampled body/helmet crossings without a bake or
frozen receipt. It is a diagnostic, not clearance or production output.

render.py uses the existing unit Cycles/light/mask pipeline; final review uses
--preview-fps20 --samples12 --size260 --gpu --trim --persistent. compose.py takes
--mode Sprint or Alert, --raw, fresh --out and --publish Downloads. Decoded pixels,
duration, alpha, crop, palette and published hashes are checked. Every chronology
page must actually be opened before recording self-review.

This is not a finished action bank or an in-game install. Alternate shield and
cosmetic fits, contacts/seams, final native mapping, export and author game
acceptance remain tracked in ON_FOOT_SWORD_SHIELD_CHECKLIST.md.
