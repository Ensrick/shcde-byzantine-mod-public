# Armored horse binding proof (isolated)

This is a **headless art experiment**, not an in-game unit or replacement atlas. It reads the author's
`D:\Game Mods\Stronghold\Stronghold Crusader DE\armored-horse.zip` and the already-approved
`art/horse/Horse_Gaits.blend`, and writes only under this candidate's ignored `_work/`. It does not edit
the production horse, Border Rider, Cataphract, their sprites, or any installed game files.

## Sources and licence

The download's Windows origin metadata identifies [**Armored Horse** by naminoff on Sketchfab](https://sketchfab.com/3d-models/armored-horse-98c3f1c40a6b422dba76bf5403e0a3d8),
listed there under **CC Attribution (CC BY)**. The archive itself contains no licence text. The exact
archive SHA-256 is `26529b159799afce45a283bf9c8f78eeff1d7a058b4a4ce6dceab46b0594b899`.
It contains an unrigged Collada DAE: nine meshes, no skin controller, no armature, and no actions.
The proof retains the creator's albedo maps and keeps the raw archive out of git. If any derived art
ships, credit “Armored Horse by naminoff, Sketchfab, CC Attribution,” link the
[model](https://sketchfab.com/3d-models/armored-horse-98c3f1c40a6b422dba76bf5403e0a3d8),
and state that it was modified for this mod. The model page labels the licence CC Attribution; the
downloaded archive contains no separate licence text.

The other new `Downloads/horse.zip` is [Horse by kenchoo](https://sketchfab.com/3d-models/horse-86d47bdcd5ab41238ba44547e4d21f9c),
which has one `Horse_walk` clip on a different 38-joint skeleton. Its Sketchfab licence is **CC BY-NC-SA**,
and its page cites a separate CC BY basemesh. That download is not used in this proof. The movement
source remains our existing Quaternius CC0 `Horse_Gaits.blend` with repaired hoof contacts, walk,
derived canter, gallop, idle, and a 50-bone `AnimalArmature` with the `Torso2` saddle socket.

## What is actually tested

`build_candidate.py` imports the DAE headlessly into Blender 4.4, aligns it with the CC0 horse, and
barycentrically transfers skin weights from the nearest triangle of the canonical horse. It renders
idle, walk and canter at frames 0, 8 and 16 from a three-quarter view, plus frames 0 and 8 from the
side. Four visibility choices are rendered at each sample:

1. The untouched canonical CC0 horse.
2. The entire newly downloaded horse, body and gear, skinned to the CC0 rig.
3. The downloaded gear over the canonical CC0 horse.
4. The same gear with the original rear harness islands omitted. The original mesh remains in the
   candidate; only this separate review variant drops them.

Commands from the repository root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/armored_horse_binding/build_candidate.py
py -3 art/horse/candidates/armored_horse_binding/make_sheet.py
```

Review:

- `_work/review/comparison_3q.png` and `_work/review/comparison_side.png`: columns show the four
  variants; rows show idle, mid-walk, mid-canter.
- `_work/Armored_Horse_Binding_Proof.blend`: all fitted objects and the canonical action library,
  kept locally rather than committed.
- `_work/proof_report.json`: nearest-surface distances, transferred bone groups, limb deformation,
  ground bounds and the count of omitted rear-harness vertices.

## Result and next step

The **full new body does animate**, but its hind legs and tail fold and stretch visibly in walk and
canter. At the current registration its body has 4.23 cm median distance from the donor skin, and its
mid-canter frame has about 1.9× edge stretch at the 95th percentile. A nearest-surface skin transfer
is insufficient; this full-body route needs a hand-authored anatomical bind and body-specific
weights, especially at hock, knee and tail. It is not sprite-ready.

The **trimmed gear on the canonical horse** is the viable direction of this proof: it follows the
approved hoof-locked gaits, keeps the rider's existing saddle-socket convention, and removes the rear
straps that visibly float and spike during canter. The neck armor and nose mask have been registered
forward; the original texture maps remain. Its dark source colours and front reins will need a native
sprite-size lighting review. The downloaded saddle has not been checked against the current rider's
pelvis/stirrups, and all gait samples and facings still need intersection checks before integration.
The omitted rear harness is better replaced, if desired, with tack built on the canonical rig.
