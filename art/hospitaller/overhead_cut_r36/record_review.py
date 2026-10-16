"""Freeze checked evidence and prepare exact owned-row commit, without staging peers."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
PROJECT=Path('D:/CodexArtProjects/hospitaller-overhead-r36')
REVIEW=Path('C:/CodexArtReviews/hospitaller-overhead-r36')
BODY=PROJECT/'body_c'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    build=json.loads((BODY/'build.json').read_text())
    recipe=json.loads((BODY/'recipe.json').read_text())
    assert recipe['controller']==(HERE/'motion.py').read_text()
    assert recipe['builder']==(HERE/'build.py').read_text()
    assert sha(Path(build['candidate']))==build['candidate_sha256']
    assert sha(Path(build['source']))==build['source_sha256']
    evidence={}
    for name in ('recipe','audit_motion','audit_protection','regression','review_readback'):
        path=BODY/(name+'.json')
        data=json.loads(path.read_text())
        if name!='recipe':
            assert data['candidate_sha256']==build['candidate_sha256']
            assert data['status'].startswith('PASS'),(name,data['status'])
        evidence[name]=dict(path=str(path),sha256=sha(path))
    motion=json.loads((BODY/'audit_motion.json').read_text())
    protection=json.loads((BODY/'audit_protection.json').read_text())
    assert motion['overhead']['passed'] and not motion['failures']
    assert protection['foot_support_passed'] and not protection['allowed_translation_changes']
    for folder,name in (('render','render'),('proof','media'),('sheets','sheets')):
        source=REVIEW/folder/(name+'.json')
        target=BODY/(name+'_review.json')
        target.write_bytes(source.read_bytes())
        assert sha(source)==sha(target)
        evidence[name]=dict(path=str(target),sha256=sha(target))
    checkpoint=dict(date='2026-10-16',issue='X-ORDERS-03',status='PROPOSED body-only overhead review; author verdict pending',
        source=build['source'],source_sha256=build['source_sha256'],candidate=build['candidate'],candidate_sha256=build['candidate_sha256'],
        source_approval='R35 scoped body-preview verdict, commit7513e0f03c; not a new-cut approval',
        evidence=evidence,review_gif=str(REVIEW/'proof/overhead_bare.gif'),
        review_gif_sha256=sha(REVIEW/'proof/overhead_bare.gif'),
        human_reference=dict(source='KayKit CC0 Knight.glb',action='1H_Melee_Attack_Chop',
            sha256='60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168',
            scope='Original six-phase multi-angle clip inspected. Stylized choreography reference, not adult donor fidelity.'),
        native_samples=305,sample_step=.25,contacts=0,original_asset_deficits=0,
        maximum_half_frame_degrees=motion['maximum_half_frame_degrees'],maximum_mount_error=motion['maximum_mount_matrix_error'],
        ready_return_error=motion['recovery_world_error'],source_feet_error=protection['maximum_source_foot_position_error'],
        protected_raw_error=protection['maximum_protected_raw_control_difference'],overhead=motion['overhead'],
        native_negative_fixtures=3,classifier_only_negative_fixtures=4,
        native_frames_per_view=39,views=['front','right','quarter','game','rear','left'],
        inspected='All six chronological39-frame sheets and selected equipped frames; single-agent self-review.',
        open=['Author body motion/effort/elbow/timing verdict','Fresh baked garments','All shield/cosmetic fits',
            'Action-bank joins and cadence','Full required native coverage, sprite export and in-game QA'],
        no_changes=['Original grip/fingers/gear/rest skeleton/native limits','Approved R35 source/old actions',
            'Runtime, game files, Steam, desktop and Downloads'],
        storage='0.5GiB Check and Retention passed; editable scene/recipes outside disposable roots. Immediate raw-frame cleanup was rejected by the execution policy; disposable intermediates remain subject to the24-hour retention rule.')
    (HERE/'checkpoint.json').write_text(json.dumps(checkpoint,indent=2)+'\n')
    text=('R36 d21e789d PROPOSED shielded overhead cut/recovery body review2026-10-16. '
        'R35 approved thrust8cdaa32c untouched. Original grip/fingers/gear/native limits preserved; '
        '305 saved quarter-frame equipped samples, zero tested contacts/assets deficits, '
        'speed14.004947deg/half-frame, mount3.8147e-6, exact ready/source-foot/protected-control return0. '
        'Actual blade back/up to forward/down, hand drop2.118315, tip minimum0.243741. '
        'Three native invalid-state fixtures, native level-thrust control and four classifier-only negatives reject. '
        'All39 phases/six native game-RGB views and GIF readback inspected. '
        'Sparse-recovery/interpolation failures preserved; search tightened inside unchanged guards. '
        'Author verdict, fresh garments/joins/variants/full bank/export/game OPEN; not installed. '
        'art/hospitaller/overhead_cut_r36/checkpoint.json.')
    board=REPO/'PROJECT_WORK_ITEMS.json'
    data=json.loads(board.read_text(encoding='utf-8'))
    item=next(item for parent in data['deliverables'] for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open'
    assert text not in item['evidence'],'This exact review is already recorded'
    old='          "evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
    assert board.read_text(encoding='utf-8').count(old)==1
    new='          "evidence": '+json.dumps(item['evidence']+' '+text,ensure_ascii=False)+','
    issue=REPO/'ISSUES.md'
    old_row=next(line for line in issue.read_text(encoding='utf-8').splitlines() if line.startswith('| X-ORDERS-03 -'))
    acceptance=' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    assert old_row.count(acceptance)==1
    checklist='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old_check=next(line for line in (REPO/checklist).read_text(encoding='utf-8').splitlines() if line.startswith('| Descending/overhead cut |'))
    new_check=('| Descending/overhead cut | R36 d21e789d PROPOSED2026-10-16: complete body-only overhead cut/ready recovery, original grasp; '
        '305 native equipped phases/contact0, three native negatives, six-angle39-frame RGB review; overhead_cut_r36/checkpoint.json. '
        'R27 rejection/R28 failures retained | Author body/elbow/timing verdict; fresh cloth, other fits, joins/full bank/export/game OPEN |')
    whole=[str(path.relative_to(REPO)).replace('\\','/') for path in sorted(HERE.iterdir())
        if path.suffix in ('.py','.md','.json') and not path.name.startswith('commit_')]
    spec=dict(whole=whole,rows=[
        dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[old,new]]),
        dict(path='ISSUES.md',text='',replace=[[acceptance,' '+text+acceptance]]),
        dict(path=checklist,text='',replace=[[old_check,new_check]]),
        dict(path='WORK_LOG.md',text='2026-10-16 Sol X-ORDERS-03 '+text)])
    (HERE/'commit_spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (HERE/'commit_message.txt').write_text('art: review guarded sword-shield overhead cut R36\n')
    print('Evidence frozen and exact owned-row commit prepared; item remains OPEN')


if __name__=='__main__': main()
