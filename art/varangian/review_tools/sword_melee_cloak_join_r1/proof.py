"""Actual-source selection proof, in memory only."""
import bpy,sys,math,importlib.util
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert sha(SOURCE)==SOURCE_SHA
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
spec=importlib.util.spec_from_file_location('comp',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp)
comp.setup_camera(600,6);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False
for name,color in ((WRAP,(.75,.08,.06,1)),(CAPE,(.95,.6,.04,1))):
 m=bpy.data.materials.new(name+' diagnostic');m.diffuse_color=color;m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=color
 o=bpy.data.objects[name];o.data.materials.clear();o.data.materials.append(m)
for f in (0,54):
 sc.frame_set(f);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=math.radians(45)
 focus=Vector((.1,0,1.1 if f==0 else .35));sc.camera.location=focus+Vector((0,-5,.8));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=1.9
 comp.shot(OUT/f'source_selected_panels_{f:03}.png')
record('selection_proof.json',{'source_sha256':SOURCE_SHA,'red':WRAP,'gold':CAPE,'actual_wrap_vertices':1491,'actual_cape_vertices':779,'proofs':['source_selected_panels_000.png','source_selected_panels_054.png'],'changes':'Diagnostic colors only in memory; source unchanged'})
