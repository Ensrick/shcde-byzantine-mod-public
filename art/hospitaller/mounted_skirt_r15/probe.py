"""Measure actual seated legs, garment profile and lance before a local edit."""
import json
from pathlib import Path
import sys
import bpy
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
bpy.ops.wm.open_mainfile(filepath=str(source))
for obj in bpy.context.scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
fit.update()
bank=json.loads(bpy.context.scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
p,f,ids=fit.body_regions(body)
lance,lance_faces=fit.evaluated(bpy.data.objects['Mounted lance shaft'])
report={}
for region in ('legs','mail_skirt','outer_skirt'):
    points=[p[i] for i in ids[region]]
    report[region]=dict(vertices=len(points),triangles=len(f[region]),
        bounds=[[min(v[j] for v in points) for j in range(3)],
                [max(v[j] for v in points) for j in range(3)]],
        lance_crossings=len(fit.crossings(p,f[region],lance,lance_faces)))
    if region=='legs':
        report[region]['slices']=[dict(z=z,points=[list(v) for v in points if abs(v.z-z)<.055])
                                 for z in (1.0,1.1,1.2,1.3,1.4,1.5)]
report['lance']=dict(points=[list(v) for v in lance],triangles=len(lance_faces))
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2))
print(json.dumps({k:{j:v for j,v in entry.items() if j not in ('slices','points')} for k,entry in report.items()}))
