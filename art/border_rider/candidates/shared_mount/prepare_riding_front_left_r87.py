"""One-time R87 review scaffolding; record subsequent scoped R86 approval."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'review/riding_front_left_r87'

def replace_required(text, old, new):
    assert old in text, old
    return text.replace(old, new)

for stem in ('riding_left', 'render_riding_left', 'compose_riding_left',
             'verify_riding_left', 'finalize_riding_left', 'probe_riding_loop'):
    dest = HERE / f'{stem.replace("riding_left", "riding_front_left")}_r87.py'
    assert not dest.exists(), dest
    text = (HERE / f'{stem}_r86.py').read_text(encoding='utf-8')
    text = replace_required(text, 'R86', 'R87')
    text = text.replace('riding_left_r86', 'riding_front_left_r87')
    text = text.replace('probe_riding_loop_r86.py', 'probe_riding_loop_r87.py')
    text = text.replace('riding_left_review', 'riding_front_left_review')
    text = text.replace("aim='left'", "aim='front_left'")
    text = text.replace('leftward', 'front-left').replace('Leftward', 'Front-left')
    text = text.replace('R87_Left_Riding_Shooting', 'R87_Front_Left_Riding_Shooting')
    text = text.replace('left_riding_two_views', 'front_left_riding_two_views')
    text = text.replace('AIM_DEGREES=90;TORSO_DEGREES=90', 'AIM_DEGREES=45;TORSO_DEGREES=45')
    text = text.replace("==90 and metrics['max_torso_turn_deg']<=90.00001", "==45 and metrics['max_torso_turn_deg']<=45.00001")
    text = text.replace('relative_aim_degrees=90', 'relative_aim_degrees=45').replace('<=90.00001', '<=45.00001')
    text = text.replace("OUT.parent/'riding_rear_left_r85'", "OUT.parent/'riding_left_r86'")
    text = text.replace('accepted rear-left R85 (top), front-left R87 (bottom)', 'accepted left R86 (top), front-left R87 (bottom)')
    text = text.replace('matched_rear_left_left.jpg', 'matched_left_front_left.jpg')
    text = text.replace('R85/R87', 'R86/R87').replace('front-left side aim', 'front-left quarter aim')
    text = text.replace('Other firing directions and horse facings', 'Combined eight-aim review and remaining horse facings')
    text = text.replace('Connected90-degree', 'Connected45-degree').replace('connected90-degree', 'connected45-degree')
    text = text.replace('Complete R80 curve/horse source through R85 adapter with zero extra arm aim; accepted R80–R85 actions preserved',
                        'Complete R80 curve/horse source with zero extra arm aim; accepted R80–R86 actions preserved')
    dest.write_text(text, encoding='utf-8')

OUT.mkdir(parents=True, exist_ok=True)
(OUT / '.gitignore').write_text('_frames/\n_tools/\n__pycache__/\n', encoding='utf-8')
(OUT / 'DESIGN.md').write_text('''# R87 scope

Author: “That's good, next!” after the complete R86 directly-left riding shot.
Prepare front-left (+45 degrees), the eighth relative riding-shot aim.
Retain the complete source draw/release/recovery and independently timed horse.
Only the connected trunk yaw envelope changes from 90 to 45 degrees.
Preserve original fingers, meshes, weights, native limbs, materials and R74 shield.
No additional arm aiming/refit, shield counter-turn or world-space forearm roll.
Review only; no sprite export, runtime edit or installation.
''', encoding='utf-8')
(OUT / 'README.md').write_text('''# Border Rider R87 — shooting front-left while riding

Status: candidate generation/verification in progress; author review pending.
No export or installation. Following R86 approval (“That's good, next!”), this
candidate aims +45 degrees, front-left relative to the horse: the eighth aim.

## Source and allowed change

Preserve the complete R80 action, string-reachable R67 draw and R79 rotation
curves, with the original independent 0.8-second horse/gait/seat clock. Adapt
the checked R86 direction recipe to a 45-degree connected trunk turn. The
native upper chain, wrists, original local fingers and bow/arrow targets follow
the chest together. Zero extra arm aim means no paired-arm refit or axial
correction is run. Slung spear follows the chest; reins stay saddle-side.

Bottom/middle/top spine share 15/45/40 percent. Preserve the exact R74 shield
fitting [13, .010, -4, .004, .002] on the evaluated forearm and protected mesh,
UV, weights and production materials. No mirroring or mesh deformation.

Timing is 3.6 seconds plus 0.4 seconds settled recovery at 30fps. Turn ramps
from 0.82 to 1.82 seconds, holds to 2.20 and returns by 3.0. Release is at 2.05.
These are review timings; native game release/cadence remains to be bound.

Installed UAL1/UAL2/KayKit discovery has no mounted bow donor. This adapts
existing local motion, not human motion capture. Inherited human-authored
body/horse/bow provenance and actual dependency hashes remain recorded.

## Checks and review

Evaluate 120 complete primary poses plus 15 phases at each of three extra gait
offsets and five fresh loop/seam samples. Check connected seat, rigid upper
transport, native lengths, original fists/fingers, wrist targets, calibrated
hinge/bend/twist, nonempty elbow skin/body checks, physical bow string/length/
grip, shield/equipment contacts and adjacent continuity. Enforce 0–45-degree
trunk yaw, zero extra arm aim and zero common reach translation.

Compare shield/torso observations to matched R80 source poses. Disclose
inherited entry/rest fitting; any turn-phase torso crossing fails. Earlier
scoped acceptance of slung-spear overlap is retained, not newly certified.

Render 240 native full-horse side/game frames through production Cycles
materials/lighting. Inspect complete phase banks, matched R86/R87 phases and
native full-draw stills before showing looping playback. These finite local
checks do not certify continuous contact or universal human anatomy. Author
playback, occluded anatomy, cloth, horse facings, loadouts, transitions, export
and game integration remain pending. See ../../ANIMATION_CHECKLIST.md.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_front_left_r87.py `
  -Tag border_rider_r87_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r87.py `
  -Tag border_rider_r87_loop -TimeoutSec 1800
$taskPython = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_front_left_r87.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_front_left_r87.py
```
''', encoding='utf-8')

path = ROOT / 'CURRENT_ART.json'
data = json.loads(path.read_text(encoding='utf-8'))
item = data['riding_left_review']
assert 'author_review' not in item, 'R86 approval already recorded; do not duplicate'
item['status'] = "Shown R86 leftward riding shot accepted by author on 2026-10-04: That's good, next! No export or installation."
item['author_review'] = dict(status='accepted_shown_action', date='2026-10-04',
    verdict="That's good, next!", scope='Shown directly-left riding action only; final front-left aim/horse facings and integration remain pending.')
item['pending'].remove('Author playback review of this leftward riding action')
path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
readme = ROOT / 'review/riding_left_r86/README.md'
readme.write_text(readme.read_text(encoding='utf-8') + '''\n## Author approval

2026-10-04: “That's good, next!” The shown R86 directly-left riding shot is
accepted. Final front-left aim, horse facings, cloth, transitions, export and
runtime integration remain pending. Generation-time receipts retain their
earlier pending status; this verdict and CURRENT_ART record subsequent approval.
''', encoding='utf-8')
