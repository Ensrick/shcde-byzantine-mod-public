"""Commit the owned guarded-alert evidence; preserve author verdict pending."""
import json, tempfile, subprocess, sys
from pathlib import Path

R = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
x = json.loads((H / 'REVIEW_RECEIPT.json').read_text())
assert x['state'] == 'PROPOSED_COMPLETE_NATIVE_GUARDED_ALERT_AUTHOR_PENDING'
assert x['native_rendered_and_inspected_frames'] == 270
assert x['native_guard_regression_tests'] == 13 and not x['failures']

def head(p):
    return subprocess.check_output(['git', '-C', str(R), 'show', 'HEAD:' + p], text=True, encoding='utf-8')

def only(p, prefix):
    rows = [s for s in head(p).splitlines() if s.startswith(prefix)]
    assert len(rows) == 1, (p, prefix)
    return rows[0]

cp = 'art/varangian/CHECKLIST_SWORD_SHIELD.md'
a = only(cp, '| 2 | Idle |')
b = '| 2 | Idle | B3 guard with breathing | Original E fist/shield fitting and R4 B/R5 gesture/rear cloak approvals retained. Horizontal R1 G and point-up R2 A REJECTED. [Guarded point-up R3 B](review_tools/sword_alert_arm_guard_r3/README.md): native shoulder swing/twist controls and elbow hinge, outward elbow, original fists/wrists/grip and complete other source motion retained; bounded right shoulder-wrap clearance.13 native limit/refusal tests,181 saved half-frame checks,270 native game/quarter/side frames across24 banks and16 phases self-inspected | Corrected alert PROPOSED author pending;8/9 other complete-action approvals retained | Author corrected elbow/point-up guard verdict; other loadouts separate | [ ] |'
path = 'PROJECT_WORK_ITEMS.json'
ls = head(path).splitlines()
idx = next(i for i, s in enumerate(ls) if '"id": "U-VAR-01"' in s)
c = next(s for s in ls[idx + 1:] if s.strip().startswith('"evidence":'))
value = json.loads('{' + c.strip().rstrip(',') + '}')['evidence']
value += (' October11 guarded alert R3 B complete preview PROPOSED author pending: candidate' + x['candidate_sha256'] +
          '; actual failed R2 had zero arm constraints/shapes/enabled IK limits, right elbow12mm inward and115deg flex; prior checker missed mixed elbow skin and visual self-review missed the defect. New native sword-arm shoulder combined swing-cone/twist drivers, single calibrated elbow hinge, frozen joint offsets/unit scales and keyed controls now enforce the arm path.13 saved native refusal/bypass/disabled-or-widened-guard regression tests pass;181 half-frame equipped mixed elbow/chest/source/hand/prop/floor/loop checks pass. Elbow about119mm outward,80deg flex, blade51..52deg upward diagonal; original wrists/digits/fist/grasp, source body/left-arm channels and bind/assets retained. A shoulder-wrap failure frozen before B bounded12mm local fitting key; source collar/back seam/old keys/UV/weights retained, kinematic cloth. All270 native game/quarter/side frames in24 banks and16 proof images self-inspected; three exact30fps six-second MP4s. Failed R2/G receipts106/214 files and scoped approved source hashes reverified. Durable unit AGENTS/POSE_CONTROLS require a tested control path before future unprotected limb changes. Actual surface/clinical/source/left-arm/cloth limits in art/varangian/review_tools/sword_alert_arm_guard_r3/README.md and REVIEW_RECEIPT.json. No sprites/export/install/runtime/game/desktop;8/9 prior complete-action approvals retained and U-VAR-01 open.')
d = c[:len(c) - len(c.lstrip())] + '"evidence": ' + json.dumps(value, ensure_ascii=False) + ','
claims = [only('WORK_LOG.md', prefix) for prefix in (
    '2026-10-11 Sol CLAIM Varangian point-up alert elbow protection R3:',
    '2026-10-11 Sol CLAIM Varangian arm-control routing:')]
result = ('2026-10-11 Sol COMPLETE/RELEASE Varangian guarded point-up alert R3 B and arm-control routing: candidate' + x['candidate_sha256'] +
          '; failed R2 actual native rig had no arm constraints/shapes/enabled IK limits, inward elbow115deg and incomplete mixed-skin checking. Native calibrated sword-arm swing/twist driver controls, one-axis elbow hinge, frozen source offsets/unit scale and exact signature validation added.13 real saved-rig enforcement/refusal tests,181 native half-frame source/whole-elbow/contact/floor/seam checks pass. Original wrist/digits/fist/weapon grasp, source body/left arm/rest/assets retained. B bounded12mm shoulder-wrap clearance after frozen A garment failure; no new cloth solve. All270 native game/quarter/side frames/24 banks and16 phase images actually self-inspected; three30fps six-second MP4s packaged. Driver-truncation, anchor-assumption and garment failures preserved; old failed R2/G106/214 receipt files and scoped approved native/media hashes unchanged. New unit AGENTS.md/POSE_CONTROLS.md carry author joint-control requirement forward. Corrected appearance PROPOSED author pending,8/9 other action approvals retained; owned evidence/checklist/U-VAR-01/approval rows only. No sprites/export/install/runtime/game/desktop. README and REVIEW_RECEIPT under art/varangian/review_tools/sword_alert_arm_guard_r3.')
approval = ('| Varangian sword/shield guarded point-up alert R3 B | PROPOSED2026-10-11; corrected elbow/stance author verdict pending,8/9 other complete-action approvals retained | candidate' + x['candidate_sha256'] +
            '; failed R2 and prior source/approved receipts frozen, original fists/grip/source motions preserved | [Guarded native review](review_tools/sword_alert_arm_guard_r3/README.md), [receipt](review_tools/sword_alert_arm_guard_r3/REVIEW_RECEIPT.json);13 guard tests,181 saved poses,270 native frames/24 banks and16 phases self-inspected | Native sword-arm swing/twist and hinge controls, outward elbow, bounded right shoulder-wrap fit; unchanged left arm and source/kinematic cloth limits disclosed. No author approval/export/install/game acceptance |')
whole = sorted(p.relative_to(R).as_posix() for p in H.rglob('*') if p.is_file() and p.suffix in ('.py', '.json', '.md', '.txt'))
whole += ['art/varangian/AGENTS.md', 'art/varangian/POSE_CONTROLS.md']
spec = {'whole': whole, 'rows': [
    {'path': cp, 'text': '', 'replace': [[a, b]]},
    {'path': path, 'text': '', 'replace': [[c, d]]},
    {'path': 'art/varangian/APPROVALS.md', 'after': None, 'text': approval},
    {'path': 'WORK_LOG.md', 'after': None, 'text': result, 'replace': [[s, '~~' + s + '~~'] for s in claims]}]}
t = Path(tempfile.mkdtemp(prefix='varangian-arm-guard-complete-'))
(t / 'spec.json').write_text(json.dumps(spec, indent=2), encoding='utf-8')
(t / 'message.txt').write_text('art(varangian): enforce sword-arm joint controls in alert idle\n\nAdd native swing/twist and elbow hinge guards, preserve original hands,\ncheck the whole elbow skin and retain corrected stance author pending.\n\nAgent: Sol (ChatGPT Codex)\n', encoding='utf-8')
subprocess.run([sys.executable, str(R / 'tools/git/rowcommit.py'), str(R), str(t / 'spec.json'), str(t / 'message.txt')], check=True)
print('OWNED_GUARDED_ALERT_PENDING_RECORDED', len(whole), 'helper/evidence files,4 shared rows')
