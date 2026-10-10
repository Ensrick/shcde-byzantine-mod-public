"""Whole-hand B comparison, matched wider framing for old and neutral wrist."""
import bpy,json,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_fit_r1';report=json.loads((O/'manifest_b.json').read_text(encoding='utf-8'));a=json.loads((O/'manifest.json').read_text(encoding='utf-8'));records=[]
spec=importlib.util.spec_from_file_location('production',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
for case,path,digest in [('b_before',R/a['source'],a['source_sha256']),('b_after',O/'candidate_b.blend',report['candidate_sha256'])]:
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest;bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();comp.setup_camera(768,16);sc.cycles.device='CPU';comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);sc.render.resolution_x=768;sc.render.resolution_y=720;sc.render.use_motion_blur=False
 hidden=[]
 for o in bpy.data.objects:
  if o.type=='MESH' and not o.hide_render and o.name not in ['Male_Peasant_Arms','Varangian_Armour_BG']:
   hidden.append(o.name);o.hide_render=True
 focus=Vector((.265,-.145,.872));camera=sc.camera;folder=O/case;folder.mkdir(exist_ok=False)
 for name,d in [('front_oblique',Vector((-.8,-.7,.5))),('back_oblique',Vector((.6,1,.4))),('side',Vector((-1,.1,.3)))]:
  camera.location=focus+d.normalized()*3;camera.rotation_euler=(focus-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=.34;bpy.context.view_layer.update();p=folder/(name+'.png');comp.shot(p);records.append({'case':case,'view':name,'file':str(p.relative_to(O)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'source_sha256':digest,'hidden':hidden,'focus':list(focus),'camera':[list(x) for x in camera.matrix_world]})
 (O/'render_b_receipt.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print('WHOLE_FIST_B_COMPARISONS_COMPLETE',flush=True)
