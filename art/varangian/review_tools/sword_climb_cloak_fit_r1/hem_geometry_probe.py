"""Reopened frozen-key coordinates versus actual evaluated cloth and BVH indices."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.context.view_layer.update();o=bpy.data.objects['Fitted climbing cloak | Back mantle'];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();points=[e.matrix_world@v.co for v in m.vertices];N=len(o.data.vertices);key=[v.co.copy() for v in o.data.shape_keys.key_blocks['Native cloth 000'].data];error=[(a-b).length for a,b in zip(key,points[:N])];e.to_mesh_clear()
test=BVHTree.FromPolygons([Vector((0,0,0)),Vector((1,0,0)),Vector((1,1,0)),Vector((0,1,0)),Vector((2,0,0)),Vector((3,0,0)),Vector((3,1,0)),Vector((2,1,0))],[(0,1,2,3),(4,5,6,7)])
record('hem_geometry_probe.json',dict(candidate_sha256=r['candidate_sha256'],maximum_key_to_actual_world_difference_m=max(error),object_matrix=[list(row) for row in o.matrix_world],key0_first=list(key[0]),actual_first=list(points[0]),quad_bvh_second_face_index=test.ray_cast(Vector((2.8,.2,1)),Vector((0,0,-1)))[2],vertex_count=N))
print(json.loads((OUT/'hem_geometry_probe.json').read_text()),flush=True)
