"""Freeze exact review metadata and commit only owned files/shared ledger rows."""
import hashlib
import json
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
PROJECT=Path('D:/CodexArtProjects/hospitaller-whole-arm-r37')
BODY=PROJECT/'body_b'
REVIEW=Path('C:/CodexArtReviews/hospitaller-whole-arm-r37')


def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    build=json.loads((BODY/'build.json').read_text())
    recipe=json.loads((BODY/'recipe.json').read_text())
    for name,text in recipe['scripts'].items(): assert text==(HERE/name).read_text()
    assert sha(Path(build['candidate']))==build['candidate_sha256']
    assert sha(Path(build['source']))==build['source_sha256']
    records={name:json.loads((BODY/(name+'.json')).read_text()) for name in
        ('audit_motion','audit_protection','audit_dense','regression','review_readback')}
    for name,data in records.items():
        assert data['candidate_sha256']==build['candidate_sha256'] and data['status'].startswith('PASS'),name
    assert records['audit_motion']['overhead']['passed']
    assert records['audit_protection']['foot_support_passed'] and not records['audit_protection']['allowed_translation_changes']
    assert records['regression']['candidate']['passed'] and not records['regression']['baseline']['passed']
    gif=REVIEW/'overhead_bare.gif'
    assert sha(gif)==records['review_readback']['gif_sha256']
    for name in ('overhead_bare.gif','comparison.gif'):
        with Image.open(REVIEW/name) as image: assert image.n_frames==39
    for row in records['review_readback']['sheets']: assert sha(Path(row['path']))==row['sha256']
    assert not (REVIEW/'render').exists() and not (REVIEW/'proof').exists()
    evidence={name:dict(path=str(BODY/(name+'.json')),sha256=sha(BODY/(name+'.json'))) for name in
        ('recipe','audit_motion','audit_protection','audit_dense','regression','review_readback','render_review','media_review','sheets_review','comparison_review')}
    checkpoint=dict(date='2026-10-16',issue='X-ORDERS-03',status='PROPOSED whole-arm overhead body review; author verdict pending',
        candidate=build['candidate'],candidate_sha256=build['candidate_sha256'],source=build['source'],source_sha256=build['source_sha256'],
        rejected_r36_sha256='d21e789dd89a21903bf5c61db18abca4d7baf968f162e4043c03dc1b7f68cf0b',
        original_human_reference='KayKit CC0 1H_Melee_Attack_Chop original overview re-inspected; qualitative, not adult donor fidelity.',
        evidence=evidence,whole_arm=records['regression']['candidate'],
        equipped_samples=305,equipped_contact_failures=0,dense_joint_samples=609,
        native_negative_fixtures=3,classifier_only_negative_fixtures=3,
        maximum_half_frame_degrees=records['audit_motion']['maximum_half_frame_degrees'],
        maximum_mount_error=records['audit_motion']['maximum_mount_matrix_error'],
        source_foot_error=records['audit_protection']['maximum_source_foot_position_error'],
        protected_raw_error=records['audit_protection']['maximum_protected_raw_control_difference'],
        ready_world_return_error=records['audit_motion']['recovery_world_error'],
        media=[dict(path=str(REVIEW/name),sha256=sha(REVIEW/name)) for name in ('overhead_bare.gif','comparison.gif')],
        inspected='All six39-frame native RGB chronological sheets and selected raised/mid/finish equipment frames; single-agent self-review, not full-speed playback.',
        open=['Author motion/elbow/effort/timing verdict','Fresh baked cloak/mantle','Other shield/cosmetic fits','Action joins/full bank/export/game'],
        no_changes=['Original grip, fingers, equipment, materials, rest skeleton and native bounds','Approved R35 action/source','Runtime/install/Steam/desktop/Downloads'],
        storage='Retention and0.5GiB Check passed; verified raw render/composite trees removed using checked literal paths; editable scene/recipes/audits outside disposable roots.')
    (HERE/'checkpoint.json').write_text(json.dumps(checkpoint,indent=2)+'\n')
    (REVIEW/'delivery.json').write_text(json.dumps(dict(candidate_sha256=build['candidate_sha256'],media=checkpoint['media'],
        raw_intermediates_removed=True,readback=str(BODY/'review_readback.json'),sheets=records['review_readback']['sheets']),indent=2)+'\n')
    text=('R37 f596a2ea PROPOSED whole-arm overhead body review2026-10-16. '
        'Author REJECTED R36 elbow-driven cut; exact d21e789d/GIF4c4292fe retained and verdict recorded. '
        'Actual upper-arm endpoint sweep131.000017deg versus61.492961deg, relative elbow descent1.119644, low finish-0.545838; same165deg blade arc. '
        '305 equipped quarter samples/contact0 and609 eighth-frame native joints PASS; original grasp/fingers/assets/native bounds and retimed R35 body/feet preserved. '
        'Speed14.004947deg/half-frame, mount3.8147e-6, source foot/protected controls/ready return0. '
        'Three actual native negatives, actual R36 RED/current contribution GREEN and three classifier-only negatives checked. '
        'All39 phases/six native game-RGB views, matched right-camera comparison and GIF readback inspected; raw intermediates removed. '
        'Author verdict, fresh garments/other fits/joins/full bank/export/game OPEN; nothing installed. art/hospitaller/whole_arm_overhead_r37/checkpoint.json.')
    board=REPO/'PROJECT_WORK_ITEMS.json'
    data=json.loads(board.read_text(encoding='utf-8'))
    item=next(item for parent in data['deliverables'] for item in parent['items'] if item['id']=='X-ORDERS-03')
    assert item['status']=='open' and text not in item['evidence']
    old='          "evidence": '+json.dumps(item['evidence'],ensure_ascii=False)+','
    assert board.read_text(encoding='utf-8').count(old)==1
    new='          "evidence": '+json.dumps(item['evidence']+' '+text,ensure_ascii=False)+','
    acceptance=' | Approve equipment/ready pose and complete one-handed sword/shield motions with baked garments, then verify all required native action coverage. |'
    checklist='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md'
    old_check=next(line for line in (REPO/checklist).read_text(encoding='utf-8').splitlines() if line.startswith('| Descending/overhead cut |'))
    new_check=('| Descending/overhead cut | R37 f596a2ea PROPOSED2026-10-16: shoulder-led full-arm cut/ready recovery, original grasp; '
        'upper-arm131deg,305 equipped samples/contact0,609 dense native joints, six-angle39-frame RGB and R36 comparison; '
        'whole_arm_overhead_r37/checkpoint.json. R36 elbow-driven motion AUTHOR REJECTED; exact prior evidence retained | '
        'Author body/elbow/effort/timing verdict; fresh cloth, other fits, joins/full bank/export/game OPEN |')
    claim=next(line for line in (REPO/'WORK_LOG.md').read_text(encoding='utf-8').splitlines() if line.startswith('2026-10-16 Sol CLAIM X-ORDERS-03 whole-arm overhead R37.'))
    whole=[str(path.relative_to(REPO)).replace('\\','/') for path in sorted(HERE.iterdir())
        if (path.suffix in ('.py','.md','.json') or path.name=='.gitignore') and not path.name.startswith('commit_')]
    whole+=['art/hospitaller/overhead_cut_r36/author_verdict_20261016.json']
    spec=dict(whole=whole,rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[old,new]]),
        dict(path='ISSUES.md',text='',replace=[[acceptance,' '+text+acceptance]]),
        dict(path=checklist,text='',replace=[[old_check,new_check]]),
        dict(path='WORK_LOG.md',text=claim),dict(path='WORK_LOG.md',text='2026-10-16 Sol X-ORDERS-03 '+text),
        dict(path='DESIGN.md',text='\n### Hospitaller whole-arm overhead R37 (2026-10-16)\n\nAuthor rejects R36 elbow-driven cut and requests the full arm to carry the swing. Preserve original physical grip, gear, native bounds, R35 ready/body source. R37 uses a raised-to-low humerus direction corridor and bounded forearm/wrist accommodation; not a rigid elbow or forearm swivel. Body-only complete multi-angle review before garments/export/game; no blanket approval.')])
    (HERE/'commit_spec.json').write_text(json.dumps(spec,indent=2)+'\n')
    (HERE/'commit_message.txt').write_text('art: review shoulder-led full-arm overhead R37\n')
    print('Exact body review evidence/owned ledger rows prepared; author verdict remains OPEN')


if __name__=='__main__': main()
