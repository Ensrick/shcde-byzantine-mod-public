"""One private arm shader, exact preserved actor, same-light EEVEE32 stills."""
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
sys.path.insert(0, str(OWN))
import inventory_materials as inv
from model_signature import signature, digest

NEW_MATERIAL = 'Lord_R40_Arm_Scale_Worn_Gold'
LIFT = 'R40 metal-masked original roughness lift'
TINT = [1.8, 1.25, .16, 1.0]
ROUGHNESS_LIFT = .14
sha = inv.sha


def write(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def load(name, path):
    module = importlib.util.module_from_spec(spec := importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def images():
    return {i.name:inv.image_record(i) for i in bpy.data.images}


def normalized_new_tree(tree, old_tree):
    result = copy.deepcopy(tree)
    result['nodes'] = [n for n in result['nodes'] if n['name'] != LIFT]
    old_gold = next(n for n in old_tree['nodes'] if n['name'] == 'Gold on original metallic map')
    for node in result['nodes']:
        if node['name'] == old_gold['name']:
            for sock in node['inputs']:
                if sock['identifier'] == 'Color2':
                    sock['default'] = next(s['default'] for s in old_gold['inputs'] if s['identifier'] == 'Color2')
    result['links'] = [l for l in result['links'] if l['from_node'] != LIFT and l['to_node'] != LIFT]
    result['links'].append(next(l for l in old_tree['links'] if l['from_node'] == 'Original donor roughness'
                               and l['to_node'] == 'Principled BSDF' and l['to_socket'] == 'Roughness'))
    result['links'] = sorted(result['links'], key=lambda l:json.dumps(l, sort_keys=True))
    reference = copy.deepcopy(old_tree)
    reference['links'] = sorted(reference['links'], key=lambda l:json.dumps(l, sort_keys=True))
    assert result == reference, 'Unexpected copied material change beyond tint and roughness lift'


def protected(before, original_tree, image_before, seals):
    current = signature()
    expected = copy.deepcopy(before)
    for name in inv.ARMS:
        expected['meshes'][name]['materials'] = [NEW_MATERIAL]
    expected['materials'][NEW_MATERIAL] = current['materials'][NEW_MATERIAL]
    assert current == expected, 'Protected model/action/material/binding changed'
    old = bpy.data.materials[inv.ARM_MATERIAL]
    new = bpy.data.materials[NEW_MATERIAL]
    assert inv.tree_record(old.node_tree) == original_tree, 'Original arm shader changed'
    normalized_new_tree(inv.tree_record(new.node_tree), original_tree)
    assert images() == image_before, 'Original packed images/color spaces changed'
    assert seals == {o.name:inv.constraint_seal(o) for o in bpy.data.objects if o.type == 'ARMATURE'}
    rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    arm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
    reset = json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
    inv.source_guard(rig, arm, reset)
    inv.check_clavicles(rig, json.loads(rig['R28_CLAVICLE_PROFILE']))
    return current


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--freeze', required=True)
    parser.add_argument('--expected-freeze-sha256', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    freeze_path = Path(args.freeze)
    assert sha(freeze_path) == args.expected_freeze_sha256
    freeze = json.loads(freeze_path.read_text())
    for path, h in freeze['dependencies'].items():
        assert sha(path) == h, ('Changed build dependency', path)
    source = Path(bpy.data.filepath)
    assert source.resolve() == Path(freeze['source']).resolve() and sha(source) == inv.SOURCE_SHA
    out = Path(freeze['out'])
    out.mkdir(parents=True, exist_ok=False)
    print('R40 GOLD: exact source/dependencies verified', flush=True)
    scene = bpy.context.scene
    scene.frame_set(0)
    bpy.context.view_layer.update()
    body = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    assert body.animation_data.action.name == 'Lord_R39_Inspection_Slow_Scan_R1'
    action = dict(name=body.animation_data.action.name, slot=body.animation_data.action_slot.identifier,
                  frames=[0,285], fps=scene.render.fps, fps_base=scene.render.fps_base)
    assert action['fps'] == 60 and action['fps_base'] == 1
    source_rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    assert not source_rig.animation_data or source_rig.animation_data.action is None
    source_reset = json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
    inv.source_guard(source_rig,bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],source_reset)
    inv.check_clavicles(source_rig,json.loads(source_rig['R28_CLAVICLE_PROFILE']))
    before = signature()
    original = bpy.data.materials[inv.ARM_MATERIAL]
    original_tree = inv.tree_record(original.node_tree)
    inventory = json.loads(Path(freeze['inventory']).read_text())
    assert original_tree == inventory['materials'][inv.ARM_MATERIAL]['node_tree']
    image_before = images()
    seals = {o.name:inv.constraint_seal(o) for o in bpy.data.objects if o.type == 'ARMATURE'}
    users = [(o.name,i) for o in bpy.data.objects if o.type == 'MESH'
             for i,s in enumerate(o.material_slots) if s.material is original]
    assert sorted(users) == sorted((n,0) for n in inv.ARMS)
    assert NEW_MATERIAL not in bpy.data.materials
    # Retain the original graph in the saved candidate for exact rollback/comparison.
    original.use_fake_user = True
    material = original.copy()
    material.name = NEW_MATERIAL
    assert material.node_tree is not original.node_tree
    nodes, links = material.node_tree.nodes, material.node_tree.links
    gold = nodes['Gold on original metallic map']
    assert gold.blend_type == 'MULTIPLY' and gold.inputs[0].default_value == 1
    assert max(abs(a-b) for a,b in zip(gold.inputs[2].default_value,[2.8,1.7,.47,1])) < 1e-6
    gold.inputs[2].default_value = TINT
    lift = nodes.new('ShaderNodeMath')
    lift.name = LIFT
    lift.operation = 'MULTIPLY_ADD'
    lift.use_clamp = True
    lift.inputs[1].default_value = ROUGHNESS_LIFT
    links.new(nodes['Original donor metallic'].outputs['Color'], lift.inputs[0])
    links.new(nodes['Original donor roughness'].outputs['Color'], lift.inputs[2])
    links.new(lift.outputs[0], nodes['Principled BSDF'].inputs['Roughness'])
    for name in inv.ARMS:
        bpy.data.objects[name].data.materials[0] = material
    expected = protected(before, original_tree, image_before, seals)
    print('R40 GOLD: exact allowed material delta/preservation passed', flush=True)
    candidate = out/'Lord_R40_Inspection_Arm_Gold.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
    candidate_sha = sha(candidate)
    print('R40 GOLD: saved candidate', candidate_sha, flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    scene = bpy.context.scene
    scene.frame_set(0)
    bpy.context.view_layer.update()
    saved = protected(before, original_tree, image_before, seals)
    assert saved == expected
    body = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    assert dict(name=body.animation_data.action.name, slot=body.animation_data.action_slot.identifier,
                frames=[0,285], fps=scene.render.fps, fps_base=scene.render.fps_base) == action
    print('R40 GOLD: native saved-reopen preservation passed', flush=True)
    proof = dict(schema='lord_r40_arm_material_patch/1',
                 source=dict(path=str(source),sha256=inv.SOURCE_SHA),
                 candidate=dict(path=str(candidate),sha256=candidate_sha),active_action=action,
                 allowed_material_changes=[dict(object=n,slot=0,original=inv.ARM_MATERIAL,new=NEW_MATERIAL)
                                           for n in inv.ARMS],
                 preservation=dict(coordinates_topology_uv_weights_shape_keys_exact=True,
                    bindings_rest_pose_constraints_exact=True, all_original_actions_exact=True,
                    active_action_clock_exact=True, original_fists_two_hand_carry_exact=True,
                    unrelated_materials_images_exact=True, original_scale_material_graph_retained=True,
                    native_saved_reopen_exact=True),
                 old_graph_sha256=digest(original_tree),new_graph_sha256=digest(inv.tree_record(bpy.data.materials[NEW_MATERIAL].node_tree)),
                 preserved_image_sha256=digest(image_before),source_action_hashes=before['actions'],
                 allowed_node_delta=dict(gold_multiplier_before=[2.8,1.7,.47,1],gold_multiplier_after=TINT,
                    new_math_node=LIFT,roughness='clamp(original_roughness + 0.14 * original_metallic,0,1)',
                    original_metallic_normal_albedo_images_and_uvs_unchanged=True,
                    original_material_fake_user=True),
                 geometry_motion_scope='Material-only static saved delta; original G57 full571 motion proof retained, not rerun.',
                 native_saves=1,native_solves=0,export_allowed=False,author_review='PENDING')
    # Exactly the same EEVEE32 setup, fixed camera and display tint as current review.
    media = REPO/'art/lord/varangian_base/remaining_actions_r39/signature_memory/rest_eevee_motion_v1'
    sys.path.insert(0,str(media))
    renderer = load('_r40_original_eevee_renderer',media/'render_eevee.py')
    import common_eevee as common
    spec = json.loads(Path(freeze['preview_spec']).read_text())
    module = ast.parse(common.SETUP_SOURCE.read_text(encoding='utf-8-sig'))
    definitions = [n for n in module.body if isinstance(n,ast.FunctionDef)
                   and n.name in ('setup_render','set_view','setup_lights')]
    assert len(definitions) == 3
    env = dict(bpy=bpy,Vector=Vector)
    exec(compile(ast.Module(body=definitions,type_ignores=[]),str(common.SETUP_SOURCE),'exec'),env)
    cfg = json.loads(common.CONFIG.read_text())
    env['setup_render'](cfg,32)
    env['setup_lights'](cfg,cfg['lighting']['preset'])
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.eevee.taa_render_samples = 32
    scene.eevee.use_raytracing = False
    scene.render.film_transparent = False
    scene.render.use_stamp = False
    scene.render.use_stamp_filename = scene.render.use_stamp_frame = scene.render.use_stamp_camera = True
    scene.render.use_stamp_note = True
    scene.render.resolution_x,scene.render.resolution_y = common.SIZE
    renderer.appearance(spec)
    cam = bpy.data.objects.new('R39 front_quarter',bpy.data.cameras.new('R40 comparison camera'))
    scene.collection.objects.link(cam)
    target = Vector(spec['target'])
    cam.location = target + Vector(spec['views']['front_quarter'])
    cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = spec['ortho_scale']
    cam.data.clip_start,cam.data.clip_end = .01,100
    scene.camera = cam
    framed = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.name != 'Ground')
    assert len(framed) > 30
    renderer.framing_check(cam,framed)
    previews = {}
    for variant,matname in [('before',inv.ARM_MATERIAL),('after',NEW_MATERIAL)]:
        for name in inv.ARMS:
            bpy.data.objects[name].data.materials[0] = bpy.data.materials[matname]
        scene.render.stamp_note = f'R40 original maps / same EEVEE32 camera-light comparison {variant}'
        path = out/f'arm_gold_{variant}.png'
        scene.render.filepath = str(path)
        renderer.render_checked(spec,out)
        guard = renderer.pixel_guard.blender_png(path,common.SIZE)
        previews[variant] = dict(path=str(path),sha256=sha(path),pixel_guard=guard,
                                actual_settings=renderer.engine_settings(),actual_gpu_backend=renderer.gpu_backend())
        print('R40 GOLD: same-light preview',variant,flush=True)
    assert sha(source) == inv.SOURCE_SHA and sha(candidate) == candidate_sha
    proof.update(status='COMPLETE SAVED ARM-MATERIAL CANDIDATE AND MATCHED EEVEE32 STILLS; AUTHOR PENDING',
                 previews=previews,preview_frame=0,preview_camera='Exact original front_quarter',
                 preview_limit='Single capeless frame under original EEVEE32 lighting; not cloth, full animation, Cycles appearance or author acceptance.')
    write(out/'MATERIAL_PATCH_PROOF.json',proof)
    print('R40 GOLD COMPLETE',candidate_sha,flush=True)


if __name__ == '__main__':
    main()
