import runpy,json,sys,traceback
from pathlib import Path
HERE=Path(__file__).absolute().parent;OUT=HERE.parents[3]/'art/varangian/review/sword_disease_r1';status={'state':'running','completed':[]}
try:
    stages=[('check.py',['held','probe']),('sword_physics.py',[]),('check.py',[]),('cloth.py',[]),('check.py',['probe']),('asset_checks.py',[]),('render.py',[])]
    if 'resume' in sys.argv:stages=stages[2:]
    for name,args in stages:
        status['active']=name+' '+' '.join(args);(OUT/'pipeline_status.json').write_text(json.dumps(status,indent=2));sys.argv=[str(HERE/name),*args]
        runpy.run_path(str(HERE/name),run_name='__main__');status['completed'].append(status['active'])
        if name=='check.py':(OUT/('held_body_checks.json' if 'held' in args else ('released_body_checks.json' if not (OUT/'Varangian_Sword_Disease_R1.blend').exists() else 'final_body_checks.json'))).write_bytes((OUT/'saved_checks.json').read_bytes())
    status.update(state='complete',active=None)
except BaseException as e:status.update(state='failed',error=str(e),traceback=traceback.format_exc());raise
finally:(OUT/'pipeline_status.json').write_text(json.dumps(status,indent=2))
