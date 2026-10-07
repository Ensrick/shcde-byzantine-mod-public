"""Matched side-camera source/candidate windup and delivery evidence."""
import bpy,importlib.util,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).absolute().parents[4];OUT=ROOT/'art/varangian/review/sword_power_r3'
record=json.loads((OUT/'manifest.json').read_text())
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
for tag,path,frames in [('before',ROOT/record['source_r2'],[41,59]),('after',OUT/record['candidate'],[43,55])]:
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);comp.setup_camera(400,6);sc=bpy.context.scene;sc.cycles.device='CPU'
 comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.use_persistent_data=True
 turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=math.radians(90)
 focus=Vector((0,-.04,1.25));elev=math.radians(10);sc.camera.location=focus+Vector((0,-6*math.cos(elev),6*math.sin(elev)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=3.5
 for phase,f in zip(['windup','delivery'],frames):
  sc.frame_set(f);bpy.context.view_layer.update();comp.shot(OUT/f'{tag}_{phase}.png')
print('MATCHED_COMPARISON_READY',flush=True)
