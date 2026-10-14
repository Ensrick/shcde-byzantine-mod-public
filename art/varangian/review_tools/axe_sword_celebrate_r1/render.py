import bpy,json,math,hashlib,importlib.util,sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review_gate import require_ready
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_sword_celebrate_r1';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();b=json.loads((O/'build_receipt.json').read_text());C=O/b['candidate'];assert sha(C)==b['candidate_sha256'];checks=json.loads((O/'native_checks.json').read_text());assert checks['candidate_sha256']==sha(C)
require_ready(checks,sha(C))
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(320,4);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;sc.render.resolution_x=320;sc.render.resolution_y=384;turn=bpy.data.objects['Shared_Humanoid_Height'];cam=sc.camera;records={}
def camera(angle,elev,focus=Vector((0,-.05,1.1)),scale=2.9):
 turn.rotation_euler.z=math.radians(angle);a=math.radians(elev);cam.location=focus+Vector((0,-5*math.cos(a),5*math.sin(a)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;bpy.context.view_layer.update()
for view,angle,elev in [('game',45,30),('quarter',45,12),('side',90,10)]:
 folder=O/'frames'/view;folder.mkdir(parents=True,exist_ok=False)
 for f in range(25,156):
  sc.frame_set(f);fr=b['framing'][view];camera(angle,elev,Vector(fr['focus']),fr['ortho_scale']);comp.shot(folder/f'{f:03d}.png');print('SOURCE_REPLAY_NATIVE',view,f,flush=True)
 records[view]={'candidate_sha256':sha(C),'frames':{p.name:sha(p) for p in sorted(folder.glob('*.png'))},'native_frames':131,'resolution':[320,384],'angle':angle,'elevation':elev};(O/'render_receipt.json').write_text(json.dumps(records,indent=2))
folder=O/'proof';folder.mkdir(exist_ok=False);sc.render.resolution_x=480;sc.render.resolution_y=576
for view,angle,elev in [('front',0,10),('side',90,10),('quarter',45,12)]:
 for f in [57,69,93]:
  sc.frame_set(f);fr=b['framing']['side' if view=='side' else 'quarter'];camera(angle,elev,Vector(fr['focus']),fr['ortho_scale']);comp.shot(folder/f'{view}_{f}.png')
for o in bpy.data.objects:
 if o.name.startswith(('Walk R2 cloak |','Left shield |','Chest clasp')) or o.name.startswith('Varangian_Core_sword_shield_Shield'):o.hide_render=True
for f in [57,69,93]:
 sc.frame_set(f);bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];points=[rig.matrix_world@rig.pose.bones[n+'_'+s].head for n in ['upperarm','lowerarm','hand'] for s in 'lr'];up=Vector((0,math.sin(math.radians(10)),math.cos(math.radians(10))));xs=[p.x for p in points];ys=[p.dot(up) for p in points];focus=Vector(((min(xs)+max(xs))/2,0,0))+up*((min(ys)+max(ys))/2);scale=max(1.8,max(ys)-min(ys)+.6,(max(xs)-min(xs)+.6)*576/480);camera(0,10,focus,scale);comp.shot(folder/f'unobstructed_{f}.png')
assert sha(C)==b['candidate_sha256']
