"""Rebuild 30fps input authority from original Q geometry, not the new dense scene."""
import argparse
import json
import sys
from pathlib import Path

import bpy

LOCAL = Path(__file__).resolve().parent
sys.path.insert(0, str(LOCAL))
from prepare_cloth import TEMPLATE, TEMPLATE_SHA, action_sha, core


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    recipe = json.loads(args.stage.with_name('prepare.json').read_text())
    assert core.sha(args.stage) == recipe['candidate_sha256']
    assert recipe['parent_candidate_sha256'] == TEMPLATE_SHA
    body = recipe['r27_attack']
    attack = Path(body['attack'])
    assert core.sha(attack) == body['attack_sha256']
    assert core.sha(TEMPLATE) == TEMPLATE_SHA
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'make_cloth_reference.py').write_bytes(Path(__file__).read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE), load_ui=False, use_scripts=False)
    for obj in bpy.context.scene.objects:
        for mod in obj.modifiers:
            if mod.type == 'CLOTH':
                mod.show_viewport = mod.show_render = False
                with bpy.context.temp_override(object=obj, active_object=obj, point_cache=mod.point_cache):
                    bpy.ops.ptcache.free_bake()
    before = core.compact_assets()
    with bpy.data.libraries.load(str(attack), link=False) as (available, loaded):
        assert body['action_name'] in available.actions
        loaded.actions = [body['action_name']]
    original = loaded.actions[0]
    assert action_sha(original) == body['source_action_sha256']
    warmup_name = 'Foot R27 | physical startup to fitted attack ready'
    with bpy.data.libraries.load(str(args.stage), link=False) as (available, loaded):
        assert warmup_name in available.actions
        loaded.actions = [warmup_name]
    warmup = loaded.actions[0]
    rig = bpy.data.objects['Templar']
    core.prior.ac.play(rig, warmup)
    scene = bpy.context.scene
    assert scene.render.fps == 30 and scene.render.fps_base == 1
    scene.frame_start, scene.frame_end = 1, 481
    for role in ('mantle', 'cloak'):
        cloth = next(mod for mod in bpy.data.objects['R26 | native ' + role].modifiers if mod.type == 'CLOTH')
        assert cloth.point_cache.frame_start == 1 and cloth.point_cache.frame_end == 481
    for action in bpy.data.actions:
        action.use_fake_user = True
    core.frame(1)
    after = core.compact_assets()
    differences = [(role, name) for role, values in before.items() for name, value in values.items()
                   if after.get(role, {}).get(name) != value]
    assert not differences, differences
    target = args.out / 'input30.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    core.dump(args.out / 'reference30.json', dict(status='PREPARED source input reference; no physics',
        candidate_sha256=core.sha(target), template_sha256=TEMPLATE_SHA,
        attack=str(attack), attack_sha256=body['attack_sha256'], original_action=original.name,
        original_action_sha256=action_sha(original), warmup_action=warmup.name,
        warmup_action_sha256=action_sha(warmup), warmup_source_stage_sha256=core.sha(args.stage),
        original_template_asset_deficits=differences,
        boundary='Original Q garment/fixture/dressing/wind inputs unchanged; original I attack action and declared new warmup only. No dense garment geometry borrowed.'))


if __name__ == '__main__':
    main()
