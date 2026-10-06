# Mounted Orders and Jerusalem Outfit R1

State: **PROPOSED**, private static 3D appearance review, 2026-10-05.
No riding motion, fresh mounted cloth bake, atlas or installation. Existing
on-foot scenes and game files are untouched. See DESIGN.md for author direction.

## Sources and Changes

The knight input is the frozen Templar R1 material candidate from `9e1e1f76`.
Purchased source rights remain unresolved for redistribution in CREDITS; this
round reuses the existing private scene and distributes no third-party files.
The Kenchoo horse and Naminoff tack reuse the existing credited private sources.
The latest author-supplied Downloads `images.jpg` is a visual reference only.
Hashes are in manifest.json. No image generator was used.

Quartering is cloth-bound UV data, not a screen-space overlay. Jerusalem blue,
red and black read the existing native RGB receipt. On-foot candidates retain
ready frame241, original geometry and every pose matrix. Existing appearance
recipes and input textures are not overwritten.

A uniform 0.4 rider parent converts the 2.5x review scene to horse metre space;
hips seat at 1.53 m. Original-length arms/legs are fitted for one static pose.
Original posed fists/shield binding are retained. Shield width/height scale
around the actual palm while preserving handle depth. The lance uses the
original weapon's calibrated palm/shaft axes. The existing short sheath replaces
the long sheath only in this mounted candidate.

Split cloth panels wrap the horse back with a saddle/leg gap. Separate mail
panels extend 65 mm beyond the hems. These are visual fits, not simulated cloth.
A continuous derived cape drape retains neckline anchors; original cape geometry
is preserved in the source scene. Two square crosses are present per flank.

## Evidence and Limits

Final private outputs: mounted `trial-g`, foot `jerusalem-foot-d`, supplemental
`proof-a` under the external run directory. Six composed author sheets are in
Downloads; all were opened. Coverage: 21 mounted stills, 12 Jerusalem foot
colour/view stills, 2 matched original comparisons, 6 actual native-size foot
proofs and 4 unobstructed mounted-arm diagnostics. Cycles uses sprite key/fill/
world, Standard/None and native RGB; the foot scene keeps original material flags.
The final saved shield is viewport-visible as well as render-visible. Against
trial-f, all 21 alpha buffers are exact; RGB differs by one byte at at most five
pixels per frame. The cause of that tiny render variation was not isolated.
Both final mounted sheets were reopened and visually inspected.

Foot pose delta 0, geometry counts unchanged and front/quarter alpha exact.
Four mounted inputs retain their hashes. Reopened mounted fit: 78 rest bones
unchanged, local scale error 3.58e-7, maximum relative length error 8.27e-6
(below 0.001%). Actual left-hand skin 134 vertices/256 triangles versus painted
shield 30 triangles has 0 crossings in this pose. Limb endpoint miss at most
5.68 micrometres; joint connection miss 0. This is not full anatomy/contact approval.

The 34.39/39.57-degree forearm-to-hand bone-axis angles are not calibrated
anatomical wrist measurements or passes of the 8-degree held-grip registry gate.
Original finger preservation is not anatomy certification. Joint range, strain,
grip enclosure, whole-kit contact, gait, rein control, cloth collision/recovery
and in-game appearance remain pending. Mounted Hospitaller dye is a first-pass
separate approximation, not a full R4 material-bank replacement.

## Reproduce

Run Blender headlessly with `--background --factory-startup -t 2
--python-exit-code 1 --python SCRIPT -- ARGUMENTS`; outputs must be fresh.

- `inspect.py OUTPUT KNIGHT HORSE`: read-only inventory.
- `build.py KNIGHT HORSE ORIGINAL_GRIP_SCENE PALETTE OUTPUT`: mounted fit.
- `foot_jerusalem.py KNIGHT PALETTE OUTPUT`: on-foot materials.
- `proof.py KNIGHT FOOT_OUTPUT MOUNTED_OUTPUT OUTPUT`: matched, side, native and arm evidence.
- `audit.py MOUNTED_BLEND REPORT_JSON KNIGHT`: reopened hand/board and bone checks.
- `compose.py MOUNTED_OUTPUT FOOT_OUTPUT DOWNLOADS --proof PROOF_OUTPUT`: assembly, no repainting.

Blender 5.2.0 LTS/CUDA and Pillow. No game launch, live physics, runtime option
change or deployment. Private source files are supplied by arguments, not tracked.

## Findings

Published context: [Met horse-armour history](https://www.metmuseum.org/fr/essays/horse-armor-in-europe)
places textile caparisons/mail trappers in this period, but does not certify
this silhouette. The [Morgan Crusader Bible](https://www.themorgan.org/collection/Crusader-Bible)
was period context only; its folios were not inspected as animation donors.

Local lessons: evaluate render-visible but viewport-disabled objects before
contact checks, or Blender can leave a shield at an identity matrix and produce
false zero-crossing results. The corrected check rejects the original bad fit:
61 crossings and 14 vertices up to 14.28 mm in front; the final has 0 crossings and
0 front intrusions over 134 covered hand vertices. This is a scoped negative
fixture, not full grip qualification. Scale shields about the palm and preserve
handle depth; uniform scaling put fingers through the front. A hard cape-height clamp
made a folded hole; a continuous drape replaced that method. Explicitly route
original image/tangent-normal UVs and mask prints to cloth when adding appearance
UVs. Metal can still reflect nearby coloured cloth without painted texture edits.
These are local static fixes, not a reusable mounted animation solver.
