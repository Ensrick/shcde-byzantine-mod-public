"""Camera-only native production rear inspection; never saves the source."""
import bpy, json, math, hashlib, importlib.util, time
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/sword_rear_cloak_review_r1'
C=R/'art/varangian/review/sword_weighted_sword_idle_r5/candidate_a.blend'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
expected='cae204f5a054849e3a41199abc44ff76da3459f52079ab39ea03311af89adf9f'
assert sha(C)==expected
bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(600,4)
sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];camera=sc.camera
vis={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'}
inventory=[{'name':o.name,'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'hide_render':o.hide_render,'parent':o.parent.name if o.parent else None,'parent_bone':o.parent_bone,'modifiers':[{'name':m.name,'type':m.type,'show_viewport':m.show_viewport,'show_render':m.show_render} for m in o.modifiers],'constraints':[{'name':c.name,'type':c.type,'subtarget':getattr(c,'subtarget',None)} for c in o.constraints]} for o in bpy.data.objects if o.type=='MESH' and any(s in o.name.lower() for s in ['cloak','mantle','cape'])]
(O/'cloak_inventory.json').write_text(json.dumps({'candidate_sha256':expected,'objects':inventory,'limit':'Named mesh/attachment inventory only, not new collision or cloth certification.'},indent=2)+'\n')
def pose(f,angle,pixels,size):
 sc.frame_set(f);turn.rotation_euler.z=math.radians(angle);focus=Vector((0,0,.88));elev=math.radians(12);camera.location=focus+Vector((0,-5*math.cos(elev),5*math.sin(elev)));camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=size;sc.render.resolution_x=pixels;sc.render.resolution_y=round(pixels*7/6) if pixels==600 else 480;bpy.context.view_layer.update();assert all(o.hide_render==vis[o.name] for o in bpy.data.objects if o.type=='MESH')
proof=O/'proof';proof.mkdir(exist_ok=False);records=[]
for view,angle in [('rear',180),('rear_quarter',135)]:
 for f in [0,24,56]:
  pose(f,angle,600,2.15);p=proof/f'{view}_{f:03d}.png';comp.shot(p);records.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'frame':f,'turn_degrees':angle,'camera_matrix':[list(x) for x in camera.matrix_world]})
(O/'proof_receipt.json').write_text(json.dumps({'candidate_sha256':expected,'source_unchanged':sha(C)==expected,'all_equipped_visibility_preserved':True,'views':records},indent=2)+'\n');print('REAR_PHASES_READY',flush=True)
gate=H/'PHASE_REVIEW.json'
while not gate.exists():time.sleep(1)
g=json.loads(gate.read_text());assert g['candidate_sha256']==expected and g['state']=='COMPLETE_REAR_PHASE_INSPECTION'
folder=O/'frames';folder.mkdir(exist_ok=False);start=time.monotonic()
for f in range(84):
 pose(f,180,420,2.5);comp.shot(folder/f'{f:03d}.png');print('REAR_NATIVE_FRAME',f,flush=True)
assert sha(C)==expected
(O/'render_receipt.json').write_text(json.dumps({'candidate_sha256':expected,'source_unchanged':True,'all_equipped_visibility_preserved':True,'frames':{p.name:sha(p) for p in sorted(folder.glob('*.png'))},'resolution':[420,480],'fps':30,'turn_degrees':180,'elevation':12,'ortho_scale':2.5,'native_render_seconds':time.monotonic()-start},indent=2)+'\n');print('REAR_NATIVE_RENDER_COMPLETE',flush=True)
