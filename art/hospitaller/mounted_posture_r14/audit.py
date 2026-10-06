"""Fresh-open static surface intersections and native attachment evidence."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit

source,out=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:][:2]]
assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=str(source))
scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
fit.update()
bank=json.loads(scene['r12_bank'])
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
points,regions,ids=fit.body_regions(body)
trees={n:fit.tree(points,f) for n,f in regions.items()}
contacts={}
for key in ('Hospitaller R11 | shoulder mantle','Hospitaller R11 | back cape'):
    name=bank['copies'][key];p,f=fit.evaluated(bpy.data.objects[name]);tr=fit.tree(p,f)
    contacts[name]={region:len(fit.crossings(p,f,points,regions[region])) for region in regions}
p,f=fit.evaluated(bpy.data.objects[bank['shields']['heater']]);tr=fit.tree(p,f)
contacts['heater']={region:len(fit.crossings(p,f,points,regions[region])) for region in regions}
full_points,full_faces=fit.evaluated(body)
contacts['heater']['whole_rider_body']=len(fit.crossings(p,f,full_points,full_faces))
for prop in (bank['helmet'],'Mounted lance shaft'):
    q,g=fit.evaluated(bpy.data.objects[prop])
    contacts['heater'][prop]=len(fit.crossings(p,f,q,g))
for role in ('shoulder mantle','back cape'):
    name=bank['copies']['Hospitaller R11 | '+role]
    q,g=fit.evaluated(bpy.data.objects[name])
    contacts['heater'][role]=len(fit.crossings(p,f,q,g))
for pair in (('outer_skirt','legs'),('outer_skirt','mail_skirt'),('mail_skirt','legs')):
    a,b=pair;pairs=fit.crossings(points,regions[a],points,regions[b])
    centers=[sum((points[i] for i in regions[a][j]),Vector())/3 for j,k in pairs]
    contacts[a+'/'+b]=dict(triangle_pairs=len(pairs),centers=[list(p) for p in centers[:40]])
rig=bpy.data.objects['Templar']
bones={}
for b in rig.pose.bones:
    if any(term in b.name for term in ('Arm','Hand','Leg','Foot','Spine','Hips')) and 'Hand' not in b.name or b.name.endswith('Hand'):
        bones[b.name]=dict(head=list(fit.position(rig,b)),tail=list(fit.position(rig,b,True)),
                          scale=list(b.scale),rotation=list(b.rotation_quaternion))
result=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            coverage='Static BVH candidates plus segment/triangle narrow phase; not coplanar contact, containment, moving cloth, gait or full grip certification',
            regions={n:dict(vertices=len(ids[n]),triangles=len(f)) for n,f in regions.items()},contacts=contacts,bones=bones)
out.write_text(json.dumps(result,indent=2))
print(json.dumps(dict(contacts={n:({k:v for k,v in d.items() if k!='centers'}) for n,d in contacts.items()},regions=result['regions'])),flush=True)
