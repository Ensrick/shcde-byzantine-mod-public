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
import importlib.util
import time
import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'media'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_eevee import (CONFIG, SETUP_SOURCE, BLENDER, SIZE, sha, read, write_new, progress,
                    require, verify_bank, unique_phases, validate_png, input_hashes, engine_note)
import pixel_guard
from audit_saved import audit_saved, animation_context

RENDER_GUARDS = {}


def loaded(name, path):
    module = importlib.util.module_from_spec(spec := importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = module; spec.loader.exec_module(module)
    return module


def source_context():
    scene = bpy.context.scene
    return {'fps': scene.render.fps, 'fps_base': scene.render.fps_base,
            'frame_map_old': scene.render.frame_map_old, 'frame_map_new': scene.render.frame_map_new,
            'gravity': list(scene.gravity), 'use_gravity': scene.use_gravity,
            'units': scene.unit_settings.system, 'scale_length': scene.unit_settings.scale_length,
            'world': {'name':scene.world.name,'library':scene.world.library.filepath if scene.world.library else None} if scene.world else None,
            'actions': sorted(action.name for action in bpy.data.actions),
            'animation_controls': animation_context(),
            'rig_actions': {obj.name: {'action': obj.animation_data.action.name if obj.animation_data and obj.animation_data.action else None,
                                     'slot': getattr(getattr(obj.animation_data, 'action_slot', None), 'identifier', None)}
                            for obj in bpy.data.objects if obj.type == 'ARMATURE' or obj.name == 'Lord_Mace'}}


def initialize_render_guards(spec):
    root = Path(__file__).resolve().parents[2]
    r26 = loaded('_rest_eevee_r26', root.parent/'arm_reset_r26/guard.py')
    r28 = loaded('_rest_eevee_r28', root.parent/'carry_skirt_r28/clavicle_guard.py')
    exact = loaded('_rest_eevee_frozen_material_loop', root/'signature_memory/rest_render_compare_v2/compare_render.py')
    collector = exact.material_collector(root.parent/'skirt_restore_r29/model_signature.py')
    rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    saved = RENDER_GUARDS['saved_audit']
    require(saved['candidate_sha256'] == spec['scene']['sha256'], 'Reopened geometry anchors bind another source')
    anchors = {str(row['frame']): row['actor_and_rig_fingerprint'] for row in saved['phase_fingerprints']}
    require(set(anchors) == {str(frame) for frame in range(240,421)}, 'All181 actual reopened geometry anchors required')
    RENDER_GUARDS.update(r26=r26.source_guard, r28=r28.check_clavicles, rig=rig,
                        raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'],
                        reset=read('__R39_BIND_BACKUP_C_FWD__/arm_reset_r26/reset_v5/reset.json'),
                        profile=json.loads(rig['R28_CLAVICLE_PROFILE']), collector=collector,
                        materials=collector(), source_context=source_context(), anchors=anchors)
    guard_render_state()


def engine_settings():
    scene = bpy.context.scene
    settings = {'engine': scene.render.engine, 'samples': scene.eevee.taa_render_samples,
                'raytracing': bool(scene.eevee.use_raytracing)}
    require(settings == {'engine': 'BLENDER_EEVEE_NEXT', 'samples': 32, 'raytracing': False}, 'Actual EEVEE settings changed')
    return settings


def gpu_backend():
    import gpu
    backend = {'renderer': gpu.platform.renderer_get(), 'vendor': gpu.platform.vendor_get(), 'backend': gpu.platform.backend_type_get()}
    require('3080' in backend['renderer'] and 'NVIDIA' in backend['vendor'].upper(), 'Expected actual EEVEE graphics device unavailable')
    return backend


def guard_render_state():
    if not RENDER_GUARDS:
        return None  # Only the original early pre-setup modifier check precedes initialization.
    g = RENDER_GUARDS
    require(g['collector']() == g['materials'], 'Protected R29 material nodes/links changed')
    require(source_context() == g['source_context'], 'Source action/clock/unit context changed')
    engine_settings()
    return {'r26': g['r26'](g['rig'], g['raw'], g['reset']), 'r28': g['r28'](g['rig'], g['profile'])}


def render_checked(spec, bank):
    scene = bpy.context.scene
    before = actor_observation(spec.get('cape_object'))
    context = (scene.camera.name, [list(row) for row in scene.camera.matrix_world], scene.camera.data.type,
               scene.camera.data.ortho_scale, scene.camera.data.clip_start, scene.camera.data.clip_end,
               scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage,
               scene.render.film_transparent, scene.display_settings.display_device, scene.view_settings.view_transform,
               scene.view_settings.look, scene.view_settings.exposure, scene.view_settings.gamma,
               scene.render.use_compositing, scene.render.use_sequencer,
               [(ob.name, [list(row) for row in ob.matrix_world], ob.data.energy, list(ob.data.color), ob.hide_render)
                for ob in bpy.data.objects if ob.type == 'LIGHT'], scene.world.name)
    started = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    seconds = time.perf_counter() - started
    require(actor_observation(spec.get('cape_object')) == before, 'Actual geometry/rig/guard changed during render')
    after = (scene.camera.name, [list(row) for row in scene.camera.matrix_world], scene.camera.data.type,
             scene.camera.data.ortho_scale, scene.camera.data.clip_start, scene.camera.data.clip_end,
             scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage,
             scene.render.film_transparent, scene.display_settings.display_device, scene.view_settings.view_transform,
             scene.view_settings.look, scene.view_settings.exposure, scene.view_settings.gamma,
             scene.render.use_compositing, scene.render.use_sequencer,
             [(ob.name, [list(row) for row in ob.matrix_world], ob.data.energy, list(ob.data.color), ob.hide_render)
              for ob in bpy.data.objects if ob.type == 'LIGHT'], scene.world.name)
    require(after == context, 'Shared camera/light/color context changed during render')
    actual = engine_settings(); backend = gpu_backend()
    with (bank/'RENDER_TIMES.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps({'scene_frame': scene.frame_current_final, 'view': scene.camera.name,
                                'render_and_write_seconds': seconds, 'actual_settings': actual, 'actual_gpu_backend': backend})+'\n')
        stream.flush(); os.fsync(stream.fileno())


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
    if RENDER_GUARDS:
        phase = str(int(bpy.context.scene.frame_current_final))
        if phase in RENDER_GUARDS['anchors']:
            require(h.hexdigest() == RENDER_GUARDS['anchors'][phase], 'Actual geometry/rig differs from captured unchanged source anchor')
    return {'actual_geometry_and_rigs_sha256': h.hexdigest(), 'visible_meshes': rows,
            'source_guard_checks': guard_render_state(),
            'cape_name': cape_name, 'scope': 'Actual evaluated mesh and posed rig fingerprint, not anatomy/contact/actor preservation proof'}


def frame_set(frame):
    base = math.floor(frame)
    bpy.context.scene.frame_set(base, subframe=frame - base)
    bpy.context.view_layer.update()
    visible_evaluation_parity_check()
    guard_render_state()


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
    require(False,'UNBOUND overhead renderer draft: no actual saved181-qualified media bank or launch freeze exists')
    parser = argparse.ArgumentParser()
    parser.add_argument('--bank', required=True)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--expected-freeze-sha256', required=True)
    parser.add_argument('--resource-grant', required=True)
    parser.add_argument('--audit-only', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    bank, spec, freeze = verify_bank(args.bank)
    require(args.audit_only or not (bank/'INTENT.json').exists(), 'Render capture resume is outside this preparable verifier')
    require(args.resource_grant.strip() and sha(bank/'FREEZE.json') == args.expected_freeze_sha256,
            'Fresh immutable root-granted EEVEE bank required')
    require(Path(bpy.data.filepath).resolve() == Path(spec['scene']['path']).resolve(), 'Wrong native scene opened')
    require(Path(bpy.app.binary_path).resolve() == BLENDER.resolve(), 'Wrong Blender')
    lock = bank / 'LOCK.json'
    if lock.exists():
        require(args.resume and not alive(read(lock)['pid']), 'Live or unknown render lock')
        lock.rename(bank / ('LOCK.stale.' + uuid.uuid4().hex + '.json'))
    token = uuid.uuid4().hex
    write_new(lock, {'pid': os.getpid(), 'token': token, 'native_saves': 0})
    write_new(bank/('NATIVE_ENTRY.'+hashlib.sha256(args.resource_grant.encode()).hexdigest()[:16]+'.json'), {'opened_file': bpy.data.filepath, 'source_sha256': spec['scene']['sha256'],
                                      'freeze_sha256': args.expected_freeze_sha256, 'resource_grant': args.resource_grant,
                                      'native_saves': 0, 'native_solves': 0})
    try:
        current_entry=bank/('NATIVE_ENTRY.'+hashlib.sha256(args.resource_grant.encode()).hexdigest()[:16]+'.json')
        scene = bpy.context.scene
        dependency_evaluation = source_dependency_and_evaluation_check(spec)
        require(not any(mod.type == 'CLOTH' and (mod.show_viewport or mod.show_render)
                        for ob in bpy.data.objects for mod in ob.modifiers), 'Media must replay cached cloth, never solve')
        if spec['cape_status'] == 'new_action_native_replay':
            cape = bpy.data.objects.get(spec['cape_object'])
            require(cape and cape.type == 'MESH' and not cape.hide_render, 'Missing visible new-action cape')
        saved_audit = audit_saved(spec, bank, args.expected_freeze_sha256, args.resource_grant, actor_observation, source_context)
        RENDER_GUARDS['bank'] = bank; RENDER_GUARDS['saved_audit'] = saved_audit
        if args.audit_only:
            write_new(bank/('AUDIT_ONLY.'+hashlib.sha256(args.resource_grant.encode()).hexdigest()[:16]+'.json'),saved_audit)
            return
        source_context_before = source_context()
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
        require(hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples') and hasattr(scene.eevee, 'use_raytracing'), 'Actual EEVEE flags unavailable')
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
        scene.eevee.taa_render_samples = 32; scene.eevee.use_raytracing = False
        devices = ['EEVEE system graphics; actual renderer verified after each render']
        scene.render.film_transparent = False
        scene.render.use_stamp = False
        scene.render.use_stamp_filename = scene.render.use_stamp_frame = scene.render.use_stamp_camera = True
        scene.render.use_stamp_note = True; scene.render.stamp_note_text = engine_note(spec)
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
        initialize_render_guards(spec)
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
        observations = {}
        for phase in phases:
            frame_set(phase)
            observations[str(phase)] = actor_observation(spec.get('cape_object'))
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
            bounds[view] = {}
            for phase in phases:
                frame_set(phase)
                bounds[view][str(phase)] = framing_check(cam, framed)
        intent = {'spec_sha256': sha(bank / 'SPEC.json'), 'freeze_sha256': sha(bank / 'FREEZE.json'),
                  'opening': opening, 'actual_lights': lights, 'team_display': display,
                  'source_dependency_and_evaluation': dependency_evaluation,
                  'framing_excluded_background': framing_exclusions,
                  'framing_inventory': framed,
                  'actual_devices': devices, 'observations': observations, 'framing': bounds,
                  'native_saves': 0, 'native_solves': 0, 'pixel_guard_policy': pixel_guard.POLICY,
                  'render_engine': 'BLENDER_EEVEE_NEXT', 'samples': 32, 'raytracing': False,
                  'source_context': source_context_before, 'saved_audit_sha256': saved_audit['completion_sha256'],'saved_audit_path':saved_audit['completion_receipt'], 'exact_r29_materials_after_private_team_display': RENDER_GUARDS['materials'],
                  'guard_scope': 'R26/R28 and unchanged material graphs at every sampled phase and before/after actual captures'}
        if (bank / 'INTENT.json').exists():
            require(args.resume and read(bank / 'INTENT.json') == intent, 'Resume actual source/settings drift')
        else:
            write_new(bank / 'INTENT.json', intent)
        all_views = {}
        for view, camera in cameras.items():
            folder = bank / view
            folder.mkdir(exist_ok=True)
            (folder / 'frames').mkdir(exist_ok=True); (folder / 'receipts').mkdir(exist_ok=True); (folder / 'pending').mkdir(exist_ok=True)
            scene.camera = camera
            records = {}
            for index, phase in enumerate(phases):
                path = folder / 'frames' / f'{index:04d}.png'
                receipt = folder / 'receipts' / f'{index:04d}.json'
                contract = {'view': view, 'scene_frame': phase, 'intent_sha256': sha(bank / 'INTENT.json'),
                            'dimensions': list(SIZE), 'samples': spec['samples'], 'engine': spec['render_engine'],
                            'raytracing': False}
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
                    render_checked(spec, bank)
                    check = validate_png(pending, spec, view, phase)
                    pixels = pixel_guard.blender_png(pending, SIZE)
                    row = {'sha256': check['sha256'], 'contract': contract, 'png': check, 'pixel_guard': pixels,
                           'actual_engine_settings': engine_settings(), 'actual_gpu_backend': gpu_backend(),
                           'pending_path': str(pending), 'native_saves': 0}
                    write_new(receipt, row)
                    require(not path.exists(), 'PNG appeared concurrently')
                    pending.rename(path)
                records[str(phase)] = {'path': str(path), 'sha256': row['sha256'], 'receipt_sha256': sha(receipt)}
                progress(bank / 'PROGRESS.json', {'view': view, 'completed_unique_frames': len(records),
                                               'expected_unique_frames': len(phases), 'native_saves': 0})
                print('R39 captured', view, index + 1, '/', len(phases), flush=True)
            all_views[view] = records
        verify_bank(args.bank)
        require(sha(bank/'FREEZE.json') == args.expected_freeze_sha256, 'Immutable native-entry freeze changed')
        require(source_context() == source_context_before, 'Source action/clock/unit context changed')
        guard_render_state()
        result = {'status': 'COMPLETE GUARDED EEVEE MOTION PNG BANK; VISUAL REVIEW PENDING',
                  'spec_sha256': sha(bank / 'SPEC.json'), 'intent_sha256': sha(bank / 'INTENT.json'),
                  'source_sha256': spec['scene']['sha256'], 'views': all_views,
                  'unique_phases': phases, 'expected_unique_phases_per_view': len(phases),
                  'expected_output_frames_per_view': len(spec['frames']), 'fps': spec['fps'],
                  'duration_seconds': spec['duration_seconds'], 'native_saves': 0, 'native_solves': 0,
                  'limits': spec['limitations'], 'render_engine': spec['render_engine'], 'samples': 32,
                  'raytracing': False, 'actual_gpu_backend': gpu_backend(), 'source_context_exact': True, 'source_context': source_context_before, 'saved_audit_sha256': saved_audit['completion_sha256'],'saved_audit_path':saved_audit['completion_receipt'],
                  'freeze_sha256': args.expected_freeze_sha256, 'resource_grant': args.resource_grant,
                  'native_entry_sha256': sha(current_entry),'native_entry_path':str(current_entry), 'render_times_sha256': sha(bank/'RENDER_TIMES.jsonl')}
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
