"""Fit-only still proof on the private Cataphract snapshot."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent
sys.path[:0]=[str(HERE),str(R/'art/tools')]
from fit import load,OUT,mesh_sha
import gear_kit as gk
import anim_cookbook as ac
OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];before=np.array([list(map(list,b.matrix_basis)) for b in rig.pose.bones])
torso,report=load(rig);bpy.context.view_layer.update()
assert np.array_equal(before,np.array([list(map(list,b.matrix_basis)) for b in rig.pose.bones]))
report['pose_drift']=0
report['torso_bounds_world']=np.array(ac.world_mesh(torso)[0]).min(0).tolist(),np.array(ac.world_mesh(torso)[0]).max(0).tolist()
(OUT/'fit_probe.json').write_text(json.dumps(report,indent=2));print('## fitted donor',report,flush=True)
cam=gk.ensure_camera('Cataphract_Rider_Torso_R1')
tt=rig.parent.parent;cameras=json.loads((R/'art/cataphract/review/rest_idle_r1/manifest.json').read_text())['cameras']
for f in (3,5,7,4):
 tt.rotation_euler.z=math.radians((3-f)*45);bpy.context.view_layer.update()
 head=rig.matrix_world@rig.pose.bones['spine_03'].head
 gk.aim_camera(cam,head+Vector((0,0,.00)),Vector((0,math.cos(math.radians(30)),-.5)),1.25)
 gk.render_png(cam,str(OUT/f'_work/torso_f{f}.png'),(640,640))
tt.rotation_euler.z=0;bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_varangian_torso_fit.blend'))
print('## saved fitted rider',flush=True)
