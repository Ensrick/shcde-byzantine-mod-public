"""Finite A/A2/C(/D) residency diagnostic. Never qualifies or writes a bank.

A is frozen all-tile capture, A2 repeats its batch without scene mutation, and
C removes only hidden other-case tile objects and unused copied tile meshes.
Optional D rebuilds active tile objects/meshes while retaining the original
material/light/collection caches and original source-pose snapshot.
"""
import argparse
import ctypes
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import time
import zlib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
SCRATCH = ROOT / '_work/cataphract-full-variants-20261028/low_memory_pilot_20261029'
REVIEW = Path('C:/CodexArtReviews/byzantine-cataphract-low-memory-pilot-20261029')


def require(value, message):
    if not value:
        raise ValueError(message)


def decoded(packet):
    """Diagnostic-only CLY1 reader; qualification uses the production C# reader."""
    require(16 <= len(packet) <= 64 * 1024 * 1024, 'CLY1 packet extent')
    magic, width, height, x, y, scale, flags = struct.unpack('<4s6H', packet[:16])
    require(magic == b'CLY1' and scale == 2 and flags == 0, 'CLY1 diagnostic header')
    require(0 < width <= 2048 and 0 < height <= 2048 and width * height <= 1048576, 'CLY1 diagnostic dimensions')
    extent = width * height * 12
    decompressor = zlib.decompressobj(-15)
    raw = decompressor.decompress(packet[16:], extent + 1)
    require(decompressor.eof and not decompressor.unused_data and not decompressor.unconsumed_tail and len(raw) == extent,
            'CLY1 diagnostic decoded extent')
    return (width, height, x, y, scale, flags), raw


def difference(left, right):
    one, a = decoded(left)
    two, b = decoded(right)
    result = {'identical_packet': left == right, 'header_equal': one == two,
              'changed_fields': dict.fromkeys(['red', 'green', 'blue', 'alpha', 'team', 'depth_mm'], 0),
              'maximum_field_difference': dict.fromkeys(['red', 'green', 'blue', 'alpha', 'team', 'depth_mm'], 0),
              'examples': []}
    if one != two:
        return result
    names = list(result['changed_fields'])
    for index, (first, second) in enumerate(zip(struct.iter_unpack('<5eH', a), struct.iter_unpack('<5eH', b))):
        changed = {}
        for name, value, other in zip(names, first, second):
            if value != other:
                result['changed_fields'][name] += 1
                result['maximum_field_difference'][name] = max(result['maximum_field_difference'][name], abs(value - other))
                changed[name] = [value, other]
        if changed and len(result['examples']) < 8:
            result['examples'].append({'x': one[2] + index % one[0], 'y': one[3] + index // one[0], 'fields': changed})
    return result


def self_test():
    def packet(values, width=1):
        compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
        raw = struct.pack('<5eH', *values)
        return struct.pack('<4s6H', b'CLY1', width, 1, 2, 3, 2, 0) + compressor.compress(raw) + compressor.flush()
    base = packet([.25, .5, .75, 1, .5, 30000])
    require(difference(base, base)['identical_packet'], 'Identity control')
    for field, index in [('red', 0), ('alpha', 3), ('team', 4), ('depth_mm', 5)]:
        values = [.25, .5, .75, 1, .5, 30000]
        values[index] += 1 if index == 5 else .125
        report = difference(base, packet(values))
        require(report['changed_fields'][field] == 1 and sum(report['changed_fields'].values()) == 1, 'Channel control')
    for bad in [base[:15], base + b'junk', packet([.25, .5, .75, 1, .5, 30000], width=2)]:
        try:
            decoded(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('Corrupt extent was accepted')
    print('PASS 8 pure diagnostic identity/channel/extent controls; no Blender or native rendering')


class Counters(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [
        (name, ctypes.c_size_t) for name in ['peak_ws', 'ws', 'peak_paged', 'paged', 'peak_nonpaged',
                                          'nonpaged', 'commit', 'peak_commit', 'private']]


def memory():
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    api = ctypes.windll.psapi
    api.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
    value = Counters()
    value.size = ctypes.sizeof(value)
    require(value.size == 80 and api.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(value), value.size),
            'Owned renderer memory counters unavailable')
    return {name: getattr(value, name) for name in ['ws', 'peak_ws', 'private', 'peak_commit']}


class Experiment:
    def __init__(self, args, bpy, np, frozen, policy, images, reference):
        self.args, self.bpy, self.np, self.frozen = args, bpy, np, frozen
        self.policy, self.images, self.reference = policy, images, reference
        self.started = time.monotonic()
        self.stages, self.image_scopes, self.rows = [], [], []
        self.capture = None

    def record(self, stage, **extra):
        row = {'stage': stage, 'seconds': time.monotonic() - self.started, **memory(),
               'objects': len(self.bpy.data.objects), 'meshes': len(self.bpy.data.meshes),
               'materials': len(self.bpy.data.materials), **extra}
        self.stages.append(row)
        (self.args.evidence / 'stages.json').write_text(json.dumps(self.stages, indent=2) + '\n', encoding='utf-8')
        print('## RESIDENCY ' + stage + ' ' + json.dumps({k: row[k] for k in ['seconds', 'ws', 'private', 'peak_ws']}), flush=True)

    def fingerprints(self, keys):
        capture = self.capture
        return {key: {name: {'object': ob.as_pointer(), 'mesh': ob.data.as_pointer(),
                            'materials': [slot.material.as_pointer() if slot.material else 0 for slot in ob.material_slots],
                            'matrix': [list(row) for row in ob.matrix_world], 'pass_index': ob.pass_index,
                            'visible_camera': ob.visible_camera, 'hide_render': ob.hide_render}
                      for name, ob in capture.tiles[key].items()} for key in keys}

    def cache_identity(self):
        capture = self.capture
        return {'materials': sorted(m.as_pointer() for pair in capture.tile_mats.values() for m in pair if m),
                'lights': {key: [(ob.as_pointer(), ob.data.as_pointer()) for ob in lights]
                           for key, lights in capture.tile_lights.items()},
                'collections': {key: value.as_pointer() for key, value in capture.tile_collections.items()}}

    def drop_tiles(self, keys, require_hidden):
        """Only remove copied tile objects and zero-user copied tile meshes."""
        capture, bpy = self.capture, self.bpy
        before = len(capture.tile_geometry)
        removed_objects = 0
        for key in keys:
            objects = capture.tiles.pop(key)
            for ob in objects.values():
                require(ob.as_pointer() not in self.protected_objects, 'Original/snapshot object deletion refused')
                # A partly built D object may still reference a protected source
                # snapshot mesh. Removing only that owned object is safe; never
                # remove its protected data. C must be fully built copied tiles.
                require(not require_hidden or ob.data.as_pointer() not in self.protected_meshes,
                        'Original/snapshot mesh alias refused in C')
                require(not require_hidden or ob.hide_render, 'Other tile is not hidden')
                bpy.data.objects.remove(ob, do_unlink=True)
                removed_objects += 1
        for key, (mesh, _, _) in list(capture.tile_geometry.items()):
            require(mesh.as_pointer() not in self.protected_meshes, 'Original/snapshot mesh deletion refused')
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
                del capture.tile_geometry[key]
        return {'removed_objects': removed_objects, 'removed_unused_meshes': before - len(capture.tile_geometry)}

    def rebuild_active(self, keys):
        """Frozen tile-copy/material-slot operations, with existing cache identities."""
        capture, bpy, np = self.capture, self.bpy, self.np
        require(not capture.tiles and not capture.tile_geometry, 'Active rebuild requires emptied owned tile geometry')
        for key in keys:
            collection = capture.tile_collections[key]
            objects = {}
            capture.tiles[key] = objects
            for name in capture.cases[key]['objects']:
                source = capture.clones[name]
                ob = source.copy()
                objects[name] = ob  # Track before any operation that may raise.
                pairs = []
                for material in capture.cases[key]['slots'][name]:
                    require(material is None or material.as_pointer() in capture.tile_mats, 'D cannot create a new material')
                    pairs.append(capture.tile_material(key, material) if material else (None, None))
                geometry_key = (source.data.as_pointer(), tuple(m[0].as_pointer() if m[0] else 0 for m in pairs))
                if geometry_key not in capture.tile_geometry:
                    mesh = source.data.copy()
                    capture.tile_geometry[geometry_key] = (mesh, [m[0] for m in pairs], [m[1] for m in pairs])
                    require(len(mesh.materials) == len(pairs), 'Native slot count changed')
                    indices = np.empty(len(mesh.polygons), np.int32)
                    mesh.polygons.foreach_get('material_index', indices)
                    for index, (material, _) in enumerate(pairs):
                        mesh.materials[index] = material
                    actual = np.empty_like(indices)
                    mesh.polygons.foreach_get('material_index', actual)
                    require(np.array_equal(indices, actual), 'Native face material indices changed')
                ob.data = capture.tile_geometry[geometry_key][0]
                collection.objects.link(ob)
                ob.hide_render = True
                ob.hide_set(False)
                for slot in ob.material_slots:
                    slot.link = 'DATA'

    def render(self, label, keys):
        began = time.monotonic()
        result = self.capture.batch(keys, self.args.face)
        require(list(result) == list(keys), 'Batch case order changed')
        arm = self.args.out / label
        arm.mkdir(exist_ok=False)
        for key, (packet, info, _) in result.items():
            path = arm / (key + '.cly')
            with path.open('xb') as stream:
                stream.write(packet)
            self.rows.append({'arm': label, 'action': self.args.action, 'phase': self.args.phase,
                              'face': self.args.face, 'part': key, 'file': str(path.relative_to(self.args.out)),
                              'bytes': len(packet), 'sha256': hashlib.sha256(packet).hexdigest(), 'info': info})
        result.clear()
        self.capture.rows.clear()
        self.record(label + '_rendered', render_seconds=time.monotonic() - began)

    def run(self, item, extra):
        self.record('factory')
        with self.policy.ScopedImageBuffers(self.frozen.n, self.images) as scope:
            self.capture = self.frozen.TiledCapture(item, self.args.evidence / 'temporary', extra=extra, mask_mode='native')
        self.image_scopes.append({'stage': 'construction', **scope.report()})
        self.record('constructed')
        self.capture.snapshot(item['frames'][self.args.phase])
        require(len(self.capture.cases) == 78 and len(self.capture.tiles) == 78, 'Original complete context set required')
        tile_objects = {tile.as_pointer() for objects in self.capture.tiles.values() for tile in objects.values()}
        self.protected_objects = {ob.as_pointer() for ob in self.bpy.data.objects if ob.as_pointer() not in tile_objects}
        tile_meshes = {mesh.as_pointer() for mesh, _, _ in self.capture.tile_geometry.values()}
        self.protected_meshes = {mesh.as_pointer() for mesh in self.bpy.data.meshes if mesh.as_pointer() not in tile_meshes}
        require(not ({ob.data.as_pointer() for ob in self.capture.clones.values()} & tile_meshes), 'Tile mesh aliases source snapshot')
        keys = [key for key in self.capture.cases if not key.startswith('shadow_')]
        keys = [keys[:14], keys[14:44], keys[44:]][self.args.group]
        self.record('all_78_contexts_snapshotted', active_keys=keys)
        self.render('A', keys)
        self.render('A2', keys)
        fingerprint, caches = self.fingerprints(keys), self.cache_identity()
        require(all(light.hide_render for key, lights in self.capture.tile_lights.items() if key not in keys for light in lights),
                'Other-context light was not hidden before C')
        removed = self.drop_tiles([key for key in self.capture.tiles if key not in keys], require_hidden=True)
        require(self.fingerprints(keys) == fingerprint and self.cache_identity() == caches, 'C mutated retained active identities or caches')
        self.record('C_hidden_other_tiles_removed', **removed)
        self.render('C', keys)
        if self.args.rebuild:
            removed = self.drop_tiles(list(self.capture.tiles), require_hidden=False)
            self.rebuild_active(keys)
            require(self.cache_identity() == caches, 'D mutated material/light/collection cache identities')
            self.record('D_active_geometry_rebuilt', **removed)
            self.render('D', keys)
        comparisons = []
        for arm in ['A2', 'C'] + (['D'] if self.args.rebuild else []):
            for key in keys:
                left = (self.args.out / 'A' / (key + '.cly')).read_bytes()
                right = (self.args.out / arm / (key + '.cly')).read_bytes()
                comparisons.append({'left': 'A', 'right': arm, 'part': key, **difference(left, right)})
        self.record('raw_packet_diagnostics_complete')
        self.drop_tiles(list(self.capture.tiles), require_hidden=False)
        with self.policy.ScopedImageBuffers(self.frozen.n, self.images) as scope:
            guard = self.capture.verify()
        self.image_scopes.append({'stage': 'source-close', **scope.report()})
        require(guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'], 'Original source guard failed')
        self.record('original_source_guard_passed')
        return {'source_guard': guard, 'packet_comparisons': comparisons, 'arms': ['A', 'A2', 'C'] + (['D'] if self.args.rebuild else []),
                'packets': self.rows, 'stages': self.stages, 'image_scopes': self.image_scopes}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if argv == ['--self-test']:
        self_test()
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--action', required=True, choices=['lance_walk', 'mace_walk'])
    parser.add_argument('--phase', required=True, type=int)
    parser.add_argument('--face', required=True, type=int, choices=range(8))
    parser.add_argument('--group', required=True, type=int, choices=range(3))
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--evidence', required=True, type=Path)
    parser.add_argument('--source-ref', required=True)
    parser.add_argument('--rebuild', action='store_true')
    args = parser.parse_args(argv)
    args.out, args.evidence = args.out.resolve(), args.evidence.resolve()
    require(args.out.is_relative_to(REVIEW.resolve()) and args.out != REVIEW.resolve(), 'Owned review subdirectory required')
    require(args.evidence.is_relative_to(SCRATCH.resolve()) and args.evidence != SCRATCH.resolve(), 'Owned scratch subdirectory required')
    require(not args.out.exists() and not args.evidence.exists(), 'Preserve prior diagnostic evidence')
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(FROZEN))
    import bpy
    import numpy as np
    import reference
    import tiled_capture as frozen
    from image_reuse import Images
    require(Path(frozen.__file__).resolve() == FROZEN / 'tiled_capture.py', 'Frozen module import precedence')
    require(Path(sys.modules['capture'].__file__).resolve() == FROZEN / 'capture.py', 'Frozen Capture module precedence')
    spec = importlib.util.spec_from_file_location('cat_residency_image_policy', HERE / 'policy.py')
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    sources = []
    for name in ['residency_experiment.py', 'capture.py', 'policy.py', 'reference.py']:
        path = HERE / name
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', args.source_ref + ':' + path.relative_to(ROOT).as_posix()])
        require(path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted experiment source: ' + name)
        sources.append(reference.pin(path))
    # Read the retained recipe, never open a writer or update its checkpoint.
    bank = ROOT / '_work/cataphract-full-variants-20261028/bank_measured_pilot_1'
    recipe = reference.read(bank / args.action / 'recipe.json')
    reference.frozen_sources(recipe)
    item = next(value for value in reference.read(FROZEN / 'inputs.json')['actions'] if value['action'] == args.action)
    require(0 <= args.phase < len(item['frames']), 'Native phase out of range')
    extra = {'shadow_' + style + '_' + shape: {'style': style, 'shield': shield}
             for style in ['lamellar', 'scale']
             for shape, shield in [('almond_kite', 'almond_kite/chevrons_white'), ('long_kite', 'long_kite/chevrons_white')]}
    args.out.mkdir(parents=True, exist_ok=False)
    args.evidence.mkdir(parents=True, exist_ok=False)
    experiment = Experiment(args, bpy, np, frozen, policy, Images, reference)
    try:
        result = experiment.run(item, extra)
        result.update(schema='cat-native-residency-diagnostic/1', source_ref=args.source_ref, executed_sources=sources,
                      core=reference.CORE, action=args.action, phase=args.phase, face=args.face, group=args.group,
                      directory=str(args.out), total_seconds=time.monotonic() - experiment.started,
                      qualification=False,
                      limits='Finite one-phase/one-facing/one-group diagnostic; raw Python CLY1 comparison is not production composition qualification or full-action/author acceptance.')
        reference.save(args.evidence / 'manifest.json', result)
        print('## RESIDENCY DIAGNOSTIC CLOSED ' + json.dumps(reference.pin(args.evidence / 'manifest.json')), flush=True)
    except BaseException as error:
        cleanup, guarded = {}, {}
        if experiment.capture is not None:
            if hasattr(experiment, 'protected_objects'):
                try:
                    cleanup = experiment.drop_tiles(list(experiment.capture.tiles), require_hidden=False)
                except BaseException as cleanup_error:
                    cleanup = {'error': repr(cleanup_error)}
            try:
                with policy.ScopedImageBuffers(frozen.n, Images):
                    guarded = experiment.capture.verify()
            except BaseException as guard_error:
                guarded = {'error': repr(guard_error)}
        reference.save(args.evidence / 'failure.json', {'error': repr(error), 'stages': experiment.stages,
                                                       'source_ref': args.source_ref, 'executed_sources': sources,
                                                       'cleanup': cleanup, 'failure_source_guard': guarded})
        raise


if __name__ == '__main__':
    main()
