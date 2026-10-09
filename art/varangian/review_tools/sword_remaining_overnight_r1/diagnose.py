import bpy,sys,json,importlib.util,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Matrix,Vector
r=json.loads((OUT/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene
src=json.loads((ROOT/'art/varangian/review/danish_ladder_climb_r2/vanguard_climb.json').read_text())
result={}
for f in (0,30,72,144):
 sc.frame_set(f);bpy.context.view_layer.update();rows=[]
 for b in rig.pose.bones:
  t=Matrix(src['frames'][f*2]['armature'][b.name]);q=b.matrix.to_quaternion().rotation_difference(t.to_quaternion()).angle
  rows.append(dict(bone=b.name,position_error=(b.matrix.translation-t.translation).length,rotation_error_deg=math.degrees(q),scale=list(b.scale),location=list(b.location),rest_det=b.bone.matrix_local.determinant(),matrix_det=b.matrix.determinant(),constraints=[c.name for c in b.constraints]))
 result[str(f)]=sorted(rows,key=lambda x:x['rotation_error_deg'],reverse=True)[:12]
result['objects']={}
sc.frame_set(0);dg=bpy.context.evaluated_depsgraph_get()
for n in ('Male_Peasant_Body','Varangian_Core_sword_shield_Shield','Varangian_Armour_Torso'):
 o=bpy.data.objects[n];e=o.evaluated_get(dg);m=e.to_mesh();result['objects'][n]=dict(vertices=len(m.vertices),polygons=len(m.polygons),matrix_world=[list(x) for x in e.matrix_world],bounds=[list(x) for x in e.bound_box],modifiers=[(x.name,x.type) for x in o.modifiers]);e.to_mesh_clear()
record('diagnosis.json',result)
spec=importlib.util.spec_from_file_location('production',ROOT/'art/varangian/composite_review/render.py');comp=importlib.util.module_from_spec(spec);spec.loader.exec_module(comp);comp.setup_camera(400,6)
for o in sc.objects:
 if 'cloak |' in o.name:o.hide_render=True
sc.camera.location=(0,-6,3);focus=Vector((0,-.5,1.3));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.camera.data.ortho_scale=3.8
bpy.data.objects['Ground'].hide_render=True
for f in (0,30,72,144):
 sc.frame_set(f);comp.shot(OUT/f'diagnose_verified_{f:03}.png')
print('DIAGNOSIS_READY',flush=True)
