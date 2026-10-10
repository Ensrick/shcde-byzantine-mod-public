"""Exact approved R47 body and coordinated shovel/dirt, into an isolated receiver.

No solver, pose repair, rest-rig edit, weight edit or source overwrite. The caller
fits the receiver's own shield separately. Incompatible rigs fail before save.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def err(A,B):return max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))
def geometry(rig):
 rows={}
 for o in bpy.data.objects:
  if o.type!='MESH' or not any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers):continue
  rows[o.name]=hashlib.sha256(json.dumps({'v':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],'uv':[[list(v.uv) for v in l.data] for l in o.data.uv_layers],'weights':[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices]},sort_keys=True).encode()).hexdigest()
 return rows
def transfer(bank_path,rig_name):
 receiver=Path(bpy.data.filepath).resolve();receiver_sha=sha(receiver);descriptor=json.loads(Path(bank_path).read_bytes());assert descriptor['schema']=='approved_dense_human_dig_descriptor/1' and descriptor['motion_author_approved']
 for k in ('approval','source_scene','native_bank','native_check','effects_check'):
  ref=descriptor[k];assert sha(ROOT/ref['path'])==ref['sha256'],('stale pinned input',k)
 native=json.loads((ROOT/descriptor['native_bank']['path']).read_bytes());source=ROOT/descriptor['source_scene']['path'];assert source!=receiver
 rig=bpy.data.objects[rig_name];protected=geometry(rig);world=rig.matrix_world.copy();rests=native['bones'];rest_error=max(err(rig.data.bones[n].matrix_local,Matrix(r['rest_matrix'])) for n,r in rests.items());assert rest_error<1e-5,'Different rest rig needs an explicit retarget adapter'
 assert all((rig.data.bones[n].parent.name if rig.data.bones[n].parent else None)==r['parent'] for n,r in rests.items()),'Native hierarchy differs: use a named adapter'
 extras=[b.name for b in rig.data.bones if b.name not in rests]
 known_helpers={'VANGUARD_R55_ARM_R_Twist':'lowerarm_r'}
 assert all(n in known_helpers and rig.data.bones[n].parent and rig.data.bones[n].parent.name==known_helpers[n] for n in extras),'Unrecognized helper bones'
 bpy.ops.wm.open_mainfile(filepath=str(source));src=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source_world=src.matrix_world.copy();inherit={n:(src.data.bones[n].use_inherit_rotation,src.data.bones[n].inherit_scale,src.data.bones[n].use_local_location) for n in rests};expected=[]
 for q in range(769):
  f=1+q/2;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);expected.append({n:src.pose.bones[n].matrix.copy() for n in rests})
 bpy.ops.wm.open_mainfile(filepath=str(receiver));rig=bpy.data.objects[rig_name];assert geometry(rig)==protected;assert err(world,source_world)<1e-5,'Receiver root alignment differs: review an explicit root adapter'
 for n in rests:assert (rig.data.bones[n].use_inherit_rotation,rig.data.bones[n].inherit_scale,rig.data.bones[n].use_local_location)==inherit[n],('Inheritance differs',n)
 muted=[];rig.animation_data_clear()
 for n in list(rests)+extras:
  pb=rig.pose.bones[n]
  for c in pb.constraints:
   if not c.mute:muted.append([n,c.name]);c.mute=True
  pb.rotation_mode='QUATERNION';pb.matrix_basis=Matrix.Identity(4)
 rig.animation_data_create();rig.animation_data.action=bpy.data.actions.new('APPROVED_R47_Dense_Dig_Transfer_'+rig_name)
 prior={}
 for row in native['frames']:
  f=row['frame'];bpy.context.scene.frame_set(f)
  for n,M in row['basis'].items():
   pb=rig.pose.bones[n];pb.matrix_basis=Matrix(M)
   if n in prior and pb.rotation_quaternion.dot(prior[n])<0:pb.rotation_quaternion.negate()
   prior[n]=pb.rotation_quaternion.copy()
   for path in ('location','rotation_quaternion','scale'):pb.keyframe_insert(path,frame=f)
 for fc in rig.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
 props=descriptor['prop_names'];assert all(n not in bpy.data.objects for n in props),'Receiving scene already has same-name props; resolve explicitly'
 with bpy.data.libraries.load(str(source),link=False) as (a,b):
  assert all(n in a.objects for n in props);b.objects=props
 for o in b.objects:bpy.context.scene.collection.objects.link(o)
 scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=385;scene.render.fps=120;scene.render.fps_base=1;maximum=0;rows=[]
 for q,ref in enumerate(expected):
  f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1);e=max(err(rig.pose.bones[n].matrix,M) for n,M in ref.items());root_error=err(rig.matrix_world,source_world);maximum=max(maximum,e,root_error);rows.append({'frame':f,'matrix_error':e,'root_error':root_error})
 assert maximum<2e-5,('Approved motion departed',maximum)
 assert geometry(rig)==protected,'Receiver bound meshes/UVs/weights changed'
 assert sha(receiver)==receiver_sha,'Source overwritten'
 scene.frame_set(1)
 return {'schema':'approved_dense_dig_receiver_transfer/1','passed':True,'receiver_source':str(receiver),'receiver_sha256':receiver_sha,'rig':rig_name,'bank_path':str(Path(bank_path).resolve()),'bank_sha256':sha(bank_path),'approved_source_sha256':descriptor['source_scene']['sha256'],'rest_error_max':rest_error,'body_matrix_error_max':maximum,'sample_count':769,'bone_count':65,'native_frames':385,'duration_s':3.2,'extra_helpers_follow_original_parent':extras,'muted_constraints_in_isolated_copy':muted,'receiver_bound_geometry_uv_weights_preserved':True,'bound_mesh_hashes':protected,'rows':rows,'scope':'Exact65-bone source motion at whole/half native times plus original coordinated shovel/grain actions. Extra known twist helper follows its unchanged native parent with identity basis; original mesh weights retained. Receiver shield/outfit/grasp review is separate. No sprites/install.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bank',type=Path,required=True);p.add_argument('--rig',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);assert not a.out.exists() and not a.report.exists();r=transfer(a.bank,a.rig);a.out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(a.out.resolve()),compress=True);r['candidate']={'path':str(a.out.resolve()),'sha256':sha(a.out)};a.report.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print('DENSE_DIG_TRANSFER',r['sample_count'],r['body_matrix_error_max'],flush=True)
