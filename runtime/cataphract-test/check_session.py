"""Read-only capability gate. Readiness and assigned pixels are separate facts."""
from pathlib import Path
import argparse,hashlib,json,re,sys
def assess(text,require,actions,expected_version='0.1.0'):
    if expected_version not in ('0.1.0','0.1.1'):raise ValueError('Unsupported Cataphract first-test runtime version')
    needed={'loaded':f'[CAT_TEST] loaded version={expected_version} dependency-contract=accepted','route':'[CAT_TEST] art-route-ready','registry':'[BZSTAT] writer-registry writer=CataphractTest','profile':'[BZSTAT] profile writer=CataphractTest'}
    if require=='load':needed={k:v for k,v in needed.items() if k=='loaded'}
    missing=[name for name,token in needed.items() if token not in text]
    errors=[line for line in text.splitlines() if '[CAT_TEST]' in line and any(x in line for x in ['startup refused','presentation disabled','restoration failed','cleanup retained'])]
    sight={int(g):(int(u),bank) for u,g,bank in re.findall(r'first-sight writer=CataphractTest unit=(\d+) global=(\d+) owner=\d+ bank=(\w+)',text)}
    readback={int(g):bank for g,bank in re.findall(r'readback writer=CataphractTest unit=\d+ global=(\d+) bank=(\w+)',text)}
    observed={int(g) for g in re.findall(r'observed-outcome writer=CataphractTest global=(\d+) observation=post-camera-assignment match=True',text)}
    lost=re.findall(r'observed-outcome writer=CataphractTest global=(\d+).*?match=False',text)
    phases=set(re.findall(r'\[CAT_TEST\] first-action=(\w+)',text))
    if require=='placements':
        for weapon in ['mace','lance']:
            if not any(g in observed and g in readback and bank.startswith(weapon+'_') and readback[g].startswith(weapon+'_') for g,(_,bank) in sight.items()):missing.append(weapon+' actual tagged post-camera assignment')
    missing+=['action '+x for x in actions if x not in phases]
    if lost:errors.append('Post-camera assignment mismatch globals='+','.join(lost))
    return {'passed':not missing and not errors,'require':require,'expected_version':expected_version,'missing':missing,'errors':errors,'first_sight_globals':sorted(sight),'post_camera_globals':sorted(observed),'action_coverage':sorted(phases),'author_pixel_appearance_and_feel':'pending; not established by this gate','limits':'Offscreen/unsampled units and actions absent from this exact session remain unknown; batch/nosound does not establish interactive audio/input.'}
def tests():
    base='\n'.join(['[CAT_TEST] loaded version=0.1.0 dependency-contract=accepted','[CAT_TEST] art-route-ready','[BZSTAT] writer-registry writer=CataphractTest','[BZSTAT] profile writer=CataphractTest'])
    assert assess(base,'startup',[])['passed'];assert not assess(base,'placements',[])['passed'];assert assess(needed_load:='[CAT_TEST] loaded version=0.1.0 dependency-contract=accepted','load',[])['passed'];assert not assess(needed_load,'startup',[])['passed']
    full=base
    for g,w in [(101,'mace'),(102,'lance')]:full+=f'\n[BZSTAT] first-sight writer=CataphractTest unit={g} global={g} owner=1 bank={w}_rest\n[BZSTAT] readback writer=CataphractTest unit={g} global={g} bank={w}_rest\n[BZSTAT] observed-outcome writer=CataphractTest global={g} observation=post-camera-assignment match=True'
    assert assess(full,'placements',[])['passed'];assert not assess(full.replace('global=102 observation','global=999 observation'),'placements',[])['passed']
    assert not assess(full+'\n[CAT_TEST] presentation disabled; fixture','startup',[])['passed']
    assert not assess(full,'placements',['lance_death'])['passed']
    newer=base.replace('version=0.1.0','version=0.1.1')
    assert assess(newer,'startup',[],'0.1.1')['passed'];assert not assess(newer,'startup',[])['passed'];assert not assess(base,'startup',[],'0.1.1')['passed']
    assert assess(full.replace('version=0.1.0','version=0.1.1'),'placements',[],'0.1.1')['passed'];assert not assess(newer,'placements',[],'0.1.1')['passed']
    try:assess(newer,'load',[],'0.2.0')
    except ValueError:pass
    else:raise AssertionError('Unsupported version was accepted')
    print('PASS14 capability-gate scenarios; synthetic logs only, no game acceptance.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--log');p.add_argument('--dll');p.add_argument('--expected-dll-sha256');p.add_argument('--expected-version',choices=['0.1.0','0.1.1'],default='0.1.0');p.add_argument('--require',choices=['load','startup','placements'],default='placements');p.add_argument('--require-action',action='append',default=[]);p.add_argument('--out');p.add_argument('--self-test',action='store_true');a=p.parse_args()
    if a.self_test:tests();sys.exit(0)
    assert a.log and a.dll and a.expected_dll_sha256 and a.out
    raw=Path(a.log).read_bytes();dll=hashlib.sha256(Path(a.dll).read_bytes()).hexdigest();report=assess(raw.decode('utf8',errors='replace'),a.require,a.require_action,a.expected_version)
    report.update(log_sha256=hashlib.sha256(raw).hexdigest(),dll_sha256=dll,expected_dll_sha256=a.expected_dll_sha256)
    if dll!=a.expected_dll_sha256.lower():report['passed']=False;report['errors'].append('Actual candidate DLL hash differs')
    Path(a.out).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(json.dumps(report,indent=2));sys.exit(0 if report['passed'] else 2)
