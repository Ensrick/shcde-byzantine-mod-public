"""Bind both completed previews and exact owned delivery/checklist rows."""
import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'foot_walk_r18'))
from prepare_record import read,sha,write

CLAIM='2026-10-11 Sol CLAIM Hospitaller sword-shield R20 sprint/run and sword-up alert idle: own art/hospitaller/foot_run_alert_r20, new R20 reference cases, and exact walk/run/combat-ready checklist and X-ORDERS-03 evidence rows. Record author approval of shown R19 walk separately; preserve its scene/media and cloth contact/loop limitations. New human-source actions, native frozen cloth and complete six-angle cloak/mantle ON/OFF Downloads previews. Preserve R11 equipment/grips/native limits and approved R16 appearance. No runtime/export/install/game/desktop.'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--run-cloth',type=Path,required=True)
    p.add_argument('--alert-cloth',type=Path,required=True)
    p.add_argument('--run-media',type=Path,required=True)
    p.add_argument('--alert-media',type=Path,required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    notes=read(a.notes)
    previous=read(HERE.parent/'foot_walk_r19/manifest.json')
    assert sha(REPO/previous['candidate']['path'])==previous['candidate']['sha256']
    assert all(sha(REPO/x['published'])==x['sha256'] for x in previous['previews'])
    records={}
    for mode,cloth,media_dir,donor_key,donor_count in (
        ('sprint',a.run_cloth,a.run_media,'sprint',9),
        ('alert',a.alert_cloth,a.alert_media,'alert',21)):
        bake,audit,freeze,contacts,catch,media=[read(x) for x in (
            cloth/'bake.json',cloth/'audit.json',cloth/'verification.json',cloth/'contacts.json',cloth/'catch.json',media_dir/'media.json')]
        candidate=Path(bake['candidate'])
        h=sha(candidate)
        build=read(bake['body_build'])
        note=notes[mode]
        assert all(r['candidate_sha256']==h for r in (bake,audit,freeze,contacts,media,note))
        assert catch['source_sha256']==h
        assert len(catch['phases'])==81 and catch['clear']
        assert audit['source_assets_preserved'] and audit['body_equipment_clear'] and not audit['enabled_physics']
        assert len(audit['joint_samples'])==241 and len(audit['geometry_samples'])>=11
        assert all(x['decoded_pixels_verified'] and sha(x['published'])==x['sha256'] for x in media['outputs'])
        opened=note['opened_evidence']
        assert {str(x.resolve()) for x in media_dir.glob('*_chronology_*.jpg')}=={str(Path(x['path']).resolve()) for x in opened}
        assert all(x['opened'] for x in opened)
        if not audit['cloth_contact_clear'] or not catch['clear']:
            assert note['remaining_defects']
        paths={'build':Path(bake['body_build']),'bake':cloth/'bake.json','raw':cloth/'native_cloth.npz',
            'audit':cloth/'audit.json','freeze':cloth/'verification.json','contacts':cloth/'contacts.json',
            'catch':cloth/'catch.json','media':media_dir/'media.json'}
        receipts={k:dict(path=str(v),sha256=sha(v)) for k,v in paths.items()}
        if mode=='sprint':
            regression_path=Path(bake['body_build']).with_name('regression.json')
            regression=read(regression_path)
            assert regression['candidate_sha256']==build['candidate_sha256']
            assert regression['baseline_expected_failure'] and regression['candidate_sampled_regression_pass']
            receipts['body_regression']=dict(path=str(regression_path),sha256=sha(regression_path))
        records[mode]=dict(status='PROPOSED complete paired review; author pending',
            candidate=dict(path=str(candidate),sha256=h),source=dict(path=build['source'],sha256=build['source_sha256']),
            action=build['action'],range=[build['start'],build['end']],fps=build['fps'],period=build['period'],
            human_reference=build['donor'],receipts=receipts,
            checks=dict(protected_counts=audit['protected_counts'],body_equipment_clear=True,
                native_limits_preserved=True,half_frame_samples=len(audit['joint_samples']),
                equipment_samples=len(audit['geometry_samples']),negative_rollbacks=audit['negative_tests'],
                maximum_mount_matrix_error=audit['maximum_mount_matrix_error'],
                maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],
                body_loop_matrix_error=audit['body_loop_world_matrix_error'],minimum_sole_z=audit['minimum_sole_z']),
            cloth=dict(wind=bake['wind'],garments=bake['garments'],freeze=freeze['garments'],
                contacts_clear=audit['cloth_contact_clear'],catch=catch,
                live_physics=0,postfilter=False,postprojection=False),
            previews=media['outputs'],visual_review=note,limitations=audit['limitations']+note['remaining_defects'])
        case_path=REPO/f'art/reference_workflow/cases/hospitaller_r20_{mode}/case.json'
        case=read(case_path)
        donor_dir=REPO/f'art/reference_workflow/cases/hospitaller_r20_{donor_key}_donor'
        if mode=='alert':
            donor_dir=REPO/'art/reference_workflow/cases/hospitaller_r20_alert_donor'
        donor_sheets=sorted((a.root/f'donor_{donor_key}_review').glob('original_walk_*.jpg'))
        assert len(donor_sheets)==(donor_count+5)//6
        case['reference'].update(exact_equipment_match=False,visual_audition='reviewed',
            equipment_mismatch=build['donor']['limitation'],
            adaptation_plan='Preserve original fists, wrists and sockets. Fit native sword-up/shield carry separately; retain full source sprint order with bounded retiming, or restrained source-backed whole-body idle variation. Check saved equipped phases and frozen cloth independently.',
            evidence=[dict(path=str(x),sha256=sha(x),opened=True,source_sha256=build['donor']['sha256'],
                views=['front','right','rear','left','quarter'],phases=['complete_original_cycle']) for x in donor_sheets])
        case.update(candidate=dict(path=str(candidate),sha256=h),
            required_phases=['cycle_start','complete_cycle','cycle_return'],
            allowed_changes=['New copied body/equipment actions, native original fist-preserving carry, new native cloth copies.'],
            protected_details=['Original mesh/UV/weights/materials/images/actions/rest bones/native controls/limits/fists/prop sockets.','Approved R19 walk scene/media and R16 shown appearance.'],
            evidence=[dict(path=x['path'],sha256=sha(x['path']),candidate_sha256=h,opened=True,views=x['views'],phases=x['phases']) for x in opened],
            measurements=[dict(category=k,status=s,sample_count=n,report=receipts[r],candidate_sha256=h,values=v,limitations=l)
                for k,s,n,r,v,l in (
                    ('protected_assets','pass',241,'audit',{'preserved':1},'Original recorded source assets and controls.'),
                    ('motion_continuity','pass',241,'audit',{'loop_matrix_error':audit['body_loop_world_matrix_error']},'Native right-arm guard; not universal anatomy or game routing.'),
                    ('contact_geometry','pass' if audit['cloth_contact_clear'] and catch['clear'] else 'fail',len(audit['geometry_samples']),'audit',
                        {'body_equipment_clear':1,'cloth_clear':int(audit['cloth_contact_clear']),'gear_catch_clear':int(catch['clear'])},'Sampled actual surfaces; body and cloth results separated.'))],
            visual_review=dict(status='reviewed',candidate_sha256=h,reviewer='Codex self-review',observations=note['observations'],remaining_defects=note['remaining_defects']),
            author_review=dict(status='not_reviewed',candidate_sha256=h,evidence=None))
        write(case_path,case)
    manifest=dict(date='2026-10-11',issue='X-ORDERS-03',state='PROPOSED two new complete animations; author pending',
        scope='Selected red/Heater1, six-angle native rendered sprint/run and sword-up alert idle, each cloak/mantle ON/OFF.',
        prior_approval='author_verdict_r19.json preserves exact shown R19 walk approval separately.',
        actions=records,source_code={x.name:sha(x) for x in HERE.glob('*.py')},
        workbench_checks={mode:dict(path=str(a.root/f'{mode}_case_check.json'),
            sha256=sha(a.root/f'{mode}_case_check.json'),result=read(a.root/f'{mode}_case_check.json'))
            for mode in ('sprint','alert')},
        retained_trial_evidence=[dict(path=str(a.root/p),sha256=sha(a.root/p)) for p in (
            'run_body_a/audit.json','run_body_d/audit.json','run_body_e/regression.json',
            'alert_audit_b.log','alert_cloth_a.log','run_cloth_a/bake.json','run_cloth_b/verification.json',
            'alert_seed_a/seed_probe.json','alert_seed_b/seed_probe.json','catch_wrapper_failed.py',
            'run_catch_d.log','alert_catch_c.log')],
        dependencies={p:sha(REPO/p) for p in (
            'art/hospitaller/foot_walk_r18/build.py','art/hospitaller/foot_walk_r18/audit.py',
            'art/hospitaller/foot_walk_r18/render.py','art/hospitaller/foot_walk_r18/verify_cloth.py',
            'art/hospitaller/foot_walk_r19/cloth.py','art/hospitaller/quiet_idle_cloth_r14/cloth.py',
            'art/hospitaller/combat_ready_slash_r17/build_r17.py','art/hospitaller/combat_ready_slash_r17/common_r17.py',
            'art/hospitaller/combat_ready_slash_r17/repair_cloth_clock.py','art/hospitaller/combat_ready_slash_r17/compose_r17.py',
            'art/hospitaller/rest_elbow_r7/guard.py','art/tools/anim_cookbook.py')},
        limitations=['No alternate shield/cosmetic motion fit, final bank/joins, native timing/root travel, sprite export, runtime installation or in-game acceptance claimed.'])
    write(HERE/'manifest.json',manifest)
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old=item['evidence']
    extra=(' R19 shown complete revised walk 3D-APPROVED2026-10-11: author sees no obvious issues and moves on; '
        'exact scene/media and left/back cloth/periodic seam debt preserved in art/hospitaller/foot_run_alert_r20/author_verdict_r19.json. '
        'R20 new sprint/run and sword-up alert idle PROPOSED2026-10-11: actual original UAL1 Sprint_Loop/Sword_Idle fully auditioned; '
        'separate source-preserving copied actions and native frozen headwind cloth. Original grips/assets/native limits/R16 colours retained. '
        'Saved fractional body/gear/sole/loop and negative tests, exact native raw/clock, complete paired six-angle Downloads GIFs and decoded '
        'readback/self-review recorded; cloth contacts/seams separately disclosed, not certified clear. art/hospitaller/foot_run_alert_r20/manifest.json. '
        'Author new-action verdict/full bank/joins/alternate fits/game OPEN. Setup failures retained. No sprites/runtime/install/game/desktop.')
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old,ensure_ascii=False)[1:-1],json.dumps(old+extra,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old,old+extra]]),
        dict(path='WORK_LOG.md',text='',replace=[[CLAIM,'~~'+CLAIM+'~~']]),
        dict(path='WORK_LOG.md',after=None,text='2026-10-11 Sol R20 RESULT: new sprint/run and sword-up alert idle PROPOSED with complete paired six-angle native RGB Downloads GIFs. Saved source/body/gear/sole/loop/negative and exact frozen native cloth/clock evidence recorded; contacts/seams and remaining bank/runtime/game stay OPEN. Shown R19 walk author approval recorded narrowly; its source/media untouched. Failed setup evidence retained; claim released. No export/install/game/desktop.'),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md',text='',replace=[
            ['| Walk | R18 REJECTED for weak swing/lowered shield/shoulder cloth; R19 revised complete ON/OFF preview PROPOSED, see foot_walk_r19/manifest.json | Author verdict; remaining left/back cloth contacts and periodic seam; runtime travel/joins |',
             '| Walk | R19 shown revised complete ON/OFF walk 3D-APPROVED2026-10-11; exact verdict in foot_run_alert_r20/author_verdict_r19.json | Remaining left/back cloth contacts and periodic seam; runtime travel/joins |'],
            ['| Run/sprint | Missing for this loadout | Complete restrained-carry cycle and preview |',
             '| Run/sprint | R20 genuine Sprint_Loop adaptation and complete paired six-angle review PROPOSED; foot_run_alert_r20/manifest.json | Author verdict; cloth contacts/periodic seam; runtime travel and joins |'],
            ['| Combat-ready idle | R17 complete review | Author verdict; repeatable cloth/body loop |',
             '| Combat-ready idle | R20 separate sword-up alert loop complete paired six-angle review PROPOSED; R17 historical entry/cut preserved | Author verdict; cloth contacts/periodic seam; entry/exit and attack joins |']])]
    whole=sorted(x.relative_to(REPO).as_posix() for x in HERE.iterdir() if x.suffix in ('.py','.json','.md'))
    whole.extend(f'art/reference_workflow/cases/hospitaller_r20_{mode}/case.json' for mode in records)
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('art(hospitaller): add sprint and sword-up alert reviews\n\nPreserve approved walk and source assets; paired six-angle native frozen cloth previews, scoped evidence and open action-bank gates.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
    print('R20 two-action review metadata prepared',len(whole))


if __name__=='__main__':
    main()
