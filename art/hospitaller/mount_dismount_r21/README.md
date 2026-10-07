# Mount And Dismount R21

State: **PROPOSED**, first complete transfer study, not a mounted-animation
approval or a sprite input. No game files or the R20 static gallery are changed.

Current review checkpoint: the author asked, "Show me what you have."
The four paired-view GIFs and two phase sheets are in Downloads. Further motion
and cloth refinement is held for their feedback. Representative decoded phases
were inspected from all four angles; no claim of frame-by-frame visual approval.
The unobstructed arm-chain proof remains pending, with no new render started.

The longsword stays in a matching long sheath. The rider starts with free hands,
uses the left stirrup and saddle for the ascent, swings the right leg over the
croup, seats, then takes the front-left shield and the right-side planted lance.
The dismount returns both items before the supported step-down.

## Authority And Reference

Appearance: packed R20 at art commit
`239ae098298d9676c792b18b07038159eee8f26a`, scene SHA-256
`e7a82193ef3f1b672d7eb912bbe6211fdd5f874dfb33cee06212c5700e830f9e`.
The latest approval covers the shown enlarged kite sizes, not all contacts.
See [DESIGN.md](DESIGN.md) for the confirmed direction and protected scope.

Installed UAL1, UAL2 and KayKit discovery found no suitable mount clip. This is
custom reference-guided kinematics, **not retargeted mocap**. The human reference
is Jennifer Leach, WSU Extension, *Beginning Horsemanship*, printed pp.37-38,
figures43-46. Both pages were rendered and visually inspected. The reference
informs the supported transfer and leg path, not a frame-exact animation donor.
https://s3.wp.wsu.edu/uploads/sites/2050/2023/01/em4842e-Beginning-Horsemanship.pdf

No newly downloaded model is introduced. The private R20 source retains the
existing asset provenance/restrictions, including the horse's CC BY-NC-SA
restriction despite its legacy object name containing `CC0`. Packed source
scenes and derived model data stay outside Git. The WSU guide is only inspected,
not redistributed or incorporated into model/texture data.

## Reproduce

Use Blender 5.2 (the source version), a private scratch directory, the native
palette JSON from the team-colour audit, and a font supplied as arguments.
Placeholders below are caller-selected paths, not files inside this case.

```powershell
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/build.py -- $R20 $Out
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/verify.py -- $R20 "$Out/crusader_mount_r21.blend" "$Out/verify.json" "$Out/build.json" "$Out/crusader_dismount_r21.blend"
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/render.py -- --scene "$Out/crusader_mount_r21.blend" --out "$Out/mount_raw" --step 2 --views front_left left back_left right
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/render.py -- --scene "$Out/crusader_dismount_r21.blend" --out "$Out/dismount_raw" --step 2 --views front_left left back_left right
& $Python art/hospitaller/mount_dismount_r21/compose.py --raw "$Out/mount_raw" --out $Review --palette $Palette --font $Font
& $Python art/hospitaller/mount_dismount_r21/compose.py --raw "$Out/dismount_raw" --out $Review --palette $Palette --font $Font
```

Render one Cycles/CUDA worker at a time. The four views use the inherited
production lights/material flags, Standard/None, native team index1 tint and
fixed 400x440 camera panels. Two paired-view GIFs per action stay below 5 MB each,
preserving 24fps action time with an extra one-second endpoint hold. The planted
horse has no new gait.

All three shield assemblies retain their R20 mesh size and original attachment
offsets. The motion review shows Templar/team-on-white, Bay, gold, triangular
kite. Other cosmetics remain in the bank, **not independently motion-approved**.
Do not call the old appearance selector on a candidate: it activates the
original parented props rather than these transfer copies.

## Method And Limits

- Animate the actual humerus/biceps, forearm, clavicle, spine, pelvis and leg
  chains; keep native rest lengths and scales. Palm sockets are distinct from
  bone heads. The lance pull uses its original glove-derived shaft socket.
- Shield storage uses the exact pickup transform. The world-keyed prop stays
  still until takeover; the reverse returns it. There is no parent-switch pop.
  Storage/hanger hardware and attachment to a moving horse are not yet authored.
- Preserve the source body's **held R17 shape key**, not its unused Basis.
  Original body remains a hidden checkpoint. Only a derived copy has finite
  absolute skirt-drape keys. The mounted endpoint returns to source geometry.
- Frozen cape/mantle are inverse-bound to the rider for this study. The source
  object-coordinate material masks are carried into a fabric-bound attribute
  in copied materials so rebinding does not slide their painted regions.
- Contacts were classified by sleeve, glove and skirt region. Early trial
  shield crossings were measured with a placement scan, then the stored shield,
  pickup and torso reach were moved together. No blanket geometry inflation.
- Four clear key poses did not clear the action: half-frame evaluation found
  sleeve/leg/skirt crossings between them. Further prop-only scans still left
  leg contacts, so the ascent's whole-body and knee path were revised instead.
- Blender can exit zero after a Python traceback. Use `--python-exit-code 1`
  and require a fresh receipt with matching input hashes. Copy plain names/data
  before opening another scene; an RNA object handle does not survive a reload.
- Quaternion continuity and whole-chain guides avoid a last-phase hand twist.
  Dismount reverses every related rider/prop/skirt channel, not just the skeleton.
- A linear elbow-pole blend crossed its own arm axis and turned nearly 79 degrees
  in one frame. Even an arc retained a branch switch when the starting pole lay
  near that axis. A fixed lateral starting pole and unwrapped angular route
  reduced the right-arm half-frame peak to 10.63 degrees in this study. This
  measured case is not a universal joint-limit solver.

These garments use deterministic fitted deformation, **not a native cloth
simulation/bake**. Full cloak/mantle/body/horse/saddle contact, storage fasteners,
dynamic balance, game timing and mount/dismount state events remain pending.
Numerical endpoint, socket and sampled-triangle checks are limited evidence,
not human-anatomy or natural-motion certification. See the manifest for actual
measurements and remaining defects; author review is pending.
