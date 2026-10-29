"""Frozen all-tile A/A2 control; no Writer, bank edits or qualification decision.

The only render scheduling change is an immediate unchanged repeat of each
original face/group batch. Source settings, scene residency and math are frozen.
ReloadProof separately checks decoded float32 pixels; original sha_image remains
the metadata/packed-source guard and is never replaced by the diagnostic digest.
"""
import argparse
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
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
EVIDENCE_ROOT = ROOT / '_work/cataphract-full-variants-20261028/low_memory_pilot_20261029/baseline_repeat'
BANK = ROOT / '_work/cataphract-full-variants-20261028/bank_measured_pilot_1'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(FROZEN))
import bpy
import numpy as np
import reference
import tiled_capture as frozen
from export_action import Shadow
from image_reuse import Images
from pilot import Recorder

assert Path(frozen.__file__).resolve() == FROZEN / 'tiled_capture.py'
assert Path(sys.modules['capture'].__file__).resolve() == FROZEN / 'capture.py'
assert Path(reference.__file__).resolve() == HERE / 'reference.py'
assert Path(sys.modules[Recorder.__module__].__file__).resolve() == HERE / 'pilot.py'
policy_spec = importlib.util.spec_from_file_location('cat_frozen_repeat_image_policy', HERE / 'policy.py')
policy = importlib.util.module_from_spec(policy_spec)
policy_spec.loader.exec_module(policy)


class ReloadProof(policy.ScopedImageBuffers):
    """At most one <=512MiB float32 diagnostic array, freed before cache eviction."""
    LIMIT = 512 * 1024 * 1024

    def __init__(self, native, image_cache_class, evidence):
        super().__init__(native, image_cache_class)
        self.path = Path(evidence) / 'decoded_reload_proof.json'
        self.seen = set()
        self.proofs = []
        self.peak_temporary = 0
        self.failure = None
        self.stage = 'construction'

    def decoded(self, image):
        dimensions = tuple(image.size)
        count = len(image.pixels)
        size = count * np.dtype(np.float32).itemsize
        if count <= 0 or min(dimensions) <= 0 or size > self.LIMIT:
            raise ValueError('Decoded-image proof refused: zero pixels or >512MiB temporary buffer: ' + str((dimensions, size)))
        self.peak_temporary = max(self.peak_temporary, size)
        values = np.empty(count, dtype=np.float32)
        try:
            image.pixels.foreach_get(values)
            digest = hashlib.sha256(memoryview(values).cast('B')).hexdigest()
        finally:
            del values
        return dict(dimensions=list(dimensions), values=count, temporary_bytes=size, float32_pixel_sha256=digest)

    def release(self, image):
        eligible = (image is not None and image.source == 'FILE' and image.packed_file is not None and
                    image.has_data and not getattr(image, 'is_dirty', True))
        if not eligible:
            return super().release(image)
        # Descriptors survive library scene changes and avoid pointer reuse.
        descriptor = dict(original_sha_image=self.old_hash(image), name=image.name,
                          alpha_mode=image.alpha_mode, colorspace=image.colorspace_settings.name,
                          dimensions=list(image.size))
        identity = json.dumps(descriptor, sort_keys=True)
        if identity in self.seen:
            return super().release(image)
        try:
            before = self.decoded(image)
            super().release(image)
            after = self.decoded(image)
            assert before == after, 'Cache reload changed actual decoded float32 pixels: ' + image.name
            assert self.old_hash(image) == descriptor['original_sha_image'], 'Original metadata/packed guard changed'
            super().release(image)
            self.seen.add(identity)
            self.proofs.append(dict(stage=self.stage, descriptor=descriptor, before=before, after=after, equal=True))
            if len(self.proofs) % 32 == 0:
                self.save_proof()
        except BaseException as error:
            self.failure = dict(stage=self.stage, descriptor=descriptor, error=repr(error))
            raise

    def save_proof(self):
        value = dict(schema='cat-clean-decoded-reload-proof/1',
                     decoded_unique_proofs=len(self.proofs), temporary_array_limit_bytes=self.LIMIT,
                     peak_temporary_array_bytes=self.peak_temporary, proofs=self.proofs, failure=self.failure,
                     scope='Constructor/source-close and original image-cache dedup release; unique full descriptors',
                     original_metadata_hash_retained=True, source_pixels_or_properties_written=False,
                     image_buffer_policy=super().report())
        self.path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

    def __exit__(self, kind, value, traceback):
        try:
            return super().__exit__(kind, value, traceback)
        finally:
            self.save_proof()


def source_pins(source_ref):
    assert re.fullmatch('[0-9a-f]{40}', source_ref)
    rows = []
    # Recorder is reused unchanged from the measured candidate pilot.
    for name in ['baseline_repeat.py', 'capture.py', 'policy.py', 'reference.py', 'pilot.py']:
        path = HERE / name
        canonical = subprocess.check_output(['git', '-C', str(ROOT), 'show', source_ref + ':' + path.relative_to(ROOT).as_posix()])
        assert path.read_bytes().replace(b'\r\n', b'\n') == canonical, 'Uncommitted repeat-control source: ' + name
        rows.append(reference.pin(path))
    return rows


def render_phase(capture, groups, shadows, worker, phase, frame, packet, recorder):
    began = time.monotonic()
    capture.snapshot(frame)
    snapshot_seconds = time.monotonic() - began
    recorder.record('phase_' + str(phase) + '_all_tiles_snapshotted')
    arms = ('A', 'A2')
    rendering = {arm: 0. for arm in arms}
    # Frozen production order is face outer, group inner. Each batch is
    # repeated immediately without edits/rebuild/source reload in between.
    for face in range(8):
        for index, group in enumerate(groups):
            for arm in arms:
                batch_started = time.monotonic()
                rendered = capture.batch(group, face)
                assert set(rendered) == set(group)
                for key, (value, _, _) in rendered.items():
                    packet(arm, phase, face, key, value)
                rendered.clear()
                capture.rows.clear()
                rendering[arm] += time.monotonic() - batch_started
                recorder.record(f'phase_{phase}_face_{face}_group_{index}_{arm}')
        # One actual original Shadow packet per stream/facing is written
        # independently to both arms. Shadow repeatability is not tested.
        for key, native in shadows.items():
            value = worker.packet(capture, native, face)
            for arm in arms:
                packet(arm, phase, face, key, value)
    result = dict(phase=phase, paired_seconds=time.monotonic() - began,
                  shared_snapshot_seconds=snapshot_seconds, batch_seconds=rendering)
    recorder.record('phase_' + str(phase) + '_pair_complete')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--action', choices=list(reference.SCENARIOS), required=True)
    for name in ['out', 'evidence', 'source-ref']:
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output, evidence = Path(args.out).resolve(), Path(args.evidence).resolve()
    assert output.is_relative_to(Path('C:/CodexArtReviews').resolve()) and output != Path('C:/CodexArtReviews').resolve()
    assert evidence == EVIDENCE_ROOT / args.action, 'Dedicated baseline-repeat evidence namespace required'
    assert not output.exists() and not evidence.exists(), 'Preserve prior pilot/reference/failure outputs'
    executed = source_pins(args.source_ref)
    item = next(v for v in reference.read(FROZEN / 'inputs.json')['actions'] if v['action'] == args.action)
    recipe_path = BANK / args.action / 'recipe.json'
    recipe = reference.read(recipe_path)
    reference.frozen_sources(recipe)
    assert recipe['action'] == item, 'Catalog/action differs from the retained frozen826 bank recipe'
    source_recipe = reference.pin(recipe_path)
    output.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    arms = ('A', 'A2')
    for arm in arms:
        (output / arm).mkdir()
        (evidence / arm).mkdir()
    reference.save(evidence / 'recipe.json', recipe)
    recorder = Recorder(evidence)
    recorder.record('factory')
    extra, shadows = {}, {}
    for style in ['lamellar', 'scale']:
        for shape, shield in [('almond_kite', 'almond_kite/chevrons_white'), ('sentinel_round', None), ('long_kite', 'long_kite/chevrons_white')]:
            key = 'shadow_' + style + '_' + shape
            if shield:
                extra[key] = dict(style=style, shield=shield)
            shadows[key] = key if shield else 'core_' + style + '_steel'
    proof = ReloadProof(frozen.n, Images, evidence)
    with proof:
        capture = frozen.TiledCapture(item, evidence / 'temporary', extra=extra, mask_mode='native')
    recorder.record('constructed_frozen_capture')
    keys = [key for key in capture.cases if not key.startswith('shadow_')]
    assert len(keys) == len(set(keys)) == 74
    groups = [keys[:14], keys[14:44], keys[44:]]
    rows = {arm: [] for arm in arms}
    phase_timings = []

    def packet(arm, phase, face, key, value):
        assert value[:4] in (b'CLY1', b'CSH1')
        name = args.action + f'_p{phase}_f{face}_' + key + ('.csh' if value[:4] == b'CSH1' else '.cly')
        with (output / arm / name).open('xb') as stream:
            stream.write(value)
        rows[arm].append(dict(action=args.action, phase=phase, face=face, part=key, file=name,
                              bytes=len(value), sha256=hashlib.sha256(value).hexdigest()))

    worker = Shadow(evidence)
    try:
        for phase in reference.SCENARIOS[args.action]:
            phase_timings.append(render_phase(capture, groups, shadows, worker, phase, item['frames'][phase], packet, recorder))
        proof.stage = 'source-close'
        with proof:
            guard = capture.verify()
        recorder.record('source_guard_passed')
    finally:
        worker.close()
    assert guard['original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged'] is True
    assert proof.failure is None and proof.proofs
    count = len(reference.SCENARIOS[args.action]) * 8 * 80
    canvas = capture.native_cfg['canvas']
    manifests = {}
    for arm in arms:
        assert len(rows[arm]) == count and len({(row['phase'], row['face'], row['part']) for row in rows[arm]}) == count
        result = dict(schema='cat-low-memory-packets/1', directory=str(output / arm),
             scenarios=[dict(action=args.action, phases=reference.SCENARIOS[args.action], width=canvas['width'],
                             height=canvas['height'], groundY=canvas['height'] - canvas['pivot_px'][1])],
             packets=rows[arm], source_ref=args.source_ref, core=reference.CORE, executed=executed,
             retained_recipe=source_recipe,
             source_guard=guard, arm=arm, control='Frozen all-tile TiledCapture; immediate unchanged same-batch repeat',
             render_order='phase/face/group/A-then-A2', decoded_reload_proof=reference.pin(proof.path),
             paired_phase_timings=phase_timings, total_seconds=time.monotonic() - recorder.start, stages=recorder.stages,
             shared_original_shadow_packets=True,
             limits='Same frozen scene A/A2 numerical variation control; no new-policy qualification, full export or game acceptance.')
        path = evidence / arm / 'manifest.json'
        reference.save(path, result)
        manifests[arm] = reference.pin(path)
    assert source_pins(args.source_ref) == executed
    assert reference.pin(recipe_path) == source_recipe, 'Retained bank recipe changed during control'
    reference.save(evidence / 'CLOSED.json', dict(schema='cat-frozen-native-repeat/1', action=args.action, manifests=manifests,
                   decoded_reload_proof=reference.pin(proof.path), source_ref=args.source_ref, source_guard=guard,
                   packets_per_arm=count, qualified=False))
    print('## FROZEN BASELINE REPEAT CLOSED ' + json.dumps(dict(action=args.action, packets_per_arm=count, manifests=manifests)), flush=True)


if __name__ == '__main__':
    main()
