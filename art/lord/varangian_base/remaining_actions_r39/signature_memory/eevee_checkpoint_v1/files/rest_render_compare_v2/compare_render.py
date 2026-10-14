"""Four review-only rest pixels; original guards/actor/lighting, two engines."""
import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

OWN = Path(__file__).resolve().parent
FREEZE = OWN/'FREEZE.json'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')
        stream.flush(); os.fsync(stream.fileno())


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def verify(expected):
    assert sha(FREEZE) == expected, 'Immutable comparison freeze changed'
    freeze = json.loads(FREEZE.read_text())
    for path, digest in freeze['dependencies'].items():
        assert sha(path) == digest, ('Frozen comparison input changed', path)
    return freeze


def material_collector(path):
    """Reuse precisely the frozen R29 material loop; no action/key collection."""
    tree = ast.parse(Path(path).read_text())
    signature = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'signature')
    loop = next(node for node in signature.body if isinstance(node, ast.For) and ast.unparse(node.iter) == 'bpy.data.materials')
    definitions = [copy.deepcopy(node) for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in ['digest', 'basic']]
    body = ast.parse("result = {'materials': {}}\n").body + [copy.deepcopy(loop)] + ast.parse("return result['materials']\n").body
    definitions.append(ast.FunctionDef(name='collect', args=ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]), body=body, decorator_list=[]))
    namespace = dict(bpy=bpy, hashlib=hashlib, json=json)
    exec(compile(ast.fix_missing_locations(ast.Module(body=definitions, type_ignores=[])), str(path)+':unchanged-material-loop', 'exec'), namespace)
    return namespace['collect']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--expected-freeze-sha256', required=True)
    parser.add_argument('--resource-grant', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert args.resource_grant.strip()
    freeze = verify(args.expected_freeze_sha256)
    out = Path(freeze['out'])
    assert not out.exists() and out.parent.is_dir(), 'Fresh isolated output only'
    out.mkdir()
    started = time.perf_counter()
    result = dict(status='RUNNING RENDER COMPARISON ONLY', source_sha256=freeze['source_sha256'],
                  freeze_sha256=args.expected_freeze_sha256, resource_grant=args.resource_grant,
                  native_saves=0, native_solves=0, complete_motion_clip=False, export_allowed=False)
    write(out/'NATIVE_ENTRY.json', result)
    try:
        assert tuple(bpy.app.version[:2]) == (4, 4)
        assert Path(bpy.data.filepath).resolve() == Path(freeze['source']).resolve()
        assert Path(bpy.app.binary_path).resolve() == Path(freeze['blender']).resolve()
        media = Path(freeze['media'])
        sys.path.insert(0, str(media))
        common = module('common', media/'common.py')
        renderer = module('_frozen_r39_render_compare', media/'render_v3.py')
        bank, spec, _ = common.verify_bank(freeze['baseline_bank'])
        assert spec['scene']['sha256'] == freeze['source_sha256'] and Path(spec['scene']['path']).resolve() == Path(freeze['source']).resolve()
        assert spec['cape_status'] == 'body_only_diagnostic' and spec['cape_object'] is None
        assert all(phase in common.unique_phases(spec) for phase in freeze['phases'])
        scene = bpy.context.scene
        assert scene.render.fps/scene.render.fps_base == spec['source_scene_fps'] == 60
        assert scene.render.frame_map_old == scene.render.frame_map_new == 100
        assert not any(mod.type == 'CLOTH' and (mod.show_viewport or mod.show_render) for obj in bpy.data.objects for mod in obj.modifiers)
        source_context = dict(fps=scene.render.fps, fps_base=scene.render.fps_base,
                              frame_map_old=scene.render.frame_map_old, frame_map_new=scene.render.frame_map_new,
                              gravity=list(scene.gravity), use_gravity=scene.use_gravity,
                              units=scene.unit_settings.system, scale_length=scene.unit_settings.scale_length,
                              actions=sorted(action.name for action in bpy.data.actions),
                              rig_actions={obj.name: obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None
                                           for obj in bpy.data.objects if obj.type == 'ARMATURE'})
        dependency = renderer.source_dependency_and_evaluation_check(spec)
        setup_tree = ast.parse(common.SETUP_SOURCE.read_text(encoding='utf-8-sig'))
        definitions = [node for node in setup_tree.body if isinstance(node, ast.FunctionDef) and node.name in ('setup_render', 'set_view', 'setup_lights')]
        assert len(definitions) == 3
        setup = dict(bpy=bpy, Vector=Vector)
        exec(compile(ast.Module(body=definitions, type_ignores=[]), str(common.SETUP_SOURCE), 'exec'), setup)
        config = common.read(common.CONFIG)
        setup['setup_render'](config, 8)
        lights = setup['setup_lights'](config, config['lighting']['preset'])
        scene.render.film_transparent = False
        scene.render.use_stamp = False
        scene.render.use_stamp_filename = scene.render.use_stamp_frame = scene.render.use_stamp_camera = True
        scene.render.use_stamp_note = True
        scene.render.resolution_x, scene.render.resolution_y = common.SIZE
        display = renderer.appearance(spec)
        collect_materials = material_collector(freeze['material_guard'])
        materials = collect_materials()
        visible = sorted(obj.name for obj in bpy.data.objects if obj.type == 'MESH' and not obj.hide_render)
        ground = bpy.data.objects['Ground']
        assert len(ground.data.vertices) == 4 and len(ground.data.polygons) == 1
        assert [slot.material.name if slot.material else None for slot in ground.material_slots] == ['Ground']
        assert all(abs((ground.matrix_world@v.co).z+.004)<1e-6 for v in ground.data.vertices)
        framed = [name for name in visible if name != 'Ground']
        assert len(framed)>30
        view = freeze['view']; assert view == 'front_quarter'
        assert 'R39 '+view not in bpy.data.objects
        camera = bpy.data.objects.new('R39 '+view, bpy.data.cameras.new('R39 '+view))
        scene.collection.objects.link(camera)
        target = Vector(spec['target'])
        camera.location = target+Vector(spec['views'][view])
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera.data.type = 'ORTHO'; camera.data.ortho_scale = spec['ortho_scale']
        camera.data.clip_start, camera.data.clip_end = .01, 100
        scene.camera = camera
        bpy.context.view_layer.update()
        def render_context():
            return dict(camera_name=scene.camera.name, camera_matrix=[list(row) for row in camera.matrix_world],
                        camera_type=camera.data.type, ortho_scale=camera.data.ortho_scale,
                        clip_start=camera.data.clip_start, clip_end=camera.data.clip_end,
                        lights={obj.name: dict(matrix=[list(row) for row in obj.matrix_world], type=obj.data.type,
                                              energy=obj.data.energy, color=list(obj.data.color), hidden=obj.hide_render)
                                for obj in bpy.data.objects if obj.type == 'LIGHT'},
                        world_name=scene.world.name, world_color=list(scene.world.color),
                        world_nodes=sha_nodes(scene.world.node_tree),
                        width=scene.render.resolution_x, height=scene.render.resolution_y,
                        percentage=scene.render.resolution_percentage, transparent=scene.render.film_transparent,
                        display_device=scene.display_settings.display_device, view_transform=scene.view_settings.view_transform,
                        look=scene.view_settings.look, exposure=scene.view_settings.exposure, gamma=scene.view_settings.gamma,
                        use_compositing=scene.render.use_compositing, use_sequencer=scene.render.use_sequencer)
        def sha_nodes(tree):
            return hashlib.sha256(json.dumps(dict(nodes=[(n.name, n.bl_idname, [(i.name, list(i.default_value) if hasattr(i.default_value, '__iter__') and not isinstance(i.default_value, str) else str(i.default_value)) for i in n.inputs if hasattr(i, 'default_value')]) for n in tree.nodes], links=[(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in tree.links]), sort_keys=True).encode()).hexdigest()
        common_context = render_context()
        source_guard = module('_compare_r26', freeze['r26_guard']).source_guard
        clavicle_guard = module('_compare_r28', freeze['r28_guard']).check_clavicles
        arms = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
        rawarm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
        reset = common.read(freeze['reset'])
        profile = json.loads(arms['R28_CLAVICLE_PROFILE'])
        observations = {}; framing = {}; guards = {}
        for phase in freeze['phases']:
            renderer.frame_set(phase)
            observations[str(phase)] = renderer.actor_observation(None)
            framing[str(phase)] = renderer.framing_check(camera, framed)
            guards[str(phase)] = dict(r26=source_guard(arms, rawarm, reset), r28=clavicle_guard(arms, profile))
        write(out/'INTENT.json', dict(source=freeze['source'], source_sha256=freeze['source_sha256'],
              freeze_sha256=args.expected_freeze_sha256, original_bank_spec_sha256=sha(bank/'SPEC.json'),
              phases=freeze['phases'], source_fps=60, view=view, camera=spec['views'][view], target=spec['target'],
              ortho_scale=spec['ortho_scale'], dimensions=list(common.SIZE), actual_lights=lights,
              team_display=display, source_dependency_and_evaluation=dependency, observations=observations,
              framing=framing, source_guards=guards, materials=materials, limits=freeze['limits']))
        # Source actions and context are recorded, never rewritten or substituted.
        write(out/'CONTEXT.json', dict(source=source_context, common_render_context=common_context))
        rows = []
        for engine in freeze['engines']:
            folder = out/engine['id']; folder.mkdir()
            if engine['engine'] == 'CYCLES':
                preferences = bpy.context.preferences.addons['cycles'].preferences
                preferences.compute_device_type = 'CUDA'; preferences.get_devices()
                devices = []
                for device in preferences.devices:
                    device.use = device.type == 'CUDA'
                    if device.use: devices.append(device.name)
                assert devices and all('3080 Ti' in name for name in devices)
                scene.render.engine = 'CYCLES'; scene.cycles.samples = 8
                scene.cycles.device = 'GPU'; scene.cycles.use_denoising = True
                scene.cycles.denoiser = 'OPTIX'; scene.cycles.denoising_use_gpu = True
                scene.cycles.seed = 0; scene.cycles.use_animated_seed = False
                assert engine['samples'] == 8
            else:
                assert engine['engine'] == 'BLENDER_EEVEE_NEXT' and engine['samples'] == 32
                assert hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples') and hasattr(scene.eevee, 'use_raytracing')
                scene.render.engine = 'BLENDER_EEVEE_NEXT'
                scene.eevee.taa_render_samples = 32; scene.eevee.use_raytracing = False
                assert scene.eevee.taa_render_samples == 32 and scene.eevee.use_raytracing is False
                devices = ['EEVEE system graphics; renderer identity observed after render']
            for phase in freeze['phases']:
                renderer.frame_set(phase)
                assert renderer.actor_observation(None) == observations[str(phase)]
                source_guard(arms, rawarm, reset); clavicle_guard(arms, profile)
                assert collect_materials() == materials, 'Protected material nodes/links changed'
                assert render_context() == common_context, 'Engine changed shared camera/lights/color/context'
                note = 'R39 REVIEW ONLY '+engine['id']+' samples='+str(engine['samples'])+' source='+freeze['source_sha256']
                scene.render.stamp_note_text = note
                path = folder/('frame_'+str(int(phase))+'.png')
                scene.render.filepath = str(path)
                print('REST COMPARE RENDER', engine['id'], phase, flush=True)
                before = time.perf_counter()
                bpy.ops.render.render(write_still=True)
                render_seconds = time.perf_counter()-before
                check_start = time.perf_counter()
                assert renderer.actor_observation(None) == observations[str(phase)] and collect_materials() == materials
                assert render_context() == common_context, 'Render changed shared camera/lights/color/context'
                assert scene.render.engine == engine['engine']
                dimensions, metadata = common.png_info(path)
                assert dimensions == common.SIZE and path.stat().st_size < common.MAX_BYTES
                assert Path(metadata['File']).resolve() == Path(freeze['source']).resolve()
                assert int(metadata['Frame']) == math.floor(phase) and metadata['Camera'] == 'R39 '+view
                assert metadata['Note'] == note, 'Engine/sample/source provenance missing from PNG'
                if engine['engine'] == 'CYCLES': assert int(metadata['cycles.ViewLayer.samples']) == 8
                pixels = renderer.pixel_guard.blender_png(path, common.SIZE)
                backend = None
                if engine['engine'] == 'BLENDER_EEVEE_NEXT':
                    import gpu
                    backend = dict(renderer=gpu.platform.renderer_get(), vendor=gpu.platform.vendor_get(), backend=gpu.platform.backend_type_get())
                    assert '3080' in backend['renderer'] and 'NVIDIA' in backend['vendor'].upper(), 'Expected actual EEVEE graphics device unavailable'
                settings = dict(engine=scene.render.engine, samples=scene.cycles.samples if engine['engine'] == 'CYCLES' else scene.eevee.taa_render_samples,
                                raytracing=bool(scene.eevee.use_raytracing) if engine['engine'] == 'BLENDER_EEVEE_NEXT' else None,
                                cycles_device=scene.cycles.device if engine['engine'] == 'CYCLES' else None,
                                cycles_denoiser=scene.cycles.denoiser if engine['engine'] == 'CYCLES' else None,
                                cycles_use_denoising=bool(scene.cycles.use_denoising) if engine['engine'] == 'CYCLES' else None,
                                cycles_denoising_use_gpu=bool(scene.cycles.denoising_use_gpu) if engine['engine'] == 'CYCLES' else None,
                                cycles_compute_device_type=preferences.compute_device_type if engine['engine'] == 'CYCLES' else None,
                                cycles_seed=scene.cycles.seed if engine['engine'] == 'CYCLES' else None,
                                cycles_animated_seed=bool(scene.cycles.use_animated_seed) if engine['engine'] == 'CYCLES' else None)
                assert settings['samples'] == engine['samples']
                if engine['engine'] == 'CYCLES':
                    assert settings['cycles_device'] == 'GPU' and settings['cycles_denoiser'] == 'OPTIX'
                    assert settings['cycles_use_denoising'] and settings['cycles_denoising_use_gpu']
                    assert settings['cycles_compute_device_type'] == 'CUDA' and settings['cycles_seed'] == 0 and settings['cycles_animated_seed'] is False
                else:
                    assert settings['raytracing'] is False, 'Actual post-render EEVEE raytracing flag changed'
                row = dict(engine=engine, actual_engine_settings=settings, phase=phase, source_elapsed_seconds=(phase-240)/60,
                           view=view, path=str(path), sha256=sha(path), metadata=metadata, pixel_guard=pixels,
                           render_and_write_seconds=render_seconds, validation_seconds=time.perf_counter()-check_start,
                           actual_cycles_devices=devices, actual_eevee_backend=backend, material_guard_exact=True,
                           actor_and_rig_fingerprint=observations[str(phase)]['actual_geometry_and_rigs_sha256'])
                write(folder/('frame_'+str(int(phase))+'.json'), row); rows.append(row)
                print('REST COMPARE PIXEL PASS', engine['id'], phase, render_seconds, flush=True)
        verify(args.expected_freeze_sha256); common.verify_bank(freeze['baseline_bank'])
        assert sorted(action.name for action in bpy.data.actions) == source_context['actions']
        assert {obj.name: obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None for obj in bpy.data.objects if obj.type == 'ARMATURE'} == source_context['rig_actions']
        assert dict(fps=scene.render.fps, fps_base=scene.render.fps_base, frame_map_old=scene.render.frame_map_old,
                    frame_map_new=scene.render.frame_map_new, gravity=list(scene.gravity), use_gravity=scene.use_gravity,
                    units=scene.unit_settings.system, scale_length=scene.unit_settings.scale_length) == {key: value for key, value in source_context.items() if key not in ('actions', 'rig_actions')}
        result.update(status='COMPLETE FOUR REVIEW-ONLY ENGINE COMPARISON IMAGES; VISUAL REVIEW PENDING',
                      rows=rows, phases=freeze['phases'], images=4, actual_source_unchanged=True,
                      elapsed_seconds=time.perf_counter()-started, limits=freeze['limits'])
        assert len(rows) == 4
        result['evidence_sha256'] = {name: sha(out/name) for name in ['NATIVE_ENTRY.json', 'INTENT.json', 'CONTEXT.json'] + [engine['id']+'/frame_'+str(phase)+'.json' for engine in freeze['engines'] for phase in freeze['phases']]}
        write(out/'RESULTS.json', result)
        print('REST COMPARE COMPLETE 4 images; no clip/export/acceptance', flush=True)
    except BaseException as error:
        result.update(status='REFUSED/INCOMPLETE RENDER COMPARISON', error=repr(error), elapsed_seconds=time.perf_counter()-started)
        write(out/'FAILURE.json', result)
        raise


if __name__ == '__main__':
    main()
