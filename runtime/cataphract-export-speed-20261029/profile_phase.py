"""Isolated inclusive CPU/render/EXR timing over the unchanged qualified producer.

No bank Writer is imported. Every intercepted native call receives its original
arguments and returns its original result. Image wrappers are unwrapped before
native removal. Nested timings overlap and must never be added as independent
costs. Root owns resource/storage supervision and actual native execution.
"""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import copy
import functools
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
H = ROOT / 'runtime/cataphract-low-memory-pilot-20261029'
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
EVIDENCE_ROOT = ROOT / '_work/cataphract-full-variants-20261028/speed_audit_20261029'
BANK = ROOT / '_work/cataphract-full-variants-20261028/bank_measured_pilot_1'
BASE_SOURCE = 'e9210c0c928fecb132ffac1bead78d7116cf19d7'
sys.path.insert(0, str(H))
sys.path.insert(0, str(FROZEN))
import bpy
import reference
import tiled_capture as tiled
import layer_packet
from capture import Capture as NativeCapture
from export_action import Shadow

assert Path(tiled.__file__).resolve() == FROZEN / 'tiled_capture.py'
assert Path(sys.modules[NativeCapture.__module__].__file__).resolve() == FROZEN / 'capture.py'
assert Path(reference.__file__).resolve() == H / 'reference.py'


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


class Profiler:
    def __init__(self, evidence):
        self.evidence = evidence
        self.start = time.perf_counter()
        self.metrics = defaultdict(lambda: dict(calls=0, wall_seconds=0., cpu_seconds=0., max_wall_seconds=0., errors=0))
        self.stack = []
        self.context = {}
        self.exr_files = []
        self.observer_errors = []
        self.bookkeeping_seconds = 0.

    def live(self):
        began = time.perf_counter()
        try:
            save(self.evidence / 'LIVE_STAGE.json', dict(seconds=began-self.start, context=self.context,
                 stage=self.stack[-1] if self.stack else 'idle', stack=list(self.stack)))
        except OSError as error:
            # A diagnostic publication must not change a native call's result.
            if len(self.observer_errors) < 16:
                self.observer_errors.append(repr(error))
        finally:
            self.bookkeeping_seconds += time.perf_counter()-began

    def call(self, name, function, *args, live=False, **kwargs):
        if live:
            self.stack.append(name); self.live()
        wall, cpu, failed = time.perf_counter(), time.process_time(), True
        try:
            result = function(*args, **kwargs)
            failed = False
            return result
        finally:
            elapsed, used = time.perf_counter()-wall, time.process_time()-cpu
            row = self.metrics[name]
            row['calls'] += 1; row['wall_seconds'] += elapsed; row['cpu_seconds'] += used
            row['max_wall_seconds'] = max(row['max_wall_seconds'], elapsed); row['errors'] += int(failed)
            if live:
                self.stack.pop(); self.live()

    def wrapper(self, name, function, *, live=False):
        @functools.wraps(function)
        def observed(*args, **kwargs):
            return self.call(name, function, *args, live=live, **kwargs)
        return observed

    def snapshot(self):
        return {name: dict(row) for name, row in self.metrics.items()}

    def delta(self, before):
        result = {}
        for name, row in self.metrics.items():
            old = before.get(name, {})
            result[name] = {key: value-old.get(key, 0) for key, value in row.items() if key != 'max_wall_seconds'}
        return result

    def checkpoint(self, kind, before, **fields):
        value = dict(kind=kind, context=dict(self.context), inclusive_delta=self.delta(before),
                     observer_bookkeeping_seconds=self.bookkeeping_seconds, **fields)
        with (self.evidence / 'timing_deltas.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(value) + '\n')
        save(self.evidence / 'TIMINGS.json', dict(schema='cat-native-stage-profile/1', inclusive=self.snapshot(),
             observer_bookkeeping_seconds=self.bookkeeping_seconds, observer_errors=self.observer_errors,
             exr_files=self.exr_files, limits='Nested scopes overlap; process CPU is Blender parent only. Shadow child CPU is included only as wait in Shadow.packet.'))


class PixelsProxy:
    def __init__(self, raw, profiler): self.raw, self.profiler = raw, profiler
    def __getattr__(self, name): return getattr(self.raw, name)
    def foreach_get(self, *args, **kwargs):
        return self.profiler.call('exr.foreach_get', self.raw.foreach_get, *args, live=True, **kwargs)


class ImageProxy:
    def __init__(self, raw, profiler): self.raw, self.profiler = raw, profiler
    def __getattr__(self, name): return getattr(self.raw, name)
    @property
    def size(self): return self.profiler.call('exr.size', lambda: self.raw.size, live=True)
    @property
    def pixels(self):
        value = self.profiler.call('exr.pixels_property', lambda: self.raw.pixels)
        return PixelsProxy(value, self.profiler)


class ImagesProxy:
    def __init__(self, resolve, profiler): self.resolve, self.profiler = resolve, profiler
    @property
    def raw(self): return self.resolve()
    def __getattr__(self, name): return getattr(self.raw, name)
    def load(self, *args, **kwargs):
        path = Path(args[0] if args else kwargs['filepath'])
        try:
            self.profiler.exr_files.append(dict(path=str(path), bytes=path.stat().st_size, context=dict(self.profiler.context)))
        except OSError as error:
            self.profiler.observer_errors.append('EXR stat: ' + repr(error))
        result = self.profiler.call('exr.load', self.raw.load, *args, live=True, **kwargs)
        return ImageProxy(result, self.profiler)
    def remove(self, *args, **kwargs):
        args = tuple(value.raw if isinstance(value, ImageProxy) else value for value in args)
        kwargs = {key: value.raw if isinstance(value, ImageProxy) else value for key, value in kwargs.items()}
        return self.profiler.call('exr.remove', self.raw.remove, *args, live=True, **kwargs)


class Delegate:
    def __init__(self, raw, **overrides): self.raw, self.overrides = raw, overrides
    def __getattr__(self, name):
        if name in self.overrides: return self.overrides[name]
        return getattr(self.raw, name)


class DynamicDelegate:
    """Never retain BlendData/collection RNA across open_mainfile."""
    def __init__(self, resolve, **overrides): self.resolve, self.overrides = resolve, overrides
    def __getattr__(self, name):
        if name in self.overrides: return self.overrides[name]
        return getattr(self.resolve(), name)


class BpyProxy(Delegate):
    def __init__(self, real, profiler):
        images = ImagesProxy(lambda: real.data.images, profiler)
        def render_call(*args, **kwargs): return real.ops.render.render(*args, **kwargs)
        render = DynamicDelegate(lambda: real.ops.render, render=profiler.wrapper('render_operator', render_call, live=True))
        super().__init__(real, data=DynamicDelegate(lambda: real.data, images=images),
                         ops=DynamicDelegate(lambda: real.ops, render=render))


class CompressorProxy(Delegate):
    def __init__(self, raw, profiler):
        super().__init__(raw, compress=profiler.wrapper('zlib.compress', raw.compress), flush=profiler.wrapper('zlib.flush', raw.flush))


class ZlibProxy(Delegate):
    def __init__(self, raw, profiler):
        def compressobj(*args, **kwargs): return CompressorProxy(raw.compressobj(*args, **kwargs), profiler)
        super().__init__(raw, compressobj=compressobj)


@contextmanager
def instrumentation(profiler, shadow_class=None):
    patches = []
    def patch(owner, name, replacement):
        patches.append((owner, name, getattr(owner, name))); setattr(owner, name, replacement)
    try:
        patch(tiled, 'bpy', BpyProxy(tiled.bpy, profiler))
        patch(tiled.TiledCapture, 'clear_tiles', profiler.wrapper('clear_tiles', tiled.TiledCapture.clear_tiles, live=True))
        patch(NativeCapture, 'snapshot', profiler.wrapper('native_snapshot', NativeCapture.snapshot, live=True))
        patch(tiled.TiledCapture, 'snapshot', profiler.wrapper('snapshot', tiled.TiledCapture.snapshot, live=True))
        patch(tiled.TiledCapture, 'batch', profiler.wrapper('batch', tiled.TiledCapture.batch, live=True))
        patch(tiled.n.gk, 'world_mesh', profiler.wrapper('world_mesh', tiled.n.gk.world_mesh))
        session_class = sys.modules[NativeCapture.__module__].loadout.Session
        original_init = session_class.__init__
        @functools.wraps(original_init)
        def session_init(instance, *args, **kwargs):
            result = original_init(instance, *args, **kwargs)
            # Session installs the update closure on the instance during init.
            # Initial sf.prepare work remains inside construction timing.
            patch(instance, 'update', profiler.wrapper('session_update', instance.update, live=True))
            return result
        patch(session_class, '__init__', session_init)
        patch(tiled, 'encode', profiler.wrapper('encode', tiled.encode))
        patch(layer_packet, 'zlib', ZlibProxy(layer_packet.zlib, profiler))
        shadow_class = Shadow if shadow_class is None else shadow_class
        patch(shadow_class, 'packet', profiler.wrapper('shadow_packet', shadow_class.packet, live=True))
        yield
    finally:
        for owner, name, original in reversed(patches): setattr(owner, name, original)


def source_pins(source_ref, capture_policy='original', shadow_policy='original'):
    assert re.fullmatch('[0-9a-f]{40}', source_ref)
    assert capture_policy in ('original', 'bulk', 'efficient') and shadow_policy in ('original', 'grouped-union')
    result = []
    selected = [(Path(__file__).resolve(), source_ref)]
    if capture_policy in ('bulk', 'efficient'): selected.append((HERE/'speed_capture.py', source_ref))
    if capture_policy == 'efficient':
        selected.extend((HERE/name, source_ref) for name in ['redundant_writes.py', 'efficient_capture.py'])
    if shadow_policy == 'grouped-union':
        selected.extend((HERE/name, source_ref) for name in ['shadow_union.py', 'shadow_union_worker.py'])
    for path, ref in selected + [(H/name, BASE_SOURCE) for name in ['cache_capture.py', 'policy.py', 'reference.py']]:
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', ref + ':' + path.relative_to(ROOT).as_posix()])
        assert path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted/pin-drift profiler input: ' + str(path)
        result.append(dict(**reference.pin(path), source_ref=ref))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=['lance_walk'], required=True)
    parser.add_argument('--phases', default='96,97')
    for name in ['out', 'evidence', 'source-ref']: parser.add_argument('--'+name, required=True)
    parser.add_argument('--exr-codec', choices=['ZIP', 'NONE'], default='ZIP')
    parser.add_argument('--capture-policy', choices=['original', 'bulk', 'efficient'], default='original')
    parser.add_argument('--shadow-policy', choices=['original', 'grouped-union'], default='original')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    phases = [int(value) for value in args.phases.split(',')]
    assert 1 <= len(phases) <= 2 and phases == sorted(set(phases))
    output, evidence = Path(args.out).resolve(), Path(args.evidence).resolve()
    assert output.is_relative_to(Path('C:/CodexArtReviews').resolve()) and output != Path('C:/CodexArtReviews').resolve()
    assert evidence.is_relative_to(EVIDENCE_ROOT) and evidence != EVIDENCE_ROOT
    assert not output.exists() and not evidence.exists(), 'Preserve previous source/profile/native outputs'
    executed = source_pins(args.source_ref, args.capture_policy, args.shadow_policy)
    recipe_path = BANK / args.action / 'recipe.json'
    recipe = reference.read(recipe_path); reference.frozen_sources(recipe)
    item = next(row for row in reference.read(FROZEN/'inputs.json')['actions'] if row['action'] == args.action)
    assert recipe['action'] == item and all(0 <= phase < item['phases'] for phase in phases)
    retained_recipe = reference.pin(recipe_path)
    output.mkdir(parents=True, exist_ok=False); evidence.mkdir(parents=True, exist_ok=False)
    reference.save(evidence/'recipe.json', recipe)
    profiler = Profiler(evidence)
    capture_path = H/'cache_capture.py' if args.capture_policy == 'original' else HERE/('speed_capture.py' if args.capture_policy == 'bulk' else 'efficient_capture.py')
    module = importlib.util.spec_from_file_location('cat_speed_explicit_capture_policy', capture_path)
    candidate = importlib.util.module_from_spec(module); module.loader.exec_module(candidate)
    shadow_class = Shadow
    if args.shadow_policy == 'grouped-union':
        module = importlib.util.spec_from_file_location('cat_speed_selected_shadow', HERE/'shadow_union.py')
        shadow_module = importlib.util.module_from_spec(module); module.loader.exec_module(shadow_module)
        shadow_class = shadow_module.Shadow
    extra, shadows = {}, {}
    for style in ['lamellar', 'scale']:
        for shape, shield in [('almond_kite', 'almond_kite/chevrons_white'), ('sentinel_round', None), ('long_kite', 'long_kite/chevrons_white')]:
            key = 'shadow_'+style+'_'+shape
            if shield: extra[key] = dict(style=style, shield=shield)
            shadows[key] = key if shield else 'core_'+style+'_steel'
    rows, timings, worker, capture = [], [], None, None
    original_codecs = None
    def packet(phase, face, key, value):
        name = args.action+f'_p{phase}_f{face}_'+key+('.csh' if value[:4] == b'CSH1' else '.cly')
        assert value[:4] in (b'CLY1', b'CSH1')
        def write_packet():
            with (output/name).open('xb') as stream: stream.write(value)
        profiler.call('packet_write', write_packet)
        rows.append(dict(action=args.action, phase=phase, face=face, part=key, file=name, bytes=len(value), sha256=hashlib.sha256(value).hexdigest()))
    try:
        with instrumentation(profiler, shadow_class):
            before = profiler.snapshot()
            capture = profiler.call('construction', candidate.LowMemoryCapture, item, evidence/'temporary', extra=extra, mask_mode='native', live=True)
            profiler.checkpoint('construction', before)
            original_codecs = capture.out.format.exr_codec, capture.fields.format.exr_codec
            assert original_codecs == ('ZIP', 'ZIP') and capture.s.cycles.samples == 64
            capture.out.format.exr_codec = args.exr_codec; capture.fields.format.exr_codec = args.exr_codec
            quality = dict(samples=capture.s.cycles.samples, device=capture.s.cycles.device, adaptive_sampling=capture.s.cycles.use_adaptive_sampling,
                 denoise=capture.s.cycles.use_denoising, seed=capture.s.cycles.seed, animated_seed=capture.s.cycles.use_animated_seed,
                 filter_width=capture.s.cycles.filter_width, threads=capture.s.render.threads, thread_mode=capture.s.render.threads_mode,
                 native_canvas=capture.native_cfg['canvas'], exr_codec=args.exr_codec)
            guard_before = copy.deepcopy(profiler.call('source_guard_before', capture.verify, live=True))
            reference.save(evidence/'SOURCE_GUARD_BEFORE.json', guard_before)
            keys = [key for key in capture.cases if not key.startswith('shadow_')]
            assert len(keys) == len(set(keys)) == 74
            groups = [keys[:14], keys[14:44], keys[44:]]
            worker = shadow_class(evidence)
            for phase in phases:
                profiler.context = dict(action=args.action, phase=phase)
                phase_start = time.perf_counter(); phase_before = profiler.snapshot()
                capture.snapshot(item['frames'][phase])
                profiler.checkpoint('snapshot', phase_before)
                for face in range(8):
                    for group_index, group in enumerate(groups):
                        profiler.context = dict(action=args.action, phase=phase, face=face, group=group_index)
                        before = profiler.snapshot()
                        rendered = capture.batch(group, face)
                        assert set(rendered) == set(group)
                        for key, (value, _, _) in rendered.items(): packet(phase, face, key, value)
                        rendered.clear(); capture.rows.clear()
                        profiler.checkpoint('batch', before)
                    profiler.context = dict(action=args.action, phase=phase, face=face, operation='shadows')
                    before = profiler.snapshot()
                    for key, native in shadows.items(): packet(phase, face, key, worker.packet(capture, native, face))
                    profiler.checkpoint('six_shadows', before)
                timings.append(dict(phase=phase, seconds=time.perf_counter()-phase_start))
                profiler.checkpoint('phase', phase_before, phase_wall_seconds=timings[-1]['seconds'])
            guard = profiler.call('source_guard_end', capture.verify, live=True)
            reference.save(evidence/'SOURCE_GUARD_END.json', guard)
    finally:
        try:
            if worker is not None: worker.close()
        finally:
            if original_codecs is not None:
                capture.out.format.exr_codec, capture.fields.format.exr_codec = original_codecs
            profiler.context = dict(state='native_calls_restored'); profiler.live()
            profiler.checkpoint('final', {})
    assert guard_before['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True
    assert guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True
    assert len(rows) == len(phases)*8*80 and len({(row['phase'], row['face'], row['part']) for row in rows}) == len(rows)
    assert reference.pin(recipe_path) == retained_recipe and source_pins(args.source_ref, args.capture_policy, args.shadow_policy) == executed
    assert not profiler.observer_errors, 'Timing publication had errors; retain packets/evidence, review profile'
    canvas = capture.native_cfg['canvas']
    manifest = dict(schema='cat-low-memory-packets/1', directory=str(output), packets=rows,
        scenarios=[dict(action=args.action, phases=phases, width=canvas['width'], height=canvas['height'], groundY=canvas['height']-canvas['pivot_px'][1])],
        source_ref=args.source_ref, core=reference.CORE, executed=executed, retained_recipe=retained_recipe,
        capture_policy=args.capture_policy, capture_module=str(capture_path), shadow_policy=args.shadow_policy,
        source_guard_before=guard_before, source_guard=guard, phase_seconds=timings, quality=quality,
        timing=reference.pin(evidence/'TIMINGS.json'), limits='Diagnostic inclusive timings; nested scopes overlap. ZIP is baseline; optional NONE changes only lossless file transport. No bank writes or install.')
    reference.save(evidence/'manifest.json', manifest)
    reference.save(evidence/'CLOSED.json', dict(state='CLOSED_NATIVE_SPEED_PROFILE_NOT_INSTALLED', manifest=reference.pin(evidence/'manifest.json'), bank_unchanged_by_design=True))
    print('## NATIVE SPEED PROFILE CLOSED '+str(dict(phases=phases, packets=len(rows), manifest=reference.pin(evidence/'manifest.json'))), flush=True)


if __name__ == '__main__': main()
