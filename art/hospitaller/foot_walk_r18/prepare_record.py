"""Bind real audit and opened media, preparing only the owned work-item rows."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def portable(value):
    if isinstance(value,str) and Path(value).is_absolute():
        return os.path.relpath(value,REPO).replace('\\','/')
    if isinstance(value,dict):
        return {k:portable(v) for k,v in value.items()}
    if isinstance(value,list):
        return [portable(v) for v in value]
    return value


def write(path,value):
    Path(path).write_text(json.dumps(portable(value),indent=2)+'\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--cloth',type=Path,required=True)
    p.add_argument('--media',type=Path,required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    cloth=a.cloth
    bake=read(cloth/'bake.json')
    audit=read(cloth/'audit.json')
    freeze=read(cloth/'verification.json')
    media=read(a.media/'media.json')
    notes=read(a.notes)
    candidate=Path(bake['candidate'])
    h=sha(candidate)
    assert h==bake['candidate_sha256']==audit['candidate_sha256']==freeze['candidate_sha256']==media['candidate_sha256']==notes['candidate_sha256']
    assert audit['source_assets_preserved'] and audit['body_equipment_clear'] and not audit['enabled_physics']
    assert len(audit['joint_samples'])==241 and len(audit['geometry_samples'])==15
    assert all(x['decoded_pixels_verified'] and sha(x['published'])==x['sha256'] for x in media['outputs'])
    opened=notes['opened_evidence']
    actual_sheets=sorted(a.media.glob('*_chronology_*.jpg'))
    assert {str(x.resolve()) for x in actual_sheets}=={str(Path(x['path']).resolve()) for x in opened}
    assert all(x['opened'] for x in opened)
    cloth_max={role:max(row['cloth'][role]['body'] for row in audit['geometry_samples']) for role in ('mantle','cloak')}
    if not audit['cloth_contact_clear']:
        assert notes['remaining_defects']
    build=read(bake['body_build'])
    receipts={label:dict(path=str(path),sha256=sha(path)) for label,path in {
        'build':Path(bake['body_build']),'audit':cloth/'audit.json','freeze':cloth/'verification.json',
        'bake':cloth/'bake.json','raw':cloth/'native_cloth.npz','media':a.media/'media.json'}.items()}
    manifest=dict(date='2026-10-10',issue='X-ORDERS-03',state='PROPOSED walk review; author pending',
        scope='One selected-Heater1 equipped in-place walk, three cycles, mantle/cloak ON and OFF.',
        source=dict(path=build['source'],sha256=build['source_sha256'],approved_scope='R16 shown material appearance only'),
        candidate=dict(path=str(candidate),sha256=h),human_reference=build['donor'],receipts=receipts,
        checks=dict(protected_counts=audit['protected_counts'],half_frame_samples=241,equipment_phases=15,
            source_assets_preserved=True,body_equipment_clear=True,negative_rollbacks=len(audit['negative_tests']),
            mount_matrix_error=audit['maximum_mount_matrix_error'],half_frame_degrees=audit['maximum_half_frame_degrees'],
            body_loop_matrix_error=audit['body_loop_world_matrix_error'],minimum_sole_z=audit['minimum_sole_z'],
            cloth_contact_clear=audit['cloth_contact_clear'],cloth_body_max=cloth_max,
            exact_native_freeze=freeze['garments'],render_checks=len(media['render_checks']),live_physics=0),
        previews=media['outputs'],visual_review=notes,limitations=audit['limitations']+[
            'Cloth contacts/seam are retained for later correction under current author direction.',
            'Three visible in-place cycles are not a runtime speed or translation acceptance test.',
            'Only selected Heater1/red, no full bank/other shield/colour/export/game approval.'])
    write(HERE/'manifest.json',manifest)
    case_path=REPO/'art/reference_workflow/cases/hospitaller_r18_walk/case.json'
    case=read(case_path)
    phases=['stance','left_support','right_support','swing','loop_join']
    case['required_phases']=phases
    case['reference'].update(exact_equipment_match=False,visual_audition='reviewed',
        equipment_mismatch='Original human donor unarmed; forearm-supported shield and sword retained in native grips.',
        adaptation_plan='Rest-aware complete leg/hip cycle; restrained torso/upper-arm carry, exact forearms/fingers, actual sole fitting.')
    donor=a.root/'donor_review'
    case['reference']['evidence']=[dict(path=str(x),sha256=sha(x),source_sha256=case['reference']['sha256'],
        opened=True,phases=phases) for x in sorted(donor.glob('original_walk_*.jpg'))]
    case['allowed_changes']=['New copied body/leg action, bounded fixed-length foot support and native garment copies.']
    case['protected_details']=['Original143 meshes/UV/weights,138 actions,78 rest bones and original material/image/binding/driver data.',
        'Exact original hand/finger/forearm rotations, physical hand mounts, kit proportions and native limits.',
        'Approved R16 colours and native RGB; no geometry/texture changes or simulated output filtering.']
    case['candidate']=dict(path=str(candidate),sha256=h)
    case['evidence']=[dict(path=x['path'],sha256=sha(x['path']),candidate_sha256=h,
        opened=True,views=x['views'],phases=x['phases']) for x in opened]
    case['measurements']=[dict(category=category,status=status,sample_count=count,values=values,
        report=receipts['audit'],candidate_sha256=h,limitations=limitation) for category,status,count,values,limitation in [
        ('protected_assets','pass',sum(audit['protected_counts'].values()),{'meshes':143,'bones':78},
            'Full original asset data checked; not every modifier/collider RNA property.'),
        ('motion_continuity','pass',241,{'maximum_half_frame_degrees':audit['maximum_half_frame_degrees'],
            'loop_matrix_error':audit['body_loop_world_matrix_error']},'Native right guard and both connected chains, not clinical ROM.'),
        ('contact_geometry','pass' if audit['cloth_contact_clear'] else 'fail',15,
            {'cloth_body_max':max(cloth_max.values()),'minimum_sole_z':audit['minimum_sole_z']},
            'Equipped meshes and sampled cloth contacts; no universal containment certificate or gameplay root travel.')]]
    case['visual_review']=dict(status='reviewed',candidate_sha256=h,reviewer='Codex self-review',
        observations=notes['observations'],remaining_defects=notes['remaining_defects'])
    case['author_review']=dict(status='not_reviewed',candidate_sha256=h,evidence=None)
    write(case_path,case)
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old=item['evidence']
    extra=(' R18 equipped walk PROPOSED2026-10-10: author resumes on-foot sword/shield bank and defers minor cloth fixes; '
        'action-bank checklist created without crediting older longsword actions. Original UAL1 human Walk_Loop fully auditioned; '
        'rest-aware hips/legs, restrained supported carry, exact original grasps and unchanged approved R16 colours. '
        'Saved241 half-frame poses,15 equipped phases, loop/sole/source/negative checks and exact native freeze verified. '
        'Paired complete six-angle Downloads previews self-reviewed. Cloth contacts/seam retained as deferred, not certified clear. '
        'art/hospitaller/foot_walk_r18/manifest.json; ON_FOOT_SWORD_SHIELD_CHECKLIST.md tracks run/remaining attacks/deaths/victory/joins. '
        'Author/full bank/alternate fits/runtime/game remain OPEN; no sprites/install/desktop.')
    claim='2026-10-10 Sol CLAIM Hospitaller sword-shield R18: author defers minor cloth fixes and resumes all on-foot animations. Own art/hospitaller/foot_walk_r18, ON_FOOT_SWORD_SHIELD_CHECKLIST.md and reference_workflow/cases/hospitaller_r18_walk_donor. Preserve R16 appearance, R17 body/cloth evidence and all original grips/equipment; first new action is human-source walking, paired cloak/mantle ON/OFF review. Headless only; no game, desktop, sprites or runtime/install.'
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(old+extra,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old,old+extra]]),
        dict(path='WORK_LOG.md',text='',replace=[[claim,'~~'+claim+'~~']]),
        dict(path='WORK_LOG.md',after=None,text='2026-10-10 Sol R18 RESULT: sword/shield walk PROPOSED; three native cycles and complete six-view cloak/mantle ON/OFF previews in Downloads. Original source/assets/fingers/forearms/kit/native limits preserved; full saved body, sole, contact and exact freeze evidence recorded. Author/full-bank/current cloth seam and contacts/alternate shields/game remain OPEN. Failure records preserved, claim released; no sprites/runtime/install/game/desktop.')]
    whole=sorted(x.relative_to(REPO).as_posix() for x in HERE.iterdir() if x.suffix in ('.py','.json','.md'))
    whole += ['art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md',case_path.relative_to(REPO).as_posix()]
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('art(hospitaller): add equipped sword-shield walk review\n\n'
        'Resume the action-bank checklist, preserving approved appearance and exact grips. Record native body/floor/loop '
        'checks, frozen cloth and paired review media; author and remaining bank stay open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
    print('R18 scoped delivery prepared',h,len(whole),'cloth contact gate',audit['cloth_contact_clear'])


if __name__=='__main__':
    main()
