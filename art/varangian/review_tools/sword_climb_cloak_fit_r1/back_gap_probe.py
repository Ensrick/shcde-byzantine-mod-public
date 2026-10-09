"""Original shield/torso contacts and current seam's actual body/shield gap."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
assert sha(SOURCE)==SOURCE_SHA;bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rows=[]
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@x.co for x in me.vertices];t=[tuple(x.vertices) for x in me.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(v,t,all_triangles=True)
for f in range(145):
 sc.frame_set(f);bpy.context.view_layer.update();shield=tree(bpy.data.objects['Varangian_Core_sword_shield_Shield']);body=tree(bpy.data.objects['Varangian_Armour_Torso']);pairs=shield.overlap(body)
 if pairs:rows.append(dict(frame=f,triangle_pairs=len(pairs)))
sc.frame_set(0);bpy.context.view_layer.update();chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;body=tree(bpy.data.objects['Varangian_Armour_Torso']);shield=tree(bpy.data.objects['Varangian_Core_sword_shield_Shield']);setup=json.loads((OUT/'climb_setup.json').read_text());gaps=[]
direction=(chest.to_3x3()@Vector((0,0,1))).normalized()
for e in setup['source_cloth']:
 for i in e['pins']:
  p=Vector(e['points'][i]);local=chest.inverted()@p
  if local.z>-.05:continue
  b=body.ray_cast(chest@Vector((local.x,local.y,-.6)),direction,1.2);s=shield.ray_cast(chest@Vector((local.x,local.y,.6)),-direction,1.2)
  if b[0] is not None and s[0] is not None:gaps.append(dict(garment=e['name'],index=i,body_back_z=(chest.inverted()@b[0]).z,shield_inner_z=(chest.inverted()@s[0]).z,gap_m=(b[0]-s[0]).dot(direction)))
record('back_gap_probe.json',dict(source_sha256=SOURCE_SHA,all145_shield_torso_contacts=rows,frame0_seam_gaps=gaps,limits='Actual full surfaces and all integer-frame shield/torso pairs. Ray section gaps at initial seam targets; no other body part or complete containment certification.'))
print('SHIELD_TORSO',len(rows),'MIN_GAP',min((x['gap_m'] for x in gaps),default=None),flush=True)
