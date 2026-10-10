import sys
"""Complete native three-view walk bank; scoped immutable candidate."""
import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_adjustment_idles_r2'/sys.argv[-1]
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
r=json.loads((O/'manifest.json').read_text(encoding='utf-8'));assert sha(O/r['candidate'])==r['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(O/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(420,4)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];camera=sc.camera;sc.render.resolution_x=420;sc.render.resolution_y=480
views=[('game',2,30,2.8),('quarter',2,12,2.5),('side',1,10,2.5)];records={}
for name,facing,elev,ortho in views:
 folder=O/'frames'/name;folder.mkdir(parents=True,exist_ok=False)
 for f in range(90):
  sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.88));angle=math.radians(elev);camera.location=focus+Vector((0,-5*math.cos(angle),5*math.sin(angle)));camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=ortho;bpy.context.view_layer.update();comp.shot(folder/f'{f:03d}.png')
  print('IDLE_NATIVE_FRAME',name,f,flush=True)
 records[name]={'candidate_sha256':r['candidate_sha256'],'frames':{p.name:sha(p) for p in sorted(folder.glob('*.png'))},'facing':facing,'elevation':elev,'ortho_scale':ortho,'resolution':[420,480],'camera_matrix':[[float(v) for v in row] for row in camera.matrix_world]}
 (O/'render_receipt.json').write_text(json.dumps(records,indent=2),encoding='utf-8');print('IDLE_NATIVE_VIEW_COMPLETE',name,flush=True)
assert sha(O/r['candidate'])==r['candidate_sha256'];print('IDLE_THREE_VIEW_RENDER_COMPLETE',flush=True)
