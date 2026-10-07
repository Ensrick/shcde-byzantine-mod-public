"""Inventory actual shield parts, print coordinates and protected arm landmarks."""
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mounted_posture_r14'));sys.path.insert(1,str(here.parent/'cosmetics_r12'))
import fit
import gear
import selection
source,out=map(Path,sys.argv[sys.argv.index('--')+1:][:2]);assert not out.exists()
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
for obj in scene.objects:
    obj.hide_viewport=False;obj.hide_set(False)
selection.select(scene,'hospitaller','white_on_team','heater','gold',True)
bank=json.loads(scene['r12_bank']);rig=bpy.data.objects['Templar']
result=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),shields={})
for shape,name in bank['shields'].items():
    obj=bpy.data.objects[name];points,faces=fit.evaluated(obj);parts=[]
    for ids in gear.components(obj.data):
        selected=set(ids);polys=[p for p in obj.data.polygons if set(p.vertices)<=selected]
        co=[obj.data.vertices[i].co for i in ids]
        parts.append(dict(vertices=len(ids),minimum_index=min(ids),ids=ids,
                          bounds=[[min(p[j] for p in co) for j in range(3)],[max(p[j] for p in co) for j in range(3)]],
                          materials={str(slot):sum(p.material_index==slot for p in polys) for slot in {p.material_index for p in polys}}))
    result['shields'][shape]=dict(name=name,vertices=len(obj.data.vertices),faces=len(obj.data.polygons),
        parent=obj.parent.name if obj.parent else None,parent_type=obj.parent_type,parent_bone=obj.parent_bone,
        matrix_world=[list(r) for r in obj.matrix_world],materials=[m.name for m in obj.data.materials],
        parts=parts,world_bounds=[[min(p[j] for p in points) for j in range(3)],[max(p[j] for p in points) for j in range(3)]])
pennon=bpy.data.objects[bank['copies']['Mounted lance R11 | swallowtail pennon']]
result['pennant']=dict(name=pennon.name,vertices=[list(v.co) for v in pennon.data.vertices],
    faces=[dict(vertices=list(p.vertices),material=p.material_index) for p in pennon.data.polygons],
    uv={l.name:[list(v.uv) for v in l.data] for l in pennon.data.uv_layers},
    matrix_world=[list(r) for r in pennon.matrix_world],modifiers=[dict(name=m.name,type=m.type) for m in pennon.modifiers])
result['arm']={b.name:dict(head=list(fit.position(rig,b)),tail=list(fit.position(rig,b,True))) for b in rig.pose.bones
               if b.name.startswith('mixamorig:Left') and (b.name.endswith(('Arm','Hand')) or b.name.endswith('1'))}
body=bpy.data.objects[bank['copies']['Hospitaller R11 | rider body']]
p,f,ids=fit.body_regions(body);result['left_hand_vertices']=len(ids['Left_hand'])
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
result['horse']=dict(vertices=len(horse.data.vertices),material=horse.data.materials[0].name,
    uv=horse.data.uv_layers.active.name)
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in ('pennant','shields')},indent=2),flush=True)
for shape,entry in result['shields'].items():
    print(shape,entry['name'],entry['vertices'],'vertices',len(entry['parts']),'parts',
          [(p['vertices'],p['minimum_index'],p['materials'],p['bounds']) for p in entry['parts']],flush=True)
print('Pennant',pennon.name,len(pennon.data.vertices),list(result['pennant']['uv']),flush=True)
