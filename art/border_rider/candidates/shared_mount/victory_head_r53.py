"""Head-only R52 correction: a small backward tilt, with all other keys retained."""
import sys, json, math, hashlib
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build_victory_r52 as previous
v=previous.v
base=v.base
OUT=base.ART/'border_rider/review/victory_head_r53'
ACTION='Border_Rider_Mounted_Lance_Salute_Head_R53_DRAFT'
HEAD_PATH='pose.bones["Head"].rotation_quaternion'

def envelope(frame):
    return previous.eased((frame-1)/18) if frame<=19 else (1 if frame<=67 else 1-previous.eased((frame-67)/30))

def curves_hash(action):
    rows=[]
    for f in previous.action_curves(action):
        if f.data_path==HEAD_PATH: continue
        rows.append([f.data_path,f.array_index,f.extrapolation,
            [[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type] for k in f.keyframe_points]])
    return hashlib.sha256(json.dumps(sorted(rows),sort_keys=True).encode()).hexdigest()

def pose_hash(rig):
    return hashlib.sha256(np.array([list(map(list,b.matrix_basis)) for b in rig.pose.bones if b.name!='Head'],dtype=np.float64).tobytes()).hexdigest()

def expected(receipt,frame):
    return Quaternion(receipt['neutral_quaternion']) @ Quaternion(Vector(receipt['local_lateral_axis']),math.radians(-5*envelope(frame)))

def build():
    old=json.loads((v.OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==old['candidate_sha256']
    rig=bpy.data.objects[base.br.RIG]
    original=rig.animation_data.action
    assert original.name==v.ACTION
    samples=[]
    for k in range(193):
        bpy.context.scene.frame_set(1+k//2,subframe=.5 if k%2 else 0)
        samples.append(pose_hash(rig))
    bpy.context.scene.frame_set(1)
    head=rig.pose.bones['Head']
    neutral=Matrix(old['source_pose']['Head'])
    # Anatomical pitch is about the rider's lateral X axis. Express that axis
    # in the neutral head's local coordinates; do not twist yaw/roll separately.
    axis=head.matrix.to_3x3().inverted() @ Vector((1,0,0))
    axis.normalize()
    receipt=dict(source=old['candidate'],source_sha256=old['candidate_sha256'],
        source_action=original.name,action=ACTION,maximum_backward_tilt_deg=5,
        neutral_quaternion=list(neutral.to_quaternion()),local_lateral_axis=list(axis),
        non_head_curve_sha256=curves_hash(original),non_head_pose_sha256=samples,
        source_pose=old['source_pose'],mesh_hashes=old['mesh_hashes'],material_hashes=old['material_hashes'],
        inherited_checks=str(v.OUT/'saved_checks.json'),frame_range=[1,97],fps=24,
        author_review='Head-only correction awaiting review; other salute movement described as decent by author.',installed=False)
    action=original.copy();action.name=ACTION;action.use_fake_user=True
    original.use_fake_user=True
    rig.animation_data.action=action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for f in list(bag.fcurves):
                    if f.data_path==HEAD_PATH:bag.fcurves.remove(f)
    for frame in range(1,98):
        bpy.context.scene.frame_set(frame)
        head.rotation_mode='QUATERNION'
        head.rotation_quaternion=expected(receipt,frame)
        head.keyframe_insert('rotation_quaternion',frame=frame,group='Head')
    for f in previous.action_curves(action):
        if f.data_path==HEAD_PATH:
            for k in f.keyframe_points:k.interpolation='LINEAR'
    assert curves_hash(action)==receipt['non_head_curve_sha256']
    bpy.context.scene.frame_set(1)
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
    dest=OUT/'_work/Border_Rider_Mounted_Lance_Salute_Head_R53_DRAFT.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    receipt.update(candidate=str(dest),candidate_sha256=base.sha(dest))
    assert base.sha(Path(receipt['source']))==receipt['source_sha256']
    (OUT/'build_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print('## R53 saved head-only correction',dest,flush=True)

def check():
    receipt=json.loads((OUT/'build_receipt.json').read_text())
    assert base.sha(Path(bpy.data.filepath))==receipt['candidate_sha256']
    assert base.sha(Path(receipt['source']))==receipt['source_sha256']
    rig=bpy.data.objects[base.br.RIG]
    assert rig.animation_data.action.name==ACTION
    assert curves_hash(rig.animation_data.action)==receipt['non_head_curve_sha256']
    oldhead=Matrix(receipt['source_pose']['Head'])
    samples=[]
    for k in range(193):
        frame=1+k/2
        bpy.context.scene.frame_set(1+k//2,subframe=.5 if k%2 else 0)
        assert pose_hash(rig)==receipt['non_head_pose_sha256'][k],('changed non-head pose',frame)
        head=rig.pose.bones['Head']
        assert (head.location-oldhead.translation).length<5e-6
        assert (head.scale-oldhead.to_scale()).length<5e-6
        q=head.rotation_quaternion.normalized()
        error=math.degrees(q.rotation_difference(expected(receipt,frame)).angle)
        error=min(error,360-error)
        assert error<.06,(frame,error)
        samples.append(dict(frame=frame,head_target_error_deg=error,backward_tilt_deg=5*envelope(frame)))
    for name,h in receipt['mesh_hashes'].items():assert previous.team_cloth_r29.geometry_digest(bpy.data.objects[name])==h,name
    for name,h in receipt['material_hashes'].items():assert previous.idle_padded_r6.material_signature(bpy.data.materials[name])==h,name
    v.jab.r.jab.controls.validate_structure(rig,v.SETUP)
    bpy.context.scene.frame_set(1)
    (OUT/'saved_checks.json').write_text(json.dumps(dict(samples=samples,
        non_head_animation='All non-head quaternion curves, all other curves and all non-head local poses retained exactly.',
        geometry_materials='All source mesh and material digests identical.',
        coverage='193 fresh-saved half-frame head/pose checks. Original R52 full-body grip, mount, horse and sampled shaft checks are inherited because their animation and geometry are unchanged. No new full collision audit.',
        author_review='pending',installed=False),indent=2),encoding='utf-8')
    print('## R53 fresh-saved checks passed: 193 samples; only head rotation changed',flush=True)

def render():
    # Reuse the exact R52 camera, lighting, resolution and four-second timing.
    v.OUT=OUT
    previous.render()

if __name__=='__main__':
    mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'build'
    {'build':build,'check':check,'render':render}[mode]()
