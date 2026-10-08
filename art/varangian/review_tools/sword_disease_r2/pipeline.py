import runpy,json,sys,traceback
from pathlib import Path
H=Path(__file__).absolute().parent;O=H.parents[3]/'art/varangian/review/sword_disease_r2';status={'state':'running','completed':[]}
stages=[('coupled_sword.py',[]),('onset_check.py',[]),('check.py',[]),('cloth.py',[]),('check.py',['probe']),('asset_checks.py',[]),('render.py',[])]
try:
    for name,args in stages:
        status['active']=name+' '+' '.join(args);(O/'pipeline_status.json').write_text(json.dumps(status,indent=2));sys.argv=[str(H/name),*args];runpy.run_path(str(H/name),run_name='__main__');status['completed'].append(status['active'])
        if name=='check.py':(O/('released_body_checks.json' if not args else 'final_body_checks.json')).write_bytes((O/'saved_checks.json').read_bytes())
    status.update(state='complete',active=None)
except BaseException as e:status.update(state='failed',error=str(e),traceback=traceback.format_exc());raise
finally:(O/'pipeline_status.json').write_text(json.dumps(status,indent=2))
