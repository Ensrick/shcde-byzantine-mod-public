# Cataphract R95: scale-mail cheers and mace deaths

PROPOSED complete native 3D review. No sprite export or game installation.

The author approved the four shown R94 clips and requested the next four.
This batch fits the approved R91 full scale rider/horse appearance to the
complete R73 mace cheer, R74 lance cheer and R76 ordinary/arrow mace deaths.
Each has steel and gilded previews. Original motion, fist geometry, right grip,
equipment release, blood and action-specific cape/plume samples are protected.
Exact sources and their approval records are in `sources.json`.

Cheer lasts 4.5 seconds including raising, gestures and full recovery. Both
deaths retain the complete fall and final hold, with the R76 approved native
mace drop and its explicit 10mm rear-contact fitting interval. Ordinary death
hides the source horse arrow; the arrow version is derived from that saved
scene with arrow visibility restored. No new motion or physics solve is claimed.

Current helmet/cape roots are fitted with the R94 source-preserving method.
The accepted R81 shield carry is used for cheers; the complete original death
arm and shield release remain unchanged. Original guarded wrists and fists are
retained. The imported sleeve follows the existing native forearm Twist bind.
Gilding changes only metallic shader regions, preserving textures and leather.

Reproduce from repository root with headless Blender 4.4:

```powershell
& art/cataphract/review/scale_finish_r95/run.ps1 -Stage reference
foreach ($action in 'mace_cheer','lance_cheer','death','arrow') {
    & art/cataphract/review/scale_finish_r95/run.ps1 -Stage build -Gait $action
    & art/cataphract/review/scale_finish_r95/run.ps1 -Stage check -Gait $action
    & art/cataphract/review/scale_finish_r95/run.ps1 -Stage render -Gait $action
    py -3 art/cataphract/review/scale_finish_r95/compose.py $action
}
```

The runner refuses reused log tags and candidate paths. Sources are backed up
and hash-checked before fitting. Native saved scenes and all decoded full clips
must be checked before recording self-review. Raised rest-elbow style flags are
observations; a standing-rest chest envelope cannot identify a fallen body and
is explicitly not applicable there (see R94 `INCIDENT.md`). Native control
validation and actual equipment geometry checks remain active throughout.
Finite sampled intersections and source fidelity do not establish universal
anatomy, continuous clearance, other loadouts or game readiness.

Shown loadout: darker Black horse, white-floral small round shield. Author
verdict on this scale combination, other variants and game integration remain
separate. Native production Cycles materials and Hoplite lighting are used;
bitmap processing only composites, labels and encodes actual Blender renders.

The mace-cheer check records an inherited cape contact with the horse's upper
tail closure (maximum 206 broad triangle-overlap pairs), identical on source
and candidate. The other four horse-armor surfaces have zero reported cape
overlaps. Rest-profile flags are solely the raised elbow's height in this cheer.
These observations are preserved separately from new rider/weapon clearance;
no blanket zero-contact claim is made. Later action receipts and complete
visual review determine their respective coverage.

Final self-review inspected all 1,122 decoded clip frames and 36 opposite-view
phases. All four candidates have hash-verified native backups; the twelve full
clips are pinned in `media_receipt.json`. The ordinary/ranged arrow visibility
audit covers all 193 integer phases each. `PROCESS_NOTES.md` records the read-only
diagnostic and its preserved launch errors. These are proposed previews for the
author, not an in-game acceptance or approval of every shield/coat combination.
