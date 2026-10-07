"""Approved Varangian R4 motion on protected Sentinel gear and original fists."""
import bpy, importlib.util, json, hashlib, math, struct
from pathlib import Path
from mathutils import Matrix, Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1];REPO=UNIT.parents[1]
MEDIA=Path('D:/CodexArtReviews/sentinel_axe_varangian_r69')
DATA=json.loads((MEDIA/'donor_motion.json').read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(DATA['source'])==DATA['source_sha256']
spec=importlib.util.spec_from_file_location('r69_original_fit',UNIT/'review/axe_chop_r51/r51.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
# The existing approved R66 renderer owns the current exact 75% axe recipe.
renderer=UNIT/'game_ready_r66/render.py'
m=type(old)('r69_renderer');m.__file__=str(renderer)
exec(compile(renderer.read_text(encoding='utf-8').split('\ndef main():')[0],str(renderer),'exec'),m.__dict__)
approved=m.Approved('chop');sen=approved.sen
assert all(n in sen.rig.data.bones for n in DATA['rest'])
rest_error=max(abs(sen.rig.data.bones[n].matrix_local[i][j]-mat[i][j]) for n,mat in DATA['rest'].items() for i in range(4) for j in range(4))
assert rest_error<2e-5,('rig rests differ',rest_error)
mesh_hash=lambda ob:hashlib.sha256(b''.join(struct.pack('fff',*v.co) for v in ob.data.vertices)).hexdigest()
protected={o.name:mesh_hash(o) for o in bpy.data.objects if o.type=='MESH'}
sen.rig.animation_data.action=None
digits,digit_source=old.fists(sen)
rows=[]
for source in DATA['basis']:
    basis={n:Matrix(mat) for n,mat in source.items()}
    basis.update({n:mat.copy() for n,mat in digits.items()})
    rows.append(basis)
rows,lift=old.floor(sen,rows)
theta,roll=old.choose_roll(sen,rows)
sen.axe_mount=sen.sock_r@Matrix.Rotation(theta,4,'Z')
sen.held_mount,seat=old.seat_shield(sen,rows)
ACTION='Sentinel_Varangian_R4_Overhead_R69'
sen.rig.animation_data.action=bpy.data.actions.new(ACTION)
previous={}
for phase,basis in enumerate(rows):
    frame=1+48*phase/64
    pose=old.pose(sen,basis);sen.apply(pose);bpy.context.view_layer.update()
    for bone in sen.rig.pose.bones:
        bone.rotation_mode='QUATERNION';q=bone.rotation_quaternion.copy()
        q.make_compatible(previous.get(bone.name,q));bone.rotation_quaternion=q;previous[bone.name]=q.copy()
        for prop in ('location','rotation_quaternion','scale'):bone.keyframe_insert(prop,frame=frame,group=bone.name)
for curve in sen.rig.animation_data.action.fcurves:
    for key in curve.keyframe_points:key.interpolation='LINEAR'
report={'source':DATA['source'],'source_sha256':DATA['source_sha256'],'source_action':DATA['action'],
    'candidate_action':ACTION,'duration_s':1.6,'source_interval':[25,73],'candidate_interval':[1,49],
    'rest_matrix_max_error':rest_error,'original_finger_source':digit_source,'floor_lift':lift,
    'axe_roll':old.a.c.shot.plain(roll),'shield_seat':old.a.c.shot.plain(seat),
    'axe_mount':[list(r) for r in sen.axe_mount],'held_mount':[list(r) for r in sen.held_mount],
    'mesh_changes':[n for n,h in protected.items() if mesh_hash(bpy.data.objects[n])!=h],
    'approval':'candidate_pending_author_review','installed':False}
assert not report['mesh_changes']
scene=bpy.context.scene;scene.render.fps=30;scene.frame_start=1;scene.frame_end=49
scene.frame_set(1);bpy.context.view_layer.update()
old.root.old.show(sen,old.a.frame(sen,old.pose(sen,rows[0]),'walk',0))
scene_path=MEDIA/'Sentinel_Varangian_Overhead_R69.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(scene_path),check_existing=False)
report['candidate']=str(scene_path);report['candidate_sha256']=sha(scene_path)
(MEDIA/'fitted.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('R69 fit',json.dumps({k:report[k] for k in ('rest_matrix_max_error','mesh_changes','candidate_sha256')}),flush=True)
