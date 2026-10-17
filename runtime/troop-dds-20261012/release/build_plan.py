"""Freeze an exact committed DDS plan from explicitly pinned offline artifacts.

This tool creates only a fresh private stage. It never writes to the game, changes
an input, installs, deletes output, runs the game, or grants live acceptance.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import types
import zipfile
import zlib

import transaction as t


def canonical(path):
    path = Path(path)
    if not path.is_absolute():
        raise RuntimeError('An explicit absolute artifact/root path is required')
    # Inspect the given ancestry before resolve can hide a junction.
    t.secure(Path(path.anchor), path.relative_to(path.anchor).as_posix())
    return path.resolve()


def pinned(row):
    path = canonical(row['path'])
    if not path.is_file() or t.sha(path) != row['sha256']:
        raise RuntimeError('Pinned input file differs: ' + str(path))
    return path


def git_blob(repo, commit, relative):
    return subprocess.check_output(['git', '-C', str(repo), 'show', commit + ':' + relative])


def git_export(repo, commit, required):
    """Use archive bytes and retain exact blob/export identity separately."""
    archive = subprocess.check_output(['git', '-C', str(repo), 'archive', '--format=zip', commit, '--', *sorted(required)])
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        files = [entry for entry in zipped.infolist() if not entry.is_dir()]
        if (len(files) != len(required) or {entry.filename for entry in files} != required
                or len({entry.filename.casefold() for entry in files}) != len(files)):
            raise RuntimeError('Archive export source inventory differs from exact committed text paths')
        exported = {}
        for entry in files:
            mode = entry.external_attr >> 16
            if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) and not stat.S_ISREG(mode)):
                raise RuntimeError('Archive export contains nonregular source')
            exported[entry.filename] = zipped.read(entry)
    return exported


def stable_copy(source, target, fingerprint):
    source = canonical(source)
    before = source.stat()
    if t.sha(source) != fingerprint:
        raise RuntimeError('Source hash differs before stage copy')
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as src, target.open('xb') as out:
        shutil.copyfileobj(src, out, length=1024 * 1024)
    after = source.stat()
    if (t.sha(target) != fingerprint or t.sha(source) != fingerprint
            or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)):
        raise RuntimeError('Input changed during independent stage copy')


def can_link(source, output, immutable_root):
    source = canonical(source)
    if (not source.is_relative_to(immutable_root)
            or source.stat().st_dev != output.stat().st_dev
            or not getattr(source.stat(), 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_READONLY):
        raise RuntimeError('Hardlinks require read-only immutable input on the same volume')
    if os.name != 'nt':
        raise RuntimeError('Hardlink preparation is restricted to reviewed NTFS inputs')
    import ctypes
    from ctypes import wintypes
    volume, filesystem = ctypes.create_unicode_buffer(32768), ctypes.create_unicode_buffer(256)
    kernel = ctypes.windll.kernel32
    kernel.GetVolumePathNameW.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD)
    kernel.GetVolumePathNameW.restype = wintypes.BOOL
    kernel.GetVolumeInformationW.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        wintypes.LPWSTR, wintypes.DWORD)
    kernel.GetVolumeInformationW.restype = wintypes.BOOL
    if not kernel.GetVolumePathNameW(str(source), volume, len(volume)):
        raise RuntimeError('Cannot identify immutable input volume')
    if not kernel.GetVolumeInformationW(volume.value, None, 0, None, None, None, filesystem, len(filesystem)):
        raise RuntimeError('Cannot identify immutable input filesystem')
    if filesystem.value.upper() != 'NTFS':
        raise RuntimeError('Reviewed artifact hardlinks require NTFS')


def stable_link(source, target, fingerprint, immutable_root, output):
    can_link(source, output, immutable_root)
    before = source.stat()
    if t.sha(source) != fingerprint:
        raise RuntimeError('Immutable source differs before hardlink')
    target.parent.mkdir(parents=True, exist_ok=True)
    os.link(source, target)
    after = source.stat()
    if (not os.path.samefile(source, target) or t.sha(target) != fingerprint
            or (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)):
        raise RuntimeError('Immutable source changed during hardlink preparation')


def archive_codec_dds(source, output, receipt, item, game, method='deflated'):
    """Retain one exact DDS in a bounded private archive; never extract/delete it."""
    source, output, receipt, game = map(canonical, (source, output, receipt, game))
    if (not game.is_dir() or any(p.is_relative_to(game) for p in (source, output, receipt))
            or output == receipt or output.exists() or receipt.exists()
            or not output.parent.is_dir() or receipt.parent != output.parent):
        raise RuntimeError('Codec archive requires fresh paired private output outside the game')
    if method not in ('deflated', 'stored'):
        raise RuntimeError('Codec archive permits only DEFLATED or STORED')
    binding = t.codec_raw_binding(source, item)
    before = (source.stat().st_size, source.stat().st_mtime_ns, t.sha(source))
    if item['format'] != 'BC7_UNORM' or binding['ddsBytes'] > 148 + 4096 * 4096:
        raise RuntimeError('Codec archive input exceeds reviewed BC7 page bounds')
    writer = Path(__file__).resolve()
    dependency_paths = {Path(sys.executable).resolve(), Path(zipfile.__file__).resolve()}
    zlib_file = getattr(zlib, '__file__', None)
    if zlib_file:
        dependency_paths.add(Path(zlib_file).resolve())
    python_dll = Path(sys.base_prefix) / f'python{sys.version_info.major}{sys.version_info.minor}.dll'
    if python_dll.is_file():
        dependency_paths.add(python_dll.resolve())
    def dependencies():
        return {'python': sys.version, 'zlib': zlib.ZLIB_VERSION, 'zlibRuntime': zlib.ZLIB_RUNTIME_VERSION,
                'zlibModuleOrigin': zlib.__spec__.origin,
                'files': {str(p): t.sha(canonical(p)) for p in sorted(dependency_paths)}}
    producer_sha, dependencies_before = t.sha(writer), dependencies()
    t.ensure_space(output.parent, binding['ddsBytes'] + 65536 + 65536, 'bounded lossless proof archive and receipt')
    info = zipfile.ZipInfo('payload.dds', (1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o444) << 16
    info.compress_type = zipfile.ZIP_DEFLATED if method == 'deflated' else zipfile.ZIP_STORED
    info._compresslevel = 9 if method == 'deflated' else None
    crc = 0
    with t.codec_dds_stream(source, binding, item) as (bounded, header):
        with zipfile.ZipFile(output, 'x', compression=info.compress_type, compresslevel=9,
                             allowZip64=False) as archive:
            with archive.open(info, 'w', force_zip64=False) as target:
                target.write(header)
                crc = zlib.crc32(header, crc)
                while bounded.used < binding['ddsBytes']:
                    data = bounded.read(min(1024 * 1024, binding['ddsBytes'] - bounded.used))
                    target.write(data)
                    crc = zlib.crc32(data, crc)
    archived = {**binding, 'storage': 'zip', 'sha256': t.sha(output), 'bytes': output.stat().st_size,
                'member': 'payload.dds', 'crc32': crc, 'method': method,
                'compressionLevel': 9 if method == 'deflated' else None}
    with t.codec_dds_stream(output, archived, item):
        pass
    if (before != (source.stat().st_size, source.stat().st_mtime_ns, t.sha(source))
            or t.sha(writer) != producer_sha or dependencies() != dependencies_before):
        raise RuntimeError('Codec archive source/writer/dependencies changed')
    proof = {'schema': 'troop_dds_lossless_dds_archive/1', 'passed': True,
             'writer': {'source': t.REL + '/release/build_plan.py', 'sha256': producer_sha},
             'input': {'sha256': binding['ddsSHA256'], 'bytes': binding['ddsBytes'],
                       'headerSHA256': binding['headerSHA256']},
             'output': archived, 'dimensions': {'width': item['width'], 'height': item['height']},
             'dependenciesBefore': dependencies_before, 'dependenciesAfter': dependencies_before,
             'sourceInputsBeforeAfterStable': True, 'sourceRetained': True,
             'extractionPerformed': False, 'gameWrites': False}
    t.write(receipt, proof)
    return proof


def measurement_proof_artifacts(inputs, game, output):
    """Collect the single exact same-host companion without running its workers."""
    proof_path = pinned(inputs['measurementProof'])
    if proof_path.is_relative_to(game) or output.is_relative_to(proof_path.parent):
        raise RuntimeError('Measurement proof must be an immutable separate private root')
    proof = t.read(proof_path)
    if (proof.get('schema') != 'troop_same_host_measurement_artifacts/1'
            or proof.get('measurementSHA256') != inputs['measurement']['sha256']
            or set(proof.get('receipts', {})) != {'build', 'tiny', 'buildExecution', 'sourceExport', 'execution'}):
        raise RuntimeError('Exact same-host actual measurement proof required')
    binding = {'source': 'evidence/measurement/proof.json',
        'sha256': inputs['measurementProof']['sha256'], 'bytes': proof_path.stat().st_size}
    artifacts = [(proof_path, binding['source'], binding['sha256'], False)]
    for declaration in [*proof['receipts'].values(), *proof['artifacts'].values()]:
        if (set(declaration) != {'source', 'bytes', 'sha256'} or type(declaration['bytes']) is not int
                or declaration['bytes'] < 0 or not declaration['source'].startswith('evidence/measurement/')):
            raise RuntimeError('Exact measurement companion source/bytes/SHA declaration required')
        source = t.secure(proof_path.parent, declaration['source'])
        if source.stat().st_size != declaration['bytes'] or t.sha(source) != declaration['sha256']:
            raise RuntimeError('Actual measurement companion byte identity differs')
        artifacts.append((source, declaration['source'], declaration['sha256'], False))
    return binding, artifacts


def prepare(repo, inputs_path, output, link_dds=False):
    repo, inputs_path, output = map(canonical, (repo, inputs_path, output))
    inputs = t.source_build_pinned_json(inputs_path, t.sha(inputs_path))
    if inputs.get('schema') != 'troop_dds_release_inputs/1':
        raise RuntimeError('Explicit pinned DDS release inputs required')
    kind = t.loader_build_kind(inputs)
    build_key = 'sourceBuild' if kind == 'owning-source' else 'transform'
    root_key = 'sourceBuildRoot' if kind == 'owning-source' else 'transformRoot'
    commit = inputs['sourceCommit']
    if len(commit) != 40 or any(c not in '0123456789abcdef' for c in commit):
        raise RuntimeError('Exact source commit required')
    required = t.required_source_paths(repo, commit, kind == 'owning-source')
    own = git_blob(repo, commit, t.REL + '/release/build_plan.py')
    if Path(__file__).read_bytes().replace(b'\r\n', b'\n') != own.replace(b'\r\n', b'\n'):
        raise RuntimeError('Execute the committed plan builder')
    baseline = canonical(inputs['baseline'])
    index = t.source_build_pinned_json(baseline / 'index.json', inputs['baselineIndexSHA256'])
    if index.get('complete') is not True or t.sha(baseline / 'index.json') != inputs['baselineIndexSHA256']:
        raise RuntimeError('Canonical captured baseline index differs/incomplete')
    game = canonical(index['game'])
    current_path, current_sha = inputs.get('installationStackBaseline'), inputs.get('installationStackBaselineIndexSHA256')
    if (current_path is None) != (current_sha is None):
        raise RuntimeError('Installation stack root/hash must be supplied together')
    current = canonical(current_path) if current_path is not None else None
    installation_binding = None
    if current is not None:
        if t.sha(current / 'index.json') != current_sha:
            raise RuntimeError('Explicit installation stack index hash differs')
        current_index = t.source_build_pinned_json(current / 'index.json', current_sha)
        installation_binding = {'indexSHA256': current_sha, 'schema': current_index.get('schema'),
            'originalArtBaselineIndexSHA256': current_index.get('originalArtBaselineIndexSHA256'),
            'reviewedAuthorizationSHA256': current_index.get('reviewedAuthorizationSHA256')}
    conversion_root, transform_root = map(canonical, (inputs['conversionRoot'], inputs[root_key]))
    if output.exists() or output.is_relative_to(game):
        raise RuntimeError('Use a fresh private stage outside the game')
    for root in (baseline, conversion_root, transform_root, *([current] if current is not None else [])):
        if root.is_relative_to(game) or output.is_relative_to(root):
            raise RuntimeError('Artifacts/output must be outside the game and distinct')
    conversion_path, transform_path = pinned(inputs['conversion']), pinned(inputs[build_key])
    if conversion_path != conversion_root / 'mapping.json' or transform_path != transform_root / 'receipt.json':
        raise RuntimeError('Mapping/transform receipt must be at the explicit final root')
    if kind == 'owning-source':
        mapping = t.source_build_pinned_json(conversion_path, inputs['conversion']['sha256'])
        transform = t.source_build_pinned_json(transform_path, inputs[build_key]['sha256'])
    else:
        mapping, transform = t.read(conversion_path), t.read(transform_path)
    if (mapping.get('complete') is not True or transform.get('deployable') is not True
            or transform.get('mode') != ('source-build' if kind == 'owning-source' else 'build')):
        raise RuntimeError('Partial conversion or nondeployable transform cannot be staged')
    if transform['assetContractSHA256'] != inputs['conversion']['sha256']:
        raise RuntimeError('Transform was not built against this exact final conversion mapping')
    if kind == 'owning-source':
        committed_recipe = t.source_build_json_bytes(git_blob(repo, commit, t.SOURCE_BUILD_RECIPE))
        input_paths = t.loader_source_paths(kind, committed_recipe)
        source_bindings_for_build = {}
        binary_sources = set(committed_recipe.get('binarySources', []))
        for relative in sorted(input_paths):
            blob = git_blob(repo, commit, relative)
            exported = (Path(__file__).resolve().parents[3] / relative).read_bytes()
            if (blob != exported if relative in binary_sources else blob.replace(b'\r\n', b'\n') != exported.replace(b'\r\n', b'\n')):
                raise RuntimeError('Executing owning-source export differs from declared commit')
            source_bindings_for_build[relative] = {'blobSHA256': hashlib.sha256(blob).hexdigest(),
                                                   'exportSHA256': hashlib.sha256(exported).hexdigest()}
        from capture_stack import validate_context
        _, compiler_stack, context = validate_context(baseline, current, current_sha)
        if transform.get('sourceCommit') != commit:
            raise RuntimeError('Owning-source build commit differs')
        t.source_build_evidence(transform_root, transform, compiler_stack, inputs['conversion']['sha256'], source_bindings_for_build)

    artifacts = []
    operations, scopes = [], []
    native_binding = None
    cache_binding = mapping.get('colourCache')
    if cache_binding is not None:
        if inputs.get('corpusNative') is not None or inputs.get('corpusContinuationNative') is not None:
            raise RuntimeError('Direct colour cache is separate from old whole-corpus/continuation acceptance')
        cache_root = canonical(inputs['colourCacheRoot'])
        cache_path = pinned(inputs['colourCache'])
        if (cache_root.is_relative_to(game) or output.is_relative_to(cache_root)
                or cache_path != t.secure(cache_root, cache_binding['source'])
                or inputs['colourCache']['sha256'] != cache_binding['sha256']
                or cache_path.stat().st_size != cache_binding['bytes']
                or inputs['colourCache'].get('bytes') != cache_binding['bytes']):
            raise RuntimeError('Exact independent colour-cache root/index binding required')
        relative = t.REL + '/release/colour_cache.py'
        if relative not in required:
            raise RuntimeError('Colour-cache adapter must be committed in this release')
        helper = t.secure(Path(__file__).resolve().parents[3], relative)
        raw, blob = helper.read_bytes(), git_blob(repo, commit, relative)
        if raw.replace(b'\r\n', b'\n') != blob.replace(b'\r\n', b'\n'):
            raise RuntimeError('Executing colour-cache adapter differs from committed source')
        with t.colour_cache_reader(helper, hashlib.sha256(raw).hexdigest()) as cache:
            for relative, row in cache.collect(cache_root, cache_binding, mapping).items():
                artifacts.append((row['path'], relative, row['sha256'], False))
    elif inputs.get('colourCache') is not None or inputs.get('colourCacheRoot') is not None:
        raise RuntimeError('Unexpected colour-cache release inputs without mapped cache rows')
    if inputs.get('corpusNative') is not None and inputs.get('corpusContinuationNative') is not None:
        raise RuntimeError('Ordinary and typed continuation release inputs are mutually exclusive')
    native_evidence_name = 'corpusNative'
    if inputs.get('corpusContinuationNative') is not None:
        native_evidence_name = 'corpusContinuationNative'
        helper_relatives = t.continuation_consumer_sources()
        if not set(helper_relatives).issubset(required):
            raise RuntimeError('Typed continuation consumer/helper source inventory must be committed')
        # The actual exported source tree running this committed builder supplies
        # the collector bytes. Each captured raw byte buffer is also joined to its
        # committed blob under the existing CRLF/LF source-export policy; the
        # source-pinned factory then holds those exact bytes through collection.
        source_root = Path(__file__).resolve().parents[3]
        collector_bindings = {}
        for relative in helper_relatives:
            actual = t.secure(source_root, relative)
            raw, blob = actual.read_bytes(), git_blob(repo, commit, relative)
            if b'\0' in raw or raw.replace(b'\r\n', b'\n') != blob.replace(b'\r\n', b'\n'):
                raise RuntimeError('Captured continuation collector source differs from committed blob')
            collector_bindings[relative] = {'blobSHA256': hashlib.sha256(blob).hexdigest(),
                                           'exportSHA256': hashlib.sha256(raw).hexdigest()}
        native_path = pinned(inputs['corpusContinuationNative'])
        if not native_path.is_relative_to(conversion_root):
            raise RuntimeError('Typed continuation release index must be inside the explicit conversion root')
        authority = inputs['corpusContinuationNative'].get('authority')
        if (type(authority) is not dict or set(authority) not in ({'ownedControllerGoSHA256'}, {'ownedControllerGoSHA256', 'freshAuthority'})
                or type(authority['ownedControllerGoSHA256']) is not str
                or len(authority['ownedControllerGoSHA256']) != 64
                or any(c not in '0123456789abcdef' for c in authority['ownedControllerGoSHA256'])):
            raise RuntimeError('Separate exact owned-controller GO authority pin required')
        if 'freshAuthority' in authority and type(authority['freshAuthority']) is not dict:
            raise RuntimeError('Root-authored fresh authority tuple is required, never inferred from evidence')
        native_binding = {'source': native_path.relative_to(conversion_root).as_posix(),
                          'sha256': inputs['corpusContinuationNative']['sha256'],
                          'bytes': native_path.stat().st_size, 'authority': dict(authority)}
        with t.continuation_native_reader(source_root, collector_bindings,
                expected_fresh_authority=authority.get('freshAuthority')) as module:
            groups, native_files = module.aggregate(conversion_root, native_binding, mapping,
                                                     inputs['conversion']['sha256'])
            identities = module.artifact_bindings()
            if set(identities) != native_files:
                raise RuntimeError('Typed continuation collector complete artifact declaration differs')
            for relative in sorted(native_files):
                artifacts.append((t.secure(conversion_root, relative), relative, identities[relative]['sha256'], False))
    elif inputs.get('corpusNative') is not None or any(r.get('corpusRepair') is not None for r in mapping['files']):
        if inputs.get('corpusNative') is None:
            raise RuntimeError('Generic final mapping requires its explicit pinned release index')
        helper_relative = t.REL + '/release/corpus_native_guard.py'
        if helper_relative not in required:
            raise RuntimeError('Generic release consumer must be committed in the requested source export')
        # This collector uses the exact committed blob in memory. The complete
        # guard later executes the actual staged archive bytes under its pin.
        helper_bytes = git_blob(repo, commit, helper_relative)
        module = types.ModuleType('committed_corpus_native_collector')
        module.__file__, module.t = helper_relative, t
        exec(compile(helper_bytes, helper_relative, 'exec'), module.__dict__)
        native_path = pinned(inputs['corpusNative'])
        if not native_path.is_relative_to(conversion_root):
            raise RuntimeError('Generic release index must be inside the explicit conversion artifact root')
        native_binding = {'source': native_path.relative_to(conversion_root).as_posix(),
                          'sha256': inputs['corpusNative']['sha256'], 'bytes': native_path.stat().st_size}
        groups, native_files = module.aggregate(conversion_root, native_binding, mapping, inputs['conversion']['sha256'])
        identities = {native_binding['source']: native_binding}
        for group in groups.values():
            package, _ = t.codec_package(conversion_root, dict(group['item'], codecException=group['binding']))
            declarations = [group['binding']['proof'], *[r for r in package['namedInputs'].values() if r['basis'] == 'proof-evidence']]
            for declaration in declarations:
                prior = identities.setdefault(declaration['source'], declaration)
                if prior != declaration:
                    raise RuntimeError('Generic shared portable artifact declaration conflicts')
        for relative in sorted(native_files):
            artifacts.append((t.secure(conversion_root, relative), relative, identities[relative]['sha256'], False))
    for row in mapping['files']:
        source = t.secure(conversion_root / 'art', row['target'])
        artifacts.append((source, 'bundle/' + row['target'], row['newSHA256'], True))
        operations.extend([
            {'kind': 'archive', 'target': row['source'], 'before': row['oldSHA256'], 'after': None, 'source': None},
            {'kind': 'add', 'target': row['target'], 'before': None, 'after': row['newSHA256'], 'source': row['target']}])
        if row.get('codecException'):
            kind = row['codecException'].get('kind')
            if kind in (None, 'uniform-official'):
                for control in ('failedControl', 'successfulControl'):
                    receipt = row['codecException'][control]
                    artifacts.append((t.secure(conversion_root, receipt['source']), receipt['source'], receipt['sha256'], False))
            elif kind in ('official-bc7-block-selection', 'owned-bc7-block-repair'):
                package, paths = t.codec_package(conversion_root, row)
                bindings = {row['codecException']['proof']['source']: row['codecException']['proof']}
                for binding in package['namedInputs'].values():
                    if binding['basis'] == 'proof-evidence':
                        bindings[binding['source']] = binding
                for relative in sorted(paths):
                    artifacts.append((t.secure(conversion_root, relative), relative, bindings[relative]['sha256'], False))
            else:
                raise RuntimeError('Unknown codec provenance kind')
    for row in mapping['metadata']:
        artifacts.append((t.secure(conversion_root / 'art', row['target']), 'bundle/' + row['target'], row['newSHA256'], False))
        operations.append({'kind': 'replace', 'target': row['target'], 'before': row['oldSHA256'],
                           'after': row['newSHA256'], 'source': row['target']})
    if kind == 'owning-source':
        for item in transform['artifacts']:
            artifacts.append((t.source_build_file(transform_root, item),
                              'evidence/source-build/' + item['source'], item['sha256'], False))
        for provider in transform['providers']:
            target, name = provider['target'], provider['provider']
            artifacts.append((t.secure(transform_root, name + '/candidate/' + name + '.dll'),
                              'bundle/' + target, provider['afterSHA256'], False))
            operations.append({'kind': 'replace', 'target': target, 'before': provider['beforeSHA256'],
                               'after': provider['afterSHA256'], 'source': target, 'version': provider['version']})
            scopes.append({'target': target, 'source': 'evidence/source-build/' + provider['sourceScope']['source'],
                           'sha256': provider['sourceScopeSHA256']})
    else:
        for provider in transform['providers']:
            target, name = provider['target'], Path(provider['target']).stem
            recipe_path = t.secure(transform_root, name + '.recipe.json')
            if t.sha(recipe_path) != provider['recipeSHA256']:
                raise RuntimeError('Transform recipe differs from exact build receipt')
            recipe = t.read(recipe_path)
            artifacts.append((t.secure(transform_root, name + '/candidate/' + name + '.dll'),
                              'bundle/' + target, provider['afterSHA256'], False))
            operations.append({'kind': 'replace', 'target': target, 'before': provider['beforeSHA256'],
                               'after': provider['afterSHA256'], 'source': target, 'version': recipe['afterVersion']})
            relative = 'evidence/scopes/' + name + '.json'
            artifacts.append((t.secure(transform_root, name + '/scope.json'), relative, provider['scopeSHA256'], False))
            scopes.append({'target': target, 'source': relative, 'sha256': provider['scopeSHA256']})
            artifacts.append((recipe_path, 'evidence/recipes/' + name + '.json', provider['recipeSHA256'], False))
    operations.sort(key=lambda r: r['target'])
    entrypoint_path = pinned(inputs['entrypoints'])
    entrypoint_receipt = (t.source_build_pinned_json(entrypoint_path, inputs['entrypoints']['sha256'])
                          if kind == 'owning-source' else t.read(entrypoint_path))
    entrypoints = {'source': 'evidence/entrypoints/receipt.json', 'sha256': inputs['entrypoints']['sha256']}
    artifacts.append((entrypoint_path, entrypoints['source'], entrypoints['sha256'], False))
    for run in entrypoint_receipt['runs']:
        artifacts.append((t.secure(entrypoint_path.parent, run['report']),
                          'evidence/entrypoints/' + run['report'], run['report_sha256'], False))
    corpus_path = pinned(inputs['corpus'])
    corpus_receipt = (t.source_build_pinned_json(corpus_path, inputs['corpus']['sha256'])
                      if kind == 'owning-source' else t.read(corpus_path))
    corpus = {'source': 'evidence/corpus/receipt.json', 'sha256': inputs['corpus']['sha256']}
    artifacts.append((corpus_path, corpus['source'], corpus['sha256'], False))
    for run in corpus_receipt['runs']:
        artifacts.append((t.secure(corpus_path.parent, run['report']),
                          'evidence/corpus/' + run['report'], run['report_sha256'], False))
    mask_path = pinned(inputs['maskChannels'])
    mask_receipt = t.read(mask_path)
    mask_binding = {'source': 'evidence/mask-channels/receipt.json', 'sha256': inputs['maskChannels']['sha256']}
    artifacts.append((mask_path, mask_binding['source'], mask_binding['sha256'], False))
    failure = mask_receipt['failureEvidence']
    artifacts.append((t.secure(mask_path.parent, failure['source']),
                      'evidence/mask-channels/' + failure['source'], failure['sha256'], False))
    if 'maskPolicy' in mapping:
        shader = mapping['maskShaderProof']
        shader_path = pinned(shader)
        if shader_path.stat().st_size != shader['bytes']:
            raise RuntimeError('Canonical mask shader proof byte length differs')
        artifacts.append((shader_path, 'evidence/mask-channels/shader-proof.json', shader['sha256'], False))
    # One concrete companion packages already captured actual build/test/run/raw logs.
    # No decoder or worker is executed by the builder or scalar consumer.
    measurement_proof_binding, measurement_artifacts = measurement_proof_artifacts(inputs, game, output)
    artifacts.extend(measurement_artifacts)
    for name, row in ((build_key, inputs[build_key]), ('adapter', inputs['adapter']), ('measurement', inputs['measurement'])):
        destination = 'evidence/source-build/receipt.json' if name == 'sourceBuild' else 'evidence/' + name + '.json'
        artifacts.append((pinned(row), destination, row['sha256'], False))
    artifacts.append((conversion_path, 'mapping.json', inputs['conversion']['sha256'], False))
    reports = {}
    for name in t.CONVERSION_REPORTS:
        path = t.secure(conversion_root, name)
        row = inputs['conversionReports'][name]
        if pinned(row) != path:
            raise RuntimeError('Quality report must belong to the explicit final conversion root')
        relative = 'evidence/conversion/' + name
        artifacts.append((path, relative, row['sha256'], False))
        reports[name] = {'source': relative, 'sha256': row['sha256']}
    unique = {}
    for source, target, fingerprint, is_dds in artifacts:
        t.codec_relative(target)
        if target in unique and unique[target] != (source, fingerprint, is_dds):
            raise RuntimeError('Artifact stage target collision')
        unique[target] = (source, fingerprint, is_dds)
    blobs = {relative: git_blob(repo, commit, relative) for relative in sorted(required)}
    exports = git_export(repo, commit, required)
    binary_sources = set(committed_recipe.get('binarySources', [])) if kind == 'owning-source' else set()
    if not binary_sources.issubset(set(committed_recipe['sourceFiles']) if kind == 'owning-source' else set()):
        raise RuntimeError('Binary resource source outside explicit compiler source domain')
    if any(b'\0' in value for p in required - binary_sources for value in (blobs[p], exports[p])):
        raise RuntimeError('Source export inventory must contain text only')
    if any((blobs[p] != exports[p] if p in binary_sources else blobs[p].replace(b'\r\n', b'\n') != exports[p].replace(b'\r\n', b'\n')) for p in required):
        raise RuntimeError('Archive export substituted committed source beyond CRLF/LF normalization')
    parent = output.parent
    while not parent.exists():
        parent = parent.parent
    required_bytes = sum(len(exported) for exported in exports.values()) + inputs_path.stat().st_size
    required_bytes += sum(source.stat().st_size for source, _, is_dds in unique.values() if not (link_dds and is_dds))
    required_bytes += 1024 * 1024  # bounded plan/aggregate/state JSON allowance
    budget = t.ensure_space(parent, required_bytes, 'committed source and exact artifact stage')
    print('Stage disk budget:', json.dumps(budget), flush=True)
    if link_dds:
        if not inputs.get('immutableConversionArtifactRoot') or canonical(inputs['immutableConversionArtifactRoot']) != conversion_root:
            raise RuntimeError('Hardlink mode requires the explicit immutable conversion root declaration')
        for source, _, is_dds in unique.values():
            if is_dds:
                can_link(source, parent, conversion_root)
    output.mkdir(parents=True, exist_ok=False)
    t.write(output / 'build-state.json', {'schema': 'troop_dds_plan_build_state/1', 'state': 'INCOMPLETE',
            'sourceCommit': commit, 'inputsSHA256': t.sha(inputs_path), 'gameWrites': False})
    try:
        source_bindings = {}
        for relative, exported in exports.items():
            path = t.secure(output / 'src', relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(exported)
            source_bindings[relative] = {'blobSHA256': hashlib.sha256(blobs[relative]).hexdigest(),
                                         'exportSHA256': hashlib.sha256(exported).hexdigest()}
        stable_copy(inputs_path, output / 'build-inputs.json', t.sha(inputs_path))
        print('Frozen committed sources:', len(source_bindings), '; exact artifact files:', len(unique), flush=True)
        for number, (target, (source, fingerprint, is_dds)) in enumerate(sorted(unique.items()), 1):
            dest = t.secure(output, target)
            if link_dds and is_dds:
                stable_link(source, dest, fingerprint, conversion_root, output)
            else:
                t.ensure_space(output, source.stat().st_size, 'independent artifact copy')
                stable_copy(source, dest, fingerprint)
            if number % 50 == 0 or number == len(unique):
                print('Verified stage artifacts:', number, '/', len(unique), flush=True)
        loader = {'schema': 'troop_dds_loader_release_evidence/1', 'sourceCommit': commit,
            'baselineIndexSHA256': inputs['baselineIndexSHA256'], 'conversionMappingSHA256': inputs['conversion']['sha256'],
            'operationsSHA256': t.digest(operations), build_key: {'source': 'evidence/source-build/receipt.json' if kind == 'owning-source' else 'evidence/transform.json', 'sha256': inputs[build_key]['sha256']},
            'adapter': {'source': 'evidence/adapter.json', 'sha256': inputs['adapter']['sha256']},
            'scopes': scopes, 'entrypoints': entrypoints, 'corpus': corpus,
            'claims': {'exactSourceBuildScopes' if kind == 'owning-source' else 'exactTransformScopes': True, 'loaderAdapterChecks': True,
                       'productionFiveProviderEntryPoints': True, 'completeMetadataCorpus': True},
            'nativeGameExecution': False, 'liveAcceptance': 'PENDING',
            'boundaries': ['Production five-provider CLR fixtures retain declared managed native/Unity boundaries',
                           'No GPU pixels, shader execution, native hooks/coexistence or author gameplay acceptance claimed']}
        if kind == 'owning-source':
            loader['loaderBuildKind'] = kind
        if installation_binding is not None:
            loader['installationStackBaseline'] = installation_binding
        t.write(output / 'evidence/loader.json', loader)
        conversion_binding = {'source': 'mapping.json', 'sha256': inputs['conversion']['sha256']}
        plan = {'schema': 'troop_dds_install_plan/1', 'promotable': True, 'sourceCommit': commit,
                'baselineIndexSHA256': inputs['baselineIndexSHA256'], 'operations': operations,
                'operationsSHA256': t.digest(operations), 'sourceBindings': source_bindings,
                'conversionReports': reports,
                'conversionMapping': conversion_binding, 'evidence': {'conversion': conversion_binding,
                    'loader': {'source': 'evidence/loader.json', 'sha256': t.sha(output / 'evidence/loader.json')},
                    'maskChannels': mask_binding,
                    'measurement': {'source': 'evidence/measurement.json', 'sha256': inputs['measurement']['sha256']},
                    'measurementProof': measurement_proof_binding}}
        if native_binding is not None:
            plan['evidence'][native_evidence_name] = native_binding
        if cache_binding is not None:
            plan['evidence']['colourCache'] = cache_binding
        if kind == 'owning-source':
            plan['loaderBuildKind'] = kind
        if installation_binding is not None:
            plan['installationStackBaseline'] = installation_binding
        t.installation_context(output, plan, baseline, current, current_sha)
        print('Validating complete candidate scope, hashes, raw quality and offline evidence', flush=True)
        t.check_assets(output, plan, baseline)
        if t.sha(inputs_path) != t.sha(output / 'build-inputs.json'):
            raise RuntimeError('Release input pins changed during preparation')
        t.write(output / 'plan.json', plan)
        t.write(output / 'build-state.json', {'schema': 'troop_dds_plan_build_state/1', 'state': 'COMPLETE',
                'sourceCommit': commit, 'inputsSHA256': t.sha(inputs_path), 'planSHA256': t.sha(output / 'plan.json'),
                'operationsSHA256': plan['operationsSHA256'], 'stageDiskBudget': budget,
                'ddsHardlinks': link_dds, 'gameWrites': False,
                'remainingGates': 'Exact independent plan review, fresh SE currency, candidate/whole native ABI, closed-game guarded install, author live acceptance'})
        return plan
    except BaseException as error:
        t.write(output / 'build-failure.json', {'schema': 'troop_dds_plan_build_failure/1', 'state': 'FAILED',
                'error': str(error), 'sourceCommit': commit, 'gameWrites': False, 'outputsRetained': True})
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--inputs', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--hardlink-dds', action='store_true')
    args = ap.parse_args()
    plan = prepare(args.repo, args.inputs, args.out, args.hardlink_dds)
    print(json.dumps({'result': 'STAGED', 'operations': len(plan['operations']),
                      'operationsSHA256': plan['operationsSHA256'], 'gameWrites': False}))


if __name__ == '__main__':
    main()
