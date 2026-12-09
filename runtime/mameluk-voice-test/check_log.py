"""Require observed candidate routing/clip readback, never just an Awake line."""
import argparse,json,re
from pathlib import Path

def check(text,probe,paid=False,paid_batch=False):
    required=['[MMVOX] bank=verified clips=20','[MMVOX] bridge=bound managed_postfix=true',
              'key=Mameluk fields=saved_identity_only','key=Mameluk carrier=74']
    if probe:
        required+=['[MMVOX_TEST] COMPLETE PASS native_units=2 native_slots=19 unity_clips=20 stock_voice_replacements=0',
                   'PASS native exact identity isolated from ordinary Horse Archer','PASS clicked ordinary unit overrides selected custom',
                   'PASS selected ordinary fallback native','PASS production save codec restores exact identity only']
    missing=[s for s in required if s not in text]
    errors=[s for s in text.splitlines() if ('[MMVOX]' in s and 'state=faulted' in s) or '[MMVOX_TEST] FAIL' in s
            or ('plugin=MamelukVoiceTest' in s and 'kind=fault' in s)]
    if paid or paid_batch:
        if '[MMVOX] tent=attached slots=8 ' not in text: missing.append('eight real tent controls attached')
        if '[MMVOX_PAID_TEST] FAIL' in text: errors.append('native paid tent probe failed')
        reservations = re.findall(r'key=Mameluk source=paid_tent slot=(\d+) global=(\d+) building=\d+/\d+ gold_paid=(\d+) readback=True', text)
        if not reservations:
            missing.append('native paid reservation and exact identity readback')
        else:
            if not any(f'key=Mameluk speech=paid_recruit global={gid}' in text for _, gid, _ in reservations):
                missing.append('paid recruit voice for the exact reserved unit')
            if 'clip=decoded name=MamelukRider_Recruit1.wav' not in text:
                missing.append('actual recruitment clip PCM load')
            if paid and not any(re.search(rf'key=Mameluk global={gid} slot={slot} action=\S+ phase=\d+ facing=[0-7] assigned=True', text)
                       for slot, gid, _ in reservations):
                missing.append('private sprite assignment for the paid unit')
            if paid and not any(re.search(rf'key=Mameluk global={gid} slot={slot} action=\S+ camera_assignment=true renderer_visible=true', text)
                       for slot, gid, _ in reservations):
                missing.append('paid unit assignment persisted through rendering')
            if not any(f'[MMVOX] route=custom slot={slot} global={gid} ' in text for slot, gid, _ in reservations):
                missing.append('native order/selection resolved to the paid unit voice')
            if paid_batch and not any(re.search(rf'\[MMVOX_PAID_TEST\] PASS building=\d+/\d+ unit={slot}/{gid} gold={gold} recruitment_clip=true selection_route=true', text)
                                      for slot, gid, gold in reservations):
                missing.append('batch fixture matched the paid tent origin and exact voice identity')
    if probe:
        for suffix in ['S1','S2','S3','S4','S5','S6','M1','M2','M3','M4','M5','ATKA1','ATKH1','ATKM1','ATKM2','ATKM3','ATKM4','Disband1','Moat1']:
            for route in ['custom route','stock native fallback']:
                s='PASS hooked '+route+' Ahorse_'+suffix+'.wav'
                if s not in text:missing.append(s)
        if len(re.findall(r'PASS Unity decoded PCM exact MamelukRider_',text))!=20:missing.append('all20 Unity PCM readbacks')
    if paid:
        scope = 'gameplay paid reservation, sprite and speech routing'
    elif paid_batch:
        scope = 'batch paid reservation and voice routing'
    else:
        scope = 'batch native placement/managed bridge/Unity PCM' if probe else 'startup/bridge only'
    return {'passed':not missing and not errors,'scope':scope,
            'missing':missing,'errors':errors,'audiblePlayback':'author QA pending'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('log')
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--probe',action='store_true');mode.add_argument('--paid',action='store_true');mode.add_argument('--paid-batch',action='store_true')
    a=p.parse_args()
    result=check(Path(a.log).read_text(encoding='utf8',errors='replace'),a.probe,a.paid,a.paid_batch)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
