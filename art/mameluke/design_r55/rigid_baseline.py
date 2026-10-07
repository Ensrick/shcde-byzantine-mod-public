"""Original standing rear + one skeleton attachment. No cloth, shrinkwrap, fitting or horse edits.

Run on untouched R42. This is an intentionally isolated diagnostic, not a final
cloth replacement: the hanging hem is also rigid here and may meet moving legs.
Cached original gallop body and skeleton landmarks are replayed without changes.
"""
import bpy, json, numpy as np, hashlib, sys
from pathlib import Path
from mathutils import Vector, Matrix
H=Path(__file__).resolve().parent; D=Path('D:/CodexArt/shcde-mameluke-design'); O=D/'design_r55';O.mkdir(parents=True,exist_ok=True)
SUPPORT='--support' in sys.argv
SUB='support_frames' if SUPPORT else 'frames'
S=bpy.context.scene; rig=bpy.data.objects['AnimalArmature']
cap=np.load(D/'design_r51/capture.npz');body=cap['collider_Horse']
land=np.load(D/'design_r51/investigate/mameluke_gallop.npz')['horse_heads']
names=json.loads((H.parent/'design_r51/capture_fitted_receipt.json').read_text(encoding='utf-8'))['horse_bones']
anchors=['Back'];B0=rig.matrix_world@rig.pose.bones['Back'].matrix
# Actual registered source action; avoid reconstructing bone orientation from
# moving child heads (BackShoulder heads translate, Tail1 coincides with Back).
proof=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/horse/candidates/kenchoo_composite/_work/kenchoo_cc0_geared_PROOF.blend')
with bpy.data.libraries.load(str(proof),link=False) as (src,dst):
 dst.actions=['Kenchoo_Proof_Gallop_Registered']
action=dst.actions[0]
trans=[];rms=[]
binding=None;alpha=None
if SUPPORT:
 sys.path.insert(0,str(H));import support_binding
 binding,alpha=support_binding.install(rig,bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])
rear=['Cataphract_R7_Hind_Quarter_Armor','Cataphract_R13_Upper_Tail_Lamellar_Closure','Cataphract_R13_Arched_Tail_Opening_Leather']
fitted=np.load(D/'design_r51/capture_fitted.npz');tails=np.load(D/'design_r52/unchanged_r13_positions.npz')
# Hide unrelated gear and rider for a small, clearly isolated rear assembly proof.
for ob in S.objects:ob.hide_render=True
parts={};refs={};before={};uvhash={}
dg=bpy.context.evaluated_depsgraph_get()
for n in rear:
 ob=bpy.data.objects[n]
 for mod in ob.modifiers:
  if mod.type in ('SOLIDIFY','SUBSURF'):mod.show_viewport=False
 bpy.context.view_layer.update();e=ob.evaluated_get(dg)
 me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg);me.transform(e.matrix_world)
 cp=bpy.data.objects.new('R55_Original_'+n,me);S.collection.objects.link(cp);cp.hide_render=False
 refs[n]=np.array([tuple(v.co) for v in me.vertices]);parts[n]=cp
 before[n]=fitted['fitted_'+n] if n==rear[0] else tails[n]
 assert before[n].shape[1:]==refs[n].shape,(n,before[n].shape,refs[n].shape)
 for p in me.polygons:p.use_smooth=True
 so=cp.modifiers.new('Original thickness only','SOLIDIFY');so.thickness=.005 if n!=rear[2] else .002;so.offset=0;so.use_even_offset=False
 # Diagnostic colors expose which part is moving; production materials remain untouched in source.
 for mat in me.materials:
  if mat:mat=mat.copy()
 cp.color=(.52,.24,.08,1) if n==rear[0] else ((.9,.65,.15,1) if n==rear[1] else (.18,.08,.03,1))
ob=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'];me=ob.data.copy();horse=bpy.data.objects.new('R55_Original_Horse_Capture',me);S.collection.objects.link(horse);horse.hide_render=False;horse.color=(.25,.28,.32,1)
assert len(me.vertices)==body.shape[1]
for p in me.polygons:p.use_smooth=True
rig.animation_data.action=action
if len(action.slots)==1:rig.animation_data.action_slot=action.slots[0]
bound_body=[];outside_error=[]
for ph in range(32):
 S.frame_set(ph);bpy.context.view_layer.update()
 heads=np.array([list(rig.matrix_world@rig.pose.bones[n].head) for n in names])
 rms.append(float(np.linalg.norm(heads-land[ph],axis=1).max()*1000))
 B=rig.matrix_world@rig.pose.bones['Back'].matrix;M=B@B0.inverted();linear=np.array(M)[:3,:3]
 # A bone's world matrix may contain inherited animated scale/shear. A rigid
 # attachment uses its polar rotation and pivot translation only.
 u,sv,vt=np.linalg.svd(linear);rotation=u@np.diag([1,1,np.sign(np.linalg.det(u@vt))])@vt
 translation=np.array(B.translation)-rotation@np.array(B0.translation)
 trans.append((rotation,translation))
 if SUPPORT:
  e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();q=np.array([tuple(e.matrix_world@v.co) for v in m.vertices]);e.to_mesh_clear();bound_body.append(q)
  outside_error.append(float(np.abs(q[alpha<1e-8]-body[ph][alpha<1e-8]).max()*1000))
assert max(rms)<.1,('Native action does not match captured gait',max(rms))
print('## native source action matches cached original horse skeleton, max mm',max(rms),flush=True)
if SUPPORT:
 assert max(outside_error)<.01,('Unselected horse changed',max(outside_error))
 original_body=body;body=np.array(bound_body)
 np.savez_compressed(O/'support_body_no_physics.npz',body=body,alpha=alpha)
 binding['unselected_vertices_gallop_max_change_mm']=max(outside_error)
 print('## supported haunch binding probe',binding,flush=True)
camdata=bpy.data.cameras.new('R55_DiagnosticCamera');cam=bpy.data.objects.new('R55_DiagnosticCamera',camdata);S.collection.objects.link(cam);S.camera=cam
S.render.engine='BLENDER_WORKBENCH';S.display.shading.light='STUDIO';S.display.shading.color_type='OBJECT';S.display.shading.show_shadows=True;S.display.shading.show_cavity=True;S.display.shading.cavity_type='BOTH';S.display.shading.background_type='WORLD';S.world.color=(.055,.055,.055)
S.render.resolution_x=512;S.render.resolution_y=512;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.render.film_transparent=False
camdata.type='ORTHO';camdata.ortho_scale=1.55
def view(v):
 target=Vector((0,.36,1.1));direction=Vector((-.7,-1,-.35) if v=='rump' else (-1,-.15,-.16));cam.location=target-direction.normalized()*5;cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
def pose(ph,after):
 horse.data.vertices.foreach_set('co',body[ph].ravel());horse.data.update();r,t=trans[ph]
 for n,cp in parts.items():
  q=refs[n]@r.T+t if after else before[n][ph]
  cp.data.vertices.foreach_set('co',q.ravel());cp.data.update()
 bpy.context.view_layer.update()
positions={n:np.array([refs[n]@r.T+t for r,t in trans]) for n in rear}
report={'scope':'All original rear parts rigid to native Back pivot and polar rotation; inherited scale/shear removed; includes lower hem for diagnosis, no new cloth bake', 'source':'R42 original standing evaluated shape; original R51 gallop horse, original registered Kenchoo gait action','gait_source_blend':str(proof),'gait_source_action':action.name, 'anchors':anchors,'native_vs_cached_skeleton_max_mm':max(rms),'no_horse_weight_edits':True,'no_per_vertex_fitting':True,'no_cloth_or_shrinkwrap':True,'author_review':'pending','production_candidate':False}
if SUPPORT:report['horse_binding_probe']=binding;report['no_horse_weight_edits']=False
(H/('support_receipt.json' if SUPPORT else 'baseline_receipt.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');np.savez_compressed(O/'rigid_baseline.npz',**positions)
for ph in range(0,32,2):
 for after in (False,True):
  if SUPPORT:body=bound_body if after else original_body
  pose(ph,True if SUPPORT else after)
  for v in ('rump','side'):
   view(v);p=O/SUB/f'{"rigid" if after else "skin"}_{v}'/f'{ph:02d}.png';p.parent.mkdir(parents=True,exist_ok=True);S.render.filepath=str(p);bpy.ops.render.render(write_still=True)
 print('## R55 fast rear proof phase',ph,flush=True)
pose(0,True);view('rump');bpy.ops.wm.save_as_mainfile(filepath=str(O/('Upper_Haunch_Binding_DIAGNOSTIC.blend' if SUPPORT else 'Original_Rear_No_Physics_DIAGNOSTIC.blend')),compress=True)
print('## R55 no-physics diagnostic complete; no production candidate',flush=True)
