"""Reopen the actual candidate and inspect nonempty equipped hand surfaces."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args=[Path(p).resolve() for p in sys.argv[sys.argv.index("--")+1:]]
source,output=args[:2]
reference=None
if len(args)>2:
    bpy.ops.wm.open_mainfile(filepath=str(args[2]))
    reference={b.name:{"length":b.length,"matrix":np.array(b.matrix_local)} for b in bpy.data.objects["Templar"].data.bones}
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
# Viewport-disabled objects can retain identity matrices until render evaluation.
for obj in scene.objects:
    if not obj.hide_render:
        obj.hide_viewport=False
        obj.hide_set(False)
scene.frame_set(scene.frame_current);bpy.context.view_layer.update()
body=bpy.data.objects["Body"];shield=bpy.data.objects["Shield"]
deps=bpy.context.evaluated_depsgraph_get()
ev=body.evaluated_get(deps);skin=ev.to_mesh();skin.calc_loop_triangles()
indices={g.index for g in body.vertex_groups if "LeftHand" in g.name}
selected={v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in indices)>.1}
hand_faces=[tuple(t.vertices) for t in skin.loop_triangles if all(i in selected for i in t.vertices)]
assert selected and hand_faces
co=[ev.matrix_world@v.co for v in skin.vertices]
hand=BVHTree.FromPolygons(co,hand_faces,all_triangles=True)
se=shield.evaluated_get(deps);board=se.to_mesh();board.calc_loop_triangles()
front=[tuple(t.vertices) for t in board.loop_triangles if board.polygons[t.polygon_index].material_index==1]
assert front
board_world=[se.matrix_world@v.co for v in board.vertices]
tree=BVHTree.FromPolygons(board_world,front,all_triangles=True)
hits=hand.overlap(tree)
inverse=se.matrix_world.inverted()
direction=(se.matrix_world.to_3x3()@Vector((0,1,0))).normalized()
covered=[];intruding=[]
for index in selected:
    local=inverse@co[index]
    origin=se.matrix_world@Vector((local.x,-10,local.z))
    point,normal,face,distance=tree.ray_cast(origin,direction)
    if point is not None:
        signed=direction.dot(co[index]-point)
        covered.append(index)
        if signed<-.002:intruding.append({"vertex":index,"front_depth_m":-signed})
assert covered,"Hand selection has no projected coverage on the painted board"
camera=scene.camera
ray_rows=[]
for x,y in ((352,329),(346,328),(350,324),(356,330)):
    origin=camera.location+camera.matrix_world.to_3x3()@Vector(((x/640-.5)*camera.data.ortho_scale,(.5-y/640)*camera.data.ortho_scale,0))
    direction=camera.matrix_world.to_3x3()@Vector((0,0,-1))
    hit,point,normal,face,obj,_=scene.ray_cast(deps,origin,direction)
    ray_rows.append({"pixel":[x,y],"object":obj.name if obj else None,"face":face})
result={"state":"PROPOSED","coverage":"One static reopened candidate, actual left-hand skin and painted shield board only",
        "left_hand_vertices":len(selected),"left_hand_triangles":len(hand_faces),"painted_board_triangles":len(front),
        "hand_board_surface_crossings":len(hits),"close_view_rays":ray_rows,
        "projected_hand_vertices_on_board":len(covered),"hand_vertices_in_front_of_board":len(intruding),
        "max_hand_front_depth_m":max((r["front_depth_m"] for r in intruding),default=0)}
if reference:
    rig=bpy.data.objects["Templar"]
    assert set(reference)==set(rig.data.bones.keys()) and reference
    result["bone_integrity"]={"bones":len(reference),
        "rest_matrix_max_delta":max(float(np.max(np.abs(np.array(b.matrix_local)-reference[b.name]["matrix"]))) for b in rig.data.bones),
        "posed_length_max_relative_delta":max(abs((rig.matrix_world.to_3x3()@(b.tail-b.head)).length/(reference[b.name]["length"]*.4)-1) for b in rig.pose.bones),
        "local_scale_max_delta":max(abs(v-1) for b in rig.pose.bones for v in b.scale)}
    assert result["bone_integrity"]["rest_matrix_max_delta"]==0
    assert result["bone_integrity"]["posed_length_max_relative_delta"]<.00001
    assert result["bone_integrity"]["local_scale_max_delta"]<.00001
output.write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result),flush=True)
assert len(hits)==0,f"{len(hits)} actual hand/painted-board surface crossings"
assert not intruding,f"{len(intruding)} actual hand vertices in front of the painted board"
ev.to_mesh_clear();se.to_mesh_clear()
