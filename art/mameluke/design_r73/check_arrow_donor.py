"""Actual saved arrow/raw materials/keys versus the approved arrow source."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H),str(H.parent/'design_r67'),str(R/'art/cataphract/candidates/rear_trim_r7')]
from build import frame,sha
import bulk_surface,common as c
S=json.loads((H/'scene_receipt.json').read_text());old=None;native=[];rows=[]
def signature(a):
 return [(fc.data_path,fc.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points]) for fc in a.fcurves]
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
for label,path,key in [('approved_arrow',S['arrow_source'],'arrow_source_sha256'),('candidate',S['scene'],'sha256')]:
 assert sha(path)==S[key];bpy.ops.wm.open_mainfile(filepath=path);o=bpy.data.objects[S['arrow']]
 assert o.parent is None and not o.modifiers and not o.constraints and not o.data.shape_keys and not o.data.animation_data and not o.animation_data.drivers
 a={'mesh':c.mesh_hash(o),'materials':[c.material_hash(m.material) for m in o.material_slots],'action':digest(signature(o.animation_data.action)),'scale':list(o.scale),'rotation_mode':o.rotation_mode}
 if old is None:old=a
 else:assert a==old,('approved arrow asset/keys differ',a,old)
 points=np.array([v.co for v in o.data.vertices],dtype=np.float64);exact={}
 for f in [1,8,14,32.5,40.5,73,193,233]:
  frame(f);exact[f]=bulk_surface.surface(o)[0]
 for ob in bpy.context.scene.objects:
  if ob.type=='MESH':
   for m in ob.modifiers:m.show_viewport=False
 for f,v in exact.items():
  frame(f);q=bulk_surface.surface(o)[0];err=float(np.abs(q-v).max());assert err<3e-6;native.append({'scene':label,'frame':f,'independence_error_m':err})
 for k in range(929):
  f=1+k/4;frame(f);m=np.asarray(o.matrix_world);v=points@m[:3,:3].T+m[:3,3]
  if label=='approved_arrow':rows.append(v.copy())
  else:assert np.array_equal(v,rows[k]),('approved arrow motion differs',f,float(np.abs(v-rows[k]).max()))
(H/'arrow_donor_checks.json').write_text(json.dumps({'scene_sha256':S['sha256'],'arrow_source_sha256':S['arrow_source_sha256'],'raw_mesh_materials_and_action_keys_exact':True,'native_independence_proof':native,'compared_quarter_phases_per_scene':929,'failed_samples':[],'scope':'Exact saved approved rigid arrow mesh/material fingerprints/action keys and native world motion; independence proven at8 equipped samples per scene. Not equipped contact or natural motion.'},indent=2),encoding='utf-8')
print('## approved native arrow exact across929 quarter phases',flush=True)
