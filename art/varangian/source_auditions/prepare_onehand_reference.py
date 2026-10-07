"""Prepare the unchanged original KayKit horizontal cut under sprite lighting.

Headless Blender entry; output only to the supplied new review directory.
No Varangian scene, animation, rig or shared renderer is edited.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).absolute().parents[3]
ACTION = '1H_Melee_Attack_Slice_Horizontal'
SOURCE = ROOT / 'art/reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb'
EXPECTED = '60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168'
HIDE = ['1H_Sword_Offhand', '2H_Sword', 'Badge_Shield', 'Rectangle_Shield', 'Spike_Shield']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.out.absolute()
    assert not out.exists(), 'Use a new preparation directory; preserve prior outputs'
    assert sha(SOURCE) == EXPECTED
    license_path = SOURCE.with_name('LICENSE.txt')
    assert 'Creative Commons Zero, CC0' in license_path.read_text()
    out.mkdir(parents=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    sc.render.fps_base = 1
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    rigs = [o for o in sc.objects if o.type == 'ARMATURE']
    assert len(rigs) == 1
    rig = rigs[0]
    sys.path.insert(0, str(ROOT / 'art/reference_workflow/renderer'))
    from blender_worker import bind
    action = bpy.data.actions[ACTION]
    slot = bind(rig, action)
    for name in HIDE:
        o = bpy.data.objects[name]
        o.hide_render = True
        o.hide_set(True)
    assert not bpy.data.objects['1H_Sword'].hide_render
    assert not bpy.data.objects['Round_Shield'].hide_render

    module_path = ROOT / 'art/varangian/composite_review/render.py'
    spec = importlib.util.spec_from_file_location('varangian_production_reference_lights', module_path)
    comp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(comp)
    comp.setup_camera(320, 4)
    sc.cycles.device = 'CPU'
    sc.render.use_motion_blur = False
    comp.rs.set_view(sc, comp.CFG['render']['view_transform'], comp.CFG['render']['look'])
    sc.frame_start = int(action.frame_range[0])
    sc.frame_end = int(action.frame_range[1])
    sc.frame_set(sc.frame_start)
    bpy.context.preferences.filepaths.save_version = 0
    scene_path = out / 'Original_KayKit_OneHand_Horizontal_Cycles.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path), compress=False)
    assert sha(SOURCE) == EXPECTED
    record = {
        'state': 'PROPOSED_REFERENCE_AUDITION',
        'source': SOURCE.relative_to(ROOT).as_posix(),
        'source_sha256': EXPECTED,
        'license_sha256': sha(license_path),
        'creator': 'Kay Lousberg / KayKit',
        'license': 'CC0-1.0',
        'original_action': ACTION,
        'original_action_range': list(action.frame_range),
        'armature': rig.name,
        'action_slot': slot,
        'scene_file': scene_path.name,
        'scene_sha256': sha(scene_path),
        'hidden_alternative_props': HIDE,
        'visible_loadout': ['1H_Sword', 'Round_Shield'],
        'appearance': 'Cycles, Varangian sprite-config lighting/view, original donor materials',
        'limitations': [
            'Original stylized source only, not a Varangian retarget or an approved attack.',
            'No Varangian team-color materials, outfits, fingers or guards are changed.',
            'Sword motion is not certification of head-heavy axe mechanics.',
            'The different KayKit rig requires a rest-aware adapter and equipped contact fitting.',
        ],
    }
    (out / 'preparation.json').write_text(json.dumps(record, indent=2), encoding='utf8')
    print('ORIGINAL_HORIZONTAL_REFERENCE_PREPARED', json.dumps(record), flush=True)


if __name__ == '__main__':
    main()
