"""R91 measurement only: world size of the accepted Cataphract teardrop in its donor scene.

Open the donor blend (teardrop_review_catalog.json chi_rho_gold scene) with the
headless wrapper. Prints the board's world height/width and the objects in its
parent chain; writes nothing into the donor scene.
"""
import sys, json
from pathlib import Path
import bpy
from mathutils import Vector
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'review/teardrop_size_r91'

def world_extent(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi

def main():
    board = bpy.data.objects['Cataphract_Variant_Board']
    local_z = [v.co.z for v in board.data.vertices]
    local_x = [v.co.x for v in board.data.vertices]
    axis_z = board.matrix_world.to_3x3().col[2].length
    axis_x = board.matrix_world.to_3x3().col[0].length
    chain, o = [], board
    while o:
        chain.append(dict(name=o.name, type=o.type, parent_type=o.parent_type, parent_bone=o.parent_bone,
            scale=list(o.matrix_world.to_scale())))
        o = o.parent
    lo, hi = world_extent(board)
    meshes = sorted(((ob.name, ob.dimensions.z) for ob in bpy.data.objects if ob.type == 'MESH'), key=lambda x: -x[1])[:8]
    result = dict(blend=bpy.data.filepath, board_local_long_span=max(local_z)-min(local_z),
        board_local_width_span=max(local_x)-min(local_x), board_world_axis_scale_long=axis_z,
        board_world_axis_scale_width=axis_x,
        carried_face_height_m=(max(local_z)-min(local_z))*axis_z,
        carried_face_width_m=(max(local_x)-min(local_x))*axis_x,
        world_bbox_min=list(lo), world_bbox_max=list(hi), parent_chain=chain, tallest_meshes=meshes)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'cataphract_teardrop_measure.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print('## R91 Cataphract teardrop carried size', round(result['carried_face_height_m'], 4),
        'x', round(result['carried_face_width_m'], 4), 'chain', [c['name'] for c in chain], flush=True)

if __name__ == '__main__':
    main()
