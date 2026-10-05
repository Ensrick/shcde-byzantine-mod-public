# R38 riding kit review

User requested a sabre scabbard, bow, bow case and arrow quiver. Reuse the
Border Rider bow and quiver. This first fitting is on the approved darker
red/gold R37 model. Preserve all prior finishes and source checkpoints;
propagate to other finishes after the kit placement is accepted.

## Added equipment

- Matching sabre scabbard and two original suspension rings from Arnold
  Konrad's prepared Mameluke Saber. Original geometry/UV/PBR maps retained,
  at the same uniform 0.96 scale as the actual held sabre. Left hip,
  descending backward beside the leg, not hung from a hand socket.
- Border Rider R12 riding quiver, original generator and materials: 417.6 mm
  tapered leather pouch, oval open rim, eight individually fanned arrow tails
  with shaped feathers/nocks. Right hip, following the mounted thigh angle.
- Border Rider's human-authored prepared cavalry recurve bow, 1.05 m long,
  with the correctly braced string following the limb bellies/nocks. Reuse
  the exact private source; no image-generation edit or new bow model.
- New dark grain-leather bow case, following the lower recurved limb, open
  mouth with a narrow gilt rolled lip. Left side behind the sabre scabbard.
  Separate curved leather suspension straps connect the kit to the sash.

All thirteen added objects are parented to the actual rider pelvis. Existing
hands/fingers, weapon grip, joints, armor, pose, horse and materials are not
edited. This is an equipment fit, not an archery animation or a game install.
Scabbard imported maps retain their original source appearance; finish
matching of new fittings in other variants remains after placement review.

Initial trial put the pouches too far behind the rider (preserved `review/`).
Bring the mouths forward beside the hips and shorten the suspension. The
closer bow intersected the torso and barding, so the builder tests bounded
outward offsets of the COMPLETE bow/case assembly against actual triangles.
Select the nearest zero-crossing candidate (grip X=0.475 m); preserve the
bow/case relationship and move only the ends of its two suspension straps.
Full checks/previews for this revision are in `review_checked/`; earlier
scene trials are preserved. `contacts.py` independently tests all four kit
meshes against visible torso, shield and front/hind quarter barding. The
bow inside its case is intentional and excluded from inter-prop checks.

## Reproduce and source handling

Use the existing headless wrapper, one job at a time, with `build.py`,
`verify.py`, `contacts.py`, then `render.py`. Frozen source hashes and exact paths are in
`manifest.json`; large scenes/previews live on D:. Run `compose.py` with
bundled Python to arrange the native rendered views and create the backup.

The actual downloaded cavalry bow lives in the shared checkout's private
`art/shared_gear/recurve_bow/_source/prepared/recurve_bow.blend` and `.json`.
Its source license/provenance remain in that folder's README and CREDITS;
the matching sabre/scabbard's attribution remains in `design_r2/README.md`
and `source_receipt.json`. Native bow mesh and materials are loaded at use
and render time, stripped from the saved candidate/backup. The scene stores
a named procedural proxy and the fitted bow transform; `render.py` swaps
in the actual source before rendering. An implementation reader must use
that same injection when opening/rendering this candidate.

**Cleanup hardening:** the shared generic `strip_models()` scans every
`gear_model` tag, including unrelated preexisting Cataphract gear. Do not
call it on this complete assembly. Snapshot datablock names before importing
the bow; restore its saved proxy; remove only NEW imported bow blocks tagged
`gear_model`. Preserve all preexisting blocks. Verification confirms the
named native bow meshes were removed and every original material/image kept.

Independent verification reopens both source and candidate. Compare all 115
original mesh/UV/skin/normal signatures, original rigs/rest/pose/finger
channels, transforms/visibility/parents/bindings, all original shader graphs,
73 packed images and crown/shield/trouser FACE masks. Check the original
scabbard mesh against a fresh native append at uniform 0.96 scale, original
R12 quiver counts/manifold receipt, and pelvis parenting of all additions.
Multi-angle images remain necessary for kit fit; these checks do not certify
clearance through future complete actions or ready-to-ship animations.
