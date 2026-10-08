"""Read actual R66 shot/idle adapters without modifying protected inputs."""
import importlib.util,json,sys,math
from pathlib import Path
import bpy
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=module('r73_actual_export',UNIT/'game_ready_r66/render.py')
root=Path(sys.argv[sys.argv.index('--')+1]);root.mkdir(parents=True,exist_ok=True)
rows={}
for block in (sys.argv[sys.argv.index('--')+2],):
    a=r.Approved(block)
    if a.shot:
        receipt=a.shot_receipt
        a.sen.rig.animation_data.action=a.action
        fs=[a.shot.native(a.sen,t) for t in (0,receipt['phase_times_s'][20],receipt['duration_s'])]
        rows[block]={'source':str(a.source),'sha256':a.source_sha,'duration':receipt['duration_s'],'times':receipt['phase_times_s'],
                     'frames':[{'basis':a.a.c.shot.plain(f['pose'].basis()),'frame':a.a.c.shot.plain({k:v for k,v in f.items() if k!='pose'})} for f in fs]}
    else:
        fs=[a.pose(p,False) for p in (0,15)]
        rows[block]={'source':str(a.source),'sha256':a.source_sha,'frames':[{'basis':a.a.c.shot.plain(f['pose'].basis()),'frame':a.a.c.shot.plain({k:v for k,v in f.items() if k!='pose'})} for f in fs]}
(root/('probe_'+block+'.json')).write_text(json.dumps(rows,indent=1)+'\n')
for key,row in rows.items():print('PROBE',key,row.get('duration'),row.get('times'),flush=True)
