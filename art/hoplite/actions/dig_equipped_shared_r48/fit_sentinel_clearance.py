"""Only increase fixed kit stand-off 2cm; body/tool/dirt remain untouched."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=OUT/'sentinel_transfer.json';r=json.loads(p.read_bytes());source=ROOT/r['candidate']['path'];assert sha(source)==r['candidate']['sha256'];assert source.name=='sentinel_dig_trial2.blend'
(OUT/'sentinel_clearance2_transfer.json').write_bytes(p.read_bytes());(OUT/'sentinel_clearance2_checks.json').write_bytes((OUT/'sentinel_saved_checks.json').read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene;scene.frame_set(1);rig=bpy.data.objects[r['rig']];spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
points=np.array([list(bpy.data.objects[n].matrix_world@v.co) for n in r['shield_parts'] for v in bpy.data.objects[n].data.vertices]);mean=points.mean(axis=0);_,vec=np.linalg.eigh((points-mean).T@(points-mean));normal=Vector(vec[:,0]);centre=Vector(mean)
if normal.dot(centre-spine.translation)<0:normal=-normal
offset=spine.inverted().to_3x3()@normal*.02;mounts={n:Matrix(m) for n,m in r['spine_mounts'].items()}
for n,m in mounts.items():m.translation+=offset;bpy.data.objects[n].animation_data_clear()
prior={}
for f in range(1,386):
 scene.frame_set(f);spine=rig.matrix_world@rig.pose.bones['spine_02'].matrix
 for n,m in mounts.items():
  o=bpy.data.objects[n];o.matrix_world=spine@m
  if n in prior and o.rotation_quaternion.dot(prior[n])<0:o.rotation_quaternion.negate()
  prior[n]=o.rotation_quaternion.copy()
  for path in ('location','rotation_quaternion','scale'):o.keyframe_insert(path,frame=f)
for n in mounts:
 for fc in bpy.data.objects[n].animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(1);dest=OUT/'sentinel_dig_trial3.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
r.update(candidate={'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)},spine_mounts={n:[list(row) for row in m] for n,m in mounts.items()},clearance_revision={'from':str(source.relative_to(ROOT)),'sha256':sha(source),'additional_fixed_stand_off_m':.02,'reason':'Two actual kit/body triangle witnesses during dump at frame289; increase assembly stand-off, no body refit.'})
p.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
