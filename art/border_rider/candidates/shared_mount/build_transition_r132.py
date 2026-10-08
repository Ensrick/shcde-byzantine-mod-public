"""Native preview assembly. Original skin weights, grip fingers and materials.

This first motion review carries the existing cloak surface rigidly with the
chest; it is explicitly NOT a fresh cloth bake or a deployable transition bank.
"""
import bpy,sys,json,hashlib,math
import numpy as np
from pathlib import Path
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path[:0]=[str(H),str(R/'art/border_rider')]
import transition_r132 as t
from bow_case_r122 import world_co
sha=t.sha;O=t.O;W=t.W

def transform(co,m):
 a=np.array(m);return co@a[:3,:3].T+a[:3,3]

def freeze(o):
 dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg)
 mesh=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
 out=bpy.data.objects.new('R132_'+o.name,mesh);bpy.context.scene.collection.objects.link(out)
 out.matrix_world=Matrix.Identity(4)
 co=np.empty((len(mesh.vertices),3));mesh.vertices.foreach_get('co',co.ravel())
 mesh.vertices.foreach_set('co',transform(co,ev.matrix_world).astype('f').ravel());mesh.update()
 return out

def hide(o):
 if o.animation_data:
  for fc in list(o.animation_data.drivers):
   if fc.data_path=='hide_render':o.driver_remove('hide_render')
 if o.animation_data and o.animation_data.action:
  a=o.animation_data.action.copy();o.animation_data.action=a
  for fc in list(a.fcurves):
   if fc.data_path=='hide_render':a.fcurves.remove(fc)
 o.hide_render=True

def main():
 data=json.loads((W/'solved_motion.json').read_text());assert sha(t.START)==data['source_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(t.START));sc=bpy.context.scene;sc.frame_set(691)
 rig=bpy.data.objects[t.br.RIG];p0=t.br.Pose(rig).fk({n:Matrix(m) for n,m in data['start_pose'].items()})
 original=[o for o in sc.objects if not o.hide_render and o.type in ('MESH','CURVE')]
 frozen={o.name:freeze(o) for o in original}
 # Refuse an invisible / empty prepared source. Original vertex correspondence
 # is stored by the human outfit's part builder, not guessed spatially.
 part=bpy.data.objects['Warrior_Part_Upper'];ids=np.array([v.value for v in part.data.attributes['display_index'].data])
 sources=[o for o in sc.objects if o.type=='MESH' and 'Warrior_Skirt' in o.vertex_groups and any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)]
 assert len(sources)==1,[o.name for o in sources];source=sources[0]
 upper=frozen['BR_R89_Display_Warrior_Part_Upper'];assert len(ids)==len(upper.data.vertices)
 gnames={g.index:g.name for g in source.vertex_groups};groups={n:upper.vertex_groups.new(name=n) for n in p0.order}
 for group in groups.values():group.remove(list(range(len(upper.data.vertices))))
 deforms={n:rig.matrix_world@p0.m[n]@p0.rest[n].inverted()@rig.matrix_world.inverted() for n in p0.order};baseline=world_co(upper)
 for v,i in zip(upper.data.vertices,ids):
  weights=[(gnames[g.group],g.weight) for g in source.data.vertices[int(i)].groups if g.group in gnames and gnames[g.group] in deforms and g.weight>1e-8]
  total=sum(w for n,w in weights);assert total>.99,(v.index,total)
  m=Matrix(np.zeros((4,4)).tolist())
  for n,w in weights:m+=deforms[n]*(w/total);groups[n].add([v.index],w/total,'REPLACE')
  assert abs(m.determinant())>1e-5;v.co=m.inverted()@v.co
 mod=upper.modifiers.new('Original weighted outfit skin R132','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
 bpy.context.view_layer.update();err=float(np.linalg.norm(world_co(upper)-baseline,axis=1).max());assert err<.00001,err
 # Keep the actual original mitten / fist mesh and weights, not a rebuilt hand.
 hands=bpy.data.objects['Male_Peasant_Arms'];frozen['BR_R89_Display_Male_Peasant_Arms'].hide_render=True
 hand_base=world_co(hands);assert hand_base.shape==world_co(frozen['BR_R89_Display_Male_Peasant_Arms']).shape
 handerr=float(np.linalg.norm(hand_base-world_co(frozen['BR_R89_Display_Male_Peasant_Arms']),axis=1).max());assert handerr<.00001
 # Hide every source surface, including currently invisible strings whose
 # legacy visibility keys would otherwise turn on at the new timeline.
 for o in list(sc.objects):
  if o.type in ('MESH','CURVE') and o not in frozen.values():hide(o)
 hands.hide_render=False;hands.hide_set(False);hands.hide_viewport=False
 # All source display clocks are hidden. Only the rig and rigid attachments
 # receive the new one-shot timeline; horse and saddle geometry stay frozen.
 rig.animation_data_clear();sc.frame_start=1;sc.frame_end=len(data['rows']);sc.render.fps=30;sc.render.fps_base=1
 originals={n:world_co(o).copy() for n,o in frozen.items() if not o.hide_render}
 bow0=Matrix(data['rows'][0]['bow']);spear0=Matrix(data['rows'][0]['spear'])
 rows=[];lastq={}
 for i,row in enumerate(data['rows']):
  f=i+1;p=t.br.Pose(rig).fk({n:Matrix(m) for n,m in row['basis'].items()})
  for n,m in p.basis().items():
   pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION';loc,q,scale=m.decompose()
   if n in lastq and q.dot(lastq[n])<0:q.negate()
   pb.location=loc;pb.rotation_quaternion=q;pb.scale=scale;lastq[n]=q.copy()
   for path in ('location','rotation_quaternion','scale'):pb.keyframe_insert(path,frame=f)
  chest=p.m['spine_03']@p0.m['spine_03'].inverted();arm=p.m['lowerarm_l']@p0.m['lowerarm_l'].inverted()
  bow=Matrix(row['bow'])@bow0.inverted();spear=Matrix(row['spear'])@spear0.inverted()
  for n,o in frozen.items():
   delta=None
   if n=='BR_R89_Display_BR_Bow' or 'Exact_String' in n:delta=bow
   elif n=='BR_R89_Display_BR_Spear':delta=spear
   elif 'Sentinel_Alt_Round' in n:delta=arm
   elif 'Cloth' in n or 'Chest_Clasp' in n or 'Spear_Strap' in n:delta=chest
   if delta is not None:
    o.rotation_mode='QUATERNION';o.matrix_world=delta
    for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=f)
  bpy.context.view_layer.update()
  rows.append(dict(frame=f,left=row['left'],right=row['right'],finger_basis_error=max(float(np.abs(np.array(p.basis()[n])-np.array(data['start_pose'][n])).max()) for n in p0.order if n.startswith(('index_','middle_','ring_','pinky_','thumb_'))),limb_length_error=max(abs((p.head(b)-p.head(a)).length-p0.length[a]) for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]),protected_lower_bone_error=max(float(np.abs(np.array(p.m[n])-np.array(p0.m[n])).max()) for n in p0.order if n not in p0.subtree('spine_01'))))
 for o in [rig,*frozen.values()]:
  if o.animation_data and o.animation_data.action:
   for fc in o.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
 sc.frame_set(1);bpy.context.preferences.filepaths.save_version=0
 dest=W/'Border_Rider_Bow_To_Spear_R132.blend';bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 assert sha(t.START)==data['source_sha256']
 rec=dict(candidate=dest.relative_to(R).as_posix(),candidate_sha256=sha(dest),source=t.START.relative_to(R).as_posix(),source_sha256=data['source_sha256'],native_end_sha256=data['native_end_sha256'],fitted_samples=len(rows),start=1,end=len(rows),fps=30,duration_seconds=(len(rows)-1)/30,neutral_outfit_bind_max_error_m=err,neutral_original_hands_max_error_m=handerr,samples=rows,cloth='Existing approved surface carried rigidly with chest for first transition motion review. No fresh cloth bake.',reference='Quaternius UAL1 PickUp_Table inspected for whole-body reach/recovery timing only; not an exact mounted transition donor.',limits='Per-frame calibrated arm fit; no finger shape or limb length edits. Surface collision and native bank routing not certified.',author_review='pending',installed=False,recipe_sha256=sha(__file__),solver_sha256=sha(H/'transition_r132.py'))
 (O/'build_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',newline='\n')
 print('## native R132 assembled',dest,err,handerr,flush=True)
if __name__=='__main__':main()
