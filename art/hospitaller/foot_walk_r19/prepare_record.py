"""Bind exact native correction, real opened evidence and owned delivery rows."""
import argparse
import copy
import json
import subprocess
import sys
from datetime import datetime,timezone
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'foot_walk_r18'))
from prepare_record import read,sha,write


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--cloth',type=Path,required=True)
    p.add_argument('--media',type=Path,required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    bake=read(a.cloth/'bake.json')
    audit=read(a.cloth/'audit.json')
    freeze=read(a.cloth/'verification.json')
    contacts=read(a.cloth/'contacts.json')
    catch=read(a.cloth/'catch.json')
    assert catch['clear'] and len(catch['phases'])==61
    media=read(a.media/'media.json')
    notes=read(a.notes)
    build=read(bake['body_build'])
    motion=read(Path(bake['body_build']).with_name('motion_compare.json'))
    regression=read(a.cloth/'regression.json')
    candidate=Path(bake['candidate'])
    h=sha(candidate)
    assert all(x['candidate_sha256']==h for x in (bake,audit,freeze,contacts,media,notes,regression))
    assert catch['source_sha256']==h
    assert regression['baseline_expected_failure'] and regression['candidate_sampled_regression_pass']
    assert motion['candidate_sha256']==build['candidate_sha256']
    assert motion['exact_gait_core_grips_preserved']
    assert audit['source_assets_preserved'] and audit['body_equipment_clear'] and not audit['enabled_physics']
    assert len(audit['joint_samples'])==241 and len(audit['geometry_samples'])==15
    assert all(x['decoded_pixels_verified'] and sha(x['published'])==x['sha256'] for x in media['outputs'])
    opened=notes['opened_evidence']
    sheets=sorted(a.media.glob('*_chronology_*.jpg'))
    assert {str(x.resolve()) for x in sheets}=={str(Path(x['path']).resolve()) for x in opened}
    assert all(x['opened'] for x in opened)
    right_mantle=max(x['visible']['Right'] for x in contacts['rows'] if x['role']=='mantle')
    assert right_mantle==0,('Reported mantle/right-arm defect not cleared',right_mantle)
    if not audit['cloth_contact_clear']:
        assert notes['remaining_defects']
    receipts={name:dict(path=str(path),sha256=sha(path)) for name,path in {
        'build':Path(bake['body_build']),'motion':Path(bake['body_build']).with_name('motion_compare.json'),
        'bake':a.cloth/'bake.json','raw':a.cloth/'native_cloth.npz','freeze':a.cloth/'verification.json',
        'audit':a.cloth/'audit.json','contacts':a.cloth/'contacts.json','media':a.media/'media.json',
        'regression':a.cloth/'regression.json',
        'catch':a.cloth/'catch.json',
        'baseline_contacts':a.root/'baseline_contacts.json'}.items()}
    manifest=dict(date='2026-10-11',issue='X-ORDERS-03',state='PROPOSED corrected walk; author pending',
        scope='Selected Heater1/red, three equipped walk cycles, cloak/mantle ON and OFF.',
        rejected_baseline=dict(sha256='bb6026aaf9de5392fcb82728ec77d80d8c329b84e1518e440512ac49d95c0d7e',
            reason='Insufficient arm swing, lowered shield, mantle shoulder/right-arm clipping; headwind existed but looked stiff.'),
        source=dict(path=build['arm_correction']['source'],sha256=build['arm_correction']['source_sha256'],
            appearance_scope='Approved R16 shown material appearance only; original R18 gait retained.'),
        candidate=dict(path=str(candidate),sha256=h),human_reference=build['donor'],receipts=receipts,
        motion=motion,cloth=dict(wind=bake['wind'],garments=bake['garments'],
            mantle_right_arm_visible_contact_max=right_mantle,all_cloth_contacts_clear=audit['cloth_contact_clear'],
            cloak_gear_catch=catch,
            exact_freeze=freeze['garments'],live_physics=0,postfilter=False,postprojection=False),
        checks=dict(protected_counts=audit['protected_counts'],half_frame_samples=241,equipment_phases=15,
            original_assets_preserved=True,body_equipment_clear=True,negative_rollbacks=audit['negative_tests'],
            mount_matrix_error=audit['maximum_mount_matrix_error'],minimum_sole_z=audit['minimum_sole_z'],
            body_loop_matrix_error=audit['body_loop_world_matrix_error'],render_checks=len(media['render_checks'])),
        previews=media['outputs'],visual_review=notes,limitations=audit['limitations']+notes['remaining_defects'])
    write(HERE/'manifest.json',manifest)
    case=copy.deepcopy(read(REPO/'art/reference_workflow/cases/hospitaller_r18_walk/case.json'))
    case['created_utc']=datetime.now(timezone.utc).isoformat()
    case.update(request='Correct equipped walk: more arm swing, raised attached shield, free mantle fronts and visible headwind.',
        source_resolution=dict(scene=build['arm_correction']['source'],sha256=build['arm_correction']['source_sha256'],
            reason='Preserved R18 gait/equipment and R16 appearance; rejected R18 cloth replaced by native R19 bake.'),
        candidate=dict(path=str(candidate),sha256=h),
        allowed_changes=['Four upper-arm/shoulder rotation tracks only; new native cloth copies, initial seed/pins/colliders/headwind.'],
        evidence=[dict(path=x['path'],sha256=sha(x['path']),candidate_sha256=h,opened=True,views=x['views'],phases=x['phases']) for x in opened],
        measurements=[dict(category=category,status=status,sample_count=count,values=values,
            report=receipts['audit'],candidate_sha256=h,limitations=limitation) for category,status,count,values,limitation in [
            ('protected_assets','pass',241,{'gait_grips_exact':True},'Local sampled channels and original asset identity checks.'),
            ('motion_continuity','pass',241,{'loop_error':audit['body_loop_world_matrix_error']},'Right native guard, not clinical ROM.'),
            ('contact_geometry','pass' if audit['cloth_contact_clear'] else 'fail',15,
                {'mantle_right_max':right_mantle},'Sampled actual surfaces; remaining body/layer contacts reported separately.')]],
        visual_review=dict(status='reviewed',candidate_sha256=h,reviewer='Codex self-review',
            observations=notes['observations'],remaining_defects=notes['remaining_defects']),
        author_review=dict(status='not_reviewed',candidate_sha256=h,evidence=None))
    case_path=REPO/'art/reference_workflow/cases/hospitaller_r19_walk/case.json'
    case_path.parent.mkdir(parents=True,exist_ok=False)
    write(case_path,case)
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old=item['evidence']
    extra=(' R18 walk REJECTED2026-10-10 for weak arm swing, lowered shield and mantle/right-arm shoulder clipping; '
        'prior minor-cloth deferral superseded for these defects. R19 corrected walk PROPOSED2026-10-11: raised physically attached shield, '
        'increased human upper-arm cycle, exact R18 gait/grips/R16 colours retained. Narrow native collar/clasp support, actual-surface '
        'contacts, steady noise-free headwind6 and new unfiltered frozen cloth. Saved241 half-frame poses,15 equipped phases, '
        'original-source/negative tests, actual right-mantle regression and exact cache/clock checked. Complete paired six-angle '
        'Downloads GIFs self-reviewed. art/hospitaller/foot_walk_r19/manifest.json; all author/remaining cloth/loop/bank/alternatefits/game '
        'remain OPEN. Failed setup logs and original R18 retained; no sprites/runtime/install/game/desktop.')
    claim='2026-10-10 Sol CLAIM Hospitaller sword-shield walk R19: author rejects R18 weak arm swing, lowered shield and cloak/mantle shoulder/arm clipping; requests visible headwind. Own art/hospitaller/foot_walk_r19 and the walk row in ON_FOOT_SWORD_SHIELD_CHECKLIST.md. Preserve rejected R18 scene/media, approved R16 appearance, source assets/grips/native limits and gait. Inspect actual cloth attachments/colliders/pins first; complete paired headless review only. No runtime/export/install/game/desktop.'
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(old+extra,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old,old+extra]]),
        dict(path='WORK_LOG.md',text='',replace=[[claim,'~~'+claim+'~~']]),
        dict(path='WORK_LOG.md',after=None,text='2026-10-11 Sol R19 RESULT: corrected sword/shield walk PROPOSED; raised shield, stronger upper-arm swing, new native headwind cloth and complete paired Downloads previews. Exact gait/grips/assets/R16 appearance preserved; saved body/equipment/negative/freeze and actual mantle-right-arm regression evidence recorded. Author, remaining cloth/loops/bank/alternate fits/game OPEN. Failed setup/native trials and R18 retained; claim released. No runtime/export/install/game/desktop.')]
    whole=sorted(x.relative_to(REPO).as_posix() for x in HERE.iterdir() if x.suffix in ('.py','.json','.md'))
    whole+=[case_path.relative_to(REPO).as_posix(),'art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md']
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('art(hospitaller): correct raised-shield walk and rebake cloth\n\n'
        'Preserve original gait/grips/appearance, document rejected R18 and native correction evidence. '
        'Complete paired review media; author and remaining bank stay open.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
    print('R19 scoped delivery prepared',h,len(whole),'all cloth clear',audit['cloth_contact_clear'])


if __name__=='__main__':
    main()
