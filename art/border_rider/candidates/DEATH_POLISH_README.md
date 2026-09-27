# Border Rider death polish candidate

`death_polish.py` is an isolated source experiment. It reads the approved
uniform-scale body and current death poses, writes only under ignored
`art/border_rider/_work/death_polish/`, and leaves the checked-in carrier atlas
and game install unchanged. Both deaths keep the same 24 phases, slot numbering,
ground pivot, horse/rider split and 40 Hz timing.

The original slung spear released at phase 9 and crossed the falling horse in
phases 9–11 (14, 26 and 32 triangle pairs in plain death; 8, 26 and 34 with an
arrow). `death_spear_sweep.py` tested 150 ballistic launches, temporary offsets
and later release phases against the actual horse/rider meshes. Later release
pressed the strapped spear through the rider. The selected plain-death launch
has a 0.08 m first step; the arrow-death launch takes a slightly faster
rearward path (0.15 m first step) because that fall carries the horse across
the plain route late in the action. Both routes passed `death_numeric_check.py`
at all 24 phases: zero spear/horse or spear/rider intersections, correct
release, and no ground penetration.

The original 0.90 m, 34 mm thick review arrow is reduced uniformly to 0.70 m,
about 26 mm thick; its point of entry remains fixed. A final blood pool grows
over phases 19–24. Its two connected lobes lie under the fallen rider and the
horse's shoulder. The pool is in the **horse** layer, so the horse occludes it
and the rider layer draws over it. A native Horse Archer arrow-death comparison
showed that the first two-lobe render exposed about twice as many red pixels
and looked too dark. The source now reduces both lobe radii about 30% and
brightens their material. **That last footprint/tone change still needs a
fresh beauty render and native-size review.**

Use `run_proof.ps1` only when SHCDE is closed. It starts hidden, BelowNormal,
one-thread Blender and never launches the game. From the repository root:

```powershell
$blend = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
$script = 'art/border_rider/candidates/death_polish.py'
pwsh -File art/border_rider/run_proof.ps1 -Blend $blend -Script $script -Name br_death_plain -Mode death -Extra full
pwsh -File art/border_rider/run_proof.ps1 -Blend $blend -Script $script -Name br_death_arrow -Mode death_arrow -Extra full
pwsh -File art/border_rider/run_proof.ps1 -Blend $blend -Script $script -Name br_death_plain_mask -Mode death -Extra mask-full
pwsh -File art/border_rider/run_proof.ps1 -Blend $blend -Script $script -Name br_death_arrow_mask -Mode death_arrow -Extra mask-full
py -3 art/border_rider/candidates/review_death_candidate.py
```

The full mask pass is required before atlas packing. For an isolated numeric check:

```powershell
pwsh -File art/border_rider/run_proof.ps1 -Blend $blend -Script art/border_rider/candidates/death_numeric_check.py -Name br_death_check -Mode death
pwsh -File art/border_rider/run_proof.ps1 -Blend $blend -Script art/border_rider/candidates/death_numeric_check.py -Name br_arrow_check -Mode death_arrow
```

Then run the read-only pixel checker and isolated packer:

```powershell
py -3 art/border_rider/candidates/check_death_pixels.py
py -3 art/border_rider/candidates/pack_death_candidate.py
```

The last full beauty proof and native-size comparison are at
`_work/death_polish/review/death_native_comparison.png`; its blood uses the
*previous* darker and larger trial. The full mask passes have not yet been
rendered. Accept only after the new beauty render, full masks, read-only
alpha/pivot checks, and packed atlas round-trips. Nothing here installs into
the game; that is a separate QA step.
