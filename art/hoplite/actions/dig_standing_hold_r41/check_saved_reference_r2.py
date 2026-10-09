"""Reopen and check the proposed static reference pose without authoring."""
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
A = H.parent
sys.dont_write_bytecode = True

def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def ref(p):
    return {'path': p.relative_to(ROOT).as_posix(), 'sha256': sha(p)}

def error(M, N):
    return max(abs(M[i][j]-N[i][j]) for i in range(4) for j in range(4))

helpers = load('_r41_saved_helpers', A/'dig_natural_arms_r38/inspect_motion_stow_reference.py')
c, g = helpers.c, helpers.g
source = A/'dig_r20/out/key/p14.blend'
seed = A/'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
candidate = H/'out/reference_pre_lift_h.blend'
build = H/'out/reference_pre_lift_h.json'
out = H/'out/saved_reference_checks_r2.json'
assert not out.exists()
build_doc = json.loads(build.read_bytes())
assert sha(candidate) == build_doc['scene']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.scene.frame_set(16)
rig = bpy.data.objects[g.RIG_NAME]
guard = helpers.BothBindHingeGuard(rig, json.loads(g.KEY.read_bytes()))
assets = c.capture_assets()
finger_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones
                if b.name.startswith(('thumb','index','middle','ring','pinky'))}
source_equipped = {s:helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True),c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
source_skin = {s: helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms'],rig,s,distal=True),
                                c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)) for s in 'lr'}
bpy.ops.wm.open_mainfile(filepath=str(seed))
bpy.context.scene.frame_set(1)
rig = bpy.data.objects[g.RIG_NAME]
W = rig.matrix_world.copy()
world = {b.name: W@b.matrix.copy() for b in rig.pose.bones}
T0 = bpy.data.objects[helpers.TOOL].matrix_world.copy()
G0 = {s: T0.inverted()@world['hand_'+s] for s in 'lr'}
mount = world['spine_02'].inverted()@bpy.data.objects[helpers.SHIELD].matrix_world
expected_G = {s: Matrix.Rotation(math.radians(45 if s=='l' else -45),4,'Z')@G0[s] for s in 'lr'}
expected_G['l'].translation.z -= .20
old_foot_spacing = (world['foot_l'].translation-world['foot_r'].translation).length
bpy.ops.wm.open_mainfile(filepath=str(candidate))
bpy.context.scene.frame_set(1)
rig = bpy.data.objects[g.RIG_NAME]
pb = rig.pose.bones
T = bpy.data.objects[helpers.TOOL].matrix_world.copy()
fail = []
def require(name, passed, detail=None):
    if not passed: fail.append({'check':name,'detail':detail})
audit = guard.audit(rig)
require('original_native_joint_policy',audit['passed'],audit['failures'])
require('original_mesh_rest_UV_weights',c.capture_assets()==assets)
require('all40_original_finger_bases',len(finger_basis)==40 and max(error(pb[n].matrix_basis,M) for n,M in finger_basis.items())<2e-6)
require('same_unanimated_static_scene',scene_static := (not rig.animation_data and bpy.context.scene.frame_start==bpy.context.scene.frame_end==1))
grips = {s:error(T.inverted()@W@pb['hand_'+s].matrix,expected_G[s]) for s in 'lr'}
require('declared_closed_grips_with20cm_left_axial_slide',max(grips.values())<2e-5,grips)
require('declared_tool_transform',error(T,Matrix(build_doc['winner']['tool_matrix']))<2e-5)
shield_error = error((W@pb['spine_02'].matrix).inverted()@bpy.data.objects[helpers.SHIELD].matrix_world,mount)
require('unchanged_back_shield_mount',shield_error<2e-5,shield_error)
legs = {}
for s in 'lr':
    S,E,F = [(W@pb[n+'_'+s].matrix).translation for n in ('thigh','calf','foot')]
    flex = math.degrees((E-S).angle(F-E))
    u = (F-S).normalized()
    pole = world['calf_'+s].translation-world['thigh_'+s].translation
    forward = pole-u*pole.dot(u)
    offset = E-S-u*(E-S).dot(u)
    lengths = [abs((E-S).length-pb['thigh_'+s].bone.length),abs((F-E).length-pb['calf_'+s].bone.length)]
    feet_error = error(W@pb['foot_'+s].matrix,Matrix(build_doc['winner']['feet'][s]))
    legs[s] = {'knee_flex_deg':flex,'original_bend_side_dot':offset.dot(forward),
               'length_errors_m':lengths,'feet_error':feet_error}
    require('soft_forward_knee_'+s,abs(flex-12)<.002 and offset.dot(forward)>0,legs[s])
    require('original_leg_lengths_'+s,max(lengths)<2e-5,lengths)
    require('declared_sole_'+s,feet_error<2e-5,feet_error)
new_spacing = ((W@pb['foot_l'].matrix).translation-(W@pb['foot_r'].matrix).translation).length
require('closer_feet',new_spacing<old_foot_spacing,{'old':old_foot_spacing,'new':new_spacing})
geometry = helpers.geometry(rig,source_skin)
coat=c.evaluated_triangles(['Byzantine_Quilted_Cuirass'],rig)
for s in 'lr':
    equipped=helpers.crossed(c.evaluated_triangles(['Male_Peasant_Arms','Byzantine_Padded_Sleeve_'+s.upper()],rig,s,distal=True),coat)
    geometry[s]['source_equipped_coat_crossing_faces']=len(source_equipped[s])
    geometry[s]['current_equipped_coat_crossing_faces']=len(equipped)
    geometry[s]['new_equipped_coat_crossing_faces_vs_original']=[list(f) for f in sorted(equipped-source_equipped[s])]
selected_pass = (not any(geometry[s]['new_skin_faces_vs_original'] for s in 'lr')
                 and not any(geometry[s][pair][kind] for s in 'lr' for pair in ('shield','full_arm_shield')
                             for kind in ('crossing','coplanar_overlap','touching','degenerate'))
                 and not any(geometry['shield_cuirass']['narrow_phase'][kind]
                             for kind in ('crossing','coplanar_overlap','touching','degenerate')))
require('selected_new_skin_and_shield_geometry',selected_pass,geometry)
blade_z = min((T@v.co).z for v in bpy.data.objects[helpers.TOOL].data.vertices if v.index>=32)
require('shallow_blade_ground_entry',-.10<blade_z<0,blade_z)
arm_positions = {s:{n:list((W@pb[n+'_'+s].matrix).translation) for n in ('upperarm','lowerarm','hand')} for s in 'lr'}
report = {'schema':'hoplite_r41_saved_static_reference/1','passed':not fail,'failures':fail,
          'scope':'One saved/reopened pre-lift pose; same-agent verification, no motion/author approval.',
          'source':ref(source),'seed':ref(seed),'candidate':ref(candidate),'build':ref(build),'checker':ref(Path(__file__)),
          'native_guard':audit,'grip_errors':grips,'legs':legs,'arm_positions':arm_positions,
          'shield_mount_error':shield_error,'foot_spacing_old_m':old_foot_spacing,'foot_spacing_new_m':new_spacing,
          'shaft_pitch_deg':math.degrees(math.asin(abs(T.col[2].z))),'blade_low_z_m':blade_z,
          'actual_pelvis_to_neck_inclination_deg':math.degrees(((W@pb['neck_01'].matrix).translation-(W@pb['pelvis'].matrix).translation).angle(Vector((0,0,1)))),
          'geometry':geometry,'author_approved':False,'installed':False,
          'limitations':['LEFT sleeve/coat overlaps remain separately reported; no universal costume or containment clearance claim.',
                         'Both forearm supination values are near the existing65degree caps; this is not a safe interpolated-motion certificate.',
                         'Hip/ankle clinical ranges, skin strain and exact3D reconstruction from one photograph are not certified.',
                         'The upright initial hold remains unresolved; this photograph depicts pre-lift.']}
out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('R41_SAVED_REFERENCE',report['passed'],len(fail),sha(out),flush=True)
