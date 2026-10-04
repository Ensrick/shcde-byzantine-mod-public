# Shared human digging and cheer

Author direction, 2026-10-03: all characters are human-like; motion should be
shared across them. Authoring another unit must reuse the body clip first, then
fit its kit. Do not reconstruct a different elbow/leg path merely to fit a tool.

## Find the clip

`catalog.json` records paths, exact action names/hashes, timings and status.

| Motion | Authoritative source | Status |
|---|---|---|
| Existing installed dig/fill | `art/hoplite/actions/b4_dig/dig.json`, `Hoplite_B4_Dig_Phases` | Installed source; knee/back-shield defects reopened by author |
| Corrected dig/fill | `banks/dig_r2.json`; underlying `art/hoplite/actions/dig_back_fix_r2/dig.json` | Current review candidate; closer shield fit; not installed or approved |
| Cheer/victory | `banks/cheer_b3.json`; underlying `art/hoplite/actions/b3/celebrate.json`, `Hoplite_B3_Celebrate_Phases` | Current source unchanged |

The old B2 sprite-config header, B3 shared dig helper, and Vanguard R33 cheer
are not these current sources. Hoplite R1 shield fit is rejected as floating;
its body motion is preserved exactly in R2. Vanguard R70/R71 were rejected. R72 diagnoses
their transfer errors; it is not a replacement clip.

Dig is15 phases ×4updates at40Hz =1.5seconds. Fill uses the same bank in reverse.
Cheer plays `1 2 3 4 3 2 1 2 3 4 3 2` then
`5 5 6 6 7 7 8 8 5 5 6 6 7 7 8 8`, five updates each:3.5seconds total.
These are native held phase banks. JSON `fps:30` and a Blender bank's frame
range are not the gameplay duration. Keep the complete native tables in export.

## Reuse on another shared-body human

Run from the repository root. Substitute the receiving unit's actual current
appearance scene, then save to a **new animation-only scene**:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/reference_workflow/cases/vanguard-passing-cut-r69/candidate_v2.blend --python art/shared_motions/apply_human_phase_bank.py -- --bank art/shared_motions/banks/dig_r2.json --out YOUR_NEW_REVIEW_DIR/dig_body.blend --report YOUR_NEW_REVIEW_DIR/transfer.json
```

Use `banks/cheer_b3.json` for cheer. Never overwrite the source scene, transfer
output or a current attack candidate. The tested outputs are under
`art/hoplite/actions/dig_back_fix_r1/out/transfer/`, with durable reports beside
the task scripts. All375 dig and200 cheer body matrices are compared to donor
FK; maximum position errors were0.000287mm /0.000185mm, zero reported angular
error. This is an exact sampled **body transfer**, not equipped Vanguard QA.
R2 body phases/evaluated matrices are byte-for-value identical to this tested
R1 bank; only the back-shield track and socket were refitted.

Vanguard inserted right-arm control parents, so the disposable animation copy
restores the original FK parents and mutes driving constraints for imported body
channels. Every original global bind matrix and mesh weight stays intact. The
production scene, attacks and calibrated native-control bounds are unchanged.
Do not run old attack actions in this animation-only FK copy or promote it as
the unit's new master rig. Bake/render this clip separately with its unit kit.

The same body bank can be reused with the other matching shared-body units;
their actual transfer and equipped review still need to run. A genuinely
different rest rig/proportion needs a named rest-aware adapter. Being human
allows sharing the movement; it does not make differing bone coordinate frames
interchangeable. The command rejects unrecognized rests instead of making an
unreported approximate animation.

## Keep equipment separate from body motion

The banks include source shovel/soil transforms, visibility and attachment
metadata. Use those independent tracks together with the body. Dig hides the
weapon, keeps both original hands on the shaft, and carries the shield on the
back. R2's shield follows one fixed `spine_03` local matrix throughout the action,
with its central bearing region fitted closer to the actual cuirass surface.
Fit that socket to the receiver's shield geometry/armor; do not copy the Hoplite
board mesh to a different unit by accident. A stand-off/pitch fit is a unit
adapter, not a new body motion. Keep fingers from the receiver until its grip
adapter explicitly selects/checks the shovel pose. Match evaluated body matrices
before and after fitting, and record any intended pose departure.

For the complete equipped Hoplite source, open
`art/hoplite/actions/dig_back_fix_r2/out/hoplite_dig_back_fix_r2.blend`.
It contains independently keyed body, shovel, shield, soil and visibility tracks,
all native phases, original fingers and current appearance. Reverse its phase
order for fill. Review media is in `art/hoplite/review/dig_back_fix_r2_2026-10-03/`.
R2 still awaits the author's verdict; use the installed B4 source to reproduce
existing behavior rather than silently treating R2 as approved. R1's floating
shield fit remains rejected history.

## Publish future shared motions

Use `export_human_phase_bank.py` with a source phase JSON/action and the original
65-bone human FK scene. It freezes source hashes, all rest frames, body phase
data, evaluated matrices and available prop tracks without importing an
authoring builder. Example:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend --python art/shared_motions/export_human_phase_bank.py -- --source art/hoplite/actions/b3/celebrate.json --action Hoplite_B3_Celebrate_Phases --id cheer_b3 --out art/shared_motions/banks/cheer_b3.json
```

Add a named catalog entry with timing, provenance, review/installation status,
and an equipped preview. Keep original, exact body transfer and fitted kit
separate. A contact pass alone must not certify donor-motion fidelity.
