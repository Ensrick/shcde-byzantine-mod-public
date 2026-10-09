"""Read-only rendered mesh transport versus root/head skeleton, with native camera."""
import bpy,sys,json,importlib.util,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
r=json.loads((OUT/'manifest.json').read_text());assert ACTION=='climb' and sha(OUT/r['candidate'])==r['candidate_sha256']
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(400,6)
sc.camera.animation_data_clear();sc.camera.parent=None;focus=Vector((0,-.5,1.5));sc.camera.location=focus+Vector((0,-6,2));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=2.9
names=['CC0_Head_Only','Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','Varangian_Helmet_Steel'];rows=[]
inventory={o.name:dict(parent=o.parent.name if o.parent else None,animation=o.animation_data.action.name if o.animation_data and o.animation_data.action else None,constraints=[(c.name,c.type) for c in o.constraints],modifiers=[(m.name,m.type,getattr(getattr(m,'object',None),'name',None)) for m in o.modifiers]) for o in sc.objects if o.type=='MESH' and not o.hide_render}
for f in (0,1,72,96,108,143,144):
 sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();meshes={}
 for n in names:
  e=bpy.data.objects[n].evaluated_get(dg);m=e.to_mesh();v=[e.matrix_world@p.co for p in m.vertices];e.to_mesh_clear();center=sum(v,Vector())/len(v);meshes[n]=dict(center_world=list(center),center_camera=list(world_to_camera_view(sc,sc.camera,center)),minimum_z=min(p.z for p in v),maximum_z=max(p.z for p in v))
 rows.append(dict(frame=f,root=list((rig.matrix_world@rig.pose.bones['root'].matrix).translation),neck=list(rig.matrix_world@rig.pose.bones['neck_01'].head),meshes=meshes,camera=[list(x) for x in sc.camera.matrix_world]))
record('visible_transport_audit.json',dict(candidate_sha256=r['candidate_sha256'],rows=rows,inventory=inventory,limits='Seven native phases; actual rendered mesh evaluated world geometry. Skeleton movement alone cannot prove visible mesh ascent. No action changes.'))
print('VISIBLE_TRANSPORT',rows,flush=True)
