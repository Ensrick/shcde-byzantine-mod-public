"""Bind actual reports and opened review media; prepare only owned ledger rows."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
ROOT=Path('C:/Users/danjo/AppData/Local/Temp/hospitaller-combat-r17-20261010')


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path,value):
    Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--cloth',type=Path,required=True)
    p.add_argument('--media',type=Path,required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    bake=read(a.cloth/'bake.json')
    final=read(a.cloth/'full_audit.json')
    freeze=read(a.cloth/'frozen_verification.json')
    world=read(a.cloth/'freeze_world_diagnostic.json')
    media=read(a.media/'media.json')
    notes=read(a.notes)
    build=read(bake['body_build'])
    feet=read(Path(bake['body_build']).with_name('feet_dense.json'))
    candidate=Path(bake['candidate'])
    h=sha(candidate)
    assert h==bake['candidate_sha256']==final['candidate_sha256']==freeze['candidate_sha256']==media['candidate_sha256']==notes['candidate_sha256']
    assert h==world['candidate_sha256'] and world['live_physics'] is False
    assert max(x['maximum_world_matrix_error'] for row in world['rows'] for x in row['matrix_samples'])<2e-6
    assert max(row['maximum_initial_world_vertex_error'] for row in world['rows'])<1e-5
    assert final['source_assets_preserved'] and final['body_equipment_clear']
    assert feet['source_sha256']==bake['precloth_sha256']==build['candidate_sha256']
    assert feet['sole_clear'] and feet['entry_planted'] and not final['enabled_physics']
    assert len(media['outputs'])==2 and all(x['decoded_pixels_verified'] for x in media['outputs'])
    for output in media['outputs']:
        assert sha(output['published'])==output['sha256']
    cloth_max={role:max(row['cloth'][role]['body'] for row in final['geometry_samples'])
        for role in ('mantle','cloak')}
    arm_max={role:{side:max(row['cloth'][role]['arms'][side] for row in final['geometry_samples'])
        for side in ('Right','Left')} for role in ('mantle','cloak')}
    weapon_max={role:max(v for row in final['geometry_samples'] for v in row['cloth'][role]['weapons'].values())
        for role in ('mantle','cloak')}
    clear=not any(cloth_max.values()) and not any(weapon_max.values()) and not any(v for r in arm_max.values() for v in r.values())
    if not clear:
        assert notes['remaining_defects'], 'Contact failure must be disclosed, not silently passed'
    receipts={label:dict(path=str(path),sha256=sha(path)) for label,path in dict(
        body=Path(bake['body_build']),feet=Path(bake['body_build']).with_name('feet_dense.json'),
        bake=a.cloth/'bake.json',audit=a.cloth/'full_audit.json',freeze=a.cloth/'frozen_verification.json',
        raw=a.cloth/'native_cloth.npz',world=a.cloth/'freeze_world_diagnostic.json',media=a.media/'media.json').items()}
    manifest=dict(issue='X-ORDERS-03',date='2026-10-10',status='PROPOSED; author review pending' if clear else
        'PROPOSED body review; cloth contacts unresolved',
        scope='One selected-Heater1 one-handed rising cut/recovery, alert guard and relaxed entry; cloak/mantle ON/OFF.',
        source=dict(path=build['source'],sha256=build['source_sha256'],appearance_commit='58e3e79d7cf93ffa703974e2203f069186e38642',
            approval_commit='a913eccedc',approved_scope='Shown R16 colour/material appearance only'),
        candidate=dict(path=str(candidate),sha256=h),precloth=dict(path=build['candidate'],sha256=build['candidate_sha256']),
        human_reference=build['donor'],protected_counts=final['protected_counts'],receipts=receipts,
        checks=dict(source_preservation=True,joint_samples=len(final['joint_samples']),
            equipment_phases=len(final['geometry_samples']),negative_rollbacks=len(final['negative_tests']),
            half_frame_max_degrees=final['maximum_half_frame_degrees'],mount_error=final['maximum_mount_matrix_error'],
            guard_world_matrix_error=final['guard_world_matrix_error'],feet_samples=len(feet['samples']),
            entry_ankle_drift=feet['maximum_entry_drift'],sole_min_z=feet['minimum_surface_z'],
            cloth_body_crossings_max=cloth_max,cloth_arm_crossings_max=arm_max,
            cloth_weapon_crossings_max=weapon_max,cloth_contact_pass=clear,
            frozen_keys=freeze['garments'],final_live_physics=0,native_rgb=media['rgb'],
            freeze_world_attachment_equivalent=True,
            palette_sha256=media['palette_sha256'],render_samples=len(media['render_checks']),
            decoded_previews_checked=True),
        previews=media['outputs'],visual_review=notes,limitations=final['limitations']+[
            'Entry demonstration loops back to the relaxed start; this is not a seamless attack-bank playback claim.',
            'Frozen cloth guard endpoints can differ; no complete cloth-loop seam or game timing acceptance.',
            'Selected Heater1/native red only; other shields, patterns, teams and full action bank remain open.',
            'Self-review, not independent review or author approval. No sprite/runtime/install/game/desktop work.'])
    write(HERE/'manifest.json',manifest)
    case_path=REPO/'art/reference_workflow/cases/hospitaller_r17_guard_slash/case.json'
    case=read(case_path)
    case['source_resolution']['scene']=build['source']
    case['reference'].update(exact_equipment_match=False,visual_audition='reviewed',
        equipment_mismatch='Original donor has a free offhand and no modelled sword/shield; native Heater1 is strapped.',
        adaptation_plan='Keep calibrated native grasps, collar-local right humeral direction, supported left upper arm, coupled fixed-length legs and complete recovery.')
    phases=['ready','preparation','drive','contact','follow_through','recovery']
    donor=REPO/'art/reference_workflow/cases/hospitaller_r17_donor/Sword_Attack_overview.jpg'
    case['reference']['evidence']=[dict(path=str(donor),sha256=sha(donor),source_sha256=case['reference']['sha256'],
        opened=True,phases=phases)]
    case['allowed_changes']=['New copied whole-body action, constant socket bases, bounded pelvis support and planted legs.',
        'New native cloth copies, initial drape fit and recorded native simulation/freeze.']
    case['protected_details']=['Original meshes/UV/weights/actions/rest rig/bindings/packed images/material graphs.',
        'Original wrists/fists/fingers, equipment proportions/physical sockets and native right-arm limits.',
        'R16 approved red gain1.40/outer balance1.12, native RGB and deep black policy.']
    case['candidate']=dict(path=str(candidate),sha256=h)
    case['evidence']=[dict(path=x['path'],sha256=sha(x['path']),candidate_sha256=h,
        opened=True,views=x['views'],phases=x['phases']) for x in notes['opened_evidence']]
    report=receipts['audit']
    case['measurements']=[dict(category=category,status=status,sample_count=count,values=values,
        report=report,candidate_sha256=h,limitations=limitation) for category,status,count,values,limitation in [
        ('protected_assets','pass',sum(final['protected_counts'].values()),{'original_meshes':final['protected_counts']['meshes']},
            'Actual original assets checked; not every modifier RNA/collider property protected.'),
        ('motion_continuity','pass',len(final['joint_samples']),{'maximum_half_frame_degrees':final['maximum_half_frame_degrees']},
            'Right-specific anatomical guard plus both connected chains; not clinical left ROM or game timing.'),
        ('contact_geometry','pass' if clear else 'fail',len(final['geometry_samples']),
            {'cloth_body_max':max(cloth_max.values()),'cloth_weapon_max':max(weapon_max.values())},
            'Actual sampled triangle crossings; no every-frame swept-volume containment certificate.')]]
    case['visual_review']=dict(status='reviewed',candidate_sha256=h,reviewer='Codex self-review',
        observations=notes['observations'],remaining_defects=notes['remaining_defects'])
    case['author_review']=dict(status='not_reviewed',candidate_sha256=h,evidence=None)
    write(case_path,case)
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old=item['evidence']
    extra=(' R17 complete selected-Heater1 combat review PROPOSED2026-10-10: written acceptance checklist, '
        'original UAL1 human guard/cut audition, protected R16 colour/source, new whole-body guard/entry/rising cut '
        'and recovery. Saved native half-frame joint/socket/negative tests, exact fixed grasps, dense equipped '
        'surfaces and planted feet checked. Actual native cloth/freeze/clock and paired six-angle decoded '
        'Downloads previews recorded, with contact result '+('clear at sampled phases' if clear else 'UNRESOLVED; no cloth pass')+
        '. Scope/known failures and limitations: art/hospitaller/combat_ready_slash_r17/manifest.json and CHECKLIST.md. '
        'Author/full action bank/alternate loadouts/cloth loops/game remain OPEN; no export/runtime/install/desktop.')
    log=('| 2026-10-10 | Codex (Hospitaller chat) | ~~Combat guard and first slash R17~~ | '
        'art/hospitaller/combat_ready_slash_r17/, own X-ORDERS-03 evidence | PROPOSED selected-Heater1 '
        'whole-body entry/guard/rising cut/recovery; written checklist and actual original UAL1 audition. '
        'Protected R16 assets/colours/grips/limits; native saved joints/sockets/contact/feet regressions, '
        'frozen actual cloth and paired six-angle Downloads previews. Cloth contact '+('sampled clear' if clear else 'UNRESOLVED')+
        '; self-review only, author/full bank/game OPEN. Failures retained/disclosed; no sprites/runtime/install/game/desktop. |')
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],
        json.dumps(old+extra,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old,old+extra]]),
        dict(path='WORK_LOG.md',after='# Work log: who is editing what right now',text=log)]
    whole=sorted(path.relative_to(REPO).as_posix() for path in HERE.iterdir() if path.suffix in ('.py','.json','.md'))
    whole.append(case_path.relative_to(REPO).as_posix())
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('art(hospitaller): add checked combat guard and first cut review\n\n'
        'Track actual native source preservation, complete body/grip/foot checks, failed trials and paired '
        'cloth/no-cloth evidence with a written checklist. Author/full bank/game remain open. '
        'No sprite or runtime installation.\n',encoding='utf-8')
    print('OWNED R17 DELIVERY PREPARED',len(whole),'cloth_contact_pass',clear)


if __name__=='__main__':
    main()
