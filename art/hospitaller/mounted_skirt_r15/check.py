"""Actual garment, leg and lance checks; source failures are retained as evidence."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit

source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2])
assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
fit.update()
bank=json.loads(scene['r12_bank']);body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
p,f,ids=fit.body_regions(body)
obstacles={name:fit.evaluated(bpy.data.objects[name]) for name in
           ['Mounted lance shaft',bank['shields']['heater'],bank['copies']['Hospitaller R11 | back cape'],
            bank['copies']['Hospitaller R11 | shoulder mantle']]}
cloth=ids['outer_skirt']|ids['mail_skirt']
rest_faces=[t for t in fit.evaluated(body)[1] if not set(t)&cloth]
contacts={}
locations={}


def measure(name,points,faces,other,other_faces):
    pairs=fit.crossings(points,faces,other,other_faces)
    contacts[name]=len(pairs)
    if pairs:
        centers=[sum((points[i] for i in faces[a]),Vector())/3 for a,b in pairs]
        locations[name]=dict(minimum_z=min(v.z for v in centers),maximum_z=max(v.z for v in centers),
                             sample=[list(v) for v in centers[:8]])


for a,b in (('outer_skirt','legs'),('mail_skirt','legs'),('outer_skirt','mail_skirt')):
    measure(a+'/'+b,p,f[a],p,f[b])
for region in ('outer_skirt','mail_skirt'):
    measure(region+'/other_body',p,f[region],p,rest_faces)
    for name,(q,g) in obstacles.items():
        measure(region+'/'+name,p,f[region],q,g)
q,g=obstacles['Mounted lance shaft']
contacts['legs/lance']=len(fit.crossings(p,f['legs'],q,g))
for region in ('Right_arm','Right_hand'):
    for name in ('Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape'):
        q,g=obstacles[bank['copies'][name]]
        contacts[region+'/'+name]=len(fit.crossings(p,f[region],q,g))
bounds={name:[[min(p[i][j] for i in ids[name]) for j in range(3)],
              [max(p[i][j] for i in ids[name]) for j in range(3)]] for name in ('outer_skirt','mail_skirt','legs')}
report=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),contacts=contacts,bounds=bounds,
            crossing_locations=locations,
            regions={n:dict(vertices=len(ids[n]),triangles=len(f[n])) for n in f},
            all_selected_crossings_zero=not any(contacts.values()),
            coverage='One reopened pose; segment/triangle crossings only, not containment, coplanar contact, complete drape or motion.')
out.write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
