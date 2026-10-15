"""Actual Python import-chain RED/GREEN; no Blender or geometry execution."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import os
import subprocess
import sys

OWN=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    assert not args.out.exists();args.out.mkdir(parents=True)
    code=r'''
from pathlib import Path
import ast,importlib.util,json,sys,types
own=Path(sys.argv[1]);mode=sys.argv[2];cloth=own.parent/'cloth'
sys.path.insert(0,str(cloth))
from case_common import c,PIPE,load
initial=c
if mode=='old':
    try:import run_saved_audit
    except ImportError as error:
        assert 'free_memory' in str(error)
        assert Path(sys.modules['dispatch'].__file__).resolve()==(cloth/'dispatch.py').resolve()
        assert sys.modules['contract'] is initial
        print(json.dumps(dict(status='EXPECTED_RED',failure=str(error),dispatch=sys.modules['dispatch'].__file__,contract_preserved=True)))
    else:raise AssertionError('Old import unexpectedly succeeded')
else:
    native=load('_r48_import_probe_native',own/'native_audit.py')
    core=native.install_core_dispatch()
    import run_saved_audit
    assert Path(run_saved_audit.__file__).resolve()==(PIPE/'run_saved_audit.py').resolve()
    assert run_saved_audit.free_memory is core.free_memory
    assert core.c is run_saved_audit.c is sys.modules['contract'] is initial
    host=load('_r48_import_probe_host',own/'run_audit.py')
    sources=host.bound_sources(c.sha(own/'run_audit.py'))
    assert sources[str((own/'native_audit.py').resolve())]==c.sha(own/'native_audit.py')
    assert sources[str((PIPE/'dispatch.py').resolve())]==c.sha(PIPE/'dispatch.py')
    # Execute the actual frozen greeting adapter's source-generation function,
    # replacing only module loading/main calls with explicit stand-ins.
    original=cloth/'audit_dispatch.py';tree=ast.parse(original.read_text())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
    captured={}
    def capture(name,path,text=None):
        if text is not None:captured['source']=text
        return types.SimpleNamespace(main=lambda:0)
    scope=dict(c=c,OWN=cloth,PIPE=PIPE,load=capture)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(original),'exec'),scope)
    assert scope['main']()==0
    recipe,new=host.adapted_source()
    restored=new.replace("    own_sha.update(_r48_sources)\n",'').replace('str(_r48_bootstrap)',"str(OWN / 'native_bootstrap.py')")
    assert restored==captured['source']
    # Resource and output-schema code is exactly the previously frozen adapter.
    assert "'entry_gib': 6." in new and "'stable_seconds': 15." in new and "'gate_seconds': 300." in new
    assert "'reserve_gib': 2." in new and "'wall_seconds': 1500." in new
    assert "fresh>=6. and time.monotonic()-gate_start<300" in new
    bootstrap=load('_r48_import_probe_original_bootstrap',cloth/'native_bootstrap.py')
    path,text=bootstrap.stage_recipe('saved_audit')
    assert path==PIPE/'audit_saved.py' and 'time.monotonic()-started<1200' in text
    refused=[]
    try:host.bound_sources('0'*64)
    except (AssertionError,ValueError):refused.append('wrong host recipe hash')
    else:raise AssertionError('Changed host authority accepted')
    sys.modules['contract']=object()
    try:native.install_core_dispatch()
    except (AssertionError,ValueError):refused.append('wrong cached contract')
    else:raise AssertionError('Changed contract identity accepted')
    sys.modules['contract']=initial
    native.load=lambda *a,**k:types.SimpleNamespace(__file__=str(cloth/'dispatch.py'),c=initial)
    try:native.install_core_dispatch()
    except (AssertionError,ValueError):refused.append('wrong dispatch module')
    else:raise AssertionError('Wrong dispatch module accepted')
    print(json.dumps(dict(status='GREEN_IMPORT_ONLY',actual_core_module=run_saved_audit.__file__,dispatch=core.__file__,contract_preserved=True,host_restores_exact_frozen_adapter=True,source_bindings=len(sources),negative_refusals=refused,blender_launched=False,geometry_audited=False)))
'''
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    records={}
    for mode in ('old','new'):
        result=subprocess.run([sys.executable,'-B','-c',code,str(OWN),mode],capture_output=True,text=True,timeout=20,env=env,
            creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        (args.out/(mode+'.stdout.log')).write_text(result.stdout)
        (args.out/(mode+'.stderr.log')).write_text(result.stderr)
        assert result.returncode==0,(mode,result.returncode,result.stderr)
        records[mode]=json.loads(result.stdout.strip().splitlines()[-1])
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    proof=dict(schema='lord_r48_saved_audit_import_regression/1',status='PASS_ACTUAL_IMPORT_ONLY',observations=records,
        files={n:sha(OWN/n) for n in ('run_audit.py','native_audit.py','test_import_chain.py')},
        scope='Actual original case_common, cached greeting contract, core run_saved_audit and core dispatch imports; original V8 host source exact after removing two R48 additions. No Blender child, model, geometry, saved-audit or resource completion claimed.')
    path=args.out/'REGRESSION.json';path.write_text(json.dumps(proof,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(path=str(path),sha256=sha(path),old=records['old']['status'],new=records['new']['status'])))


if __name__=='__main__':main()
