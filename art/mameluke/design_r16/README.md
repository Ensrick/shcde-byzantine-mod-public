# Mameluke R16 — restored shield hand and downloaded round shield

Author: "Looking good, his hand is warped still, this was fixed on the
Cataphract. He has the wrong shield." R15 gold trim accepted for static look.
Freeze its saved scene/hash before this correction; no armor or face changes.

The Mameluke and accepted Cataphract R35 carry have identical 3,315-vertex /
5,338-face glove topology, group names, rest rig and original arm positions.
Transfer only R34's 1,147 restored left-hand vertices/normals and the matching
left hand/cuff skinning/mask region. All other coordinates and weights remain
exact. Apply R35's left lower-arm and wrist bases and its corresponding source
digit bases; preserve original rig rest and every unrelated pose. The restored
fist is already baked and rigid to the palm: do not curl it a second time.

R35 is a scoped static carry reference accepted by the author, not a complete
animation reference. Its underlying fist source is the original Quaternius CC0
`Male_Peasant.gltf` with human-authored UAL2 `Idle_Shield_Loop`, frame 12. R34's
diagnosis distinguishes baked geometry, mask omissions and a backwards wrist
rest frame; resetting digit channels alone did not repair those problems.

Replace only the old red Cataphract round-board/rim/handle placeholder with the
original downloaded S2 `VikingShield.fbx`, reviewed in `asset_review_r1`.
Import its original supplied 1k albedo/normal/roughness/metallic textures, pack
them and retain its wood grain, metal boss, rim, rear handle and UVs. Uniform
fitting produces a 60 cm round shield; all four parts use one native `hand_l`
attachment and preserve their original relative geometry. The source is kept
unchanged. S2's original creator/license identification is still recorded as
unresolved in the equipment review; this local candidate is not distributed.
The FBX supplies a constant Alpha of .2 despite solid wood/metal surfaces.
Repair that import value to 1 on a material copy, retaining original PBR maps.
The retired shield carrier and its hidden children naturally follow the corrected
hand; their original local bases and parent links are preserved. Every unrelated
original object's world transform remains exact after reopening.

The initial guessed mount sat at the wrist and was rejected in our close-up.
`grip_landmarks.py` reads the original authored closed finger joints solely as
landmarks, fits their loop centers and row, and records a shaft channel in the
native hand frame. `refit_handle.py` moves only the new shield to that channel,
with no changes to the restored fist or other equipment. Final handle placement
is visually inspected in `after_shield_grip.png`; source landmarks alone are
not contact certification. Mounted/front/quarter/side/rear images are refreshed
after the refit. Shield-hidden hand/arm diagnostics are reusable because their
entire geometry, poses, lighting and material state remain exact.

`probe.json` records exact source hashes, source anatomy and imported shield.
`manifest.json` records the allowed shape/weights/pose change, mount and hashes.
`verify.py` reopens baseline/reference/candidate and checks the protected region,
UVs, topology, rest bones, poses, object transforms and original material slots.
`render.py` uses actual Cycles/hoplite-b lighting for equipped angles and matched
unobstructed hand/whole-arm diagnostics. Diagnostic hiding never alters the
saved scene. Numerical wrist alignment does not certify shield-grip contact or
complete motion; inspect the actual images and retain author review pending.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r16/probe.py -Tag mameluke_r16_sources
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r16/grip_landmarks.py -Tag mameluke_r16_channel
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r16/build.py -Tag mameluke_r16_hand_shield
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r16/verify.py -Tag mameluke_r16_saved_check
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r16/render.py -Tag mameluke_r16_review
python art/mameluke/design_r16/compose.py
python art/mameluke/design_r16/backup.py
```

Static 3D review only. No new actions, sprite render, game launch or deployment.
