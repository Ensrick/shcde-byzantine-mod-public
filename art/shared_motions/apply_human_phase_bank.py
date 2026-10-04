"""Apply a shared bank to an ISOLATED animation scene, never the source file.

Matching shared-body rests transfer exactly despite unit control-rig differences.
Constraints/drivers for imported body channels are muted in the candidate only;
existing attacks stay in the original scene with their native controls.
Foreign humanoid rests require a named rest-aware adapter, rather than guessing.
This tool transfers body motion; it does not certify/finalize equipment fitting.
"""
import bpy,json,sys,argparse,hashlib,math
from pathlib import Path
from mathutils import Matrix,Quaternion,Vector
p=argparse.ArgumentParser();p.add_argument('--bank',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
source=Path(bpy.data.filepath).resolve();assert args.out.resolve()!=source,'Never overwrite the production scene'
assert not args.out.exists(),'Refuse to overwrite a previous transfer'
sourcehash=hashlib.sha256(source.read_bytes()).hexdigest();d=json.loads(args.bank.read_text());rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];mapped=d['body_bones'];rest_errors=[];reparent=[]
for n in d['rig_rest']:
 b=rig.data.bones.get(n);assert b is not None,f'Missing humanoid body bone {n}'
 ref=d['rig_rest'][n]
 if (b.parent.name if b.parent else None)!=ref['parent']:
  assert b.parent and b.parent.name not in d['rig_rest'],f'{n}: unrelated hierarchy needs a named parent-map adapter'
  reparent.append({'bone':n,'inserted_control_parent':b.parent.name,'FK_parent':ref['parent']})
 delta=max(abs(b.matrix_local[i][j]-ref['matrix'][i][j]) for i in range(4) for j in range(4));rest_errors.append(delta)
assert max(rest_errors)<1e-5,'Different human proportions/rests need a rest-aware retarget adapter'
# Strip only inserted native control parents from the disposable animation copy.
# Mesh weights and every original bone's global bind matrix remain exact.
if reparent:
 bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for row in reparent:
  eb=rig.data.edit_bones[row['bone']];saved=eb.matrix.copy();eb.use_connect=False;eb.parent=rig.data.edit_bones.get(row['FK_parent']);eb.matrix=saved
 bpy.ops.object.mode_set(mode='OBJECT')
for n,ref in d['rig_rest'].items():
 b=rig.data.bones[n]
 for field in ('use_inherit_rotation','inherit_scale','use_local_location'):setattr(b,field,ref[field])
 assert max(abs(b.matrix_local[i][j]-ref['matrix'][i][j]) for i in range(4) for j in range(4))<1e-5
muted=[]
for n in mapped:
 pb=rig.pose.bones[n]
 for c in pb.constraints:
  if not c.mute:muted.append({'bone':n,'constraint':c.name});c.mute=True
 pb.rotation_mode='QUATERNION'
ad=rig.animation_data_create()
for track in ad.nla_tracks:track.mute=True
drivers=[]
for fc in ad.drivers:
 if any(fc.data_path.startswith('pose.bones["'+n+'"]') for n in mapped):fc.mute=True;drivers.append(fc.data_path)
act=bpy.data.actions.new('SharedHuman_'+d['id']+'_Body_Phases');act.use_fake_user=True;ad.action=act
a=d['phase_bank'];errors=[];angular=[];rows=[]
for i,f in enumerate(a['frames']):
 bpy.context.scene.frame_set(int(f))
 for n in mapped:
  pb=rig.pose.bones[n];pb.rotation_quaternion=Quaternion(a['rotation_quaternion'][n][i]);pb.location=Vector(a.get('location',{}).get(n,[[0,0,0]]*len(a['frames']))[i]);pb.scale=(1,1,1)
  pb.keyframe_insert('rotation_quaternion',frame=f,group=n);pb.keyframe_insert('location',frame=f,group=n);pb.keyframe_insert('scale',frame=f,group=n)
 bpy.context.view_layer.update()
 for n in mapped:
  actual=rig.pose.bones[n].matrix;expected=Matrix(d['evaluated_armature_matrices'][i][n]);errors.append((actual.translation-expected.translation).length)
  angle=math.degrees(actual.to_quaternion().rotation_difference(expected.to_quaternion()).angle);angular.append(min(angle,360-angle))
assert max(errors)<.000025,f'Body transfer departed from donor: {max(errors)*1000}mm'
assert max(angular)<.06,f'Body transfer rotated away from donor: {max(angular)}deg'
for fc in act.fcurves:
 for k in fc.keyframe_points:k.interpolation='CONSTANT'
scene=bpy.context.scene;scene.frame_start=int(a['frames'][0]);scene.frame_end=int(a['frames'][-1]);scene.render.fps=10 if d['id'].startswith('dig') else 8;scene.frame_set(scene.frame_start)
scene['shared_motion_review_status']='Body-only exact FK transfer in separate scene. Tool/shield/cloth contacts pending. Native phase timing comes from catalog, not scene fps for cheer.'
args.out.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()))
assert hashlib.sha256(source.read_bytes()).hexdigest()==sourcehash
report={'bank':str(args.bank.resolve()),'bank_sha256':hashlib.sha256(args.bank.read_bytes()).hexdigest(),'source_scene':str(source),'source_sha256':sourcehash,'output':str(args.out.resolve()),'output_sha256':hashlib.sha256(args.out.read_bytes()).hexdigest(),'action':act.name,'phases':len(a['frames']),'body_bones':len(mapped),'sample_count':len(errors),'position_error_mm_max':max(errors)*1000,'rotation_error_deg_max':max(angular),'rest_error_max':max(rest_errors),'FK_parent_adapter_in_candidate_only':reparent,'constraints_muted_in_candidate_only':muted,'drivers_muted_in_candidate_only':drivers,'source_scene_unchanged':True,'equipment_checked':False,'author_approved':False,'status':'PASS exact sampled body transfer; equipped review pending'}
args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2)+'\n');print('SHARED_TRANSFER',json.dumps(report),flush=True)
