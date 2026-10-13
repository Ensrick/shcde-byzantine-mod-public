"""Serial R38 native review renderer. Resume only receipted images; never save native data."""
import argparse
import ctypes
import importlib.util
import json
import os
from pathlib import Path
import sys
import uuid
import bpy
import numpy as np
from mathutils import Vector

OWN = Path(__file__).resolve().parent
sys.path.insert(0, str(OWN))
from media_common import (REPO, ROOT, BANK_ROOT, CANDIDATE, CAPE, VIEWS, FRAMES, SIZE, STILL_SIZE, FPS, SECONDS,
                          NATIVE_VERTICES, NATIVE_FACES, NATIVE_PHASES,
                          CONNECTIVITY_HELPER, CONNECTIVITY_SHA256,
                          BLENDER, BLENDER_SHA256, sha, read_json, require, write_new_json, checkpoint,
                          bank_path, candidate_inputs, verify_inputs, recipe_hashes, check_dependencies,
                          check_executables, validate_png, validate_manifest, frame_names)
import pixel_guard


def process_alive(pid):
    if os.name == 'nt':
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel.OpenProcess(0x1000, 0, pid)
        if handle:
            kernel.CloseHandle(handle)
            return True  # A surviving PID is conservatively treated as occupied.
        return ctypes.get_last_error() != 87
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


class SerialLock:
    def __init__(self, path, resume):
        self.path, self.resume, self.token = path, resume, uuid.uuid4().hex

    def __enter__(self):
        if self.path.exists():
            previous = read_json(self.path)
            require(self.resume and not process_alive(previous['pid']), 'Render bank is locked; live/unknown PID cannot be replaced')
            # Preserve the exact stale lock as termination evidence.
            self.path.rename(self.path.with_name('render.lock.stale.' + uuid.uuid4().hex + '.json'))
        write_new_json(self.path, {'pid': os.getpid(), 'token': self.token, 'native_saves': 0})
        return self

    def __exit__(self, *_):
        require(read_json(self.path)['token'] == self.token, 'Render lock ownership changed')
        self.path.unlink()


def replay_check(inputs):
    cape = bpy.data.objects[CAPE]
    require(cape.type == 'MESH' and not cape.hide_render and not cape.hide_viewport, 'Replay is not a visible mesh')
    require(len(cape.data.vertices) == NATIVE_VERTICES and len(cape.data.polygons) == NATIVE_FACES, 'Wrong fixed replay topology')
    require(cape.get('raw_native_cloth') is True, 'Replay lacks raw-native provenance flag')
    require(cape.get('native_fixed_diagonal') is True, 'Replay lacks actual fixed-diagonal authority')
    require(not any(mod.type == 'CLOTH' and mod.show_render for mod in cape.modifiers), 'Render must use saved raw replay, not solve cloth')
    require(cape.data.shape_keys is not None and len(cape.data.shape_keys.key_blocks) == NATIVE_PHASES + 1, 'Wrong replay keys')
    require(len(cape.modifiers) == 2 and [m.type for m in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY'], 'Fixed triangulate must precede two-millimetre shell')
    fixed, solid = cape.modifiers
    require(fixed.quad_method == 'FIXED' and fixed.ngon_method == 'CLIP' and fixed.min_vertices == 4
            and not fixed.keep_custom_normals and fixed.show_render and fixed.show_viewport, 'Wrong saved fixed triangulation settings')
    require(abs(solid.thickness - .002) < 1e-9 and solid.offset == 0 and solid.show_render and solid.show_viewport, 'Wrong saved native wool thickness')
    require(sha(CONNECTIVITY_HELPER) == CONNECTIVITY_SHA256, 'Frozen fixed connectivity checker changed')
    sys.path.insert(0, str(CONNECTIVITY_HELPER.parent))
    import fixed_triangle_connectivity as fc
    maximum = 0.
    with np.load(inputs['native_samples'], allow_pickle=False) as raw:
        faces = raw['faces'].copy()
        for index, expected in enumerate(raw['review_positions']):
            key = cape.data.shape_keys.key_blocks.get(f'Native phase{index}')
            require(key is not None, 'Native replay phase key missing')
            values = np.empty(NATIVE_VERTICES * 3, dtype=np.float32)
            key.data.foreach_get('co', values)
            error = float(np.abs(values.reshape(NATIVE_VERTICES, 3) - expected).max())
            require(error < 1e-7, 'Saved replay key differs from raw native sample')
            maximum = max(maximum, error)
    with np.load(inputs['pattern_input'],allow_pickle=False) as fitted:
        uv=np.empty(len(cape.data.uv_layers.active.data)*2,np.float32)
        cape.data.uv_layers.active.data.foreach_get('uv',uv)
        require(uv.shape==(len(fitted['uv'])*2,) and float(np.max(np.abs(uv.reshape(-1,2)-fitted['uv'])))<1e-7,'Saved fitted UV coordinates changed')
    sys.path.insert(0,str(REPO/'art/tools'));import gear_kit as actor_gear
    actor=read_json(inputs['native_actor_phase_receipt'])
    import hashlib
    rigs=sorted(ob.name for ob in bpy.data.objects if ob.type=='ARMATURE')
    for index in range(121):
        bpy.context.scene.frame_set(240+index);bpy.context.view_layer.update();h=hashlib.sha256()
        for name in actor['visible']:
            v,t=actor_gear.world_mesh(bpy.data.objects[name]);h.update(name.encode());h.update(v.tobytes());h.update(t.tobytes())
        for name in rigs:
            rig=bpy.data.objects[name];h.update(name.encode());h.update(np.asarray(rig.matrix_world).tobytes())
            for bone in rig.pose.bones:h.update(bone.name.encode());h.update(np.asarray(bone.matrix).tobytes())
        require(h.hexdigest()==actor['hashes'][index],'Original corrected actor differs in saved replay phase '+str(index))

    def check_connectivity(label):
        evaluated = cape.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.to_mesh()
        try:
            require(len(mesh.vertices) == NATIVE_VERTICES, 'Fixed replay evaluated vertex IDs/count changed')
            mesh.calc_loop_triangles()
            triangles = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
            mesh.loop_triangles.foreach_get('vertices', triangles)
            checked = fc.require_fixed_connectivity(triangles.reshape(-1, 3), faces, label)
            require(checked['triangle_connectivity_sha256'] == inputs['fixed_oriented_connectivity_sha256'], 'Replay/native oriented fixed connectivity differs')
        finally:
            evaluated.to_mesh_clear()

    # Inspect the saved fixed fabric before its intact thickness shell. Restore flags even on refusal.
    shell_flags = solid.show_viewport, solid.show_render
    solid.show_viewport = solid.show_render = False
    try:
        for index in range(NATIVE_PHASES):
            bpy.context.scene.frame_set(240 + index)
            bpy.context.view_layer.update()
            for phase in range(NATIVE_PHASES):
                value = cape.data.shape_keys.key_blocks[f'Native phase{phase}'].value
                require(abs(value - int(index == phase)) < 1e-6, 'Saved replay action selects the wrong native phase')
            check_connectivity('Fixed integer replay frame' + str(240 + index))
        for index in range(NATIVE_PHASES - 1):
            bpy.context.scene.frame_set(240 + index, subframe=.5)
            bpy.context.view_layer.update()
            for phase in range(NATIVE_PHASES):
                expected = .5 if phase in (index, index + 1) else 0.
                require(abs(cape.data.shape_keys.key_blocks[f'Native phase{phase}'].value - expected) < 1e-6,
                        'Saved half phase is not the actual linear raw replay')
            check_connectivity('Fixed half replay frame' + str(240 + index) + '.5')
    finally:
        solid.show_viewport, solid.show_render = shell_flags
        bpy.context.scene.frame_set(240)
        bpy.context.view_layer.update()
    return cape, {'raw_phases_checked': NATIVE_PHASES, 'maximum_key_coordinate_error_m': maximum,
                  'integer_action_phases_checked': NATIVE_PHASES, 'fixed_triangle_integer_phases_checked': 121,
                  'fixed_triangle_half_phases_checked': 120, 'fixed_oriented_connectivity_sha256': inputs['fixed_oriented_connectivity_sha256'],
                  'solidify_restored_after_base_sheet_inspection': True,
                  'source_actor_integer_phases_checked':121,
                  'fitted_UV_coordinates_checked':True,
                  'scope': 'Exact saved native keys/action and oriented fixed base-sheet connectivity across121 integer plus120 half phases; no contact/loop/visual approval'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=BANK_ROOT)
    parser.add_argument('--candidate', type=Path, default=CANDIDATE)
    parser.add_argument('--bank', default='media_fold_walk_v1')
    parser.add_argument('--view', choices=('all', *VIEWS), default='all')
    parser.add_argument('--samples', type=int, choices=(8, 16), default=8)
    parser.add_argument('--still-samples', type=int, choices=(8, 16), default=16)
    parser.add_argument('--stills-only', action='store_true', help='Capture requested view stills without any walk frames; resume later for the full bank')
    parser.add_argument('--diagnostic-stills', action='store_true', help='Only rear/side scene240 and rear-quarter scene300 in a separate diagnostic bank')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    require(not args.diagnostic_stills and not args.stills_only, 'Only complete two-view motion capture is authorized by this recipe')
    if args.diagnostic_stills:
        require(args.view == 'all', 'Diagnostic triplet specifies its own three cameras')
        args.stills_only = True
        args.bank += '_diagnostics'
    require((OWN/'FREEZE.json').exists(),'Final media freeze must precede render')
    inputs = candidate_inputs(args.candidate)
    require(Path(bpy.data.filepath).resolve() == Path(inputs['source']), 'Blender opened a different candidate')
    require(Path(bpy.app.binary_path).resolve() == BLENDER.resolve(), 'Wrong Blender executable')
    check_executables(blender=True)
    dependencies, recipes = check_dependencies(), recipe_hashes()
    render_runtime = dependencies['render_runtime']
    require(sys.version == render_runtime['python_version'] and sha(sys.executable) == render_runtime['python_sha256'],
            'Bundled Blender Python runtime changed')
    require(np.__version__ == render_runtime['numpy_version'] and sha(np.__file__) == render_runtime['numpy_init_sha256'],
            'Bundled Blender NumPy runtime changed')
    require((importlib.util.find_spec('PIL') is not None) == render_runtime['pillow_available'],
            'Bundled Blender Pillow availability profile changed')
    bank = bank_path(args.root, args.bank)
    if bank.exists():
        require(args.resume, 'Existing bank requires --resume; preserve prior evidence')
    else:
        bank.mkdir(parents=True)
    with SerialLock(bank / 'render.lock.json', args.resume):
        saved_scene = bpy.context.scene
        opening = {'scene_use_gravity': bool(saved_scene.use_gravity),
                   'scene_gravity': [float(q) for q in saved_scene.gravity],
                   'render_frame_map_old': int(saved_scene.render.frame_map_old),
                   'render_frame_map_new': int(saved_scene.render.frame_map_new),
                   'scene_frame_at_opening': int(saved_scene.frame_current)}
        opening_record = {'source': inputs['source'], 'source_sha256': inputs['source_sha256'],
                          'native_binding_sha256': sha(BANK_ROOT / 'NATIVE_INPUTS.json'),
                          'recipe_freeze_sha256': sha(OWN / 'FREEZE.json'),
                          'actual_saved_scene_opening': opening, 'native_saves': 0, 'native_solves': 0,
                          'scope': 'Actual saved candidate flags observed before replay inspection/preview/pixels; no assumed physical setting'}
        opening_path = bank / 'SCENE_OPENING.json'
        if opening_path.exists():
            require(args.resume and read_json(opening_path) == opening_record, 'Existing saved-opening observation differs')
        else:
            write_new_json(opening_path, opening_record)
        print('## R38 fold002 actual saved scene opening', json.dumps(opening, sort_keys=True), flush=True)
        cape, replay_receipt = replay_check(inputs)
        sys.path[:0] = [str(OWN), str(REPO / 'art/tools'), str(REPO / 'art/hoplite/sprites'), str(REPO / 'art/lord/varangian_base')]
        import gear_kit as gk
        import render_sprites as rs
        import game_team_tint
        import cloth_preview
        scene = bpy.context.scene
        original_slots = [(slot, slot.link, slot.material) for slot in cape.material_slots]
        require(original_slots and all(link == 'DATA' and material.name == cloth_preview.SOURCE_MATERIAL
                                       for _, link, material in original_slots), 'Wrong native cape material ownership')
        original_data = tuple(cape.data.materials)
        protected = [(ob, index, slot.link, slot.material) for ob in bpy.data.objects if ob.type == 'MESH' and ob != cape
                     for index, slot in enumerate(ob.material_slots)
                     if not slot.material or not (slot.material.get('team_colour') or slot.material.get('lord_team_colour'))]
        require(any(material and material.name.startswith('Lord_R33_Purple_') for _, _, _, material in protected), 'Purple protection selection is empty')
        require(any(material and material.name == 'Lord_R34_Gold_Boot_Splints' for _, _, _, material in protected), 'Gold protection selection is empty')

        def protect_slots():
            for ob, index, link, material in protected:
                slot = ob.material_slots[index]
                require(slot.link == link and slot.material is material, 'Fixed purple/gold/other material slot changed: ' + ob.name)
            require(tuple(cape.data.materials) == original_data, 'Native cape DATA materials changed')

        def restore_native_cape():
            for slot, link, material in original_slots:
                if slot.link == 'OBJECT':
                    slot.material = material
                slot.link = link
                require(slot.material is material, 'Native cape material restore failed')
            protect_slots()

        cfg = read_json(REPO / 'art/hoplite/sprites/sprite_config.json')
        rs.setup_render(cfg, args.samples)
        preferences = bpy.context.preferences.addons['cycles'].preferences
        preferences.compute_device_type = 'CUDA'
        preferences.get_devices()
        gpu_names = []
        for device in preferences.devices:
            device.use = device.type == 'CUDA'
            if device.use:
                gpu_names.append(device.name)
        require(gpu_names and all('3080 Ti' in name for name in gpu_names), 'Expected verified CUDA device unavailable')
        scene.cycles.device = 'GPU'
        light_receipt = rs.setup_lights(cfg, cfg['lighting']['preset'])
        game_team_tint.apply(1)
        restore_native_cape()
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPTIX'
        scene.cycles.denoising_use_gpu = True
        scene.cycles.use_animated_seed = False
        scene.cycles.seed = 0
        scene.render.use_persistent_data = True
        scene.render.film_transparent = False
        scene.render.threads_mode = 'FIXED'
        scene.render.threads = 2
        scene.render.fps = 60
        scene.render.use_stamp = False
        scene.render.use_stamp_filename = scene.render.use_stamp_frame = scene.render.use_stamp_camera = True
        target = Vector((0, -.04, 1.02))
        views = ('rear', 'right_side', 'rear_quarter') if args.diagnostic_stills else (VIEWS if args.view == 'all' else (args.view,))
        for view in views:
            still_frame = (300 if view == 'rear_quarter' else 240) if args.diagnostic_stills else 240
            folder = bank / ('review__' + view)
            intent = dict(inputs, view=view, cape_object=CAPE, frame_numbers=[], dimensions=list(STILL_SIZE),
                          playback_fps=None, duration_seconds=None, native_fps=60,
                          cycles_samples=args.samples, still_cycles_samples=args.still_samples,
                          recipes=recipes, dependencies=dependencies, blender_sha256=BLENDER_SHA256,
                          camera_direction=list(VIEWS[view]), target=list(target), ortho_scale=2.05,
                          lights=light_receipt, fixed_seed=0, threads=2, denoising=True, denoiser="OPTIX GPU", persistent_data=True, cycles_device="CUDA GPU", gpu_devices=gpu_names,
                          native_saves=0, protected_fixed_material_slots=len(protected), replay_check=replay_receipt,
                          actual_saved_scene_opening=opening, saved_scene_opening_sha256=sha(opening_path),
                          pixel_guard_policy=pixel_guard.POLICY, diagnostic_stills=args.diagnostic_stills,
                          requested_still_scene_frame=still_frame)
            if not folder.exists():
                folder.mkdir()
                (folder / (view + '_walk')).mkdir()
                (folder / 'image_receipts').mkdir()
                (folder / '_pending').mkdir()
                write_new_json(folder / 'intent.json', intent)
            require(read_json(folder / 'intent.json') == intent, 'Resume source/settings/recipes differ from pinned view')
            require(not folder.is_symlink(), 'Symlink review folder is not owned')
            walk = folder / (view + '_walk')
            require({p.name for p in walk.iterdir()} <= set(frame_names()), 'Unexpected native frame artifact')

            def guarded_png(path, dimensions):
                try:
                    return pixel_guard.blender_png(path, dimensions)
                except pixel_guard.PixelRefusal as failure:
                    diagnostic = {'image': str(path), 'image_sha256': sha(path), 'source_sha256': inputs['source_sha256'],
                                  'intent_sha256': sha(folder / 'intent.json'), 'pixel_guard': failure.record,
                                  'action': 'REFUSED; image/pending bytes preserved, no new native image receipt publication',
                                  'native_saves': 0}
                    log = folder / '_pending' / ('pixel_refusal.' + uuid.uuid4().hex + '.json')
                    write_new_json(log, diagnostic)
                    print('## R38 pixel refusal; original/pending image preserved', log, flush=True)
                    raise

            if (folder / 'render.json').exists():
                record = read_json(folder / 'render.json')
                validate_manifest(record, view)
                for index, name in enumerate(frame_names()):
                    path = walk / name
                    require(sha(path) == record['frames'][name], 'Completed frame changed')
                    validate_png(path, inputs['source'], view, FRAMES[index], SIZE, args.samples)
                    row_path = folder / 'image_receipts' / f'frame_{index:03d}.json'
                    require(sha(row_path) == record['image_receipts'][f'frame_{index:03d}'], 'Completed image receipt changed')
                    row = read_json(row_path)
                    require(row['sha256'] == sha(path) and row['pixel_guard'] == guarded_png(path, SIZE), 'Completed pixel guard/receipt differs')
                for name, digest in record['images'].items():
                    path = folder / name
                    require(sha(path) == digest, 'Completed still changed')
                    validate_png(path, inputs['source'], view, 240, STILL_SIZE, args.still_samples)
                    identifier = 'still_blue' if name == 'rear_blue.png' else 'still_red'
                    row_path = folder / 'image_receipts' / (identifier + '.json')
                    require(sha(row_path) == record['image_receipts'][identifier], 'Completed still receipt changed')
                    row = read_json(row_path)
                    require(row['sha256'] == sha(path) and row['pixel_guard'] == guarded_png(path, STILL_SIZE), 'Completed still pixel guard/receipt differs')
                print('## R38 complete verified view reused', view, flush=True)
                continue
            camera = gk.ensure_camera('R38 ' + view)
            camera.location = target + Vector(VIEWS[view])
            camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
            camera.data.ortho_scale = 2.05
            files, images, still_metadata, image_records = {}, {}, {}, {}
            cleanup = {}

            def progress():
                checkpoint(folder / 'checkpoint.json', {'intent_sha256': sha(folder / 'intent.json'),
                           'frames': files, 'images': images, 'image_records': image_records,
                           'completed_frames': len(files), 'expected_frames': 0, 'native_saves': 0})

            def capture(path, identifier, frame, dimensions, samples, player):
                receipt_path = folder / 'image_receipts' / (identifier + '.json')
                contract = {'path': str(path), 'intent_sha256': sha(folder / 'intent.json'), 'native_frame': frame,
                            'dimensions': list(dimensions), 'samples': samples, 'cape_player': player}
                if receipt_path.exists():
                    row = read_json(receipt_path)
                    require(row['contract'] == contract, 'Image receipt differs from pinned render intent')
                    if not path.exists():
                        pending = Path(row['pending'])
                        require(pending.parent == folder / '_pending' and sha(pending) == row['sha256'], 'Missing receipted image/pending image')
                        require(row['pixel_guard'] == guarded_png(pending, dimensions), 'Pending resume pixel guard differs')
                        pending.rename(path)
                    require(not path.is_symlink() and sha(path) == row['sha256'], 'Existing image changed')
                    require(validate_png(path, inputs['source'], view, frame, dimensions, samples)['sha256'] == row['sha256'], 'Existing PNG provenance changed')
                    require(row['pixel_guard'] == guarded_png(path, dimensions), 'Existing resume pixel guard differs')
                else:
                    require(not path.exists(), 'Unreceipted image preserved; use a fresh bank, never overwrite it')
                    scene.frame_set(frame)
                    bpy.context.view_layer.update()
                    protect_slots()
                    scene.cycles.samples = samples
                    pending = folder / '_pending' / (identifier + '.' + uuid.uuid4().hex + '.png')
                    gk.render_png(camera, pending, dimensions)
                    checked = validate_png(pending, inputs['source'], view, frame, dimensions, samples)
                    checked_pixels = guarded_png(pending, dimensions)
                    row = dict(checked, contract=contract, pending=str(pending), native_saves=0, pixel_guard=checked_pixels)
                    write_new_json(receipt_path, row)
                    require(not path.exists(), 'Image appeared concurrently; preserve evidence')
                    pending.rename(path)
                image_records[identifier] = sha(receipt_path)
                return row['sha256']

            red_receipt, red_token = cloth_preview.apply([CAPE], player=1)
            try:
                still = folder / (view + (f'_scene{still_frame}.png' if args.diagnostic_stills else '.png'))
                images[still.name] = capture(still, 'still_red', still_frame, STILL_SIZE, args.still_samples, 1)
                still_metadata[still.name] = {'native_frame': still_frame, 'actual_raw_simulation_frame': inputs['native_review_frames'][0] + still_frame - 240,
                                             'dimensions': list(STILL_SIZE), 'samples': args.still_samples, 'cape_player': 1}
                progress()
                for index, frame in enumerate(() if args.stills_only else FRAMES):
                    path = walk / f'{index:03d}.png'
                    files[path.name] = capture(path, f'frame_{index:03d}', frame, SIZE, args.samples, 1)
                    progress()
                    print('## R38 receipted native walk', view, index + 1, '/60', flush=True)
            finally:
                cleanup['red'] = cloth_preview.restore(red_token)
                restore_native_cape()
            blue_receipt = None
            if view == 'rear' and not args.diagnostic_stills:
                blue_receipt, blue_token = cloth_preview.apply([CAPE], player=2)
                try:
                    blue = folder / 'rear_blue.png'
                    images[blue.name] = capture(blue, 'still_blue', 240, STILL_SIZE, args.still_samples, 2)
                    still_metadata[blue.name] = {'native_frame': 240, 'dimensions': list(STILL_SIZE), 'samples': args.still_samples, 'cape_player': 2}
                    progress()
                finally:
                    cleanup['blue'] = cloth_preview.restore(blue_token)
                    restore_native_cape()
            verify_inputs(inputs)
            if args.stills_only:
                still_record = dict(intent, images=images, still_metadata=still_metadata,
                                    image_receipts=image_records, preview_cleanup=cleanup, cape_preview_red=red_receipt, cape_preview_blue=None,
                                    status='COMPLETE REQUESTED VIEW STILLS ONLY; FULL WALK NOT RENDERED',
                                    scope=f'Saved scene frame{still_frame} render-only appearance inspection with actual raw-frame mapping; no simulation or native saves')
                still_path = folder / 'stills.json'
                if still_path.exists():
                    require(read_json(still_path) == still_record, 'Prior still receipt differs; preserve evidence')
                else:
                    write_new_json(still_path, still_record)
                print('## R38 fixed stills completed; full walk remains pending', view, flush=True)
                continue
            require(set(files) == set(frame_names()) and {p.name for p in walk.iterdir()} == set(frame_names()), 'Incomplete native frame bank')
            record = dict(intent, frames=files, images=images, still_metadata=still_metadata, frame_folder=walk.name,
                          image_receipts=image_records, cape_preview_red=red_receipt, cape_preview_blue=blue_receipt,
                          preview_cleanup=cleanup, simulation_frames=list(range(inputs['native_review_frames'][0], inputs['native_review_frames'][1], 2)),
                          status='COMPLETE NATIVE REVIEW FRAMES; VISUAL REVIEW PENDING',
                          limits='Raw replay/render provenance only. Preservation/contact gates and complete visual inspection are separate; no author acceptance.',
                          scope='Complete original actor240..360 walk with exact selected R38 native raw cloth, production lights and private wool tint. No native saves, sprites, game, desktop, GIF or raster retouch.')
            validate_manifest(record, view)
            write_new_json(folder / 'render.json', record)
            print('## R38 view completed', view, flush=True)
        verify_inputs(inputs)


if __name__ == '__main__':
    main()
