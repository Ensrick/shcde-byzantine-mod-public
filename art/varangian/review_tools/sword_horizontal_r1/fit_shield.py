"""Make room for the horizontal follow-through without changing the sword arm."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Matrix
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_horizontal_r1'
r=json.loads((OUT/'manifest.json').read_text());source=OUT/r['candidate']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)==r['candidate_sha256']
checkpoint=OUT/(source.name+'.before-shield-fit')
if not checkpoint.exists():checkpoint.write_bytes(source.read_bytes())
assert sha(checkpoint)==r.get('body_before_shield_fit_sha256',r['candidate_sha256'])
failed=OUT/(source.name+'.shield-fit-v1')
if sha(source)!=sha(checkpoint) and not failed.exists():failed.write_bytes(source.read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(checkpoint),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];mount=Matrix(r['mounts'][shield.name])
for o in sc.objects:
    for mod in o.modifiers:
        if mod.type=='COLLISION':mod.show_viewport=False;mod.show_render=False
def smooth(u):return u*u*(3-2*u)
def amount(t):
    if t<=61 or t>=105:return 0
    if t<73:return smooth((t-61)/12)
    if t<=85:return 1
    return 1-smooth((t-85)/20)
previous=None;previous_prop=None;rows=[]
for i in range(289):
    t=1+i*.5;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
    upper=rig.pose.bones['upperarm_l'];pivot=upper.head.copy();oldloc=upper.location.copy();oldscale=upper.scale.copy()
    a=amount(t);upper.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(30*a),4,'Z')@Matrix.Rotation(math.radians(-15*a),4,'Y')@Matrix.Rotation(math.radians(15*a),4,'X')@Matrix.Translation(-pivot)@upper.matrix
    bpy.context.view_layer.update()
    assert (upper.location-oldloc).length<1e-5 and (upper.scale-oldscale).length<1e-5
    q=upper.rotation_quaternion.copy();q.make_compatible(previous or q);previous=q.copy();upper.rotation_quaternion=q;upper.keyframe_insert('rotation_quaternion',frame=t)
    m=turn.matrix_world.inverted()@rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@mount
    l,q,s=m.decompose();q.make_compatible(previous_prop or q);previous_prop=q.copy();shield.location=l;shield.rotation_quaternion=q;shield.scale=s
    for path in ('location','rotation_quaternion','scale'):shield.keyframe_insert(path,frame=t)
    rows.append({'frame':t,'correction_weight':a})
for action in (rig.animation_data.action,shield.animation_data.action):
    for fc in action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=False)
r.update({'candidate_sha256':sha(source),'body_before_shield_fit_sha256':sha(checkpoint),
    'shield_fit':'Whole left upper arm rotates X15/Y-15/Z30 degrees in armature space, smooth weight 61-73, held through85, fades by105. Forearm/wrist/grip local bases unchanged; shield rigidly remounted.',
    'protected_left_arm_bones':[n for n in r['protected_left_arm_bones'] if n!='upperarm_l'],
    'allowed_changes':'Approved donor body/right arm/hand; original Varangian fingers; left upper arm fits the shield during follow-through, its forearm/wrist local bases retained. Guard blends, coherent accelerating delivery, rigid edge roll and fresh native cloak.'})
(OUT/'manifest.json').write_text(json.dumps(r,indent=2));(OUT/'shield_fit.json').write_text(json.dumps({'candidate_sha256':r['candidate_sha256'],'rows':rows},indent=2))
print('SHIELD_FIT_READY',r['candidate_sha256'],flush=True)
