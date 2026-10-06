"""Sentinel R54 celebrate: the existing look-2 Sentinel_Celebrate on the current body and gear.

The R48 checkpoint still holds Sentinel_Celebrate (12 keys, one per native phase of the
Archer celebrate block 640-687, played 1-12-1 three times) and the bow's own keyed path
(Sentinel_Bow_Celebrate_Path on Sentinel_Bow_Celebrate), installed with look 2 on
2026-09-28. This renders it with the current bow-mode renderer: body from the action,
bow from its path (converted to rig space), the 75% axe on the belt is not shown.

  blender -b -t 2 --python-exit-code 1 --python look.py
"""
import importlib.util, json, math, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location('r54_belt', HERE.parent / 'belt_axe_r52/belt.py')
belt = importlib.util.module_from_spec(sp)
sp.loader.exec_module(belt)
a, root = belt.a, belt.root
MEDIA = Path('D:/CodexArtReviews/sentinel_celebrate_r54')
OUT = MEDIA / 'out'
OUT.mkdir(parents=True, exist_ok=True)
VIEWS = (('front', 0), ('right', 90), ('quarter', 45))


def main():
    sen = belt.setup()
    rig = sen.rig
    bowpath = bpy.data.objects['Sentinel_Bow_Celebrate']
    root.OUT = OUT
    rows = []
    for k in range(1, 13):
        sen.tt.rotation_euler.z = 0
        rig.animation_data.action = bpy.data.actions['Sentinel_Celebrate']
        bpy.context.scene.frame_set(k)
        bpy.context.view_layer.update()
        p = belt.pose_of(sen)
        bow = rig.matrix_world.inverted() @ bowpath.matrix_world
        rig.animation_data.action = None
        f = a.frame(sen, p, 'walk', k - 1)
        f['bow'] = bow
        f['nock'] = bow @ Vector(a.MOUNT['rest_nock'])
        f['phase'] = k
        carry = p.m['hand_l'] @ Matrix(a.MOUNT['bow_mount'])
        rows.append({'phase': k, 'bow_vs_fist_carry_m': (bow.translation - carry.translation).length})
        for view, angle in VIEWS:
            root.render(sen, f, 'old_' + view, angle)
        print('R54 OLD', k, round(rows[-1]['bow_vs_fist_carry_m'], 3), flush=True)
    (HERE / 'old_look.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')


main()
