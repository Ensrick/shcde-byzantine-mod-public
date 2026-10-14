"""Actual equipped round board/rim against complete visible body/horse/cloth."""
from pathlib import Path
import bpy,sys,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(H.parent/'relaxed_idle_r109'));import native as n
sys.path.insert(0,str(R/'art/cataphract/review/shield_collision_r71'));from contact_geometry import crossing_pairs
rec=n.read(H/'fit_receipt.json');p=R/rec['scene'];assert n.sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
boards=['R97_R72_10_00','R97_R72_10_01'];targets=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()and o.name not in boards and o.name!='Ground'];assert len(targets)>20
rows=[]
for frame in [0,24,48,72,96,120,144]:
 s.frame_set(frame);bpy.context.view_layer.update();surfaces={o.name:n.gk.world_mesh(o)for o in targets};trees={name:BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)for name,(v,t)in surfaces.items()};hits=[]
 for name in boards:
  v,t=n.gk.world_mesh(bpy.data.objects[name]);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  for other,(q,tt)in surfaces.items():
   pairs=tree.overlap(trees[other]);cross=crossing_pairs(v,t,q,tt,pairs)
   if cross:hits.append({'board':name,'target':other,'crossing_pairs':cross})
 hand=bpy.data.objects['Cataphract_Varangian_Gloved_Hands_R2'];q,t=surfaces[hand.name];ht=trees[hand.name]
 grip=bpy.data.objects['R114_Round_Actual_Palm_Grip'];points=grip.data.splines[0].points;center=(grip.matrix_world@Vector(points[1].co[:3])+grip.matrix_world@Vector(points[2].co[:3]))/2
 rows.append({'frame':frame,'actual_grip_bar_center_to_hand_surface_m':float(ht.find_nearest(center)[3]),'body_horse_armor_cloth_crossings':hits})
result={'scene_sha256':rec['scene_sha256'],'actual_visible_targets':[o.name for o in targets],'frames':rows,'limitations':'Seven saved equipped phases. Triangle crossings, not continuous collision or containment proof. Original leather supports intentionally contact the held hand/brace; not a blanket zero-contact claim.'}
(H/'complete_surface_checks.json').write_text(json.dumps(result,indent=2)+'\n')
assert all(not x['body_horse_armor_cloth_crossings']for x in rows),result['frames']
assert max(x['actual_grip_bar_center_to_hand_surface_m']for x in rows)<.015
print('## R114 equipped board/rim checks clear',len(targets),'actual targets',len(rows),'phases; actual grip-bar maximum hand distance',max(x['actual_grip_bar_center_to_hand_surface_m']for x in rows),flush=True)
