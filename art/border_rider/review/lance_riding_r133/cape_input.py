"""Transport the approved R130 settled cape onto the current riding chest."""
import bpy,json,sys,hashlib,numpy as np
from mathutils import Matrix,Vector
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];sys.path.insert(0,str(O));from build import co
native=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Gaze_Native_R130.blend'
equipped=R/'art/border_rider/review/head_target_r130/_work/Border_Rider_Medium_Target_Gaze_R130.blend'
bpy.ops.wm.open_mainfile(filepath=str(native));bpy.context.scene.frame_set(1)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];anchor=rig.matrix_world@rig.pose.bones['spine_03'].matrix
bpy.ops.wm.open_mainfile(filepath=str(equipped));sc=bpy.context.scene;sc.frame_set(sc.frame_start)
cape=bpy.data.objects['BR_R89_Loop_Fitted_Cloth']
for mod in list(cape.modifiers):cape.modifiers.remove(mod)
points=co(cape);assert points.shape==(735,3)
rec=json.loads((O/'build_receipt.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(R/rec['candidate']));bpy.context.scene.frame_set(1)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];transport=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@anchor.inverted()
pattern=np.array([tuple(transport@Vector(v)) for v in points],dtype=np.float32)
dest=O/'_work/cape_input_r133.npz';np.savez_compressed(dest,pattern=pattern)
(O/'cape_input_receipt.json').write_text(json.dumps({'source':equipped.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(equipped.read_bytes()).hexdigest(),'shape':'Approved R130 735-vertex settled lance-rest cape, rigid chest transport only','pattern':dest.relative_to(R).as_posix(),'pattern_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'changed_geometry':False,'fit_limit_m':.09,'author_review':'pending'},indent=2)+'\n')
