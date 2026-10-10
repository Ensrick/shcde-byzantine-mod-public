import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_relaxed_idle_r1';r=json.loads((O/'build_receipt.json').read_text(encoding='utf-8'));assert hashlib.sha256((O/'candidate.blend').read_bytes()).hexdigest()==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(O/'candidate.blend'),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(420,4);sc=bpy.context.scene;sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];camera=sc.camera;sc.render.resolution_x=420;sc.render.resolution_y=480;folder=O/'pose';folder.mkdir(exist_ok=False)
for facing in range(8):
 sc.frame_set(0);turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.88));a=math.radians(12);camera.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=2.5;bpy.context.view_layer.update();comp.shot(folder/f'{facing}.png')
print('IDLE_POSE_VIEWS_COMPLETE',flush=True)
