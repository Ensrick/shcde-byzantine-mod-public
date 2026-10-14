"""Complete actual native bank; phase review and exact saved receipt required."""
import bpy,json,math,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt_n.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256'];v=json.loads((H/'PHASE_VISUAL_N.json').read_text());assert v['candidate_sha256']==sha(C) and v['state']=='PHASE_SELF_REVIEW_COMPLETE';m=json.loads((O/'manifest_n.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(420,4);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.resolution_x=420;sc.render.resolution_y=480;turn=bpy.data.objects['Shared_Humanoid_Height'];cam=sc.camera;records={}
for view,angle,elev in [('game',45,30),('quarter',45,12),('side',90,10)]:
 folder=O/'frames_n'/view;folder.mkdir(parents=True,exist_ok=False)
 for f in range(65):
  sc.frame_set(f);turn.rotation_euler.z=math.radians(angle);focus=Vector((0,-.05,1.1));a=math.radians(elev);cam.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.9;bpy.context.view_layer.update();comp.shot(folder/f'{f:03d}.png');print('CHOP_NATIVE',view,f,flush=True)
 records[view]={'candidate_sha256':sha(C),'frames':{p.name:sha(p) for p in sorted(folder.glob('*.png'))},'native_frames':65,'resolution':[420,480],'angle':angle,'elevation':elev,'diagnostic_failures':m['failures']};(O/'render_receipt_n.json').write_text(json.dumps(records,indent=2)+'\n')
assert sha(C)==b['candidate_sha256']
