"""Actual contact samples and native clear/inside/equipped connection views."""
import bpy,json,hashlib,importlib.util
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/left_arm_connection_r1';C=O/'candidate_d.blend';manifest=json.loads((O/'manifest_d.json').read_text())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];weights=[{g.group:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,weights
def tree(o):v,t,w=surface(o);return BVHTree.FromPolygons(v,t,all_triangles=True)
assert sha(C)==manifest['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(C),load_ui=False);sc=bpy.context.scene;rows=[]
for frame in [0,18,26,40,90]:
 sc.frame_set(frame);bpy.context.view_layer.update();contacts={}
 for target in ['Varangian_Armour_BG','Varangian_Armour_Torso','Walk R2 cloak | Back mantle','Walk R2 cloak | Shoulder wrap','CC0_Head_Only']:
  obj=bpy.data.objects.get(target)
  if obj and not obj.hide_render:
   body=tree(obj);contacts[target]={name:len(body.overlap(tree(bpy.data.objects[name]))) for name in manifest['new_hardware']}
 rows.append({'frame':frame,'actual_hardware_body_surface_pairs':contacts});print('ADDITIONAL_CONTACTS',json.dumps(rows[-1]),flush=True)
(O/'additional_contacts_d.json').write_text(json.dumps({'candidate_sha256':sha(C),'rows':rows,'limits':'Actual sampled surface crossings; no continuous or containment certification'},indent=2)+chr(10))
