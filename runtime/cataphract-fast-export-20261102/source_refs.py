"""Bind plain prepared references to actual source bytes and the native environment.

No source data is saved. Call only inside the owned bounded worker after its
start gate; cold discovery opens the original read-only scenes under the
existing image-buffer eviction scope. Runtime/controller/docs edits are not
preparation dependencies. The caller still owns native output qualification.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cat_fast_prepared_values', HERE / 'prepared_refs.py')
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


def _sha(path):
    before = path.stat()
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(4 * 2**20): digest.update(chunk)
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Preparation dependency changed while hashing: ' + str(path))
    return digest.hexdigest()


def dependency_manifest(root, loadout):
    root = Path(root).resolve()
    sf = loadout.sf
    if Path(sf.R).resolve() != root:
        raise ValueError('Source-fit and cache namespace roots differ')
    files = {}

    def record(path, kind, expected=None):
        path = Path(path).resolve()
        actual = files[path]['sha256'] if path in files else _sha(path)
        if expected is not None and actual != expected:
            raise ValueError('Frozen preparation scene SHA differs: ' + str(path))
        row = dict(path=str(path), sha256=actual, kind=kind)
        if expected is not None: row['expected_sha256'] = expected
        files.setdefault(path, row)

    def read(path):
        path = Path(path).resolve()
        before = _sha(path)
        value = json.loads(path.read_text(encoding='utf-8'))
        record(path, 'json')
        if files[path]['sha256'] != before:
            raise ValueError('Preparation metadata changed while reading')
        return value

    p = Path(sf.P)
    actions = read(p / 'inputs.json')['actions']
    base = read(p / 'downward_current/preflight.json')['forward_original']
    approved = read(p / 'clasp_seating/candidate_receipt.json')
    for name in ('surface_fit.json', 'fit_probe.json'): read(p / 'clasp_seating' / name)
    read(root / 'art/cataphract/review/variant_fit_finish_r114/fit_receipt.json')
    read(root / 'art/cataphract/review/wrist_connection_r111/_work/reference_patch.json')
    native = read(Path(loadout.H) / 'inputs.json')
    scenes = [(base['scene'], base['sha256']), (approved['scene'], approved['scene_sha256'])]
    for action in ('rest', 'lance_walk'):
        item = next(x for x in actions if x['action'] == action)
        scenes.append((item['scene'], item['sha256']))
    scenes.extend((x['scene'], x['sha256']) for x in native['coats'])
    donor = native['lamellar_horse_material_donor']
    scenes.append((donor['scene'], donor['sha256']))
    for path, expected in scenes:
        record(root / path, 'scene', expected)

    # Include logical in-root ART paths before resolving compatibility links.
    helpers = {Path(sf.__file__), Path(loadout.__file__)}
    art = root / 'art'
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if not isinstance(filename, str): continue
        path = Path(os.path.abspath(filename))
        if path.suffix == '.py' and path.is_relative_to(art): helpers.add(path)
    for path in sorted(helpers, key=lambda x: str(x).casefold()): record(path, 'helper')
    app = sf.bpy.app
    build = app.build_hash
    environment = dict(blender_version=app.version_string,
        blender_build=build.hex() if isinstance(build, bytes) else str(build),
        numpy_version=np.__version__, python_version=platform.python_version(),
        platform=platform.platform(), machine=platform.machine(), byteorder=sys.byteorder)
    return dict(schema='cat-preparation-dependencies/1', source_root=str(root),
        files=sorted(files.values(), key=lambda x: x['path'].casefold()), environment=environment)


def _default_context_factory(root):
    path = root / 'runtime/cataphract-low-memory-pilot-20261029/cache_capture.py'
    spec = importlib.util.spec_from_file_location('cat_fast_reference_image_scope', path)
    native_cache = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native_cache)
    return lambda: native_cache.policy.ScopedImageBuffers(native_cache.frozen.n, native_cache.Images)


def _fingerprint(manifest):
    encoded = json.dumps(manifest, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    return hashlib.sha256(encoded).hexdigest()


def load_prepared(cache_path, root, loadout, *, discovery_context_factory=None):
    """Return ({refs,donors}, receipt), verifying actual dependencies even on hit."""
    began = time.monotonic()
    root = Path(root).resolve()
    if not Path(cache_path).resolve().is_relative_to((root / '_work').resolve()):
        raise ValueError('Prepared references must stay in the owned project work area')
    factory = discovery_context_factory or _default_context_factory(root)
    manifest = dependency_manifest(root, loadout)
    fingerprint = _fingerprint(manifest)

    def build():
        with factory():
            data = dict(refs=loadout.sf.references(), donors=loadout.donor_references())
        if _fingerprint(dependency_manifest(root, loadout)) != fingerprint:
            raise ValueError('Preparation dependencies changed during cold discovery')
        return data

    prepared = cache.PreparedReferences(cache_path, root, fingerprint, matrix_type=loadout.sf.Matrix)
    data, receipt = prepared.get_or_build(build)
    if type(data) is not dict or set(data) != {'refs', 'donors'}:
        raise ValueError('Prepared cache is not a references/donors pair')
    receipt.update(dependency_manifest=manifest, dependency_manifest_sha256=fingerprint,
                   preparation_seconds=time.monotonic()-began)
    return data, receipt
