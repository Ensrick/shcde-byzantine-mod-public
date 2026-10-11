"""All96 native frames, three equipped views; immutable checked candidate."""
import bpy,json,math,hashlib,importlib.util,time
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_weighted_shield_idle_r4'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
r=json.loads((O/'manifest_b.json').read_text());assert not r['failures'];assert sha(O/r['candidate'])==r['candidate_sha256']
gate=Path(__file__).resolve().parent/'PHASE_VISUAL_B.json';print('WAITING_FOR_COMPLETE_NATIVE_PHASE_SELF_INSPECTION',flush=True)
while not gate.exists():time.sleep(1)
phase=json.loads(gate.read_text());assert phase['candidate_sha256']==r['candidate_sha256'] and phase['state']=='PHASE_SELF_REVIEW_COMPLETE_FULL_ACTION_PENDING'
bpy.ops.wm.open_mainfile(filepath=str(O/r['candidate']),load_ui=False)
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(420,4)
sc=bpy.context.scene;prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
assert any(d.type=='OPTIX' for d in prefs.devices);sc.cycles.device='GPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);turn=bpy.data.objects['Shared_Humanoid_Height'];camera=sc.camera;sc.render.resolution_x=420;sc.render.resolution_y=480;records={};visibility={o.name:o.hide_render for o in bpy.data.objects if o.type=='MESH'}
for name,facing,elev,ortho in [('game',2,30,2.8),('quarter',2,12,2.5),('side',1,10,2.5)]:
 folder=O/'frames_b'/name;folder.mkdir(parents=True,exist_ok=False)
 for f in range(96):
  sc.frame_set(f);turn.rotation_euler.z=math.radians((3-facing)*45);focus=Vector((0,0,.88));angle=math.radians(elev);camera.location=focus+Vector((0,-5*math.cos(angle),5*math.sin(angle)));camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=ortho;bpy.context.view_layer.update();assert all(o.hide_render==visibility[o.name] for o in bpy.data.objects if o.type=='MESH');comp.shot(folder/f'{f:03d}.png');print('SHIELD_NATIVE_FRAME',name,f,flush=True)
 records[name]={'candidate_sha256':r['candidate_sha256'],'frames':{p.name:sha(p) for p in sorted(folder.glob('*.png'))},'facing':facing,'elevation':elev,'ortho_scale':ortho,'resolution':[420,480],'render_device':'Native Cycles OPTIX NVIDIA RTX3080Ti,4samples, no motion blur; local process preferences only','camera_matrix':[[float(v) for v in row] for row in camera.matrix_world]};(O/'render_receipt_b.json').write_text(json.dumps(records,indent=2)+'\n');print('SHIELD_NATIVE_VIEW_COMPLETE',name,flush=True)
assert sha(O/r['candidate'])==r['candidate_sha256'];print('SHIELD_THREE_VIEW_COMPLETE',flush=True)
