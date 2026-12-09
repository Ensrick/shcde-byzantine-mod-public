"""Freeze small truthful diagnostic evidence, without copying assets or builds."""
import hashlib
import json
from pathlib import Path

O=Path(__file__).resolve().parent
R=O.parents[3]
W=O/'_work'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    specs=[('epoch_save',22),('bad_bridge_save',5),('variant_pools',104),
           ('current_metadata_routes',25882),('lifecycle64_epoch',93)]
    checks=[]
    for name,count in specs:
        p=W/(name+'.txt');text=p.read_text(encoding='utf8').strip()
        assert text.startswith('PASS '+str(count)+' '),(name,text)
        checks.append(dict(name=name,assertions=count,result=text,log_sha256=sha(p)))
    build=W/'environment_checked_build.txt'
    assert 'Build succeeded.' in build.read_text() and '0 Error(s)' in build.read_text()
    env=json.loads((W/'environment_checked_build.environment.json').read_bytes())
    assert env['unchanged'] and env['before']==env['after']
    dependency=json.loads((W/'dependency-currency.json').read_text(encoding='utf-8-sig'))
    assert dependency['state']=='OUTDATED' and not dependency['passed']
    red=W/'early_save_actual_red.txt'
    assert 'FAIL appearance handler exists before sprites or shaders are ready' in red.read_text()
    source_files=['runtime/border-rider-actions/src/'+n+'.cs' for n in ('Plugin','VariantRuntime','ArtBank')]
    source_files+=['runtime/border-rider-actions/checks/'+n+'.cs' for n in ('EarlyAppearanceChecks','LifecycleChecks','Program')]
    source_files+=['runtime/border-rider-actions/checks/Shim/Boundary.cs']
    result=dict(schema='border-rider-r170-source-verification/1',assertions=sum(c['assertions'] for c in checks),
                suites=checks,build=dict(result='PASS warnings-as-errors diagnostic net9 fixture build; not a promoted net481 game build',sha256=sha(build)),
                original_behavioral_red=dict(reason='appearance handler absent before graphics ready',log_sha256=sha(red)),
                environment=env,dependency_currency=dependency,
                production_and_test_sources=[dict(path=p,sha256=sha(R/p)) for p in source_files],
                independent_review='User-authorized mounted_native_review: no remaining must-fix source regression after reload epoch correction; no workload launched.',
                rendered=False,game_writes=False,dependencies_changed=False,
                actual_game_launch=False,complete_variants=False,ready_for_author_game_test=False)
    dest=O/'evidence';dest.mkdir(exist_ok=True)
    (dest/'verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('Frozen',result['assertions'],'assertions; source/fixture evidence only; no installed candidate.')

if __name__=='__main__':
    main()
