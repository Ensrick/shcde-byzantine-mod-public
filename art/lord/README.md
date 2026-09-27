# Byzantine Lord rough draft

The separate [gilded lamellar candidate](GILDED_LAMELLAR.md) builds on this
draft with a 90-plate gold cuirass and measured native Lord scale. It has its
own review and private atlas package while the current draft remains intact.

This is an isolated, editable placeholder for the custom Lord. It derives from
the project's CC0 uniform-scale shared humanoid and does not replace any Firefly
model or modify a live game installation. The visual shorthand is an imperial
purple tunic, crimson mantle, gold court collar and circlet, and a spathion.
The same body is the initial appearance for the player's Byzantine choice and
all four Byzantine AI lords; character-specific variations can come later.
After the first silhouette pass, the build narrowed the hip sheath and
replaced the broad gold shoulder shelf with a curved gorget. The defeat now
finishes in a grounded side collapse with the sword released beside the body.
Its kneeling boot soles are within 1 cm of the ground; at the final pose the
torso and arm bear the body, while the legs no longer support it.

The saved [Lord_Rough.blend](Lord_Rough.blend) contains six Lord actions:

| Action | Native requirement | Editable frames |
|---|---|---:|
| Calm walk | 16 phases plus 16 halfway poses | 32 |
| Armed walk | 16 phases plus 16 halfway poses; phase 5 is the keep-door guard | 32 |
| Greet | 48 gestures, readable in reverse and short loops | 48 |
| Melee | 70 phases: chained chop, spin, diagonal blow | 70 |
| Defeat | 28 phases: arms rise, kneels, sword drops, body collapses | 28 |
| Inspect | 30 gestures, returning to rest for guard-loop use | 30 |

[carrier_slots.py](carrier_slots.py) maps every one of the native Lord's 1,680
primary slots and 256 walk alternate slots to an action, frame, facing and
drawn/sheathed/dropped sword state. The 16 unrequested slots (1200-1215) use the melee
guard. Its totals are checked on every build and in the saved-blend validator.
The approved native camera uses 72 rendered pixels per metre on a 256×256
canvas, with the Lord's world-ground point fixed at pixel (128,80) from the
bottom left. The frame table retains the native carrier's 64 pixels per unit.
The native timings and block boundaries are in
[CARRIER_LORD.md](../hoplite/CARRIER_LORD.md).

## Rebuild and validate

From the repository root, with Blender 4.4:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend --python art/lord/build_lord.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Rough.blend --python art/lord/validate_lord.py
```

The build writes only inside this directory. Validation checks the full slot
contract, all six actions, hidden spearman gear, skin weights on the new
clothing, the drawn sword's hand attachment, and defeat ground contact. It
does not render. When the shared Blender queue is free, the following commands
produce eight samples at both 300×340 review size and the 256×256 native game
camera, then build side-by-side sheets. Each sample uses `carrier_slots.py`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Rough.blend --python art/lord/render_review.py
py -3.13 art/lord/make_review_sheet.py
```

`py -3.13 art/lord/make_portrait.py --proof` can crop the 60×60 Options
portrait from the approved native greeting proof before the complete export.
The normal command below rebuilds it from raw atlas slot 307.

After the proof is approved, export and pack all 1,936 native slots. The raw
PNG frames and packed preview pages are local build outputs, not stock assets.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 1 --factory-startup art/lord/Lord_Rough.blend --python art/lord/render_atlas.py
py -3.13 art/lord/pack_atlas.py
py -3.13 art/lord/check_private_atlas.py
py -3.13 art/lord/make_portrait.py
dotnet run --project runtime/preview/lord-checks/LordChecks.csproj -c Release
dotnet run --project runtime/preview/checks/PreviewChecks.csproj -c Release
```

The atlas check walks all 1,936 raw and packed frames, checks transparent
padding and exact alpha, reconstructs the native ground pivot after trimming,
compares every atlas crop with its raw PNG, and verifies the package hashes.

The approved 72 px/m export passes that check: 1,936 nonempty frames on one
4,096×4,096 page, no frame touching the canvas edge, and no pixel or hash
mismatch. The narrowest frame still has 2,244 visible pixels. The finished
raw-slot-307 portrait matches the proof-derived 60×60 tile pixel for pixel.
The tight-crop walk/death median heights are 114/118 px against stock rect
medians of 127/130 px (stock includes roughly 3–4 px transparent padding per
side). The death block's maximum tight alpha width is 123 px; stock's 153 px
figure is its maximum Sprite-rectangle width at a different pose. The
[native motion audit](NATIVE_MOTION_AUDIT.md) compares like-for-like alpha,
true pivots and all facings. The draft's final grounded pose has only a 7 px
minimum canvas margin, so camera enlargement would risk clipping rather than
solve the pose difference.

This is a rough draft: the mantle is bone-weighted without cloth simulation,
the face uses the shared humanoid's simple material, and the melee spin still
needs visual review at game speed. The exact Lord route, Options tile,
save/reload, four AI identities and all six animation groups still need an
in-game QA pass. No live install or game launch was done for this draft.
