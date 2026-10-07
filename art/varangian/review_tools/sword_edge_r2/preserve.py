import bpy,json,hashlib,math,struct
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_edge_r2'
r=json.loads((OUT/'manifest.json').read_text());fit=json.loads((OUT/'edge_fit.json').read_text())
def curves(a):
 return [(f.data_path,f.array_index,[(tuple(k.co),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves] if a else None
def state(path):
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
 records={}
 for o in bpy.context.scene.objects:
  if o.name=='Varangian_Core_sword_shield_Weapon':continue
  records[o.name]={'action':curves(o.animation_data.action if o.animation_data else None),'hide_render':o.hide_render,
   'material_slots':[m.name if m else None for m in o.data.materials] if o.type=='MESH' else None,
   'shape_action':curves(o.data.shape_keys.animation_data.action) if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys.animation_data else None}
 return records
source=state(ROOT/r['source_r1']);candidate=state(OUT/r['candidate'])
changed=[n for n in source if source[n]!=candidate.get(n)]
assert not changed,changed
sc=bpy.context.scene;w=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];axis=Vector(fit['axis_local']);normal=Vector(fit['blade_face_normal_local']);tip=Vector(fit['tip_local'])
def evaluated(t):sc.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update();return w.matrix_world.copy()
rows=[]
for sample in fit['samples']:
 t=sample['frame'];a=evaluated(t-.125);b=evaluated(t+.125);m=evaluated(t)
 velocity=(b@tip-a@tip)/(.25/30);long=(m.to_3x3()@axis).normalized();perp=velocity-long*velocity.dot(long)
 face=(m.to_3x3()@normal).normalized();wanted=long.cross(perp).normalized()
 error=math.degrees(math.acos(min(1,max(-1,abs(face.dot(wanted))))))
 rows.append({'frame':t,'edge_plane_error_deg':error,'weight':perp.length})
report={'candidate_sha256':r['candidate_sha256'],'other_object_action_or_material_slot_changes':changed,'body_shield_and_cloak_actions_unchanged':True,
 'saved_edge_samples':rows,'saved_weighted_edge_error_deg':sum(x['weight']*x['edge_plane_error_deg'] for x in rows)/sum(x['weight'] for x in rows),
 'saved_max_edge_error_deg':max(x['edge_plane_error_deg'] for x in rows),
 'limits':['Compares action keys, visibility and material assignments; not full shader graph, UV or skin-weight fingerprint.','Blade-plane audit covers descending strike; static images and author review still assess overall motion.']}
(OUT/'preservation.json').write_text(json.dumps(report,indent=2));print('SAVED_EDGE_CHECK',report['saved_weighted_edge_error_deg'],report['saved_max_edge_error_deg'],flush=True)
assert report['saved_weighted_edge_error_deg']<2
