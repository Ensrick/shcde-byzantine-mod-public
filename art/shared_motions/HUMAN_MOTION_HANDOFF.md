# Shared human digging and cheer

<!-- HOPLITE_R49_SCOPE_BEGIN -->
## Current ownership and equipment verdict (2026-10-09)

The author limits this chat to the Hoplite. Vanguard and Sentinel have their
own agents. Their R48 demonstrations confirmed motion reuse, but the author
reports that their shields float. **Those equipment fits are not approved.**
Use the approved R47 body/shovel/dirt importer; fit receiving kit in its owner's
chat. Collision-free triangles and a rigid bone mount do not prove a close,
attached-looking fit. The Hoplite model/motion stay unchanged in its R49 closer
side/rear review: `../hoplite/review/back_shield_r49/manifest.json`.

<!-- HOPLITE_R49_SCOPE_END -->

<!-- HOPLITE_R48_APPROVED_DIG_BEGIN -->
## Current approved digging (2026-10-09, R47 approval / R48 equipped sharing)

**Use `banks/dig_r47_approved.json` with `apply_dense_human_dig.py`.** The
author approved the complete 3.2s loaded dig/toss/recovery. Approval is pinned
in `../hoplite/actions/dig_equipped_shared_r48/R47_AUTHOR_APPROVAL.json`.
Historical R47 pending metadata is superseded by this verdict; older R4/R5/R13
entries below are historical/quarantined, not current transfer instructions.
Cheer remains its separate unchanged catalog entry.

The dense importer preserves all65 original body bones/fingers and coordinated
shovel/dirt. It requires matching native rests, hierarchy, inheritance and root
placement; it rejects incompatible rigs rather than re-solving the grips.
Always specify the actual visible deforming rig. Vanguard uses
`Vanguard_R73_Original_Motion_Review_Rig` (66bones including its original helper),
not its hidden70-bone reference. Sentinel uses `Shared_Humanoid_CC0_Rig`.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --factory-startup -b RECEIVER.blend -t 2 --python-exit-code 1 -P art/shared_motions/apply_dense_human_dig.py -- --bank art/shared_motions/banks/dig_r47_approved.json --rig ACTUAL_RIG --out NEW_DIR/dig_body_props.blend --report NEW_DIR/transfer.json
```

This command transfers body/shovel/dirt only; fit each receiving unit's own
equipment in that isolated copy. No ground is needed; active weapon may be
hidden according to the unit's digging convention. Do not rewrite the approved
arm path to fit a shield. `../hoplite/actions/dig_equipped_shared_r48/README.md`
and `build_receivers.py` provide completed Vanguard/Sentinel fittings and
per-unit render/mask recipes. Final Vanguard trial2 and Sentinel trial3 pass
769 saved body/prop/mount samples and9 actual kit/body surface samples each;
four-cardinal keys and full three-view/game loops are in their R48 `out/`.
Their equipped appearance and export/install approval remain separate. This
handoff does not modify either receiver chat's authority or deploy the game.
The Hoplite's R48 equipped scene retains its exact approved body/grips/timing,
shows the smooth Chi-Rho shield on the back, removes ground and hides spear.

<!-- HOPLITE_R48_APPROVED_DIG_END -->

Author direction, 2026-10-03: all characters are human-like; motion should be
shared across them. Authoring another unit must reuse the body clip first, then
fit its kit. Do not reconstruct a different elbow/leg path merely to fit a tool.

## Find the clip

`catalog.json` records paths, exact action names/hashes, timings and status.

| Motion | Authoritative source | Status |
|---|---|---|
| Existing installed dig/fill | `art/hoplite/actions/b4_dig/dig.json`, `Hoplite_B4_Dig_Phases` | Installed source; knee/back-shield defects reopened by author |
| Corrected dig/fill | `banks/dig_r4.json`; underlying `art/hoplite/actions/dig_wrist_r4/dig.json`, `SharedHuman_Dig_R4_Phases` | Current wrist/forearm review candidate; lower grips/chest clearance retained; not installed or approved |
| Cheer/victory | `banks/cheer_b3.json`; underlying `art/hoplite/actions/b3/celebrate.json`, `Hoplite_B3_Celebrate_Phases` | Current source unchanged |

The old B2 sprite-config header, B3 shared dig helper, and Vanguard R33 cheer
are not these current sources. Hoplite R1 shield fit is rejected as floating;
its body motion is preserved exactly in R2. R2 arm fitting/grip is reopened by
the author; R3 preserves its core/legs/shield while refitting both complete arms
and coordinated tool/soil tracks. R3 is rejected for the right wrist/hand flipping upside down;
R4 adds bounded forearm roll and whole-chain/shaft fitting. Vanguard R70/R71 were rejected. R72 diagnoses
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
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background -t 2 --factory-startup --python-exit-code 1 art/reference_workflow/cases/vanguard-passing-cut-r69/candidate_v2.blend --python art/shared_motions/apply_human_phase_bank.py -- --bank art/shared_motions/banks/dig_r4.json --out YOUR_NEW_REVIEW_DIR/dig_body.blend --report YOUR_NEW_REVIEW_DIR/transfer.json
```

Use `banks/cheer_b3.json` for cheer. Never overwrite the source scene, transfer
output or a current attack candidate. Fresh R4 transfer evidence is
`art/hoplite/actions/dig_wrist_r4/vanguard_dig_transfer.json`; all375 body matrices
are compared to the current shared bank. Historical R1 dig/B3 cheer transfer
reports remain under `art/hoplite/actions/dig_back_fix_r1/`, with375/200 samples.
This is an exact sampled **body transfer**, not equipped Vanguard QA. R4 changes
the six arm channels; the other19 body bones preserve R2/R1. R2's body was
identical to R1, but its high grips and arm/chest contacts are superseded.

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
back. R4 retains R2's one fixed `spine_03` shield local matrix throughout the action,
with its central bearing region fitted closer to the actual cuirass surface.
Fit that socket to the receiver's shield geometry/armor; do not copy the Hoplite
board mesh to a different unit by accident. A stand-off/pitch fit is a unit
adapter, not a new body motion. Keep fingers from the receiver until its grip
adapter explicitly selects/checks the shovel pose. Match evaluated body matrices
before and after fitting, and record any intended pose departure.

R4 hand stations are28cm left/50cm right from the handle top; the bank explicitly
records `grip_stations_m_from_handle_top` and R3 `tool_fit` plus R4 `right_wrist_fit`. Constructor metadata
`shovel.grip_r/grip_l` is legacy geometry data, not these current palm stations.
Use the coordinated prop tracks: moving hands lower while keeping the old shaft
line caused reach/wrist failures. R4 adjusts the coordinated shaft line and soil launch to reduce right forearm roll; core/legs, shield, fingers and timing remain protected.

For the complete equipped Hoplite source, open
`art/hoplite/actions/dig_wrist_r4/out/hoplite_dig_wrist_r4.blend`.
It contains independently keyed body, shovel, shield, soil and visibility tracks,
all native phases, original fingers and current appearance. Reverse its phase
order for fill. Review media is in `art/hoplite/review/dig_wrist_r4_2026-10-03/`.
R4 awaits the author's verdict; use the installed B4 source to reproduce
existing behavior rather than silently treating R4 as approved. R1's floating
shield fit remains rejected history.

## Right wrist check coverage

`b2.wrist_bend` removes hand-axis twist and does not measure axial forearm turn.
In the author-rejected R3 dig, even the full relative wrist rotation was below
23degrees while the forearm stayed near a quarter-turn. Check the evaluated
elbow-plane/forearm frame separately, including the loop join, and inspect the
actual original hand/fingers in matched close-up views. R4's local70degree
forearm bound distinguishes that fixture; it is not a universal anatomical rule.
Do not promote a body/equipment or degree pass as the author's motion approval.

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
