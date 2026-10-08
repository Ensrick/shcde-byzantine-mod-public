"""Read-only diagnostics for failed checker initialization and camera bounds."""
import bpy,json,sys,math,hashlib
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
HERE=Path(__file__).resolve().parent
m=json.loads((HERE/'manifest.json').read_text(encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=m['scene']);scene=bpy.context.scene
sys.path.insert(0,str(HERE.parents[3]/'art/tools'));import anim_cookbook as ac
ac.play(bpy.data.objects[m['rig']],bpy.data.actions[m['action']]);scene.frame_set(1);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
cam=bpy.data.objects.new('Diagnostic only',bpy.data.cameras.new('Diagnostic only'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.9
focus=Vector((0,0,1.15));az=math.radians(-25);el=math.radians(13);cam.location=focus+Vector((6*math.sin(az)*math.cos(el),-6*math.cos(az)*math.cos(el),6*math.sin(el)));cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
rows=[];dg=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
 if o.type!='MESH' or o.hide_render or o.name=='Ground':continue
 ev=o.evaluated_get(dg);pts=[world_to_camera_view(scene,cam,ev.matrix_world@Vector(p)) for p in ev.bound_box]
 rows.append({'object':o.name,'in_active_scene':o.name in scene.objects,'min_xy':min(min(p.x,p.y) for p in pts),'max_xy':max(max(p.x,p.y) for p in pts),'parent':o.parent.name if o.parent else None,'dimensions':list(ev.dimensions)})
r={'candidate_sha256':m['sha256'],'objects':sorted(rows,key=lambda r:r['min_xy']),'failure':'Bounds of visible object bank exceed camera; inspect object inventory before fitting.', 'checker_failure':'common imports core_common, which captures scene rig at module import; factory-empty check entry has no rig.'}
(HERE/'setup_diagnostics.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
print('Lowest projected bounds',r['objects'][:5],flush=True)
