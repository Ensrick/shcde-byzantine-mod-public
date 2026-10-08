# Free Cape R30

Author verdict, 2026-10-07: R30 F 3D-REJECTED. "From the moment he starts
getting up his cape is messed up". Preserve this historical proposal's receipts.
Renewed investigation: ../mount_cloth_r31/FAILURE_REVIEW.md.

R29 is 3D-REJECTED for a rigid, potato-chip cape with no convincing cloth motion.
This case investigates only the cape; unchanged R29 mantle, R28 C body/equipment and
R26 sword angle are preserved, not newly approved. No dismount/export/install.
FAILURE_REVIEW.md owns the failure, known setup faults and verification gaps.

## Narrow Trial

The same 1,353-point cape, UV/materials and moving equipped colliders are used.
Only 41 neckline points are fixed; one 41-point soft seam row follows them.
1,271 lower points have zero target weights. B's nominal total solver mass .8,
softened bending/damping and reduced constant +Y headwind failed visually:
the cape bunched onto the upper back. C changes only wind to zero and still
bunches. D tests restoration of inherited mass against C. These are controlled
solver assumptions, not a physically calibrated cloth preset. Original R29 inputs,
native samples and rejected Downloads media remain unchanged.

`diagnose.py` reports shape residuals after optimal rigid carrier removal,
genuine free-point counts and a known rigid-motion negative control. It does
not certify visible folds, contacts or quality. R29's actual no-free-panel
setup fails the free-panel gate. Native/display samples remain separate.

## Reproduce

Use Blender 5.2 and fresh private output directories. The B recipe is
known to fail; the example below reproduces evidence, not an approved cape.
For C add `--wind-response 0`; for D also add `--total-mass 473.55`.
E adds `--no-object-collision` to D and is diagnostic only. F instead uses
`--total-mass 473.55 --wind-response .06 --inherit-material-settings`, preserving
the source material/damping with only its lower-panel goals removed.
Source and sample hashes
are checked before edits; paths are supplied, not embedded. Preserve private
paid-rider / CC BY-NC-SA horse inputs and outputs outside Git/public release.

```powershell
& $Python art/hospitaller/mount_cloth_r30/diagnose.py --samples $R29Samples --out "$Private/diagnosis-r29.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r30/build.py -- --scene $R29F --samples $R29Samples --out $Candidate --total-mass .8 --wind-response .0002
& $Python art/hospitaller/mount_cloth_r30/diagnose.py --samples "$Candidate/native_samples.npz" --label 'R30 candidate' --out "$Candidate/diagnosis.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/audit.py -- --source $R29F --candidate "$Candidate/crusader_free_cape_r30.blend" --samples "$Candidate/native_samples.npz" --receipt "$Candidate/build.json" --out "$Candidate/audit.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/assets.py -- --source $R29F --candidate "$Candidate/crusader_free_cape_r30.blend" --out "$Candidate/assets.json"
& $Blender -b -t 4 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/render.py -- --scene "$Candidate/crusader_free_cape_r30.blend" --out "$Candidate/key-raw" --frames 1 49 103 144 --views front_left left back_left right --device CPU --samples 8
```

Inspect the hanging shape and largest mounting/settling phases before full
production-colour clips. No numeric bake, free-point count or preservation
result may substitute for the actual rendered cloth behavior and author verdict.
The baked final frame is held; a reset to standing is not a dismount animation.

Mass and wind arguments are required so a failed experiment cannot silently
become the default cloth recipe. B/C/D used the preserved builder SHA256
`fbe08f43469200e2ff400fd5cdf90321479b72886b6abcaacf9a4e9565d28b98`;
the subsequent builder records its own hash and does not claim that preservation
was checked merely because baking finished.

The no-object-collision control is always labelled DIAGNOSTIC; passing through
the rider must never be promoted as moving cloth. F's initial four-angle
renders show a hanging panel with the original collision enabled. Full-action
review and the author's verdict remain separate gates.

F is the selected PROPOSED cape-only test. `manifest.json` records the original
settings, exact scene/sample hashes, preservation checks and all-frame decoded
review. Both 49-frame GIFs and the matched before/after image are in Downloads.
All four views were inspected; folds and layer intersections still need work.
The mantle is unchanged and the author's verdict remains pending.
