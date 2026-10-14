"""Read-only native capture; no source save, cloth solve or builder imports."""
import argparse
import ast
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import uuid
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import (CONFIG, SETUP_SOURCE, BLENDER, SIZE, sha, read, write_new, progress,
                    require, verify_bank, unique_phases, validate_png, input_hashes)
import pixel_guard


def visible_evaluation_parity_check():
    """Run at every sampled phase, including animated owning-object flags."""
    require(not bpy.context.scene.render.use_simplify, 'Viewport/render simplify differences are not covered')
    rows = {}
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.hide_render:
            continue
        require(not ob.hide_viewport, 'Visible render object disabled in viewport depsgraph: ' + ob.name)
        require(not ob.cycles.use_adaptive_subdivision, 'Adaptive render subdivision is outside viewport framing coverage: ' + ob.name)
        modifiers = []
        for modifier in ob.modifiers:
            require(modifier.show_viewport == modifier.show_render, 'Viewport/render modifier mismatch: ' + ob.name + '/' + modifier.name)
            if modifier.type == 'SUBSURF':
                require(modifier.levels == modifier.render_levels, 'Viewport/render subdivision mismatch: ' + ob.name)
            if modifier.type == 'NODES' and modifier.node_group:
                require(not any(node.bl_idname == 'GeometryNodeIsViewport' for node in modifier.node_group.nodes),
                        'Render-dependent geometry nodes require actual render geometry audit: ' + ob.name)
            modifiers.append({'name': modifier.name, 'type': modifier.type,
                              'viewport': bool(modifier.show_viewport), 'render': bool(modifier.show_render)})
        rows[ob.name] = modifiers
    return rows


def source_dependency_and_evaluation_check(spec):
    """Refuse unbound external assets or viewport/render geometry mismatches."""
    known = {str(Path(path).resolve()): digest for path, digest in input_hashes(spec).items()}
    external, packed, modifiers = {}, [], {}
    for library in bpy.data.libraries:
        path = Path(bpy.path.abspath(library.filepath)).resolve()
        require(str(path) in known and sha(path) == known[str(path)], 'Unbound external linked library: ' + str(path))
        external[str(path)] = known[str(path)]
    for image in bpy.data.images:
        if image.source in ('GENERATED', 'VIEWER') or image.type in ('RENDER_RESULT', 'COMPOSITING'):
            continue
        require(image.source == 'FILE', 'Unreviewed sequence/movie/tiled texture dependency: ' + image.name)
        if image.packed_file:
            packed.append(image.name)
        else:
            path = Path(bpy.path.abspath(image.filepath, library=image.library)).resolve()
            require(str(path) in known and sha(path) == known[str(path)], 'Unbound external texture: ' + str(path))
            external[str(path)] = known[str(path)]
    modifiers = visible_evaluation_parity_check()
    return {'packed_images': packed, 'bound_external_assets': external, 'visible_modifier_flags': modifiers,
            'scope': 'No unbound image/library inputs; visible viewport/render modifier flags and subdivision levels equal; simplify disabled'}


def alive(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x1000, 0, pid)
    if handle:
        kernel.CloseHandle(handle)
        return True
    return ctypes.get_last_error() != 87


def actor_observation(cape_name):
    """Record actual evaluated geometry/bones, not an uncalibrated grip claim."""
    h = hashlib.sha256()
    dg = bpy.context.evaluated_depsgraph_get()
    rows = {}
    for ob in sorted(bpy.data.objects, key=lambda ob: ob.name):
        if ob.type == 'MESH' and not ob.hide_render:
            evaluated = ob.evaluated_get(dg)
            mesh = evaluated.to_mesh()
            try:
                co = np.empty(len(mesh.vertices) * 3, np.float32)
                mesh.vertices.foreach_get('co', co)
                require(np.isfinite(co).all(), 'Nonfinite visible geometry: ' + ob.name)
                mesh.calc_loop_triangles()
                tris = np.empty(len(mesh.loop_triangles) * 3, np.int32)
                mesh.loop_triangles.foreach_get('vertices', tris)
                rows[ob.name] = {'vertices': len(mesh.vertices), 'triangles': len(mesh.loop_triangles),
                                 'geometry_sha256': hashlib.sha256(co.tobytes() + tris.tobytes()).hexdigest(),
                                 'world_matrix': np.asarray(evaluated.matrix_world).tolist()}
                h.update(ob.name.encode()); h.update(co.tobytes()); h.update(tris.tobytes())
                h.update(np.asarray(evaluated.matrix_world).tobytes())
            finally:
                evaluated.to_mesh_clear()
        elif ob.type == 'ARMATURE':
            h.update(ob.name.encode()); h.update(np.asarray(ob.matrix_world).tobytes())
            for bone in ob.pose.bones:
                h.update(bone.name.encode()); h.update(np.asarray(bone.matrix).tobytes())
    require(rows, 'Empty evaluated source geometry')
    return {'actual_geometry_and_rigs_sha256': h.hexdigest(), 'visible_meshes': rows,
            'cape_name': cape_name, 'scope': 'Actual evaluated mesh and posed rig fingerprint, not anatomy/contact/actor preservation proof'}


def frame_set(frame):
    base = math.floor(frame)
    bpy.context.scene.frame_set(base, subframe=frame - base)
    bpy.context.view_layer.update()
    visible_evaluation_parity_check()


def framing_check(camera, visible_names):
    dg = bpy.context.evaluated_depsgraph_get()
    minima, maxima, samples = [1., 1.], [0., 0.], 0
    camera_inverse = np.asarray(camera.matrix_world.normalized().inverted(), np.float64)
    frame = camera.data.view_frame(scene=bpy.context.scene)
    min_x, max_x = frame[2].x, frame[1].x
    min_y, max_y = frame[1].y, frame[0].y
    require(camera.data.type == 'ORTHO' and max_x > min_x and max_y > min_y, 'Only fixed orthographic framing is supported')
    for name in visible_names:
        ob = bpy.data.objects[name].evaluated_get(dg)
        mesh = ob.to_mesh()
        try:
            co = np.empty(len(mesh.vertices) * 3, np.float32)
            mesh.vertices.foreach_get('co', co)
            if not len(mesh.vertices):
                continue
            local = np.column_stack((co.reshape(-1, 3), np.ones(len(mesh.vertices))))
            coordinates = local @ (camera_inverse @ np.asarray(ob.matrix_world, np.float64)).T
            require(np.isfinite(coordinates).all() and np.all(coordinates[:, 2] < 0), 'Visible geometry behind camera/nonfinite: ' + name)
            xy = np.column_stack(((coordinates[:, 0] - min_x) / (max_x - min_x),
                                  (coordinates[:, 1] - min_y) / (max_y - min_y)))
            # Compare actual Blender projection on nonempty extremal witnesses;
            # all vertices still take part in the vectorized exact ortho extrema.
            witnesses = {0, len(mesh.vertices) - 1, int(np.argmin(xy[:, 0])), int(np.argmax(xy[:, 0])),
                         int(np.argmin(xy[:, 1])), int(np.argmax(xy[:, 1]))}
            for index in witnesses:
                p = world_to_camera_view(bpy.context.scene, camera, ob.matrix_world @ mesh.vertices[index].co)
                require(np.max(np.abs(np.asarray(p[:2]) - xy[index])) < 1e-6, 'Vectorized framing differs from native Blender projection')
            for axis in range(2):
                minima[axis] = min(minima[axis], float(xy[:, axis].min()))
                maxima[axis] = max(maxima[axis], float(xy[:, axis].max()))
            samples += len(mesh.vertices)
        finally:
            ob.to_mesh_clear()
    require(samples > 0, 'Empty framing coverage')
    require(all(x >= .008 for x in minima) and all(x <= .992 for x in maxima),
            'Whole-action framing crop; freeze wider fixed bank before pixels: ' + str([minima, maxima]))
    return {'vertices_checked': samples, 'minimum_xy': minima, 'maximum_xy': maxima, 'margin_fraction': .008}


def appearance(spec):
    """Approved R38 team display, source slots/material nodes left unsaved."""
    saved = [(slot, slot.link, slot.material) for ob in bpy.data.objects if ob.type == 'MESH' for slot in ob.material_slots]
    protected = [(slot, link, mat) for slot, link, mat in saved
                 if not mat or not (mat.get('team_colour') or mat.get('lord_team_colour'))]
    linear = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    tint = tuple(.84 * linear(c) for c in (.8, .109, .219))
    flat = bpy.data.materials.new('R39 render-only team1'); flat.use_nodes = True
    flat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*tint, 1)
    flat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .85
    cape_name = spec.get('cape_object')
    cape = bpy.data.objects.get(cape_name) if cape_name else None
    clones, team_slots, cape_slots = [], 0, 0
    # Identity by object iteration rather than fragile repeated RNA slot wrapper id.
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        for slot in ob.material_slots:
            material = slot.material
            if not material or not (material.get('team_colour') or material.get('lord_team_colour')):
                continue
            if ob is cape:
                require(material.name == 'team_colour_varangian_cloak_red', 'Wrong raw cape wool material')
                bsdf = material.node_tree.nodes.get('Principled BSDF')
                require(bsdf and not bsdf.inputs['Base Color'].is_linked, 'Cannot preserve wool preview base color')
                clone = material.copy(); clone.name = 'R39 private wool preview'
                require(clone.node_tree is not material.node_tree, 'Wool clone aliases original nodes')
                clone.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*tint, 1)
                clones.append(clone); slot.link = 'OBJECT'; slot.material = clone; cape_slots += 1
            else:
                slot.link = 'OBJECT'; slot.material = flat; team_slots += 1
    for slot, link, material in protected:
        require(slot.link == link and slot.material is material, 'Fixed material changed')
    return {'player': 1, 'linear_tint': list(tint), 'team_slots': team_slots, 'native_wool_slots': cape_slots,
            'wool_nodes_preserved_except_base_tint': True, 'protected_fixed_slots': len(protected), 'native_saves': 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--bank', required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    native_started = __import__('time').perf_counter()
    print('R39 stage renderer entered', flush=True)
    bank, spec, freeze = verify_bank(args.bank)
    require(args.bank == 'inspection_body_v6_source_v4' and args.resume, 'Inspection missing-first derivative requires the exact existing resume bank')
    print('R39 stage bank verified', 'elapsed', __import__('time').perf_counter() - native_started, flush=True)
    require(Path(bpy.data.filepath).resolve() == Path(spec['scene']['path']).resolve(), 'Wrong native scene opened')
    require(Path(bpy.app.binary_path).resolve() == BLENDER.resolve(), 'Wrong Blender')
    lock = bank / 'LOCK.json'
    if lock.exists():
        require(args.resume and not alive(read(lock)['pid']), 'Live or unknown render lock')
        lock.rename(bank / ('LOCK.stale.' + uuid.uuid4().hex + '.json'))
    token = uuid.uuid4().hex
    write_new(lock, {'pid': os.getpid(), 'token': token, 'native_saves': 0})
    try:
        scene = bpy.context.scene
        dependency_evaluation = source_dependency_and_evaluation_check(spec)
        print('R39 stage dependencies checked', 'elapsed', __import__('time').perf_counter() - native_started, flush=True)
        require(not any(mod.type == 'CLOTH' and (mod.show_viewport or mod.show_render)
                        for ob in bpy.data.objects for mod in ob.modifiers), 'Media must replay cached cloth, never solve')
        if spec['cape_status'] == 'new_action_native_replay':
            cape = bpy.data.objects.get(spec['cape_object'])
            require(cape and cape.type == 'MESH' and not cape.hide_render, 'Missing visible new-action cape')
        opening = {'scene_fps': scene.render.fps, 'fps_base': scene.render.fps_base,
                   'frame_map_old': scene.render.frame_map_old, 'frame_map_new': scene.render.frame_map_new,
                   'gravity': list(scene.gravity), 'use_gravity': bool(scene.use_gravity),
                   'python_version': sys.version, 'python_sha256': sha(sys.executable), 'numpy_version': np.__version__,
                   'source_sha256': spec['scene']['sha256']}
        require(abs(scene.render.fps / scene.render.fps_base - spec['source_scene_fps']) < 1e-9, 'Source clock differs from explicit plan')
        require(scene.render.frame_map_old == scene.render.frame_map_new == 100,
                'Native source has time remapping; do not present it as original action cadence')
        module = ast.parse(SETUP_SOURCE.read_text(encoding='utf-8-sig'))
        functions = [node for node in module.body if isinstance(node, ast.FunctionDef)
                     and node.name in ('setup_render', 'set_view', 'setup_lights')]
        require(len(functions) == 3, 'Missing pinned setup definitions')
        env = {'bpy': bpy, 'Vector': Vector}
        exec(compile(ast.Module(body=functions, type_ignores=[]), str(SETUP_SOURCE), 'exec'), env)
        cfg = read(CONFIG)
        env['setup_render'](cfg, spec['samples'])
        lights = env['setup_lights'](cfg, cfg['lighting']['preset'])
        preferences = bpy.context.preferences.addons['cycles'].preferences
        preferences.compute_device_type = 'CUDA'; preferences.get_devices()
        devices = []
        for d in preferences.devices:
            d.use = d.type == 'CUDA'
            if d.use:
                devices.append(d.name)
        require(devices and all('3080 Ti' in name for name in devices), 'Expected CUDA device unavailable')
        scene.cycles.device = 'GPU'; scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPTIX'; scene.cycles.denoising_use_gpu = True
        scene.cycles.seed = 0; scene.cycles.use_animated_seed = False
        scene.render.film_transparent = False
        scene.render.use_stamp = False
        scene.render.use_stamp_filename = scene.render.use_stamp_frame = scene.render.use_stamp_camera = True
        scene.render.resolution_x, scene.render.resolution_y = SIZE
        try:
            bpy.data.objects.get(None)
        except (KeyError, TypeError, SystemError):
            old_none_lookup_refused = True
        else:
            old_none_lookup_refused = False
        require(old_none_lookup_refused, 'Expected actual native None lookup regression missing')
        optional_lookup = lambda name: bpy.data.objects.get(name) if name else None
        require(optional_lookup(None) is None and optional_lookup('') is None,
                'Capeless lookup must remain absent, not substitute a model object')
        require(optional_lookup('Ground') is bpy.data.objects['Ground'] and
                optional_lookup('R39 definitely nonexistent optional cape') is None, 'Named optional lookup regression')
        display = appearance(spec)
        display['actual_native_optional_lookup_tests'] = {'old_none_lookup_refused': True,
                'absent_none': True, 'absent_empty': True, 'actual_named_object': True, 'missing_named_object': True}
        phases = unique_phases(spec)
        visible = sorted(ob.name for ob in bpy.data.objects if ob.type == 'MESH' and not ob.hide_render)
        framing_exclusions = []
        ground = bpy.data.objects.get('Ground')
        if ground and 'Ground' in visible:
            require(len(ground.data.vertices) == 4 and len(ground.data.polygons) == 1 and
                    [s.material.name if s.material else None for s in ground.material_slots] == ['Ground'] and
                    all(abs((ground.matrix_world @ v.co).z + .004) < 1e-6 for v in ground.data.vertices),
                    'Ground framing exemption must be the exact flat native background plane')
            framing_exclusions = ['Ground']
        framed = [name for name in visible if name not in framing_exclusions]
        require(len(framed) > 30, 'Actual current Lord framing inventory is incomplete')
        print('R39 stage device and appearance prepared; actor fingerprints begin', 'elapsed',
              __import__('time').perf_counter() - native_started, flush=True)
        observations = {}
        for phase in phases:
            frame_set(phase)
            observations[str(phase)] = actor_observation(spec.get('cape_object'))
        print('R39 stage all actor fingerprints passed', 'elapsed', __import__('time').perf_counter() - native_started, flush=True)
        cameras, bounds = {}, {}
        target = Vector(spec['target'])
        for view, direction in spec['views'].items():
            cam = bpy.data.objects.new('R39 ' + view, bpy.data.cameras.new('R39 ' + view))
            scene.collection.objects.link(cam); cameras[view] = cam
            cam.location = target + Vector(direction)
            cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
            cam.data.type = 'ORTHO'; cam.data.ortho_scale = spec['ortho_scale']
            cam.data.clip_start, cam.data.clip_end = .01, 100
            scene.camera = cam
            print('R39 stage camera framing begin', view, 'elapsed', __import__('time').perf_counter() - native_started, flush=True)
            bounds[view] = {}
            for phase in phases:
                frame_set(phase)
                bounds[view][str(phase)] = framing_check(cam, framed)
            print('R39 stage camera framing passed', view, 'elapsed', __import__('time').perf_counter() - native_started, flush=True)
        intent = {'spec_sha256': sha(bank / 'SPEC.json'), 'freeze_sha256': sha(bank / 'FREEZE.json'),
                  'opening': opening, 'actual_lights': lights, 'team_display': display,
                  'source_dependency_and_evaluation': dependency_evaluation,
                  'framing_excluded_background': framing_exclusions,
                  'framing_inventory': framed,
                  'actual_devices': devices, 'observations': observations, 'framing': bounds,
                  'native_saves': 0, 'native_solves': 0, 'pixel_guard_policy': pixel_guard.POLICY}
        if (bank / 'INTENT.json').exists():
            require(args.resume and read(bank / 'INTENT.json') == intent, 'Resume actual source/settings drift')
        else:
            write_new(bank / 'INTENT.json', intent)
        print('R39 stage intent accepted', 'elapsed', __import__('time').perf_counter() - native_started, flush=True)
        all_views = {view: {} for view in cameras}
        existing_at_start = {(view, index) for view in cameras for index in range(len(phases))
                             if (bank / view / 'receipts' / f'{index:04d}.json').exists()}
        # First make new pixels. The second pass runs every original image
        # validation; no decoder cache or historical-certificate shortcut.
        for capture_pass in ('missing', 'existing'):
            print('R39 stage capture pass', capture_pass, 'initial existing', len(existing_at_start),
                  'elapsed', __import__('time').perf_counter() - native_started, flush=True)
            for view, camera in cameras.items():
                folder = bank / view
                folder.mkdir(exist_ok=True)
                (folder / 'frames').mkdir(exist_ok=True); (folder / 'receipts').mkdir(exist_ok=True); (folder / 'pending').mkdir(exist_ok=True)
                scene.camera = camera
                records = all_views[view]
                for index, phase in enumerate(phases):
                    path = folder / 'frames' / f'{index:04d}.png'
                    receipt = folder / 'receipts' / f'{index:04d}.json'
                    initially_existing = (view, index) in existing_at_start
                    if initially_existing != (capture_pass == 'existing'):
                        continue
                    contract = {'view': view, 'scene_frame': phase, 'intent_sha256': sha(bank / 'INTENT.json'),
                                'dimensions': list(SIZE), 'samples': spec['samples']}
                    if receipt.exists():
                        row = read(receipt)
                        if not path.exists():
                            pending = Path(row['pending_path'])
                            require(pending.parent == folder / 'pending' and sha(pending) == row['sha256'], 'Missing receipted original/pending PNG')
                            validate_png(pending, spec, view, phase); pixel_guard.blender_png(pending, SIZE)
                            pending.rename(path)
                        require(row['contract'] == contract and sha(path) == row['sha256'], 'Completed frame drift')
                        validate_png(path, spec, view, phase); pixel_guard.blender_png(path, SIZE)
                    else:
                        require(not path.exists(), 'Unreceipted PNG retained; use new bank')
                        frame_set(phase)
                        require(actor_observation(spec.get('cape_object')) == observations[str(phase)], 'Actor/cape changed before capture')
                        pending = folder / 'pending' / (f'{index:04d}.' + uuid.uuid4().hex + '.png')
                        scene.render.filepath = str(pending)
                        bpy.ops.render.render(write_still=True)
                        check = validate_png(pending, spec, view, phase)
                        pixels = pixel_guard.blender_png(pending, SIZE)
                        row = {'sha256': check['sha256'], 'contract': contract, 'png': check, 'pixel_guard': pixels,
                               'pending_path': str(pending), 'native_saves': 0}
                        write_new(receipt, row)
                        require(not path.exists(), 'PNG appeared concurrently')
                        pending.rename(path)
                    records[str(phase)] = {'path': str(path), 'sha256': row['sha256'], 'receipt_sha256': sha(receipt)}
                    progress(bank / 'PROGRESS.json', {'view': view, 'completed_unique_frames': len(records),
                                                   'expected_unique_frames': len(phases), 'native_saves': 0})
                    print('R39 image', capture_pass, view, index + 1, '/', len(phases),
                          'view records', len(records), 'elapsed',
                          __import__('time').perf_counter() - native_started, flush=True)
                all_views[view] = records
        require(all(len(records) == len(phases) for records in all_views.values()),
                'Missing-first traversal did not validate the complete original bank')
        all_views = {view: {str(phase): all_views[view][str(phase)] for phase in phases} for view in cameras}
        print('R39 stage all native PNG checks passed', 'elapsed',
              __import__('time').perf_counter() - native_started, flush=True)
        verify_bank(args.bank)
        result = {'status': 'COMPLETE NATIVE PNG BANK; PIXEL VISUAL REVIEW PENDING',
                  'spec_sha256': sha(bank / 'SPEC.json'), 'intent_sha256': sha(bank / 'INTENT.json'),
                  'source_sha256': spec['scene']['sha256'], 'views': all_views,
                  'unique_phases': phases, 'expected_unique_phases_per_view': len(phases),
                  'expected_output_frames_per_view': len(spec['frames']), 'fps': spec['fps'],
                  'duration_seconds': spec['duration_seconds'], 'native_saves': 0, 'native_solves': 0,
                  'limits': spec['limitations']}
        if (bank / 'RENDER.json').exists():
            require(read(bank / 'RENDER.json') == result, 'Prior completed render differs')
        else:
            write_new(bank / 'RENDER.json', result)
    except BaseException as failure:
        write_new(bank / ('REFUSAL.' + uuid.uuid4().hex + '.json'), {'error': repr(failure), 'native_saves': 0,
                                                                'native_solves': 0, 'source_sha256_after': sha(spec['scene']['path'])})
        raise
    finally:
        require(read(lock)['token'] == token, 'Lock ownership changed')
        lock.unlink()


if __name__ == '__main__':
    main()
