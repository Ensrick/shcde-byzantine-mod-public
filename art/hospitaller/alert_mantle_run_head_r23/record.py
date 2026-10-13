"""Bind selected native evidence and prepare exact owned ledger rows only."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from compose import sha

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'foot_walk_r18'))
from prepare_record import read,write

CLAIM='2026-10-11 Sol CLAIM Hospitaller R23 alert mantle and sprint head: own art/hospitaller/alert_mantle_run_head_r23 and exact X-ORDERS-03/checklist rows. Preserve R21/R22 scenes/media and current other motion, equipment, colour, wind and cloth. Reproduce late alert mantle/shoulder/shield crossings on actual surfaces; correct native mantle collision only in a separate saved candidate, retain cloak. Raise sprint head slightly with other channels/frozen cloth protected. Full same-rate native-material multi-angle previews and baseline/candidate tests required; no runtime/install/game/desktop.'


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--alert',required=True)
    p.add_argument('--notes',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    old=read(HERE.parent/'foot_carry_mantle_r21/manifest.json')
    for action in old['actions'].values():
        assert sha(REPO/action['candidate']['path'])==action['candidate']['sha256']
        assert all(sha(REPO/x['published'])==x['sha256'] for x in action['previews'])
    r22=read(HERE.parent/'alert_closeup_r22/manifest.json')
    assert all(sha(REPO/x['path'])==x['sha256'] for x in r22['previews'])
    notes=read(a.notes)
    sources=dict(sprint=a.root/'run_a',alert=a.root/a.alert)
    media=dict(sprint=[a.root/'run_media_a'],alert=[a.root/('alert_media_'+a.alert.split('_')[-1]),a.root/('alert_close_media_'+a.alert.split('_')[-1])])
    actions={}
    opened=[]
    for mode,folder in sources.items():
        bake=read(folder/'bake.json')
        audit=read(folder/'audit.json')
        h=sha(folder/'inspection_frozen.blend')
        assert h==bake['candidate_sha256']==audit['candidate_sha256']==notes[mode]['candidate_sha256']
        assert audit['scope_drift_passed'] and not audit['final_live_physics']
        assert bake['preservation']['original_asset_drift']==[]
        if mode=='alert':
            settings=read(folder/'settings.json')
            assert settings['source_sha256']==h and settings['pass_scoped_settings']
            assert audit['target_clear'] and audit['native_raw_key_equality'] and audit['maximum_native_clock_error']==0
            if bake['mantle_correction'].get('closed_collision_inputs'):
                inputs=read(folder/'input_audit.json')
                assert inputs['source_sha256']==h and inputs['closed_outward'] and inputs['coverage_passed']
            if bake.get('native_warmup'):
                assert bake['native_warmup']['pass_exact_source_repeat']
                assert read(folder/'warmup_check.json')==bake['native_warmup']
                assert inputs['settling_input_repeat']
                assert max(x['maximum_repeat_track_error'] for x in inputs['settling_input_repeat'])<2e-6
                assert bake['captured_native_cache_frames']==[1+bake['native_warmup']['pre_roll_frames'],bake['end']+bake['native_warmup']['pre_roll_frames']]
            job=read(a.root/(a.alert+'_job')/'completed.json')
            assert job['exit_code']==0 and job['state']=='SUCCEEDED'
        published=[]
        receipts=[folder/'bake.json',folder/'audit.json']
        if mode=='alert':
            receipts += [folder/'settings.json',folder/'probe.json',folder/'native_cloth.npz']
            if (folder/'input_audit.json').exists():
                receipts += [folder/'input_audit.json']
            receipts += [x for x in (folder/'warmup_check.json',folder/'settings_native.json') if x.exists()]
            receipts += [a.root/(a.alert+'_job')/name for name in ('completed.json','producer.log')]
            suffix=a.alert.split('_')[-1]
            for name in (a.alert+'_audit_job',a.alert+'_input_job','alert_close_'+suffix+'_job','alert_render_'+suffix+'_job'):
                completed=read(a.root/name/'completed.json')
                assert completed['exit_code']==0 and completed['state']=='SUCCEEDED'
                receipts += [a.root/name/file for file in ('completed.json','producer.log')]
        for directory in media[mode]:
            composition=read(directory/'composition.json')
            verified=read(directory/'published.json')
            assert composition['candidate_sha256']==verified['candidate_sha256']==h
            assert len(composition['frames'])==len(verified['samples'])
            assert all(sha(x['path'])==x['sha256'] for x in verified['published'])
            published += verified['published']
            receipts += [directory/'composition.json',directory/'video.json',directory/'published.json']
            sheets=sorted(directory.glob('decoded_chronology_*.jpg'))
            opened += [str(x.resolve()) for x in sheets]
        actions[mode]=dict(candidate=dict(path=str(folder/'inspection_frozen.blend'),sha256=h),
            baseline=dict(path=bake['baseline'],sha256=bake['baseline_sha256']),action=bake['action'],range=[121,241],fps=30,
            correction=bake.get('mantle_correction',dict(head_raise_degrees=bake.get('head_raise_degrees'))),
            checks={k:v for k,v in audit.items() if k!='full_integer_and_half_frame_rows'},
            half_frame_samples=len(audit['full_integer_and_half_frame_rows']),
            original_assets=bake['preservation'],previews=published,
            receipts=[dict(path=str(x),sha256=sha(x)) for x in receipts],author_status='PROPOSED; pending author review')
    actual_opened=[str(Path(x['path']).resolve()) for mode in ('sprint','alert') for x in notes[mode]['opened_evidence']]
    assert set(actual_opened)==set(opened)
    assert all(x['opened'] and sha(x['path'])==x['sha256'] for mode in ('sprint','alert') for x in notes[mode]['opened_evidence'])
    write(HERE/'review_notes.json',notes)
    failures=[]
    reasons = dict(alert_a='Nested effector settings/collection not copied',
        alert_b='Expanded padding displaced/folded panels and increased contacts',
        alert_c='Original padding with increased collision iterations still folds through the body',
        alert_d='Normal recovery and stage reconstruction still leave shoulder/shield crossings and visible folding',
        alert_e='Overlapping .12-weight body selections exceed unchanged initial-fit displacement guard; no bake or candidate produced',
        alert_f='Closed input source tracking/coverage passes but native loose shoulder/shield contacts and visible clipping remain',
        alert_g='Corrected bounded seed/unscaled shield still fail; inherited 456-vertex exclusion continues to suppress loose shoulder collisions',
        alert_h='Pre-bake guard mistook collar-only137 for actual150 collar/front hard pins; stopped before producing a candidate',
        alert_i='Corrected exclusion with actual open body still fails: shoulder232 at121/214 at241; shield29 at211',
        alert_j='Corrected mask and closed body clear sampled right shoulder, but shield28/30/56 at121/211/241 remains; actual front/right end renders inspected',
        alert_k='Producer disappeared with exit status unknown before final frozen scene/recipe; raw samples unverified and not consumed',
        alert_l='Completed repeat of K clears sampled151..241 shoulder/shield, but introduces46 shield contacts at121 versus baseline0; not a full-action pass')
    for label, reason in reasons.items():
        folder=a.root/label
        paths=[folder/name for name in ('bake.json','settings.json','probe.json','audit.json','contact_detail.json','seed_failed.json','input_audit.json','failed.json') if (folder/name).exists()]
        failures.append(dict(trial=label,selected=False,reason=reason,
            receipts=[dict(path=str(x),sha256=sha(x)) for x in paths]))
    additional_paths=[a.root/'alert_baseline_mask_detail.json',
        a.root/'Crusader_Sword_Shield_Alert_R23_Before_After.json']
    write(HERE/'manifest.json',dict(date='2026-10-12',issue='X-ORDERS-03',state='PROPOSED; selected scoped correction previews, author pending',
        request=read(HERE/'review_request.json'),actions=actions,failed_trials=failures,
        unchanged_source_and_older_media_hashes_verified=True,visual_review=notes,
        source_code={x.name:sha(x) for x in HERE.glob('*.py')},
        additional_receipts=[dict(path=str(x),sha256=sha(x)) for x in additional_paths if x.exists()],
        limitations=['Self-review and bounded target contacts are not global cloth clearance or author acceptance.',
            'Original collar/helmet and other cloth contact debt, periodic seams, attack joins, other combinations and full action bank remain open.',
            'No sprite export, runtime, install, game launch or desktop control.']))
    board=json.loads(subprocess.check_output(['git','-C',str(REPO),'show','HEAD:PROJECT_WORK_ITEMS.json']))
    item=next(i for parent in board['deliverables'] if parent['id']=='X-ORDERS' for i in parent['items'] if i['id']=='X-ORDERS-03')
    assert item['status']=='open'
    old_evidence=item['evidence']
    extra=(' R23 PROPOSED2026-10-12: scoped alert mantle contact correction and sprint head raise; original body/gear, native RGB, frozen cloak, sprint mantle and isolated headwind protected. '
        'Complete six-angle ON/OFF previews plus full24fps alert close-up in Downloads; native raw/clock, half-frame drift and decoded transport checks, chronology self-review. '
        'Failed trials retained; art/hospitaller/alert_mantle_run_head_r23/manifest.json. Author verdict, other contact/seam debt and full bank/export/game remain pending; no runtime/install/desktop.')
    rows=[dict(path='PROJECT_WORK_ITEMS.json',text='',replace=[[json.dumps(old_evidence,ensure_ascii=False)[1:-1],json.dumps(old_evidence+extra,ensure_ascii=False)[1:-1]]]),
        dict(path='ISSUES.md',text='',replace=[[old_evidence,old_evidence+extra]]),
        dict(path='WORK_LOG.md',text='',replace=[[CLAIM,'~~'+CLAIM+'~~']]),
        dict(path='WORK_LOG.md',after=None,text='2026-10-12 Sol R23 RESULT: scoped alert mantle contact correction and sprint Head-only raise PROPOSED; native full-duration six-angle ON/OFF and alert close-up reviews in Downloads. Preserved body/gear, cloak, sprint mantle, native colours and headwind. Native samples/clock, protected half-frame drift and complete video decode checked; failed trials retained. Author verdict and wider bank/contact/seam/export/game work remain open. No runtime/install/game/desktop; art/hospitaller/alert_mantle_run_head_r23/manifest.json; claim released.'),
        dict(path='art/hospitaller/ON_FOOT_SWORD_SHIELD_CHECKLIST.md',text='',replace=[
            ['| Combat-ready idle | R20 carry REJECTED; R21 carry/fastening preserved but author reports flicker; R22 unchanged-motion front/right close-up INSPECTION, alert_closeup_r22/manifest.json; R17 historical entry/cut preserved | Visible mantle/shield and shoulder overlaps; exact flicker cause; cloth contacts/periodic seam; entry/exit and attack joins; author verdict |',
             '| Combat-ready idle | R23 scoped mantle contact correction PROPOSED; R21 body/gear/wind/cloak retained, complete native close-up and six-angle ON/OFF; alert_mantle_run_head_r23/manifest.json; R17 historical entry/cut preserved | Author verdict; other cloth contacts/periodic seam; entry/exit and attack joins |'],
            ['| Run/sprint | R20 carry/fastening REJECTED; R21 retained Sprint_Loop, sword-side carry and paired mantle fastening; author reports head tilted too far down, R22 inspection record preserves unchanged source | Head-angle correction and author verdict; cloth contacts/periodic seam; runtime travel and joins |',
             '| Run/sprint | R23 Head-only small raise PROPOSED; R21 Sprint_Loop, other bone channels, gear and both frozen garments unchanged; complete six-angle ON/OFF; alert_mantle_run_head_r23/manifest.json | Author verdict; cloth contacts/periodic seam; runtime travel and joins |']])]
    whole=[str(x.relative_to(REPO)).replace('\\','/') for x in HERE.iterdir() if x.suffix in ('.py','.md','.json')]
    write(a.out/'spec.json',dict(whole=whole,rows=rows))
    (a.out/'message.txt').write_text('art(hospitaller): correct scoped alert mantle and sprint head\n\nRetain original other motion, appearance, wind and frozen cloak.\nAuthor review pending; no export or runtime deployment.\n\nAgent: Sol (ChatGPT Codex)\n')
    print('R23 OWNED RECORD PREPARED',len(whole),flush=True)


if __name__=='__main__':
    main()
