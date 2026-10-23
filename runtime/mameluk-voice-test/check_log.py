"""Require observed candidate routing/clip readback, never just an Awake line."""
import argparse,json,re
from pathlib import Path

def check(text,probe):
    required=['[MMVOX] bank=verified clips=20','[MMVOX] bridge=bound managed_postfix=true',
              'key=Mameluk fields=saved_identity_only','key=Mameluk carrier=74']
    if probe:
        required+=['[MMVOX_TEST] COMPLETE PASS native_units=2 native_slots=19 unity_clips=20 stock_voice_replacements=0',
                   'PASS native exact identity isolated from ordinary Horse Archer','PASS clicked ordinary unit overrides selected custom',
                   'PASS selected ordinary fallback native','PASS production save codec restores exact identity only']
    missing=[s for s in required if s not in text]
    errors=[s for s in text.splitlines() if ('[MMVOX]' in s and 'state=faulted' in s) or '[MMVOX_TEST] FAIL' in s]
    if probe:
        for suffix in ['S1','S2','S3','S4','S5','S6','M1','M2','M3','M4','M5','ATKA1','ATKH1','ATKM1','ATKM2','ATKM3','ATKM4','Disband1','Moat1']:
            for route in ['custom route','stock native fallback']:
                s='PASS hooked '+route+' Ahorse_'+suffix+'.wav'
                if s not in text:missing.append(s)
        if len(re.findall(r'PASS Unity decoded PCM exact MamelukRider_',text))!=20:missing.append('all20 Unity PCM readbacks')
    return {'passed':not missing and not errors,'scope':'batch native placement/managed bridge/Unity PCM' if probe else 'startup/bridge only',
            'missing':missing,'errors':errors,'audiblePlayback':'author QA pending'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('log');p.add_argument('--probe',action='store_true');a=p.parse_args()
    result=check(Path(a.log).read_text(encoding='utf8',errors='replace'),a.probe);print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
