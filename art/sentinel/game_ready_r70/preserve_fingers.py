"""Preserve all original finger controls, including weighted terminal bones."""
import bpy,hashlib,json,math
from pathlib import Path
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ROOT=Path('D:/CodexArtReviews/sentinel_game_ready_r70')
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
source=read(UNIT/'review/axe_varangian_r69/fitted.json');assert sha(Path(source['candidate']))==source['candidate_sha256']
original=read(UNIT/'review/alert_elbow_open_r39/alert_base.json')['basis']
bpy.ops.wm.open_mainfile(filepath=source['candidate'],load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];action=bpy.data.actions[source['candidate_action']]
prefix=('index_','middle_','pinky_','ring_','thumb_')
digits={n:Matrix(mat) for n,mat in original.items() if n.startswith(prefix)}
assert len(digits)==40 and all(n in rig.pose.bones for n in digits)
def bind(ac):
    rig.animation_data.action=ac
    if ac.slots:rig.animation_data.action_slot=ac.slots[0]
def sample(ac):
    bind(ac);out=[]
    for p in range(65):
        t=1+48*p/64;bpy.context.scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
        out.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
    return out
before=sample(action)
errors={n:max(abs(before[0][n][i][j]-mat[i][j]) for i in range(4) for j in range(4)) for n,mat in digits.items()}
assert any(error>.1 for error in errors.values()),'Expected RED: R69 donor terminal fingers differ from original'
print('RED original finger preservation:',{n:e for n,e in errors.items() if e>.1},flush=True)
fixed=action.copy();fixed.name='Sentinel_Varangian_Original_Fingers_R70'
for p in range(65):
    t=1+48*p/64;rig.animation_data.action=None
    for name,mat in digits.items():
        bone=rig.pose.bones[name];bone.rotation_mode='QUATERNION'
        bone.matrix_basis=Matrix.LocRotScale(mat.translation,mat.to_quaternion().normalized(),Vector((1,1,1)))
    bind(fixed)
    for name in digits:
        bone=rig.pose.bones[name]
        for prop in ('location','rotation_quaternion','scale'):bone.keyframe_insert(prop,frame=t,group=name)
for curve in fixed.fcurves:
    if any(curve.data_path.startswith(f'pose.bones["{name}"]') for name in digits):
        for key in curve.keyframe_points:key.interpolation='LINEAR'
after=sample(fixed)
body_error=max(abs(row[n][i][j]-before[p][n][i][j]) for p,row in enumerate(after) for n in row if n not in digits for i in range(4) for j in range(4))
finger_error=max(abs(row[n][i][j]-mat[i][j]) for row in after for n,mat in digits.items() for i in range(4) for j in range(4))
assert body_error<2e-5 and finger_error<2e-5,(body_error,finger_error)
path=ROOT/'Sentinel_Varangian_Original_Fingers_R70.blend'
bpy.context.scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(path),check_existing=False)
source.update(candidate=str(path),candidate_sha256=sha(path),candidate_action=fixed.name,
    protected_motion_source='art/sentinel/review/axe_varangian_r69/approval.json',
    finger_preservation={'count':40,'includes_weighted_terminal_controls':True,'body_error':body_error,'finger_error':finger_error,'red_original_errors':errors},
    approval='author_requested_in_game_review_current_motion_preserved_original_fingers_restored')
(HERE/'fitted.json').write_text(json.dumps(source,indent=2)+'\n',encoding='utf-8')
(ROOT/'fitted.json').write_text(json.dumps(source,indent=2)+'\n',encoding='utf-8')
assert sha(Path('D:/CodexArtReviews/sentinel_axe_varangian_r69/Sentinel_Varangian_Overhead_R69.blend'))==read(UNIT/'review/axe_varangian_r69/fitted.json')['candidate_sha256']
print('GREEN full original fingers; body motion unchanged',body_error,finger_error,source['candidate_sha256'],flush=True)
