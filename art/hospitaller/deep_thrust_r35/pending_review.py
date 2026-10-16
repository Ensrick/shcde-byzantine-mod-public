"""Persist a native-tested candidate without claiming an unpublished visual review."""
import hashlib
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
ROOT=Path('D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project')

def record(path):
    path=Path(path)
    with path.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(path=str(path),sha256=digest,bytes=path.stat().st_size)

audit=json.loads((ROOT/'body_t/audit_motion.json').read_text())
protection=json.loads((ROOT/'body_t/audit_protection.json').read_text())
regression=json.loads((ROOT/'body_t/regression.json').read_text())
scene=record(ROOT/'body_t/inspection_precloth.blend')
assert scene['sha256']==audit['candidate_sha256']==protection['candidate_sha256']==regression['candidate_sha256']
assert audit['straight']['passed'] and not audit['failures'] and not audit['original_asset_deficits']
assert audit['maximum_half_frame_degrees']<15 and protection['maximum_protected_raw_control_difference']==0
assert all(row['rejected'] for row in protection['negative_native_fixtures'])
assert len(regression['synthetic_classifier_fixtures'])==5
result=dict(status='PROPOSED native-tested body candidate; full RGB review/publishing STORAGE-GATED',
    author_accepted=False,visual_review_complete=False,exportable=False,installed=False,fresh_cloth=False,
    scene=scene,movement=audit['straight'],equipped_status=audit['status'],contact_failures=0,
    maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
    legacy_donor_foot_error=audit['maximum_donor_ankle_target_error'],unchanged_foot_gate=2e-5,
    protection=protection,regression=regression,source_relocation=record(ROOT/'source_map.json'),
    rendered_frames='All37 phases/six views rendered before the new storage instruction; NOT yet visually reviewed or published.',
    storage='Required maintenance is refusing checks while initial-cleanup.inprogress exists. Do not bypass it or publish new review media. Current editable scenes/frozen records are outside disposable roots.',
    evidence=[record(ROOT/path) for path in ('body_t/build.json','body_t_recipe.json','body_t/audit_motion.json','body_t/audit_protection.json','body_t/regression.json','body_t_render/render.json')],
    open=['Mandatory Retention/Check gates after global initial cleanup','Compose/review complete native RGB GIF and six chronological sheets','Remove verified full-frame intermediates; post-review Retention','Author verdict','Legacy foot precision, fresh garments/joins/variants/export/game'])
(HERE/'pending_checkpoint.json').write_text(json.dumps(result,indent=2)+'\n')
summary=(f"R35 native body candidate {scene['sha256'][:8]} PROPOSED, NOT EXPORTABLE. "
    "R34 AUTHOR REJECTED short windup; old checkpoint preserved. "
    "Actual handle draw-back0.957934, drive2.124568 world/1.612393 hip-relative; level blade alignment>=0.99999994, elbow105.5555->7.9999deg. "
    "289 equipped samples: zero contacts/assets deficits, speed14.005394, original grip/fingers/native bounds unchanged; three native negatives and five classifier negatives rejected. "
    "Overall equipped gate remains FAIL on legacy donor-foot precision5.7583154e-5 vs2e-5; separately mapped source feet PASS1.2097394e-5. "
    "All six views rendered, but full RGB visual review and publishing are blocked by initial storage cleanup; no new GIF published. "
    "Editable scenes/frozen records relocated with112 SHA256 readbacks to D:/CodexPreservedAssets/20261015/hospitaller-deep-thrust-r35-project/source_map.json. "
    "Author acceptance, fresh cloth/joins/variants/full bank/export/game remain OPEN. art/hospitaller/deep_thrust_r35/pending_checkpoint.json. No runtime/install/game/desktop/Downloads changes.")
def head(path):
    return subprocess.check_output(['git','show','HEAD:'+path],cwd=REPO,text=True,encoding='utf-8')
checklist='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
old=next(row for row in head(checklist).splitlines() if row.startswith('| Thrust |'))
assert 'body_thrust_r34/checkpoint.json' in old
new=f"| Thrust | R34 AUTHOR REJECTED: art/hospitaller/body_thrust_r34/checkpoint.json. {summary} | Storage gates/full RGB review/author verdict/fresh cloth/foot precision/joins/variants/game OPEN; NOT EXPORTABLE |"
anchor='art/hospitaller/body_thrust_r34/checkpoint.json. No runtime/install/game/desktop/Downloads changes.'
assert head('PROJECT_WORK_ITEMS.json').count(anchor)==1
spec=dict(whole=sorted(str(path.relative_to(REPO)).replace('\\','/') for path in HERE.iterdir() if path.suffix in ('.py','.ps1') or path.name in ('.gitignore','README.md','pending_checkpoint.json')),
    rows=[dict(path='WORK_LOG.md',after=None,text='2026-10-15 Sol X-ORDERS-03 '+summary),
        dict(path=checklist,after=None,text='',replace=[[old,new]]),
        dict(path='PROJECT_WORK_ITEMS.json',after=None,text='',replace=[[anchor,anchor+' '+summary]])])
(HERE/'commit_pending.json').write_text(json.dumps(spec,indent=2)+'\n')
(HERE/'commit_pending.txt').write_text('art: preserve level-blade deep-thrust candidate behind storage gate\n')
print(summary)
