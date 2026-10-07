"""Apply R21 human motion to an isolated matching-rest receiver, keeping source safe.

blender -b RECEIVER.blend -P apply_body_bank.py -- --bank BANK.json --out NEW.blend
This does not attach a shovel, hide weapons, fit clothing/shields or install sprites.
Different rest proportions are refused rather than copied as malformed bodies.
"""
import bpy, json, argparse, sys, hashlib, math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion

parser=argparse.ArgumentParser();parser.add_argument('--bank',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
source=Path(bpy.data.filepath).resolve();output=args.out.resolve()
if source==output or output.exists(): raise ValueError('Use a new isolated output; existing sources refuse overwrite')
source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
d=json.loads(args.bank.read_text()); rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
if rig.get('hoplite_authoring_guard'): raise ValueError('Protected historical reference refuses direct bank application')
for n,r in d['rig_rest'].items():
    b=rig.data.bones.get(n)
    if b is None or (b.parent.name if b.parent else None)!=r['parent']: raise ValueError('Rest hierarchy needs a named adapter: '+n)
    if max(abs(b.matrix_local[i][j]-r['matrix'][i][j]) for i in range(4) for j in range(4))>1e-5: raise ValueError('Different human proportions need rest-aware retargeting: '+n)
    if any(getattr(b,field)!=r[field] for field in ('use_inherit_rotation','inherit_scale','use_local_location')): raise ValueError('Different bone inheritance needs a named adapter: '+n)
    if any(not c.mute and c.influence>0 for c in rig.pose.bones[n].constraints): raise ValueError('Receiver has native controls requiring its own adapter: '+n)
rig.animation_data_clear()
bank=d['phase_bank']; scene=bpy.context.scene
errors=[];angular=[]
for i,f in enumerate(bank['frames']):
    scene.frame_set(f)
    for n in d['body_bones']:
        b=rig.pose.bones[n];b.rotation_mode='QUATERNION'
        b.rotation_quaternion=Quaternion(bank['rotation_quaternion'][n][i]);b.location=Vector(bank['location'][n][i]);b.scale=Vector(bank['scale'][n][i])
        for field in ('rotation_quaternion','location','scale'):b.keyframe_insert(field,frame=f,group=n)
    bpy.context.view_layer.update()
    for n in d['body_bones']:
        actual=rig.pose.bones[n].matrix;expected=Matrix(d['evaluated_armature_matrices'][i][n])
        errors.append((actual.translation-expected.translation).length)
        q=actual.to_quaternion().rotation_difference(expected.to_quaternion());angular.append(math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w))))
if max(errors)>2.5e-5 or max(angular)>.01: raise ValueError('Transferred body differs from donor; output refused')
for fc in rig.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
rig.animation_data.action.name='SharedHuman_R21_Dig_Review';scene.render.fps=d['fps_integer'];scene.render.fps_base=d['fps_base'];scene.frame_start=bank['frames'][0];scene.frame_end=bank['frames'][-1];scene.frame_set(scene.frame_start)
scene['R21_review_status']='PROPOSED body-only transfer; receiver equipment/clothing review pending'
output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
if hashlib.sha256(source.read_bytes()).hexdigest()!=source_sha: raise ValueError('Source file changed')
report={'bank_sha256':hashlib.sha256(args.bank.read_bytes()).hexdigest(),'source_sha256':source_sha,'output_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'position_error_m_max':max(errors),'rotation_error_deg_max':max(angular),'bones':len(d['body_bones']),'frames':len(bank['frames']),'source_unchanged':True,'equipment_checked':False,'author_approved':False}
output.with_suffix('.transfer.json').write_text(json.dumps(report,indent=2)+'\n');print('R21_TRANSFER',json.dumps(report),flush=True)
