import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;R=HERE.parents[3];OUT=R/'art/cataphract/review/head_coverage_r8'
sys.path[:0]=[str(R/'art/cataphract/candidates/barding_r3'),str(R/'art/tools')]
from fitted_armor import components
import gear_kit as gk
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];rig=next(m.object for m in horse.modifiers if m.type=='ARMATURE')
head=rig.data.bones['Head'].matrix_local;inv=head.inverted()
co=np.array([list(v.co) for v in horse.data.vertices]);out={'horse':horse.name,'rig':rig.name,
 'horse_matrix':list(map(list,horse.matrix_basis)),'head_matrix':list(map(list,head)),
 'head_pose':list(map(list,rig.pose.bones['Head'].matrix_basis)),
 'bones':{b.name:{'head':list(b.head_local),'tail':list(b.tail_local)} for b in rig.data.bones if any(k in b.name for k in ['Neck','Head','Jaw'])},
 'parts':[],'armor':{},'eyes':{}}
for ids in components(horse.data):
 p=co[ids];q=np.array([list(inv@Vector(v)) for v in p])
 if p[:,1].min()<-1.0:
  out['parts'].append({'vertices':len(ids),'world_rest_min':p.min(0).tolist(),'world_rest_max':p.max(0).tolist(),
   'head_local_min':q.min(0).tolist(),'head_local_max':q.max(0).tolist()})
for name in ['Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor','Cataphract_R3_Full_Neck_Scale_Hood']:
 ob=bpy.data.objects[name];out['armor'][name]={'vertices':len(ob.data.vertices),'faces':len(ob.data.polygons),
  'parent':ob.parent.name if ob.parent else None,'basis':list(map(list,ob.matrix_basis)),
  'materials':[s.material.name if s.material else None for s in ob.material_slots],
  'modifiers':[(m.name,m.type) for m in ob.modifiers]}
for name in ['Kenchoo_Sphere','Kenchoo_Sphere.001']:
 ob=bpy.data.objects[name];p=np.array([list(inv@(rig.matrix_world.inverted()@ob.matrix_world@v.co)) for v in ob.data.vertices])
 out['eyes'][name]={'min':p.min(0).tolist(),'max':p.max(0).tolist(),'centre':p.mean(0).tolist()}
OUT.mkdir(parents=True,exist_ok=True);(OUT/'probe.json').write_text(json.dumps(out,indent=2));print('## head anatomy',json.dumps(out),flush=True)
