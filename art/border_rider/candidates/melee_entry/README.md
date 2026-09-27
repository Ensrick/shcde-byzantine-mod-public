# First-cycle melee-entry candidate

This isolated Blender proof tests a seven-phase switch from the Border Rider's
low bow carry and back-slung spear to the existing two-thrust melee. It renders
**only the upper-rider layer** and leaves every current carrier atlas and game
file unchanged. The horse/lower layer remains the staged native melee block.
Phase 7 copies the current source pose and equipment, then phase 8 is the
unchanged first-hit frame. The hand targets are solved with two-bone IK; the
body, bow, spear, sling and reins all move through the entry.

The candidate is experimental until every facing, grip, horse crossing and
7→8 join is reviewed at native sprite size. Its first phase is intended for
ride/idle carry; a melee interruption in mid bow draw requires a separate
trace and likely a second entry variant. See `../../MELEE_ENTRY_ROUTE.md` for
the exact-identity runtime guard and sound implications.

Run only with the game closed and one headless render lane available:

```powershell
$base = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
$script = 'art/border_rider/candidates/melee_entry/build_candidate.py'
pwsh -File art/border_rider/run_proof.ps1 -Blend $base -Script $script -Name border_rider_melee_entry_beauty -Mode beauty
pwsh -File art/border_rider/run_proof.ps1 -Blend $base -Script $script -Name border_rider_melee_entry_mask -Mode mask
```

Outputs stay in ignored `_work/raw/` and `_work/diagnostics.json`. No packed
atlas or runtime path is wired to this candidate yet. After both passes:

```powershell
py -3 art/border_rider/candidates/melee_entry/review.py
```

This checks all 112 beauty/mask PNGs, alpha and team-colour presence, then
creates `review/entry_all_facings_native_1x.png` with carry, the seven entry
poses, the untouched native hit at phase 8, and the ordinary melee repeat.
