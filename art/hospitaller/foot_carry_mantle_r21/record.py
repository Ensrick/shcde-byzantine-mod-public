"""Bind actual selected receipts and narrowly owned shared delivery rows."""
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

CLAIM='2026-10-11 Sol CLAIM Hospitaller R21 sword-side carry and mantle fastening: own art/hospitaller/foot_carry_mantle_r21 and exact X-ORDERS-03/checklist evidence rows. Preserve rejected R20 scenes/GIFs and approved R19 walk/R16 appearance. Correct sprint and alert right-arm carry as connected native chains, secure narrow mantle collar/front ends before fresh native cloth/freeze, complete paired six-angle previews in Downloads. Native limits/fists/gear/assets retained; contacts/seams and author verdict separate. No sprites/runtime/install/game/desktop.'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    notes=read(a.notes)
    old=read(HERE.parent/'foot_run_alert_r20/manifest.json')
    for action in old['actions'].values():
        assert sha(REPO/action['candidate']['path'])==action['candidate']['sha256']
        assert all(sha(REPO/x['published'])==x['sha256'] for x in action['previews'])
    walk=read(HERE.parent/'foot_walk_r19/manifest.json')
    assert sha(REPO/walk['candidate']['path'])==walk['candidate']['sha256']
    assert all(sha(REPO/x['published'])==x['sha256'] for x in walk['previews'])
    records={}
    cases=[]
    for mode,key in (('run','sprint'),('alert','alert')):
        body=a.root/f'{mode}_body_{"d" if mode=="run" else "c"}'
        cloth=a.root/f'{mode}_cloth_d'
        media_dir=a.root/f'{mode}_media_d'
        paths=dict(build=body/'build.json',body_audit=body/'audit.json',carry=body/'carry.json',
            bake=cloth/'bake.json',freeze=cloth/'verification.json',audit=cloth/'audit.json',
            catch=cloth/'catch.json',fastening=cloth/'fastening.json',media=media_dir/'media.json')
        reports={k:read(v) for k,v in paths.items()}
        build,bake,audit,media=[reports[k] for k in ('build','bake','audit','media')]
        h=sha(bake['candidate'])
        assert all(reports[k]['candidate_sha256']==h for k in ('bake','freeze','audit','fastening','media'))
        assert reports['carry']['candidate']['sha256']==build['candidate_sha256']
        assert reports['carry']['baseline_expected_failure'] and reports['carry']['candidate_direction_pass']
        assert len(reports['carry']['candidate']['samples'])==241
        assert reports['fastening']['baseline_expected_failure'] and reports['fastening']['candidate_attachment_pass']
        assert audit['source_assets_preserved'] and audit['native_limits_preserved'] and audit['body_equipment_clear'] and not audit['enabled_physics']
        assert len(audit['joint_samples'])==241
        assert reports['catch']['source_sha256']==h and reports['catch']['clear'] and len(reports['catch']['phases'])==81
        assert all(x['decoded_pixels_verified'] and sha(x['published'])==x['sha256'] for x in media['outputs'])
        note=notes[key]
        assert note['candidate_sha256']==h
        opened=note['opened_evidence']
        assert {str(p.resolve()) for p in media_dir.glob('*_chronology_*.jpg')}=={str(Path(x['path']).resolve()) for x in opened}
        assert len(opened)==14 and all(x['opened'] for x in opened)
        if not audit['cloth_contact_clear']:
            assert note['remaining_defects']
        receipts={k:dict(path=str(path),sha256=sha(path)) for k,path in paths.items()}
        records[key]=dict(status='PROPOSED; author review pending',candidate=dict(path=bake['candidate'],sha256=h),
            rejected_source=dict(path=build['rejected_source'],sha256=build['rejected_source_sha256']),
            source_reason='Exact R20 action-specific source rejected only for sword-side carry/front fastening; retained source human motion, timing and approved R16 appearance.',
            action=build['action'],range=[build['start'],build['end']],fps=build['fps'],period=build['period'],
            human_reference=build['donor'],carry_correction=build['carry_correction'],receipts=receipts,
            checks=dict(source_assets_preserved=True,native_limits_preserved=True,body_equipment_clear=True,
                protected_counts={k:len(v) for k,v in build['source_asset_hashes'].items()},
                cloth_contact_clear=audit['cloth_contact_clear'],live_physics=0,
                half_frame_samples=241,geometry_samples=len(audit['geometry_samples']),
                maximum_mount_matrix_error=audit['maximum_mount_matrix_error'],
                maximum_half_frame_degrees=audit['maximum_half_frame_degrees'],minimum_sole_z=audit['minimum_sole_z'],
                body_loop_matrix_error=audit['body_loop_world_matrix_error'],negative_tests=audit['negative_tests'],
                blade_side_baseline=reports['carry']['baseline']['minimum_outward'],
                blade_side_candidate=reports['carry']['candidate']['minimum_outward'],
                fastening=reports['fastening']['records']),
            cloth=dict(garments=bake['garments'],wind=bake['wind'],freeze=reports['freeze']['garments'],
                postfilter=False,postprojection=False),previews=media['outputs'],visual_review=note,
            limitations=audit['limitations']+note['remaining_defects'])
        case=copy.deepcopy(read(REPO/f'art/reference_workflow/cases/hospitaller_r20_{key}/case.json'))
        case['id']=f'hospitaller_r21_{key}'
        case['created_utc']=datetime.now(timezone.utc).isoformat()
        case['request']='Correct rejected R20 sword-side up/out carry; secure narrow collar and both mantle front ends with native physics; preserve other motion and approved appearance.'
        case['source_resolution']=dict(scene=build['rejected_source'],sha256=build['rejected_source_sha256'],reason=records[key]['source_reason'])
        case['rejected_baseline']=old['actions'][key]['candidate']
        case['candidate']=dict(path=bake['candidate'],sha256=h)
        case['required_phases']=['cycle_start','complete_cycle','cycle_return']
        case['allowed_changes']=['Connected native right-arm carry direction and small sprint elbow fold; fresh native garments with stable collar and paired front-end fastening.']
        case['protected_details']=['All original source assets/actions, other body channels, wrists/fists, sockets, limits, R19 walk and R16 appearance.']
        case['evidence']=[dict(path=x['path'],sha256=sha(x['path']),candidate_sha256=h,opened=True,views=x['views'],phases=x['phases']) for x in opened]
        case['measurements']=[dict(category=c,status=s,sample_count=n,report=receipts[r],candidate_sha256=h,values=v,limitations=l)
            for c,s,n,r,v,l in (
                ('protected_assets','pass',241,'audit',{'preserved':1},'Saved actual original assets and native controls.'),
                ('motion_continuity','pass',241,'audit',{'loop_matrix_error':audit['body_loop_world_matrix_error']},'Connected native controls, not universal clinical ROM.'),
                ('blade_side','pass',241,'carry',{'minimum_outward':reports['carry']['candidate']['minimum_outward']},'Signed blade direction, separate from collisions.'),
                ('mantle_attachment','pass',121,'fastening',{'maximum_drift':max(reports['fastening']['records']['candidate']['maximum_drift'].values())},'Original garment topology and sewn torso coordinates.'),
                ('contact_geometry','pass' if audit['cloth_contact_clear'] else 'fail',len(audit['geometry_samples']),'audit',{'body_equipment_clear':1,'cloth_clear':int(audit['cloth_contact_clear'])},'Actual sampled surfaces; global cloth contacts remain separate.'))]
        case['visual_review']=dict(status='reviewed',candidate_sha256=h,reviewer='Codex self-review',observations=note['observations'],remaining_defects=note['remaining_defects'])
        case['author_review']=dict(status='not_reviewed',candidate_sha256=h,evidence=None)
        casepath=REPO/f'art/reference_workflow/cases/hospitaller_r21_{key}/case.json'
        casepath.parent.mkdir(parents=True,exist_ok=True)
        write(casepath,case)
        cases.append(str(casepath.relative_to(REPO)).replace('\\','/'))
    manifest=dict(date='2026-10-11',issue='X-ORDERS-03',state='PROPOSED; two corrected complete paired previews',
        source_selection='Current explicit R20 carry/fastening rejection; author_verdict_r20.json. Workbench has no hospitaller route. Original UAL1 auditions recorded in R20 are retained unchanged.',
        actions=records,protected_walk_sha256=walk['candidate']['sha256'],
        source_code={x.name:sha(x) for x in HERE.glob('*.py')},
        dependencies={str(p.relative_to(REPO)).replace('\\','/'):sha(p) for folder in ('foot_run_alert_r20','foot_walk_r19','foot_walk_r18','combat_ready_slash_r17','quiet_idle_cloth_r14','rest_elbow_r7') for p in (HERE.parent/folder).glob('*.py')},
        failures=[dict(path=str(a.root/name),sha256=sha(a.root/name)) for name in ('alert_audit_a.log','run_audit_a.log','alert_preserve_b.log','run_preserve_b.log','alert_cloth_a.log','run_body_c/audit.json','carry_probe.json','carry_probe_fold.json','contact_region.log')],
        limitations=['Selected red/Heater1 only; other moving combinations remain unverified.','Cloth contacts/periodic seam, full bank/joins, final native mapping/export/install/game and author verdict remain OPEN.'])
    write(HERE/'manifest.json',manifest)
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old_evidence=item['evidence']
    extra=(' R20 sprint/alert REJECTED2026-10-11 for cross-body sword carry and insecure sprint mantle; exact prior scenes/media retained. '
        'R21 correction PROPOSED: connected native right-arm carry points up/out on sword side in both actions, with a small sprint elbow fold for thigh clearance; original other channels, wrists/fists/sockets/native limits/R16 appearance preserved. '
        'Narrow original-garment collar and paired front fastening patches, graded/free panels, fresh headwind cloth frozen verbatim. '
        'Same signed carry and sewn-frame fastening regressions RED/GREEN; saved full fractional native/body/gear/sole/loop/negative and exact cache/clock checks, '
        'complete paired six-angle Downloads previews decoded and self-reviewed. art/hospitaller/foot_carry_mantle_r21/manifest.json. '
        'R19 walk approval retained. Global cloth contacts/seams, full bank/joins/other fits/native export/game and author verdict remain OPEN. No runtime/install/game/desktop.')
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old_evidence,ensure_ascii=False)[1:-1],json.dumps(old_evidence+extra,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old_evidence,old_evidence+extra]]),
        dict(path='WORK_LOG.md',text='',replace=[[CLAIM,'~~'+CLAIM+'~~']]),
        dict(path='WORK_LOG.md',after=None,text='2026-10-11 Sol R21 RESULT: complete corrected sprint and sword-up alert previews PROPOSED in Downloads. Sword-side carry and paired mantle-front/collar fastening regressions pass on exact saved native scenes; raw cloth frozen, no live physics. R20 rejected baselines and approved R19 walk/R16 appearance preserved. Actual body/gear passes are separate from remaining cloth contacts/periodic seams. art/hospitaller/foot_carry_mantle_r21/manifest.json. Author/full bank/other fits/export/game OPEN; claim released. No runtime/install/game/desktop.'),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md',text='',replace=[
            ['| Combat-ready idle | R20 separate sword-up alert loop complete paired six-angle review PROPOSED; R17 historical entry/cut preserved | Author verdict; cloth contacts/periodic seam; entry/exit and attack joins |',
             '| Combat-ready idle | R20 carry REJECTED; R21 corrected sword-side up/out carry and secured native mantle, complete paired six-angle review PROPOSED; foot_carry_mantle_r21/manifest.json; R17 historical entry/cut preserved | Author verdict; cloth contacts/periodic seam; entry/exit and attack joins |'],
            ['| Run/sprint | R20 genuine Sprint_Loop adaptation and complete paired six-angle review PROPOSED; foot_run_alert_r20/manifest.json | Author verdict; cloth contacts/periodic seam; runtime travel and joins |',
             '| Run/sprint | R20 carry/fastening REJECTED; R21 retained genuine Sprint_Loop with corrected sword-side carry and paired mantle fastening, complete ON/OFF review PROPOSED; foot_carry_mantle_r21/manifest.json | Author verdict; cloth contacts/periodic seam; runtime travel and joins |']])]
    whole=[str(p.relative_to(REPO)).replace('\\','/') for p in HERE.iterdir() if p.suffix in ('.py','.md','.json','.ps1')]+cases
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('Correct sword-side carry and secure mantle front for Hospitaller sprint and alert\n')
    print('R21 EXACT OWNED RECORD PREPARED',len(whole),'files')

if __name__=='__main__':
    main()
