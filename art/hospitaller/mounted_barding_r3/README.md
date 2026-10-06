# Crusader head and neck cloth barding R3

**State: PROPOSED.** Static fitting and close-up review from Jerusalem R2,
`594cac539d0b728b3f6fc70c5773fcebcc082c36`. No sprite export, installation or
mounted motion approval. The author's qualified approval of the earlier style
and pennon is not approval of this new fitting.

## Assembly

- New cloth hood covers poll, forehead and cheeks, ending before the muzzle.
  Eye apertures follow a smooth ellipse; the narrow poll clears the ear roots.
- New cloth neck drape covers the neck and throat. It retains the existing
  quartered body curtains and implied mail hem, not Cataphract lamellae.
- Five derived copies of the original head straps/buckles fit over the new
  cloth. Original tack meshes stay hidden and unchanged as checkpoints.
- Jerusalem preserves R2's deep native-blue/white quarters and emblems. The
  extra Templar proof uses white cloth and deep native-red crosses, matching
  the author's new reference scheme and prior dye-depth requirement.
- Rider pose, original anatomy, saddle, blanket, stirrups, shield geometry,
  lance and pennon geometry remain unchanged. The original saddle is largely
  concealed by the tabard/cape; the separate cutaway reveals it.

The horse faces -Y, up is +Z, horse left is +X. Fitting uses the actual Head
bone frame and connected horse skin components, validated by bounds, not a
generic shrinkwrap onto the ears. New garment skin weights interpolate the
identified horse triangles. No Cataphract mesh, armor shader or texture is loaded.

## References and provenance

- Author's private `Downloads/s-l400.jpg`: white/red figurine, viewed for cloth
  coverage and style only; no pixels reused or source model imported. This is
  a costume reference, not historical accuracy certification.
- `cataphract/review/head_coverage_r8/head_coverage_before_after_r8.jpg`: local
  coverage guide, not a quality certification or an armor donor. Its related
  fitting code supplied anatomical frame/eye landmarks for the same horse.
- Existing Kenchoo body and Naminoff tack and original purchased knight retain
  R1's provenance/licence limitations. No new downloaded model or texture is used
  or redistributed. Private derived scenes are not release-ready assets.

## Reproduce

Run Blender 5.2 headlessly, factory startup, two threads:

1. `inspect.py -- SOURCE OUTPUT` inventories the original R2 scene and shows
   close baseline sides. Its first attempt is retained under `inspection-a`.
2. `build.py -- SOURCE FRESH_OUTPUT WHITE_SOURCE` builds the new cloth and tack
   copies. SOURCE is the private R2 `mounted_blue_r2.blend`; WHITE_SOURCE is the
   private Templar R1 `ready/material-candidate.blend`. Both hashes are checked.
3. `verify.py -- SOURCE OUTPUT` reopens both saved candidates and measures the
   actual render-enabled evaluated surfaces and all original rigs/meshes.
4. `proof.py -- OUTPUT FRESH_PROOF_OUTPUT` renders matched before/after heads and
   four 57.37 pixels/metre static proofs. It does not export an atlas.
5. Python/Pillow: `compose.py OUTPUT PROOF_OUTPUT DOWNLOADS_DIRECTORY`.

Current private output is `hospitaller-mounted-barding-r3/trial-d`; proofs are
`proof-d`. Earlier trials are retained, not overwritten. Parameters are in
settings.json. Sources and packed candidate hashes are in manifest.json.

Cycles CUDA, 96 samples, inherited sprite lights, Standard/None, exposure 0.
Close sides use 8-degree elevation; front head uses 20 degrees; full and native
views use the sprite camera's 30 degrees. All review sheets are actual rendered
pixels, with presentation resizing only. Native 1x pixels stay untouched and
their 4x enlargements use nearest-neighbour.

## Actual checks and remaining work

Both reopened candidate scenes preserve all **38 original meshes**, including
coordinates, loop indices, UVs, colour attributes and weights. Source rig rest
matrices, posed matrices and scales have maximum delta **0**. Every original
mesh world matrix has maximum delta **0**. Source file hashes are unchanged.

The hood has **5,941** weighted vertices, neck **4,876**; no garment vertex is
unweighted. Verified semantic selections are 1,428 poll, 1,330 cheek and 128
eye-boundary vertices. All **12 eye sightline rays** per variant are clear.
Both new cloth pieces have **0** triangle-pair intersections with the horse
skin and each eye surface in this saved pose. Ear and muzzle exposure was
visually inspected from both sides and the front.

This is **not a complete contact pass**. The overlapping hood/neck join has
649 pairs, neck/body-curtain join 1,016. Those joins need a sewn connected
garment before cloth simulation. Derived main straps have 0 hood contacts but
252 neck/rein contacts; four small derived buckle parts have 0 hood/neck pairs.
For comparison, hidden original main straps have 1,658 hood and 779 neck pairs.
The derived main tack copy moves 4,640 vertices, at most 76.386 mm; small buckle
copies move 24 each. Preserving originals does not certify the derived fit.

Rider anatomy, reins/hand contact, stirrup/boot fit, full breast coverage and
all gaits/combat/cloth dynamics remain unqualified. The earlier R1 pose limitations
still apply. This is a reviewable coverage proposal, not a production freeze.

Produced 25 final stills and six Downloads sheets; all six sheets were opened
and visually inspected, including native size, full pennon, two close sides,
head detail, cutaway and matched before/after. Author verdict remains pending.
Four original-resolution, transparent side PNGs were also copied unchanged to
Downloads as `Mounted_Crusader_Barding_R3_{templar,jerusalem}_{left,right}.png`
and opened for review; they correspond to the final `close_*.png` renders.

## Local lessons

- Removing grid faces alone leaves a saw-toothed eye aperture. Refit its surviving
  boundary to the intended ellipse; recheck actual eye sightlines afterward.
- Cloth can bury pre-existing straps despite unchanged horse anatomy. A copied
  local strap fit improved visibility, but vertex clearance alone did not remove
  every neck triangle contact; retain the actual remaining counts.
- The R1 sheet helper assumes 640-pixel renders. Reusing it on 1,000/1,200-pixel
  close-ups clipped the right/lower model. This round reads actual source sizes,
  uses matched union bounds and reinspects every assembled sheet.
