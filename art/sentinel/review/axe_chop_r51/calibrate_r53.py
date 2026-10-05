"""Calibration: does the approved Vanguard R53 clear its own torso?

Run on the R53 scene. Reports the height parent's scale, then at chosen frames
counts raw triangle-pair crossings between the Vanguard's right arm (padded
sleeve, scale arm, skin; rig -X side) and its torso armour, body, collar,
helmet and head. Same raw method as locate.py, no seam permissions, so the
counts compare like for like with the Sentinel's locate.py output.
Writes r53_calibration.json. Nothing is saved to the scene.
"""
import json, sys
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ARM = ('Byzantine_Padded_Sleeve_R', 'Male_Peasant_Arms', 'Vanguard_Leather_Scale_Arms_R24_R')
TARGETS = ('Vanguard_Fantasy_Scale_Torso_Skirt_R17', 'Male_Peasant_Body', 'Vanguard_Neck_Collar_Fit_R29',
           'Vanguard_War_Helmet', 'CC0_Head_Only')


def tree(ob, keep_right=False, rig=None):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    co = [ob.matrix_world @ v.co for v in me.vertices]
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    if keep_right:
        inv = rig.matrix_world.inverted()
        tris = [t for t in tris if sum((inv @ co[i]).x for i in t) / 3 < -0.12]
    return BVHTree.FromPolygons(co, tris, all_triangles=True), len(tris)


def main():
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    rig.animation_data.action = bpy.data.actions['Vanguard_Mild_Elbow_Extension_Cut_R53']
    h = bpy.data.objects.get('Shared_Humanoid_Height')
    info = {'height_parent_scale': list(h.matrix_world.to_scale()) if h else None,
            'rig_parent': rig.parent.name if rig.parent else None,
            'rig_world_scale': list(rig.matrix_world.to_scale()), 'frames': {}}
    names = [o.name for o in bpy.data.objects]
    for f in (1, 7, 13, 16, 19, 22, 25, 28, 31, 37, 43, 49):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        rows = {}
        for a in ARM:
            if a not in names:
                continue
            at, n = tree(bpy.data.objects[a], True, rig)
            for t in TARGETS:
                if t not in names:
                    continue
                tt, _ = tree(bpy.data.objects[t])
                c = len(at.overlap(tt))
                if c:
                    rows[f'{a}->{t}'] = c
        info['frames'][f] = rows
        print('R53 CAL', f, sum(rows.values()), rows, flush=True)
    (HERE / 'r53_calibration.json').write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print('R53 CAL scale', info['height_parent_scale'], info['rig_parent'], info['rig_world_scale'], flush=True)


main()
