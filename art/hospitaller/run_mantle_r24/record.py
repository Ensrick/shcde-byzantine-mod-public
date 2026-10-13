"""Bind the selected run-only evidence and prepare exact ledger rows."""
import argparse
import json
import subprocess
from pathlib import Path

from record_rejection import HERE,REPO,NEW_ROW,sha,write

CLAIM='2026-10-12 Sol CLAIM Hospitaller R24 run mantle: own art/hospitaller/run_mantle_r24 and exact X-ORDERS-03/run-checklist rows. Author rejects mantle/shield and shoulder clipping in R23 RUN specifically; alert not yet reviewed. Preserve exact R23 raised-head gait/body/gear/colours/wind/cloak and all old scenes/media. Reproduce run surfaces/collision eligibility before separate native mantle correction; complete fractional guards and multi-angle previews. New large output on D drive due low C space; no runtime/install/game/desktop.'


def read(path):
    return json.loads(Path(path).read_text())


def receipt(path):
    return dict(path=str(Path(path).resolve()),sha256=sha(path))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    folder=a.root/'run_h'
    h=sha(folder/'inspection_frozen.blend')
    bake=read(folder/'bake.json')
    audit=read(folder/'audit.json')
    contact=read(folder/'contact_selected.json')
    containment=read(folder/'containment.json')
    inputs=read(folder/'input_audit.json')
    native=read(folder/'native_sample_audit.json')
    settings=read(folder/'settings_final.json')
    notes=read(a.notes)
    assert h==bake['candidate_sha256']==audit['candidate_sha256']==contact['source_sha256']
    assert h==containment['source_sha256']==inputs['source_sha256']==native['source_sha256']==settings['source_sha256']
    assert notes['candidate_sha256']==h and notes['author_status']=='INSPECTION ONLY; input gates failed, author review pending'
    assert notes['visual_correction_accepted'] is False
    assert contact['garment_identity_verified'] and contact['mantle']=='R23 | frozen native mantle' and contact['native']=='R23 | native mantle'
    assert audit['scope_drift_passed'] and not audit['final_live_physics']
    assert audit['maximum_non_head_bone_drift']==audit['maximum_gear_drift']==audit['maximum_protected_cloth_drift']==0
    assert audit['native_raw_key_equality'] and audit['relative_weight_clock_verified']
    assert audit['maximum_native_clock_error'] is None and native['pass_raw_geometry']
    assert len(contact['rows'])==len(containment['rows'])==len(audit['full_integer_and_half_frame_rows'])==241
    assert len(native['rows'])==481 and len(inputs['rows'])>481
    assert all(x['upper_arm_shoulders'][side]['pairs']==0 for x in contact['rows'] for side in ('Left','Right'))
    assert all(v['pairs']==0 for x in contact['rows'] for v in x['shield'].values())
    assert all(x['ray_inside']==0 for x in containment['rows'])
    assert inputs['closed_outward'] and not inputs['coverage_passed'] and not inputs['source_tracking_passed']
    assert inputs['maximum_exact_source_track_error']>=2e-6 and not inputs['exact_active_weights_verified']
    assert max(x['maximum_repeat_track_error'] for x in inputs['settling_input_repeat'])<2e-6
    assert settings['pass_scoped_settings'] and settings['collision_exclusion_matches_original_hard_seams']
    assert settings['seed_nonposition_data_identical'] and settings['bounded_initial_fit_verified']
    assert bake['preservation']['original_asset_drift']==[]
    assert bake['native_warmup']['pass_exact_source_repeat'] and bake['captured_native_cache_frames']==[241,481]
    assert not bake['postfilter'] and not bake['postprojection']
    assert bake['native_sample_clock']['stored_native_coordinates_unchanged']
    assert sha(folder/'native_cloth.npz')==bake['raw_samples_sha256']==sha(a.root/'run_e/native_cloth.npz')
    stage=Path(bake['native_sample_clock']['native_stage'])
    assert sha(stage)==bake['native_sample_clock']['native_stage_sha256']
    stage_settings=read(a.root/'run_e/settings_native.json')
    assert stage_settings['source_sha256']==sha(stage) and stage_settings['pass_scoped_settings']
    jobs=('run_e_job','freeze_h_job','audit_h_job','contact_h_selected_job','containment_h_job','input_h_job',
          'native_sample_h_job','settings_h_job','settings_native_e_job','render_h_job','close_h_job','unobstructed_h_job')
    receipts=[folder/name for name in ('bake.json','audit.json','contact_selected.json','containment.json',
        'input_audit.json','native_sample_audit.json','settings_final.json','native_cloth.npz','warmup_check.json')]
    receipts.append(a.root/'run_e/settings_native.json')
    receipts.append(HERE/'independent_review.json')
    negative=a.root/'identity_negative_job'
    negative_job=read(negative/'completed.json')
    assert negative_job['exit_code']==1 and negative_job['state']=='FAILED'
    assert 'Wrong garment identity for source recipe' in (negative/'producer.log').read_text()
    assert not (a.root/'wrong_identity_must_not_exist.json').exists()
    receipts.extend((negative/'completed.json',negative/'producer.log'))
    for name in jobs:
        job=a.root/name
        r=read(job/'completed.json')
        if name=='input_h_job':
            assert r['state']=='FAILED' and r['exit_code']==1
        else:
            assert r['state']=='SUCCEEDED' and r['exit_code']==0,(name,r)
        receipts.extend((job/'completed.json',job/'producer.log'))
    old=read(HERE.parent/'alert_mantle_run_head_r23/manifest.json')
    for action in old['actions'].values():
        assert sha(REPO/action['candidate']['path'])==action['candidate']['sha256']
        assert all(sha(REPO/x['path'])==x['sha256'] for x in action['previews'])
    older=read(HERE.parent/'foot_carry_mantle_r21/manifest.json')
    for action in older['actions'].values():
        assert sha(REPO/action['candidate']['path'])==action['candidate']['sha256']
        assert all(sha(REPO/x['published'])==x['sha256'] for x in action['previews'])
    r22=read(HERE.parent/'alert_closeup_r22/manifest.json')
    assert all(sha(REPO/x['path'])==x['sha256'] for x in r22['previews'])
    published=[]
    expected_opened=[]
    for label in ('media_h','close_media_h','unobstructed_media_h'):
        directory=a.root/label
        comp=read(directory/'composition.json')
        verify=read(directory/('published.json' if label!='unobstructed_media_h' else 'verification.json'))
        assert comp['candidate_sha256']==verify['candidate_sha256']==h
        assert len(comp['frames'])==len(verify['samples'])
        assert all(sha(x['path'])==x['sha256'] for x in verify['published'])
        published.extend(verify['published'])
        receipts.extend((directory/'composition.json',directory/'video.json',directory/('published.json' if label!='unobstructed_media_h' else 'verification.json')))
        expected_opened.extend(str(x.resolve()) for x in directory.glob('decoded_chronology_*.jpg'))
    opened=notes['opened_evidence']
    assert set(expected_opened).issubset({str(Path(x['path']).resolve()) for x in opened})
    assert all(x['opened'] and sha(x['path'])==x['sha256'] for x in opened)
    write(HERE/'review_notes.json',notes)
    failures=[]
    reasons=dict(run_a='Right shoulder clears but left shoulder/shield crossings remain.',
        run_b='Pre-bake left bridge seed exceeds unchanged0.2 displacement guard.',
        run_c='Reduced bridge margin still exceeds seed guard; no bake.',
        run_d='Actual capped body still has raw cloth penetration and source input tracking exceeds2e-6.',
        run_e='Target surface crossings/ray containment clear, but original absolute input and frozen mantle geometry playback exceed2e-6.',
        run_f='Relative collision input playback passes stored/source precision but raw warm-up output diverges substantially; Hips envelope coverage fails. Not selected.',
        run_g_fixed='Exact serialization of F raw samples passes playback but Hips envelope coverage fails; corrected full241 selected-role contacts find right shoulder/arm peak16, left/all shield0. Original contact.json mistakenly sampled hidden R21 and is invalid candidate evidence.')
    for name,reason in reasons.items():
        paths=[x for x in (a.root/name).glob('*.json')]
        job=a.root/(name+'_job')
        paths.extend(x for x in (job/'completed.json',job/'producer.log') if x.exists())
        failures.append(dict(trial=name,selected=False,reason=reason,receipts=[receipt(x) for x in paths]))
    failures.append(dict(trial='freeze_g_job',selected=False,
        reason='Serialization helper import build resolved to another cached module; no saved candidate. Fixed direct common_r17.prior import; native F unchanged.',
        receipts=[receipt(a.root/'freeze_g_job'/name) for name in ('completed.json','producer.log','failed_freeze_clock.py')]))
    failures.append(dict(trial='contact_g_job/contact_h_job',selected=False,
        reason='Omitted identity args invoked old R21 defaults; invalid candidate-contact result. Explicit recipe identity and visible-garment checks now required.',
        receipts=[receipt(x) for x in (a.root/'run_g_fixed/contact.json',a.root/'run_h/contact.json',a.root/'contact_h_job/producer_diagnose.py')]))
    ambiguity=sum(len(x['shield_signed_inside']) for x in contact['rows'])
    write(HERE/'manifest.json',dict(date='2026-10-13',issue='X-ORDERS-03',state='INSPECTION ONLY; visual fit incomplete and input gates failed, not release-cleared',
        candidate=receipt(folder/'inspection_frozen.blend'),native_stage=receipt(stage),baseline=receipt(Path(bake['baseline'])),
        source_action=bake['action'],range=[121,241],fps=30,
        correction=bake['mantle_correction'],input_representation=bake['run_specific_inputs'],native_sample_clock=bake['native_sample_clock'],
        scoped_target=dict(samples=241,left_pairs=0,right_pairs=0,all_shield_pairs=0,ray_inside=0,
            conservative_contacts_clear=contact['contacts_clear'],conservative_upper_arm_and_shield_clear=contact['upper_arm_and_shield_clear'],
            negative_nearest_samples=ambiguity,
            explanation='Raw conservative nearest-normal flags retained; separate board-ray receipt resolves ambiguity. No diagnostic fields relabelled.'),
        scope_checks={k:v for k,v in audit.items() if k!='full_integer_and_half_frame_rows'},
        raw_playback_maximum=native['maximum_raw_playback_error'],input_track_maximum=inputs['maximum_exact_source_track_error'],
        source_input_checks=dict(source_tracking_passed=inputs['source_tracking_passed'],coverage_passed=inputs['coverage_passed'],
            maximum_selected_skin_outside=inputs['maximum_selected_skin_outside'],all_release_gates_passed=False),
        preserved_r21_r22_r23_sources_and_media=True,alert_status='R23 unreviewed; unchanged',
        previews=published,receipts=[receipt(x) for x in receipts],failed_trials=failures,
        visual_review=notes,source_code={x.name:sha(x) for x in HERE.glob('*.py')},
        limitations=['Sampled weighted shoulder/arm and equipped shield targets only; not continuous/global cloth clearance.',
            'Residual collar/body and mantle/cloak contacts, bounded but unconverged seed fit, seams, other shields/actions/variants and bank joins remain open.',
            'Independent review isolated E clock failure; selected E/H visual review is self-review. Source input tracking/coverage still fail, no readiness/acceptance claim.',
            'No sprites, runtime, installation, Steam launch or desktop operation.']))
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old_evidence=item['evidence']
    extra=(' R24 RUN-only INSPECTION2026-10-13: E native mantle with symmetric shoulder clearance, closed implicated straps and corrected collision eligibility; H preserves E raw samples with exact display playback. '
        'Exact original R23 raised-head body/gear/gait/colours/headwind/frozen cloak retained; alert remains unreviewed. '
        '241 half-frame both-weighted-shoulder/all-shield crossings and ray-inside0; raw conservative nearest flags retained separately. '
        'Independent review isolated absolute shape-key evaluation error; exact relative output weights pass unchanged native sample geometry, but input tracking and coverage still FAIL. F/G raw warm-up output differs and is not selected. A wrong-hidden-garment diagnostic batch was invalidated; chosen visible identities now required and verified. '
        'Complete native six-angle ON/OFF,24fps close-up and shield-hidden inspection self-reviewed; mantle rides up/rolls around neck and exposes upper arms, so visual correction remains INCOMPLETE. Hard150 anchors remain connected; cause of free-panel rolling unresolved, no speculative stiffness edit. Review media in Downloads. '
        'art/hospitaller/run_mantle_r24/manifest.json. Author verdict, residual collar/cloth/seam/bank/other combinations/export/game remain OPEN; no runtime/install/desktop.')
    new_row='| Run/sprint | R24 E/H RUN-only INSPECTION; sampled visible shoulder/shield crossings0 but mantle rolls/rides up, visual fit INCOMPLETE. Exact E raw display playback; source-input tracking/coverage FAIL. F/G not selected; wrong-target batch invalidated. R23 motion/gear/colour/wind/cloak and unreviewed alert unchanged; run_mantle_r24/manifest.json | Free-panel rolling/shoulder coverage, source-input failures and cloth debt; author verdict; seam/other shields/variants/runtime joins |'
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old_evidence)[1:-1],json.dumps(old_evidence+extra)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old_evidence,old_evidence+extra]]),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md',text='',replace=[[NEW_ROW,new_row]]),
        dict(path='WORK_LOG.md',text='',replace=[[CLAIM,'~~'+CLAIM+'~~']]),
        dict(path='WORK_LOG.md',after=None,text='2026-10-13 Sol R24 RESULT: E/H run-only INSPECTION, visually INCOMPLETE and not release-cleared. R23 motion/gear/colour/wind/cloak and unreviewed alert unchanged. Full six-angle ON/OFF/close-up media in Downloads; actual visible target shoulders/shield/ray checks0 at241 half poses and native raw display playback verified, but mantle rides up/rolls exposing arms. Independent review finds hard150 anchors attached, no evidence for stiffness fix; free-fold cause unresolved. Source input precision/coverage FAILED. Wrong-target batch invalidated; corrected selected-G right contacts16, not selected. All failed receipts retained; rolling/input/contact/seam/bank/author verdict OPEN. No export/runtime/install/game/desktop. art/hospitaller/run_mantle_r24/manifest.json; claim released.')]
    whole=[str(x.relative_to(REPO)).replace('\\','/') for x in HERE.iterdir() if x.suffix in ('.py','.md','.json')]
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('art(hospitaller): inspect run mantle and preserve failed input gates\n\nPreserve exact raised-head motion, gear, colour, wind and old cloak.\nKeep alert unreviewed and input failures explicit, not release-cleared.\n\nAgent: Sol (ChatGPT Codex)\n')
    print('R24 OWNED EVIDENCE PREPARED',h,flush=True)


if __name__=='__main__':
    main()
