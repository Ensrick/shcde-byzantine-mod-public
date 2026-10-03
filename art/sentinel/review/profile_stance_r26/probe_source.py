import importlib.util,math,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('probe_r25',HERE.parent/'right_step_r25/package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk)
m=pk.m;m.c.a.r18.CANDIDATE=m.CANDIDATE;s=m.setup();s.rig.animation_data.action=bpy.data.actions[m.ACTION];path=m.Path(s)
f=pk.native(s,path.times[20]);p=f['pose'];d=(f['bow']@s.arrow_pass-f['nock']);d.z=0;d.normalize()
axes={'feet':p.head('foot_l')-p.head('foot_r'),'shoulders':p.head('upperarm_l')-p.head('upperarm_r'),'hips':p.head('thigh_l')-p.head('thigh_r')}
report={'source_sha256':m.c.shot.sha(m.CANDIDATE),'shot_direction':list(d),'feet':{side:list(p.head('foot_'+side)) for side in 'lr'},'axes':{}}
for name,v in axes.items():
 v.z=0;v.normalize();report['axes'][name]={'axis':list(v),'acute_angle_to_shot_deg':math.degrees(math.acos(min(1,abs(v.dot(d)))))}
(HERE/'source_stance.json').write_text(json.dumps(report,indent=2)+'\n');print('SOURCE STANCE',report,flush=True)
