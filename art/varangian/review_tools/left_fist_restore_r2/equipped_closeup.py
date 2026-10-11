"""Frame the evaluated fist surface, with all originally visible gear retained."""
import bpy,json,hashlib,importlib.util
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_fist_restore_r2';C=O/'candidate.blend';m=json.loads((O/'manifest.json').read_text())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(C)==m['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);s=bpy.context.scene;s.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
arms=bpy.data.objects['Male_Peasant_Arms'];groups={g.index for g in arms.vertex_groups if g.name.endswith('_l') and g.name.startswith(('hand','index','middle','ring','pinky','thumb'))};e=arms.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();points=[e.matrix_world@v.co for v in me.vertices if sum(g.weight for g in v.groups if g.group in groups)>.95];e.to_mesh_clear();assert len(points)>1000
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)));hi=Vector(tuple(max(p[i] for p in points) for i in range(3)));focus=(lo+hi)/2
spec=importlib.util.spec_from_file_location('comp',R/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(768,16);s.cycles.device='CPU';comp.rs.set_view(s,comp.CFG['render']['view_transform'],comp.CFG['render']['look']);s.render.resolution_x=768;s.render.resolution_y=720;s.render.use_motion_blur=False;records=[]
for name,d in [('equipped_inner_r2',Vector((.7,1,.35))),('equipped_side_r2',Vector((-1,.1,.35)))]:
 cam=s.camera;cam.location=focus+d.normalized()*3;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.50;bpy.context.view_layer.update();projection=[world_to_camera_view(s,cam,p) for p in points];bounds=[[min(p[i] for p in projection),max(p[i] for p in projection)] for i in range(2)];assert all(.06<a<b<.94 for a,b in bounds)
 f=O/(name+'.png');assert not f.exists();comp.shot(f);records.append({'view':name,'file':f.relative_to(R).as_posix(),'sha256':sha(f),'candidate_sha256':m['candidate_sha256'],'actual_hand_vertices':len(points),'surface_bounds':[list(lo),list(hi)],'focus':list(focus),'projected_bounds':bounds,'scope':'Original equipped visibility retained; frame0 static. Shield support/fitting not corrected.'});print('EQUIPPED_FIST_RENDERED',name,flush=True)
(O/'equipped_render_receipt.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
