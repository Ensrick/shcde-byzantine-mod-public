"""Compare the original and bulk-read model signatures on the exact greeting scene."""

from array import array
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import narrow_trial
import trial

PRIVATE = narrow_trial.PRIVATE.with_name('lord-greeting-contact-20261209-signature-benchmark')
CASE = narrow_trial.CASE.with_name('cloth_signature_benchmark_20261209')
ACTION = 'greeting_cape_r43_signature_benchmark'
PLAN = PRIVATE / 'plans/solve.json'
BODY = Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v7_keys_diagnostic/Lord_R42_Unarmed_Greeting_Diagnostic.blend')
ARCHIVE = narrow_trial.CASE / 'prepared/STATIC_SIGNATURE.json'
ARCHIVE_SHA = 'd32d77df15008cb46afd0c308aa3007e5028eb0c0ff692a778366f9e8efbbb02'
STREAM = HERE.parents[1] / 'signature_memory'
MODEL = HERE.parents[2] / 'skirt_restore_r29'
PINS = {
    ARCHIVE: ARCHIVE_SHA,
    MODEL / 'model_signature.py': '2bc2c1859be57ac2649e277c1a26326b2c787cd1ff3aff19f1fa57d281903e47',
    STREAM / 'stream_action_digest.py': '285cda56f33af5c92de6133b9292b36fcb7d7ac7d95c0657b21f07f080ef08ef',
    STREAM / 'stream_signature.py': '52b16b45069e2286846472e1cc3c93d460768ebfd8019de071257dac1f65d6f6',
}
COUNTS = {'meshes': 103, 'bindings': 107, 'armatures': 4, 'actions': 194, 'materials': 72}


def prepare():
    source = Path(__file__).resolve()
    for path, digest in {BODY: trial.BODY_SHA, **PINS}.items():
        trial.require(trial.sha(path) == digest, 'Benchmark authority changed: ' + str(path))
    PLAN.parent.mkdir(parents=True, exist_ok=True)
    trial.write_new(PLAN, dict(stage='solve', scene_path=str(BODY.resolve()), scene_sha256=trial.BODY_SHA,
                    input_files={str(path.resolve()): digest for path, digest in
                                 {source: trial.sha(source), **PINS}.items()}))


def transport(arguments):
    sys.modules['fast_trial'] = SimpleNamespace(HERE=HERE, PRIVATE=PRIVATE, CANDIDATE=BODY,
                                               WORKER=HERE / 'fast_worker.py')

    def adjust(source):
        source = narrow_trial.narrower(source)
        for old, new in (('lord-greeting-contact-20261209-narrow', PRIVATE.name),
                         ('cloth_contact3_20261209', CASE.name), (narrow_trial.ACTION, ACTION),
                         ("'native_worker.py', 'fast_bootstrap.py'", "'native_worker.py', 'signature_benchmark.py'"),
                         ("fast.HERE / 'fast_bootstrap.py'", "fast.HERE / 'signature_benchmark.py'")):
            source = trial.replace_once(source, old, new)
        return source

    trial.require(not any(value.startswith('--stage') for value in arguments), 'Benchmark is read-only')
    sys.argv = [sys.argv[0], '--stage', 'solve', *arguments]
    narrow_trial.derived('fast_transport', adjust).main()


def bulk_digest(action, curves, metrics):
    digest = hashlib.sha256(b'[')
    rows, total_keys = 0, 0
    for curve in curves(action):
        keys = curve.keyframe_points
        started = time.perf_counter()
        count = len(keys)
        vectors = [array('f', [0.]) * (2 * count) for _ in range(3)]
        if count:
            for field, buffer in zip(('co', 'handle_left', 'handle_right'), vectors):
                keys.foreach_get(field, buffer)
        read_done = time.perf_counter()
        co, left, right = vectors
        payload = [([co[i], co[i + 1]], [left[i], left[i + 1]], [right[i], right[i + 1]], key.interpolation)
                   for i, key in zip(range(0, count * 2, 2), keys, strict=True)]
        pack_done = time.perf_counter()
        if rows:
            digest.update(b', ')
        # Splitting the default outer JSON list does not change a single byte.
        digest.update(json.dumps([curve.data_path, curve.array_index, payload], sort_keys=True, default=str).encode())
        metrics['bulk_vector_read_seconds'] += read_done - started
        metrics['bulk_key_rows_seconds'] += pack_done - read_done
        metrics['bulk_json_hash_seconds'] += time.perf_counter() - pack_done
        rows += 1
        total_keys += count
    metrics['curves'] += rows
    metrics['keys'] += total_keys
    digest.update(b']')
    return digest.hexdigest()


def solve(_plan, path):
    import bpy

    sys.path[:0] = [str(STREAM), str(MODEL)]
    import model_signature
    from stream_action_digest import curves
    from stream_signature import make_signature_function

    trial.require(tuple(bpy.app.version[:2]) == (4, 4), 'Exact Blender 4.4 target required')
    trial.require(Path(bpy.data.filepath).resolve() == BODY.resolve(), 'Wrong opened greeting actor')
    trial.require(trial.sha(ARCHIVE) == ARCHIVE_SHA, 'Prepared signature archive changed')
    archive = trial.read(ARCHIVE)
    trial.require({name: len(values) for name, values in archive.items()} == COUNTS, 'Incomplete archive categories')
    started = time.perf_counter()
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    frame_done = time.perf_counter()
    original = json.loads(json.dumps(model_signature.signature(), allow_nan=False))
    original_done = time.perf_counter()
    metrics = dict(curves=0, keys=0, bulk_vector_read_seconds=0., bulk_key_rows_seconds=0., bulk_json_hash_seconds=0.)
    bulk_collect = make_signature_function(model_signature, lambda action: bulk_digest(action, curves, metrics),
                                           MODEL / 'model_signature.py')
    bulk_started = time.perf_counter()
    bulk = json.loads(json.dumps(bulk_collect(), allow_nan=False))
    bulk_done = time.perf_counter()
    original_diff = model_signature.differences(archive, original)
    bulk_diff = model_signature.differences(archive, bulk)
    parity = original == archive and bulk == archive
    trial.require(trial.sha(ARCHIVE) == ARCHIVE_SHA and trial.sha(BODY) == trial.BODY_SHA,
                  'Benchmark source or archive changed during collection')
    trial.write_new(PRIVATE / 'BENCHMARK.json', dict(status='PASS exact five-category parity' if parity else 'REFUSED signature mismatch',
                    scene_sha256=trial.BODY_SHA, archive_sha256=ARCHIVE_SHA, plan_sha256=trial.sha(path),
                    blender=bpy.app.version_string, frame=0, native_save_count=0,
                    counts={name: len(values) for name, values in bulk.items()},
                    seconds=dict(frame_setup=frame_done - started, original=original_done - frame_done,
                                 bulk_compile=bulk_started - original_done, bulk=bulk_done - bulk_started),
                    bulk_action_metrics=metrics, original_vs_archive=original_diff, bulk_vs_archive=bulk_diff,
                    action_digests=bulk['actions'], scope='Read-only exact greeting benchmark; original then bulk in one process.'))
    trial.require(parity, 'Original and bulk signatures must both equal the exact prepared archive')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args == ['prepare']:
        prepare()
    elif args[:1] == ['transport']:
        transport(args[1:])
    else:
        import native_worker

        trial.PRIVATE = PRIVATE
        native_worker.solve = solve
        native_worker.main()
