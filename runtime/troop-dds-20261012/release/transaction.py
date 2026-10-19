"""Exact-path DDS transaction primitives and committed-export promotion guard.

The root session prepares/reviews the plan. This module never discovers extra
install targets, launches the game, changes dependencies, or deletes assets.
"""
import argparse
import base64
import ntpath
import ast
import contextlib
import ctypes
import datetime
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import types
import zipfile

REL = 'runtime/troop-dds-20261012'
PROVIDERS = {'ByzantinePreview', 'ByzantineUnits', 'ByzantineIconBearerController',
             'ByzantineBorderRiderActions', 'ByzantineTeamHeraldry', 'ByzantineMountedHybrid'}
COVERAGE_MANIFEST = 'art/vanguard/COVERAGE.json'
COVERAGE_MANIFEST_SHA = 'e3b65d722355e60b0e0a49c913930afc14f91728111b4ff046d6fb95ea793257'
COVERAGE_FILES = ('tools/art_coverage/coverage_gate.py', 'tools/art_coverage/registry.json', COVERAGE_MANIFEST,
    'art/hoplite/CARRIER_SKIRMISHER.md', 'art/vanguard/APPROVALS.md',
    'art/vanguard/animation_review/GAME_STATE_CHECKLIST.md', 'art/vanguard/game_ready_r122/atlas_audit.json',
    'art/vanguard/game_ready_r137/src/UnitsPlugin.cs', 'art/vanguard/game_ready_r138/install_receipt.json',
    'art/vanguard/game_ready_r139/src/UnitSprites.cs', 'docs/issues/vanguard-legacy-art-20261012/EVIDENCE.md',
    'tools/art_coverage/evidence/ByzantineUnits-178aedb3.decompiled.excerpt.cs')
_coverage_context = None
EXTRA = ('tools/abi/AbiCheck/AbiCheck.csproj', 'tools/abi/AbiCheck/Program.cs',
         'tools/abi/install_abi_migration.py', 'tools/game_install/install_lock.py',
         'runtime/startup-hash-20261012/FastHash.cs', 'runtime/startup-art-20261012/DeferredArt.cs',
         *COVERAGE_FILES, 'tools/dependencies/check_script_extender.ps1',
         REL + '/release/.gitattributes')
SUFFIXES = ('.cs', '.csproj', '.py', '.md', '.json', '.ps1', '.props', '.targets', '.h', '.cpp')
MANIFEST_SUFFIXES = {'.json', '.tsv', '.sha256'}
RESERVE_BYTES = 1024 * 1024 * 1024
CONVERSION_REPORTS = ('frame-quality.jsonl', 'frame-quality-summary.json',
                      'paired-alpha-quality.jsonl', 'standing-frame-quality.jsonl', 'companion-quality-summary.json')
_codec_closure = None


def codec_file_identity(path):
    """Full ordinary-file identity after lexical ancestry validation."""
    path = canonical_absolute(path)
    value = path.stat()
    if not stat.S_ISREG(value.st_mode) or value.st_nlink < 1:
        raise RuntimeError('Codec closure requires ordinary immutable files')
    return (value.st_size, value.st_mtime_ns, value.st_ctime_ns, value.st_ino,
            value.st_dev, value.st_nlink, getattr(value, 'st_file_attributes', 0))


class CodecClosure:
    """Transaction-local immutable byte bindings; no mutable-stage files."""
    def __init__(self):
        if os.name != 'nt':
            raise RuntimeError('Windows immutable read-sharing closure required')
        self.files, self.handles = {}, []
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
            ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        self.kernel.CreateFileW.restype = ctypes.c_void_p
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]
        self.kernel.CloseHandle.restype = ctypes.c_int

    def bind(self, path, expected=None, length=None):
        path = canonical_absolute(path)
        identity = codec_file_identity(path)
        key = str(path)
        if key in self.files:
            fingerprint, captured = self.files[key]
            if identity != captured:
                raise RuntimeError('Immutable codec file identity changed during closure')
        else:
            if len(self.files) >= 200000:
                raise RuntimeError('Codec closure handle inventory bound exceeded')
            handle = self.kernel.CreateFileW(key, 0x80000000, 1, None, 3, 0x80, None)
            if handle in (None, ctypes.c_void_p(-1).value):
                raise RuntimeError('Immutable codec read-sharing lock refused: ' + key)
            self.handles.append(handle)
            fingerprint = sha(path)
            if identity != codec_file_identity(path):
                raise RuntimeError('Codec input changed during initial byte capture')
            self.files[key] = fingerprint, identity
        if expected is not None and fingerprint != expected or length is not None and identity[0] != length:
            raise RuntimeError('Immutable codec binding SHA/length substituted')
        return fingerprint, identity[0], identity[1]

    def close(self):
        try:
            # Full byte and lexical/file membership closure even when the body failed.
            for name, (fingerprint, identity) in self.files.items():
                path = Path(name)
                if codec_file_identity(path) != identity or sha(path) != fingerprint or codec_file_identity(path) != identity:
                    raise RuntimeError('Immutable codec input changed at final byte closure')
        finally:
            for handle in reversed(self.handles):
                self.kernel.CloseHandle(handle)
            self.handles.clear()


@contextlib.contextmanager
def codec_immutable_closure():
    global _codec_closure
    if _codec_closure is not None:
        raise RuntimeError('Nested codec immutable closure refused')
    active = CodecClosure()
    _codec_closure = active
    try:
        yield active
    finally:
        try:
            active.close()
        finally:
            _codec_closure = None


def codec_stamp(path, expected=None, length=None):
    if _codec_closure is not None:
        return _codec_closure.bind(path, expected, length)
    before = codec_file_identity(path)
    fingerprint = sha(path)
    if before != codec_file_identity(path) or expected is not None and fingerprint != expected or length is not None and before[0] != length:
        raise RuntimeError('Codec exact byte capture differs')
    return fingerprint, before[0], before[1]


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, indent=2) + '\n'
    with path.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def secure(root, relative):
    root = Path(root)
    r = Path(relative)
    if not relative or r.is_absolute() or r.drive or '..' in r.parts:
        raise RuntimeError('Escaping/empty relative path')
    p = root / r
    if not p.is_relative_to(root):
        raise RuntimeError('Path outside trusted root')
    current = p
    while True:
        try:
            s = current.lstat()
        except FileNotFoundError:
            pass
        else:
            if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
                raise RuntimeError('Symlink/reparse ancestry refused: ' + str(current))
        if current == root:
            break
        current = current.parent
    return p


def canonical_absolute(value):
    path = Path(value)
    if not path.is_absolute():
        raise RuntimeError('Explicit absolute transaction path required')
    secure(Path(path.anchor), path.relative_to(path.anchor).as_posix())
    return path.resolve()


def file_hash(root, relative):
    p = secure(root, relative)
    if not p.exists():
        return None
    if not p.is_file():
        raise RuntimeError('Non-regular target: ' + relative)
    return sha(p)


def inventory(game):
    result = {}
    for prefix in ('BepInEx/plugins', 'BepInEx/config'):
        root = secure(game, prefix)
        for p in root.rglob('*'):
            relative = p.relative_to(game).as_posix()
            secure(game, relative)
            if p.is_file():
                result[relative] = sha(p)
    return result


def executable_paths(game):
    return {p.relative_to(game).as_posix() for p in game.rglob('*')
            if p.is_file() and p.suffix.lower() in ('.dll', '.exe', '.so', '.dylib')
            and not p.relative_to(game).as_posix().startswith('BepInEx/plugins_archive/')}


def check_stack(game, baseline, expected, substitutions=None):
    substitutions = substitutions or {}
    if executable_paths(game) != set(expected):
        raise RuntimeError('Complete executable/native inventory changed')
    for relative, fingerprint in expected.items():
        if file_hash(baseline / 'stack', relative) != fingerprint:
            raise RuntimeError('Preserved executable stack changed: ' + relative)
        if file_hash(game, relative) != substitutions.get(relative, fingerprint):
            raise RuntimeError('Live executable/native bytes changed: ' + relative)


def installation_context(stage, plan, original, current=None, expected=None):
    """Select an explicitly reviewed current native/protected stack, never art."""
    binding = plan.get('installationStackBaseline')
    if binding is None:
        if current is not None or expected is not None:
            raise RuntimeError('Unplanned installation stack context supplied')
        return original, read(original / 'protected-inventory.json'), read(original / 'executable-stack.json')
    keys = {'indexSHA256', 'schema', 'originalArtBaselineIndexSHA256', 'reviewedAuthorizationSHA256'}
    if (set(binding) != keys or binding.get('schema') != 'troop_dds_installation_stack_baseline/1'
            or binding.get('originalArtBaselineIndexSHA256') != plan['baselineIndexSHA256']
            or current is None or expected != binding.get('indexSHA256')):
        raise RuntimeError('Explicit installation stack index/schema/context differs')
    current = canonical_absolute(current)
    if current == original or current.is_relative_to(original) or original.is_relative_to(current):
        raise RuntimeError('Original art and current stack roots must remain distinct')
    helper_path = secure(stage / 'src', REL + '/release/capture_stack.py')
    helper_stat = helper_path.stat()
    helper_stamp = (helper_stat.st_size, helper_stat.st_mtime_ns)
    helper_bytes = helper_path.read_bytes()
    helper_read_stat = helper_path.stat()
    helper_before = hashlib.sha256(helper_bytes).hexdigest()
    if (len(helper_bytes) != helper_stamp[0]
            or (helper_read_stat.st_size, helper_read_stat.st_mtime_ns) != helper_stamp
            or helper_before != plan['sourceBindings'][REL + '/release/capture_stack.py']['exportSHA256']):
        raise RuntimeError('Installation stack helper differs from committed plan export')
    context_names = ('index.json', 'capture-state.json', 'protected-inventory.json', 'executable-stack.json',
                     'drift.json', 'reviewed-unowned-stack-delta.json', 'source-receipt.json',
                     'journal.jsonl', 'original-owned-identity.json')
    current_index = read(secure(current, 'index.json'))
    if sha(current / 'index.json') != expected:
        raise RuntimeError('Explicit installation stack index changed')
    if current_index.get('runtimeLogAdditions', 0):
        evidence_path = secure(current, 'runtime-log-evidence.json')
        runtime_evidence = read(evidence_path)
        records = runtime_evidence.get('records', [])
        if (current_index.get('runtimeLogAdditions') != 2
                or sha(evidence_path) != current_index.get('runtimeLogEvidenceSHA256')
                or runtime_evidence.get('schema') != 'troop_dds_runtime_log_evidence/1' or len(records) != 2
                or len({r.get('copy', '').casefold() for r in records}) != 2):
            raise RuntimeError('Installation stack exact runtime log evidence differs')
        for row in records:
            codec_relative(row.get('target')); codec_relative(row.get('copy'))
            if row['copy'] != 'runtime-log-evidence/' + row['target']:
                raise RuntimeError('Installation stack runtime log copy path differs')
            codec_ref(current, {'source': row['copy'], 'sha256': row['sha256'], 'bytes': row['bytes']})
        context_names += ('runtime-log-evidence.json', *(r['copy'] for r in records))
    if current_index.get('generatedConfigChanges', 0) or current_index.get('existingRuntimeLogReplacements', 0):
        companion = secure(current, 'generated-protected-evidence.json')
        generated = codec_read(companion)
        if (current_index.get('generatedConfigChanges') != 1
                or current_index.get('existingRuntimeLogReplacements') != 1
                or current_index.get('generatedProtectedCopyBytes') != 4824
                or sha(companion) != current_index.get('generatedProtectedEvidenceSHA256')
                or generated.get('schema') != 'troop_dds_generated_protected_evidence/1'
                or len(generated.get('configChanges', [])) != 1 or len(generated.get('runtimeLogReplacements', [])) != 1):
            raise RuntimeError('Installation stack generated evidence count/hash/schema differs')
        copies = []
        for name, target, size in (('configChanges', 'BepInEx/config/LandscapeAnimals.cfg', 452),
                                   ('runtimeLogReplacements', 'BepInEx/plugins/ByzantineNaval/ByzantineNaval.log', 3920)):
            row = generated[name][0]
            codec_relative(row.get('target')); codec_relative(row.get('afterCopy'))
            if row['target'] != target or row['bytes'] != size or row['afterCopy'] != 'generated-protected-evidence/after/' + target:
                raise RuntimeError('Installation stack generated copy target/path/length differs')
            codec_ref(current, {'source': row['afterCopy'], 'sha256': row['afterSHA256'], 'bytes': size})
            copies.append(row['afterCopy'])
            if name == 'configChanges':
                codec_relative(row.get('beforeCopy'))
                if row['beforeCopy'] != 'generated-protected-evidence/before/' + target:
                    raise RuntimeError('Installation stack historical config copy path differs')
                codec_ref(current, {'source': row['beforeCopy'], 'sha256': row['beforeSHA256'], 'bytes': size})
                copies.append(row['beforeCopy'])
            elif row.get('originalBytesRetained') is not False:
                raise RuntimeError('Installation stack historical Naval raw bytes cannot be claimed')
        if len({p.casefold() for p in copies}) != 3:
            raise RuntimeError('Installation stack generated copy aliases differ')
        context_names += ('generated-protected-evidence.json', *copies)
    context_before = {name: (sha(secure(current, name)), secure(current, name).stat().st_size,
                            secure(current, name).stat().st_mtime_ns) for name in context_names}
    helper = types.ModuleType('exact_committed_stack_context')
    helper.__file__ = str(helper_path)
    exec(compile(helper_bytes, str(helper_path), 'exec'), helper.__dict__)
    _, stack, context = helper.validate_context(original, current, expected)
    index = read(current / 'index.json')
    actual = {'indexSHA256': context['installationStackBaselineIndexSHA256'],
              'schema': context['installationStackBaselineSchema'],
              'originalArtBaselineIndexSHA256': context['originalArtBaselineIndexSHA256'],
              'reviewedAuthorizationSHA256': index['reviewedAuthorizationSHA256']}
    aggregate = (source_build_bound_receipt(stage, plan['evidence']['loader'])
                 if loader_build_kind(plan) == 'owning-source' else bound_receipt(stage, plan['evidence']['loader']))
    kind = loader_build_kind(plan)
    if loader_build_kind(aggregate) != kind:
        raise RuntimeError('Loader build kind differs from reviewed plan')
    transform = (source_build_bound_receipt(stage, aggregate['sourceBuild']) if kind == 'owning-source'
                 else bound_receipt(stage, aggregate['transform']))
    transform_context = transform.get('installationStackBaseline', {})
    if (transform_context.get('indexSHA256') != expected or transform_context.get('schema') != binding['schema']
            or canonical_absolute(transform_context.get('path', '')) != current):
        raise RuntimeError('Transform did not bind the explicit current installation stack')
    if (actual != binding or sha(helper_path) != helper_before or sha(current / 'index.json') != expected
            or (helper_path.stat().st_size, helper_path.stat().st_mtime_ns) != helper_stamp
            or context_before != {name: (sha(secure(current, name)), secure(current, name).stat().st_size,
                                        secure(current, name).stat().st_mtime_ns) for name in context_names}):
        raise RuntimeError('Installation stack exact binding/source changed')
    return current, read(current / 'protected-inventory.json'), stack


def check_dds(path, row, *, canonical_mask=False):
    if type(canonical_mask) is not bool:
        raise RuntimeError('DDS mask capability must be an explicit boolean')
    with path.open('rb') as stream:
        header = stream.read(148)
    if len(header) != 148 or header[:4] != b'DDS ' or struct.unpack_from('<I', header, 4)[0] != 124:
        raise RuntimeError('Malformed DDS header')
    height, width = struct.unpack_from('<II', header, 12)
    mip_count = struct.unpack_from('<I', header, 28)[0]
    if (width < 4 or height < 4 or width > 32768 or height > 32768
            or width % 4 != 0 or height % 4 != 0 or mip_count != 1
            or struct.unpack_from('<I', header, 76)[0] != 32):
        raise RuntimeError('DDS header geometry/mips/pixel format invalid')
    flags = struct.unpack_from('<I', header, 8)[0]
    pixel_flags = struct.unpack_from('<I', header, 80)[0]
    if (flags & 0x81007 != 0x81007 or flags & ~0xA1007 or pixel_flags not in (4, 5)
            or struct.unpack_from('<I', header, 24)[0] not in (0, 1)
            or any(struct.unpack_from('<I', header, n)[0] for n in range(32, 76, 4))
            or any(struct.unpack_from('<I', header, n)[0] for n in range(88, 108, 4))
            or struct.unpack_from('<I', header, 108)[0] != 0x1000
            or any(struct.unpack_from('<I', header, n)[0] for n in range(112, 128, 4))):
        raise RuntimeError('DDS compressed 2D flags/caps/reserved data invalid')
    if header[84:88] != b'DX10':
        raise RuntimeError('DDS must use a reviewed DX10 block format')
    fmt, dimension, misc, array_size, alpha = struct.unpack_from('<IIIII', header, 128)
    formats = {'BC7_UNORM': (98, 16), 'BC3_UNORM': (77, 16), 'BC1_UNORM': (71, 8)}
    allowed_alpha = (0, 1, 3) if canonical_mask and row['role'] == 'mask' else (0, 1)
    if row['format'] not in formats or fmt != formats[row['format']][0] or dimension != 3 or array_size != 1 or misc != 0 or alpha not in allowed_alpha:
        raise RuntimeError('Unsupported DDS format/dimension/array')
    if row['role'] != 'mask' and row['format'] != 'BC7_UNORM':
        raise RuntimeError('Color/white troop pages require reviewed BC7_UNORM')
    payload = ((width + 3) // 4) * ((height + 3) // 4) * formats[row['format']][1]
    if (width != row['width'] or height != row['height'] or row['payloadBytes'] != payload
            or struct.unpack_from('<I', header, 20)[0] != payload
            or path.stat().st_size != 148 + payload):
        raise RuntimeError('DDS dimensions/payload differ from conversion receipt')


def operation_check(row, protected, art, stack):
    target = row['target']
    parts = Path(target).parts
    if len(parts) < 4 or parts[:2] != ('BepInEx', 'plugins') or parts[2] not in PROVIDERS:
        raise RuntimeError('Target outside owned troop providers')
    if '\\' in target or Path(target).is_absolute() or '..' in parts or ':' in target:
        raise RuntimeError('Noncanonical target path')
    kind, before, after = row['kind'], row['before'], row['after']
    for fingerprint in (before, after):
        if fingerprint is not None and not re.fullmatch('[0-9a-f]{64}', fingerprint):
            raise RuntimeError('Invalid operation SHA256')
    if kind == 'add':
        if before is not None or after is None or target in protected or Path(target).suffix != '.dds':
            raise RuntimeError('Only absent DDS additions are supported')
    elif kind == 'archive':
        if (before is None or after is not None or protected.get(target) != before
                or art.get(target, {}).get('sha256') != before or Path(target).suffix != '.png'
                or row.get('source') is not None):
            raise RuntimeError('Archive must be an exact captured source PNG')
    elif kind == 'replace':
        if before is None or after is None or before == after or protected.get(target) != before:
            raise RuntimeError('Replacement baseline must match captured bytes')
        if Path(target).suffix == '.dll':
            if (stack.get(target) != before or not row.get('version')
                    or len(parts) != 4 or parts[-1] != parts[2] + '.dll'):
                raise RuntimeError('Loader replacement lacks captured DLL/new version')
        elif Path(target).suffix not in MANIFEST_SUFFIXES or art.get(target, {}).get('sha256') != before:
            raise RuntimeError('Only exact loader/metadata replacements are supported')
    else:
        raise RuntimeError('Unknown install operation')
    if kind != 'archive' and (not row.get('source') or row['source'] != target):
        raise RuntimeError('Candidate source must equal its canonical bundle target')
    if kind == 'archive' and any('portrait' in p.lower() or p.lower() in ('ui', 'icons') for p in parts):
        raise RuntimeError('Portrait/UI PNGs are protected')


@contextlib.contextmanager
def corpus_native_reader(path, expected):
    """Execute only the exact captured/exported generic consumer bytes."""
    path = canonical_absolute(path)
    before = path.stat()
    data = path.read_bytes()
    after = path.stat()
    identity = (before.st_size, before.st_mtime_ns)
    if (len(data) != before.st_size or identity != (after.st_size, after.st_mtime_ns)
            or hashlib.sha256(data).hexdigest() != expected):
        raise RuntimeError('Generic native consumer snapshot differs from pinned export')
    module = types.ModuleType('frozen_corpus_native_guard')
    module.__file__, module.t = str(path), sys.modules[__name__]
    exec(compile(data, str(path), 'exec'), module.__dict__)
    with codec_immutable_closure():
        codec_stamp(path, expected, len(data))
        try:
            yield module
        finally:
            end = path.stat()
            if sha(path) != expected or identity != (end.st_size, end.st_mtime_ns):
                raise RuntimeError('Generic native consumer source changed before/end')


def continuation_consumer_sources():
    """Explicit committed source inventory for the NEW typed dispatch only."""
    root = REL + '/release/'
    names = ('closed_prefix', 'prefix_ledger', 'native_reuse', 'continuation_ledger',
             'evidence_capsule', 'complete_gates', 'immutable_inputs',
             'coordinator_support', 'fresh_continuation', 'continuation_parent_contract')
    return [root + 'continuation_reader.py', root + 'continuation_release_guard.py',
            root + 'corpus_native_guard.py',
            *[root + 'continuation/' + name + '.py' for name in names]]


@contextlib.contextmanager
def colour_cache_reader(path, expected):
    """Capture the separately committed cache adapter, without old-run admission."""
    path = canonical_absolute(path)
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError('Colour cache adapter differs from committed export')
    module = types.ModuleType('committed_colour_cache')
    module.__file__, module.t = str(path), sys.modules[__name__]
    with (contextlib.nullcontext() if _codec_closure is not None else codec_immutable_closure()):
        codec_stamp(path, expected, len(raw))
        exec(compile(raw, str(path), 'exec'), module.__dict__)
        yield module
        codec_stamp(path, expected, len(raw))


@contextlib.contextmanager
def continuation_native_reader(source_root, source_bindings, *, expected_fresh_authority=None):
    """Capture exact committed factory bytes; factory owns one codec closure."""
    required = continuation_consumer_sources()
    if any(relative not in source_bindings for relative in required):
        raise RuntimeError('Typed continuation requires complete committed consumer sources')
    relative = REL + '/release/continuation_reader.py'
    path = canonical_absolute(secure(source_root, relative))
    expected = source_bindings[relative]['exportSHA256']
    before = codec_file_identity(path)
    raw = path.read_bytes()
    if (len(raw) != before[0] or codec_file_identity(path) != before
            or hashlib.sha256(raw).hexdigest() != expected):
        raise RuntimeError('Captured continuation factory differs from committed export')
    module = types.ModuleType('frozen_continuation_reader_factory')
    module.__file__, module.__capturedSourceSHA256 = str(path), expected
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    if module.source_relatives(REL) != required:
        raise RuntimeError('Typed continuation captured source inventory differs')
    with module.captured_reader(sys.modules[__name__], source_root, source_bindings,
                                expected_fresh_authority=expected_fresh_authority) as reader:
        yield reader


def check_proof_composition(mapping, native_binding, continuation_binding, cache_binding):
    """Allow independent cache/native proofs only for disjoint original pages."""
    cache_rows = [row for row in mapping['files'] if row.get('colourCache') is not None]
    native_rows = [row for row in mapping['files'] if row.get('corpusRepair') is not None]
    if continuation_binding is not None and (native_binding is not None
            or cache_binding is not None or mapping.get('colourCache') is not None or cache_rows):
        raise RuntimeError('Typed continuation is mutually exclusive with colour cache and ordinary native evidence')
    if any('colourCache' in row and 'corpusRepair' in row for row in mapping['files']):
        raise RuntimeError('One page cannot carry both colour-cache and native-repair proof classes')
    if any('codecException' in row and ('colourCache' in row or 'corpusRepair' in row)
           for row in mapping['files']):
        raise RuntimeError('Cache/native repair cannot carry a second codec proof class')
    if native_rows and native_binding is None and continuation_binding is None:
        raise RuntimeError('Native-repair rows require their explicit release index before cache replay')
    if native_binding is not None and not native_rows:
        raise RuntimeError('Ordinary native evidence requires native-repair rows before cache replay')
    for key in ('source', 'target', 'oldSHA256'):
        cached = {row[key].casefold() for row in cache_rows}
        native = {row[key].casefold() for row in native_rows}
        if cached & native:
            raise RuntimeError('Colour-cache and native-repair pages overlap in ' + key)


def check_assets(stage, plan, baseline):
    if plan.get('schema') != 'troop_dds_install_plan/1' or plan.get('promotable') is not True:
        raise RuntimeError('A committed promotable DDS plan is required')
    if not re.fullmatch('[0-9a-f]{40}', plan.get('sourceCommit', '')):
        raise RuntimeError('Plan requires exact committed source')
    index = read(baseline / 'index.json')
    if (index.get('complete') is not True or sha(baseline / 'index.json') != plan['baselineIndexSHA256']
            or index.get('schema') != 'troop_dds_baseline/1'):
        raise RuntimeError('Immutable baseline index differs/incomplete')
    for filename, key in (('protected-inventory.json', 'protectedInventorySHA256'),
                          ('art-inventory.json', 'artInventorySHA256'),
                          ('executable-stack.json', 'executableStackSHA256')):
        if sha(baseline / filename) != index[key]:
            raise RuntimeError('Baseline member inventory changed')
    protected, art, stack = (read(baseline / n) for n in
        ('protected-inventory.json', 'art-inventory.json', 'executable-stack.json'))
    rows = plan['operations']
    if (not rows or rows != sorted(rows, key=lambda r: r['target'])
            or len({r['target'].casefold() for r in rows}) != len(rows)
            or digest(rows) != plan['operationsSHA256']):
        raise RuntimeError('Operations not unique/canonical/bound')
    for row in rows:
        operation_check(row, protected, art, stack)
        if row['before'] is not None:
            prefix = 'stack' if Path(row['target']).suffix == '.dll' else 'art'
            if file_hash(baseline / prefix, row['target']) != row['before']:
                raise RuntimeError('Captured owned baseline changed')
        if row['after'] is not None and file_hash(stage / 'bundle', row['source']) != row['after']:
            raise RuntimeError('Candidate file hash changed')
    expected_files = {r['source'] for r in rows if r['after'] is not None}
    actual_files = {p.relative_to(stage / 'bundle').as_posix() for p in (stage / 'bundle').rglob('*') if p.is_file()}
    for relative in actual_files:
        secure(stage / 'bundle', relative)
    if actual_files != expected_files:
        raise RuntimeError('Bundle contains undeclared/missing files')
    mapping_path = secure(stage, plan['conversionMapping']['source'])
    if sha(mapping_path) != plan['conversionMapping']['sha256']:
        raise RuntimeError('Conversion mapping changed')
    mapping = read(mapping_path)
    if mapping.get('schema') != 'troop_dds_conversion/1' or mapping.get('complete') is not True:
        raise RuntimeError('Unknown/incomplete conversion mapping')
    for name, failure_key in (('quality', 'failedFrameCount'), ('companionQuality', 'failedCount')):
        quality = mapping.get(name, {})
        if quality.get('passed') is not True or quality.get(failure_key) != 0 or quality.get('failures') != []:
            raise RuntimeError('Complete frame/matte/companion fidelity gate failed or missing')
    gates = mapping.get('gateSettings')
    if not isinstance(gates, dict) or not gates or mapping.get('gateSettingsSHA256') != digest(gates):
        raise RuntimeError('Conversion quality gate settings hash differs')
    if mapping['quality'].get('limits') != gates.get('limits'):
        raise RuntimeError('Frame quality limits differ from bound settings')
    if gates != committed_gate_settings(stage / 'src'):
        raise RuntimeError('Conversion quality thresholds differ from committed gate source')
    if mapping.get('encoder') != read(stage / 'src' / REL / 'conversion/encoder-pin.json'):
        raise RuntimeError('Conversion encoder differs from committed official pin')
    census = read(stage / 'src' / REL / 'design/ASSET_CENSUS.json')
    registry_audit = read(stage / 'src' / REL / 'design/MANIFEST_REGISTRY_AUDIT.json')
    if (census['baselineIndexSha256'] != plan['baselineIndexSHA256']
            or census['allAssetsMatchCapturedBaseline'] is not True
            or registry_audit['baselineIndexSha256'] != plan['baselineIndexSHA256']
            or registry_audit['failures'] != []):
        raise RuntimeError('Committed scope census/registry audit differs or failed')
    scope = {r['path']: r for r in census['assets']}
    if {r['source'] for r in mapping['files']} != set(scope):
        raise RuntimeError('Converted PNG set differs from committed complete scope')
    by_target = {r['target']: r for r in rows}
    if len({r['source'] for r in mapping['files']}) != len(mapping['files']):
        raise RuntimeError('Duplicate converted PNG source')
    native_binding = plan['evidence'].get('corpusNative')
    continuation_binding = plan['evidence'].get('corpusContinuationNative')
    cache_binding = plan['evidence'].get('colourCache')
    check_proof_composition(mapping, native_binding, continuation_binding, cache_binding)
    if native_binding is not None and continuation_binding is not None:
        raise RuntimeError('Ordinary and typed continuation evidence are mutually exclusive')
    check_conversion_reports(stage, plan, mapping, registry_audit, baseline, art)
    native_groups, native_files = {}, set()
    native_results = {}
    cache_results, cache_files = {}, set()
    if cache_binding is not None or mapping.get('colourCache') is not None:
        if cache_binding != mapping.get('colourCache') or cache_binding is None:
            raise RuntimeError('Colour cache requires its exact independently replayed index binding')
        relative = REL + '/release/colour_cache.py'
        if relative not in plan['sourceBindings']:
            raise RuntimeError('Colour cache requires its exact committed adapter source')
        with colour_cache_reader(secure(stage / 'src', relative),
                plan['sourceBindings'][relative]['exportSHA256']) as cache:
            cache_results = cache.verify(stage, baseline, mapping, cache_binding)
            cache_files = set(cache.collect(stage, cache_binding, mapping))
    elif any(row.get('colourCache') is not None for row in mapping['files']):
        raise RuntimeError('Colour cache row lacks its exact independently replayed index')
    with contextlib.ExitStack() as native_context:
        native_reader = None
        if continuation_binding is not None:
            native_reader = native_context.enter_context(continuation_native_reader(
                stage / 'src', plan['sourceBindings'],
                expected_fresh_authority=continuation_binding.get('authority', {}).get('freshAuthority')))
            native_groups, native_files = native_reader.aggregate(stage, continuation_binding, mapping,
                                                                  plan['conversionMapping']['sha256'])
        elif native_binding is not None or any(r.get('corpusRepair') is not None for r in mapping['files']):
            helper = REL + '/release/corpus_native_guard.py'
            if helper not in plan['sourceBindings']:
                raise RuntimeError('Generic proof requires committed generic consumer source')
            native_reader = native_context.enter_context(corpus_native_reader(
                secure(stage / 'src', helper), plan['sourceBindings'][helper]['exportSHA256']))
            native_groups, native_files = native_reader.aggregate(stage, native_binding, mapping,
                                                                  plan['conversionMapping']['sha256'])
        mask_policy = native_context.enter_context(canonical_mask_reader(stage, mapping))
        check_asset_rows(stage, baseline, mapping, scope, art, rows, by_target, gates,
                         native_reader, native_groups, native_results, mask_policy=mask_policy,
                         cache_results=cache_results)
    required_archives = {r['source'] for r in mapping['files']}
    required_adds = {r['target'] for r in mapping['files']}
    if ({r['target'] for r in rows if r['kind'] == 'archive'} != required_archives
            or {r['target'] for r in rows if r['kind'] == 'add'} != required_adds):
        raise RuntimeError('DDS/archive operation set differs from complete mapping')
    codec_files = set(native_files) | cache_files
    for item in mapping['files']:
        codec_files.update(codec_evidence_files(stage, item))
    codec_root = secure(stage, 'evidence/codec')
    actual_codec_files = {p.relative_to(stage).as_posix() for p in codec_root.rglob('*') if p.is_file()}
    if actual_codec_files != codec_files:
        raise RuntimeError('Codec evidence contains undeclared/missing files')
    metadata_targets = set()
    for item in mapping['metadata']:
        r = by_target.get(item['target'], {})
        if (item['source'] != item['target'] or r.get('kind') != 'replace'
                or r.get('before') != item['oldSHA256'] or r.get('after') != item['newSHA256']):
            raise RuntimeError('Metadata operation differs from conversion mapping')
        metadata_targets.add(item['target'])
    if {r['target'] for r in rows if r['kind'] == 'replace' and Path(r['target']).suffix != '.dll'} != metadata_targets:
        raise RuntimeError('Metadata replacement set differs')
    if len(metadata_targets) != len(mapping['metadata']):
        raise RuntimeError('Duplicate metadata mapping rows')
    required_metadata = {r['path'] for r in registry_audit['manifests'] + registry_audit['hashInventories']}
    required_metadata.update(r['path'] for r in registry_audit['heraldryRegistries']
                             if Path(r['path']).name != 'standing-frames.tsv')
    if metadata_targets != required_metadata:
        raise RuntimeError('Changed metadata set differs from committed registry audit')
    check_conversion_reports(stage, plan, mapping, registry_audit, baseline, art)
    expected_evidence = {'conversion', 'loader', 'measurement', 'measurementProof', 'maskChannels'} | ({'corpusNative'} if native_binding is not None else set())
    if continuation_binding is not None:
        expected_evidence.add('corpusContinuationNative')
    if cache_binding is not None:
        expected_evidence.add('colourCache')
    if set(plan['evidence']) != expected_evidence:
        raise RuntimeError('Named conversion/loader/measurement/mask-channel receipts required')
    for name, evidence in plan['evidence'].items():
        path = secure(stage, evidence['source'])
        if sha(path) != evidence['sha256']:
            raise RuntimeError('Candidate ' + name + ' receipt changed/failed')
    if plan['evidence']['conversion'] != plan['conversionMapping']:
        raise RuntimeError('Conversion evidence must be the exact complete mapping')
    check_mask_channels(stage, plan, mapping, baseline, art)
    check_loader_evidence(stage, plan, by_target, stack, baseline, art)
    measurement = read(secure(stage, plan['evidence']['measurement']['source']))
    totals = measurement.get('totals', {})
    if (measurement.get('schema') != 'troop_dds_offline_measurement/1' or measurement.get('passed') is not True
            or totals.get('baseline_index_sha256') != plan['baselineIndexSHA256']
            or totals.get('mapping_sha256') != plan['conversionMapping']['sha256']
            or totals.get('files') != len(mapping['files'])
            or totals.get('source_png_disk_bytes') != sum(art[r['source']]['bytes'] for r in mapping['files'])
            or totals.get('candidate_dds_disk_bytes') != sum(148 + r['payloadBytes'] for r in mapping['files'])
            or totals.get('compressed_base_level_bytes_if_all_mapped_pages_loaded') != sum(r['payloadBytes'] for r in mapping['files'])
            or measurement.get('game_started_or_controlled') is not False
            or measurement.get('live_acceptance') != 'PENDING'):
        raise RuntimeError('Offline measurement evidence differs from exact candidate/accounting boundary')
    for key, name in (('measurement_script_sha256', 'measure.py'),
                      ('measurement_program_source_sha256', 'Program.cs'),
                      ('measurement_project_source_sha256', 'ParserBench.csproj')):
        if measurement.get('inputs', {}).get(key) != sha(stage / 'src' / REL / 'measurement' / name):
            raise RuntimeError('Offline measurement source differs from committed export')
    check_same_host_measurement(stage, plan, mapping, measurement, art)
    return protected, stack


# Narrow scalar/provenance consumer; installed source insertion stays in transaction.py.
MEASURE_SOURCES = ('measure.py', 'Program.cs', 'ParserBench.csproj', 'PngPreparation.cs', 'README.md',
                   'tests/PngPreparationChecks.cs', 'tests/PngPreparationChecks.csproj', 'tests/same_host_checks.py')
MEASURE_TESTED = {'worker': '515e78fc13b9608a43b17336772ae3f7c0c553136db17de296674f81ad967789',
    'checks': '17c7a74b5c1dcae5e7253c8805f36a7f51bc826d1d8584aea38cfc4fe32dd29d',
    'build': 'e78f5bda0d051dba885efcdbc29556e0c38ac92dc865370aaa8e1c8c1f184c19',
    'tiny': '6edb1b57ddf6105099d6250c487a86319a7f6b5c976658a6b0c9a62bd86b2604',
    'buildExecution': '9741c0a06c34837322ff5bc433991e446b1b88da52d0aea6b0dac6d9b3f9b77b',
    'drawing': '44331612f7bdb7f4efe6656f9ccae4e9fe5dceddbf3c36c63393aaa96acb11cb',
    'gdi': 'a010137a9f89d49a484a0603f0e35a19195305002c857f313f857be662e1ab92',
    'hashHelper': '0897f53df06917d3163ec64bd7004efcae1ae8333f1c191d835917a5a83189f0'}
MEASURE_RUN_LIMITS = {'subjectSeconds': 1080, 'totalSeconds': 1200, 'closureReserveSeconds': 120,
                      'processCommitBytes': 1073741824, 'jobCommitBytes': 2147483648}
MEASURE_JOB_CORE = 'de71e9476ed529487618bd758db7a856c168047829bba247faa1c30c7519f69a'


def measurement_require(value, reason):
    if not value: raise RuntimeError('Same-host measurement: ' + reason)


def measurement_int(value, positive=False):
    measurement_require(type(value) is int and value >= (1 if positive else 0), 'exact nonnegative integer required')
    return value


def measurement_sha(value):
    measurement_require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None, 'lowercase SHA64 required')
    return value


def measurement_number(value):
    measurement_require(type(value) in (int, float) and math.isfinite(value) and value >= 0, 'finite nonnegative number required')
    return value


def measurement_path_key(value):
    measurement_require(type(value) is str and Path(value).is_absolute() and '..' not in Path(value).parts,
                        'absolute lexically canonical Windows path required')
    return str(Path(value)).replace('\\', '/').casefold().rstrip('/')


def measurement_stats(values):
    values = sorted(values); n = len(values)
    return {'samples': n, 'median': (values[n // 2] if n % 2 else (values[n // 2 - 1] + values[n // 2]) / 2),
            'p95_nearest_rank': values[math.ceil(.95 * n) - 1], 'minimum': values[0], 'maximum': values[-1]}


def measurement_compare_stats(actual, expected):
    measurement_require(type(actual) is dict and set(actual) == set(expected), 'summary fields differ')
    measurement_int(actual['samples'], True)
    measurement_require(actual['samples'] == expected['samples'] and all(math.isclose(measurement_number(actual[k]), v,
        rel_tol=1e-9, abs_tol=1e-6) for k, v in expected.items() if k != 'samples'), 'raw summary reconstruction differs')


def measurement_audit_json(path):
    # Program.Hash redirects this exact source-pinned FastHash success notice
    # to stderr; measure.child retains stdout+stderr in one immutable log.
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    notice = 'startup-hash|provider=windows-bcrypt|algorithm=sha256|selftest=true|live_startup_verdict=pending'
    measurement_require(len(lines) in (1, 2) and (len(lines) == 1 or lines[1] == notice), 'unexpected audit stdout/stderr record')
    return json.loads(lines[0])


def measurement_ref(stage, declaration, json_value=False):
    measurement_require(type(declaration) is dict and set(declaration) == {'source', 'bytes', 'sha256'}, 'exact source/bytes/SHA reference required')
    measurement_int(declaration['bytes']); measurement_sha(declaration['sha256'])
    measurement_require(declaration['source'].startswith('evidence/measurement/'), 'measurement evidence namespace required')
    path = secure(stage, declaration['source'])
    measurement_require(path.stat().st_size == declaration['bytes'] and sha(path) == declaration['sha256'], 'companion byte/hash identity differs')
    return bound_receipt(stage, declaration) if json_value else path


def measurement_tested_source_inputs(stage, proof, build, source_export):
    # Preserve the original tested byte identities. A raw Git export may differ
    # only by the exact CRLF-to-LF representation demonstrated by these artifacts.
    names = {REL + '/measurement/' + name for name in MEASURE_SOURCES}
    tested = build.get('sourceInputs')
    measurement_require(type(tested) is dict and set(tested) == names,
                        'exact eight tested source inputs required')
    current_bytes = {REL + '/measurement/' + name:
        secure(stage / 'src', REL + '/measurement/' + name).read_bytes() for name in MEASURE_SOURCES}
    actual = {name: hashlib.sha256(value).hexdigest() for name, value in current_bytes.items()}
    measurement_require(all(source_export['sourceBindings'].get(name) == measurement_sha(value)
                            for name, value in tested.items()), 'tested source/export raw identity differs')
    original_names = {'tested-source/' + name for name in MEASURE_SOURCES} if tested != actual else set()
    supplied = {name for name in proof['artifacts'] if name.startswith('tested-source/')}
    measurement_require(supplied == original_names, 'exact original-eight source artifact membership differs')
    for name in MEASURE_SOURCES if original_names else ():
        relative = REL + '/measurement/' + name
        original_path = measurement_ref(stage, proof['artifacts']['tested-source/' + name])
        original = original_path.read_bytes()
        normalized = original.replace(b'\r\n', b'\n')
        measurement_require(hashlib.sha256(original).hexdigest() == tested[relative]
            and b'\r' not in current_bytes[relative] and b'\r' not in normalized
            and normalized == current_bytes[relative], 'original tested source is not exact CRLF-to-LF current source')
    return actual, dict(tested), original_names


def check_same_host_samples(mapping, measurement, art):
    same = measurement.get('same_dotnet_host')
    measurement_require(type(same) is dict and same.get('enabled') is True and same.get('immutable_read_handles_closed') is True,
                        'final measurement needs same-host mode and actual closed input handles')
    worker = measurement_sha(same.get('worker_sha256'))
    measurement_require(worker == measurement['inputs']['worker_sha256'] == MEASURE_TESTED['worker'], 'actual tiny-tested worker required')
    measurement_require(type(same.get('runtime')) is str and 1 <= len(same['runtime']) <= 80, 'bounded runtime name required')
    rows = {r['source']: r for r in mapping['files']}
    pages, scenarios = measurement.get('pages'), measurement.get('pagepair_scenarios')
    measurement_require(type(pages) is list and type(scenarios) is list and 1 <= len(scenarios) <= 3
                        and len(pages) == len(scenarios) * 2, 'one to three complete selected pairs required')
    chosen = []; sources = []
    for i, scenario in enumerate(scenarios):
        pair = scenario.get('sources')
        measurement_require(scenario.get('name') == 'selected-pair-' + str(i + 1) and type(pair) is list and len(pair) == 2
                            and all(source in rows for source in pair), 'exact declared pair membership required')
        colour, mask = [rows[source] for source in pair]
        measurement_require(colour['role'] == 'colour' and mask['role'] == 'mask'
                            and mask['source'] == colour['source'][:-4] + '_m.png'
                            and tuple(colour[k] for k in ('logicalWidth', 'logicalHeight', 'width', 'height'))
                                == tuple(mask[k] for k in ('logicalWidth', 'logicalHeight', 'width', 'height')), 'native same-source colour/mask pair differs')
        layout = [[r['logicalWidth'], r['logicalHeight']] for r in (colour, mask)]
        physical = [[r['width'], r['height']] for r in (colour, mask)]
        for value in [*layout[0], *layout[1], *physical[0], *physical[1]]: measurement_int(value, True)
        for dimensions in (scenario['logical_dimensions'], scenario['physical_dimensions']):
            measurement_require(type(dimensions) is list and len(dimensions) == 2 and all(type(pair) is list and len(pair) == 2 for pair in dimensions), 'typed scenario layout required')
            for dimension_pair in dimensions:
                for value in dimension_pair: measurement_int(value, True)
        measurement_require(scenario['logical_dimensions'] == layout and scenario['physical_dimensions'] == physical,
                            'scenario exact logical/physical layout differs')
        for key, value in (('original_rgba_base_level_bytes', sum(r['logicalWidth'] * r['logicalHeight'] * 4 for r in (colour, mask))),
                           ('compressed_base_level_bytes', sum(r['payloadBytes'] for r in (colour, mask)))):
            measurement_require(measurement_int(scenario[key]) == value, 'scenario byte math differs')
        chosen.extend((colour, mask)); sources.extend(pair)
    measurement_require(len(set(sources)) == len(sources) and len({r['target'] for r in chosen}) == len(chosen), 'duplicate selected source/target')
    calibration = same.get('rgba_calibration')
    measurement_require(type(calibration) is dict and set(calibration) == set(sources), 'calibration exact selected-source membership differs')
    disk = same.get('disk_samples'); measurement_require(type(disk) is list and len(disk) == 2 * len(chosen), 'exact PNG/DDS disk sample membership required')
    host, count, disk_paths, disk_sources = None, None, set(), set()
    for index, (page, row) in enumerate(zip(pages, chosen)):
        measurement_require(all(page[k] == row[k] for k in ('source', 'target', 'role', 'format')), 'selected page identity/order differs')
        c = calibration[row['source']]
        measurement_sha(c['rgba_sha256']); measurement_sha(c['pillow_imaging_sha256'])
        measurement_require(measurement_int(c['rgba_bytes']) == row['logicalWidth'] * row['logicalHeight'] * 4
                            and type(c['pillow']) is str and 1 <= len(c['pillow']) <= 80, 'calibration size/version differs')
        samples = page['samples']; measurement_require(type(samples) is dict and set(samples) == {'png', 'dds'}, 'two preparation modes required')
        for mode in ('png', 'dds'):
            values = samples[mode]
            measurement_require(type(values) is list and 4 <= len(values) <= 8, 'one initial plus three to seven warm samples required')
            count = len(values) if count is None else count
            measurement_require(len(values) == count, 'sample counts differ across pages/modes')
            raw_disk = disk[2 * index + (mode == 'dds')]
            expected_sha = row['oldSHA256' if mode == 'png' else 'newSHA256']
            expected_bytes = art[row['source']]['bytes'] if mode == 'png' else row['payloadBytes'] + 148
            measurement_require(type(raw_disk['source']) is str and type(raw_disk['sample']) is str
                                and measurement_path_key(raw_disk['source']) != measurement_path_key(raw_disk['sample'])
                                and measurement_path_key(raw_disk['source']) not in disk_sources
                                and measurement_path_key(raw_disk['sample']) not in disk_paths and raw_disk['sha256'] == expected_sha
                                and measurement_int(raw_disk['file_bytes']) == expected_bytes, 'ordinary sample/source identity differs')
            measurement_require(raw_disk['source'].replace('\\', '/').endswith('/' + row['source' if mode == 'png' else 'target']), 'disk source is not exact mapped path')
            disk_sources.add(measurement_path_key(raw_disk['source'])); disk_paths.add(measurement_path_key(raw_disk['sample']))
            storage = raw_disk['storage']
            measurement_require(storage['filesystem'] == 'NTFS' and storage['ntfs_compressed'] is False and storage['sparse'] is False
                                and not measurement_int(storage['file_attributes']) & (0x800 | 0x200 | 0x400), 'compressed/sparse/reparse/non-NTFS sample')
            for sample_number, sample in enumerate(values):
                dimensions = (row['logicalWidth'], row['logicalHeight']) if mode == 'png' else (row['width'], row['height'])
                measurement_require(sample.get('passed') is True and sample['schema'] == ('troop_png_dotnet_worker/1' if mode == 'png' else 'troop_dds_parser_worker/1')
                    and sample['file_sha256'] == expected_sha and measurement_int(sample['file_bytes']) == expected_bytes
                    and (measurement_int(sample['width'], True), measurement_int(sample['height'], True)) == dimensions
                    and sample['ordinary_uncompressed_ntfs_sample'] is True and sample['final_serialization_peak_observed'] is False,
                    'actual ordinary worker file/schema/layout/memory scope differs')
                identity = tuple(sample[k] for k in ('worker_sha256', 'runtime_host_sha256', 'corelib_sha256', 'process_architecture', 'runtime'))
                for digest in identity[:3]: measurement_sha(digest)
                host = identity if host is None else host
                measurement_require(identity == host and identity[0] == worker and identity[3] == 'X64' and identity[4] == same['runtime'], 'common worker/host/CoreLib/architecture differs')
                if mode == 'png':
                    measurement_require(sample['drawing_sha256'] == MEASURE_TESTED['drawing'] and sample['gdi_plus_sha256'] == MEASURE_TESTED['gdi']
                        and measurement_int(sample['rgba_buffer_bytes']) == c['rgba_bytes'] and sample['rgba_sha256'] == c['rgba_sha256'], 'PNG decoder/calibration differs')
                else:
                    measurement_require(sample['format'] == row['format'] and sample['mode'] == 'native-compressed-no-decompression'
                        and measurement_int(sample['payload_bytes']) == measurement_int(sample['parser_data_len']) == row['payloadBytes'], 'native compressed DDS parser differs')
                label = 'first-observation-uncontrolled-not-cold' if sample_number == 0 else 'warm-requested-explicit-preread'
                measurement_require(sample['cache_regime'] == label, 'cache label differs')
                part = 'png_decode_ms' if mode == 'png' else 'parse_ms'
                fields = ('read_ms', part, 'upload_preparation_ms', 'total_preparation_ms', 'child_wall_ms_including_process_start')
                for key in fields: measurement_number(sample[key])
                measurement_require(math.isclose(sample['total_preparation_ms'], sum(sample[k] for k in ('read_ms', part, 'upload_preparation_ms')),
                                    rel_tol=1e-7, abs_tol=.001), 'preparation timer reconciliation differs')
                for key in ('memory_before', 'memory_after', 'memory_after_disposal_before_serialization'):
                    memory = sample[key]
                    for field, value in memory.items(): measurement_int(value)
                    for field in ('working_set_bytes', 'peak_working_set_bytes', 'private_commit_bytes', 'peak_commit_bytes'): measurement_int(memory[field], True)
            expected_fields = {'read_ms', 'upload_preparation_ms', 'total_preparation_ms', 'child_wall_ms_including_process_start',
                               'decode_or_parse_ms', 'peak_working_set_bytes', 'peak_commit_bytes'}
            summary = page['warm_summary'][mode]; measurement_require(set(summary) == expected_fields, 'warm summary field set differs')
            for field in expected_fields:
                key = 'png_decode_ms' if mode == 'png' else 'parse_ms'
                values_raw = [v[key if field == 'decode_or_parse_ms' else field] for v in values[1:]] if not field.startswith('peak_') else [v['memory_after_disposal_before_serialization'][field] for v in values[1:]]
                measurement_compare_stats(summary[field], measurement_stats(values_raw))
    measurement_require(disk_paths.isdisjoint(disk_sources), 'sample/source path collision')
    return chosen, count, host


def check_same_host_measurement(stage, plan, mapping, measurement, art):
    chosen, count, host = check_same_host_samples(mapping, measurement, art)
    same = measurement['same_dotnet_host']
    measurement_require(same['png_preparation_source_sha256'] == sha(stage / 'src' / REL / 'measurement/PngPreparation.cs'), 'committed PNG preparation source differs')
    proof = measurement_ref(stage, plan['evidence']['measurementProof'], True)
    measurement_require(proof.get('schema') == 'troop_same_host_measurement_artifacts/1'
        and proof['measurementSHA256'] == plan['evidence']['measurement']['sha256']
        and set(proof['receipts']) == {'build', 'tiny', 'buildExecution', 'sourceExport', 'execution'}, 'exact actual measurement companions required')
    receipts = {name: measurement_ref(stage, ref, True) for name, ref in proof['receipts'].items()}
    for name in ('build', 'tiny', 'buildExecution'):
        measurement_require(proof['receipts'][name]['sha256'] == MEASURE_TESTED[name], 'actual tested build/check/execution authority differs')
    build, tiny, build_run, source_export, run = [receipts[name] for name in ('build', 'tiny', 'buildExecution', 'sourceExport', 'execution')]
    measurement_require(build['schema'] == 'troop_dds_measurement_worker_build/1' and build['workerSHA256'] == MEASURE_TESTED['worker']
        and build['pngChecksSHA256'] == MEASURE_TESTED['checks'] and build['gameStartedOrControlled'] is False,
        'actual tested worker build differs')
    actual_sources, tested_sources, original_source_artifacts = measurement_tested_source_inputs(stage, proof, build, source_export)
    measurement_require(build['sourceInputs'] == tested_sources and all(source_export['sourceBindings'].get(k) == v for k, v in tested_sources.items())
        and source_export['sourceCommit'] == build['sourceCommit'] == tiny['sourceCommit'] == build_run['sourceCommit']
        and build['sourceExportReceiptSHA256'] == build_run['exportReceiptSHA256'] == proof['receipts']['sourceExport']['sha256']
        and build_run['archiveSHA256'] == source_export['archiveSHA256'], 'committed eight-file source/build/export join differs')
    measurement_require(tiny['schema'] == 'troop_same_host_measurement_checks/1' and len(tiny['checks']) == 8 and len(set(tiny['checks'])) == 8
        and tiny['actualPngChecks']['schema'] == 'troop_png_preparation_checks/1' and measurement_int(tiny['actualPngChecks']['count']) == 20
        and len(tiny['actualPngChecks']['checks']) == 20 and tiny['inputsBefore'] == tiny['inputsAfter']
        and tiny['allOwnedReadHandlesClosed'] is True and tiny['pngWorker']['worker_sha256'] == host[0]
        and tiny['ddsWorker']['worker_sha256'] == host[0], 'actual tiny native/test input closure differs')
    for sample in (tiny['pngWorker'], tiny['ddsWorker']):
        measurement_require(tuple(sample[k] for k in ('worker_sha256', 'runtime_host_sha256', 'corelib_sha256', 'process_architecture', 'runtime')) == host,
                            'final host/runtime differs from actually tested common runtime')
    measurement_require(build_run['schema'] == 'committed-same-host-measurement-build-controls/1'
        and build_run['sourceInputsBefore'] == build_run['sourceInputsAfter'] and build_run['allImmutableReadHandlesClosed'] is True
        and len(build_run['closeReturns']) == len(build_run['sourceInputsBefore'])
        and all(type(value) is int and value == 1 for value in build_run['closeReturns']), 'actual tested build execution closure differs')
    fixed = {'worker/ParserBench.dll', 'worker/ParserBench.deps.json', 'worker/ParserBench.runtimeconfig.json', 'worker/Pfim.dll',
             'checks/PngPreparationChecks.dll', 'checks/PngPreparationChecks.deps.json', 'checks/PngPreparationChecks.runtimeconfig.json',
             'tiny-png-checks.stdout', 'tiny-png.stdout', 'tiny-dds.stdout',
             'execution/subject-closure.json', 'execution/controller-stdio.json', 'execution/go.json', 'execution/resource-envelope.py'}
    logs = {f'page-{index}-{mode}-{sample}.log' for index in range(len(chosen)) for mode in ('png', 'dds') for sample in range(count)}
    logs |= {f'audit-{mode}-{sample}.log' for mode in ('png', 'dds') for sample in range(count)} | {'audit-png-job.json', 'audit-dds-job.json'}
    measurement_require(set(proof['artifacts']) == fixed | logs | original_source_artifacts, 'exact worker/test/raw page+audit artifact membership differs')
    files = {name: measurement_ref(stage, ref) for name, ref in proof['artifacts'].items()}
    measurement_require(sha(files['worker/ParserBench.dll']) == build['workerSHA256'] and sha(files['checks/PngPreparationChecks.dll']) == build['pngChecksSHA256']
        and sha(files['worker/Pfim.dll']) == build['pfimSHA256'], 'actual binaries differ from tested build')
    for name in fixed:
        if name.startswith(('worker/', 'checks/')):
            origin = str(Path(build['worker'] if name.startswith('worker/') else build['pngChecks']).parent / Path(name).name)
            measurement_require(tiny['inputsBefore'].get(origin) == sha(files[name]), 'worker/test runtime companion differs from actual tested input closure')
    for name, key in (('tiny-png-checks.stdout', 'actualPngChecks'), ('tiny-png.stdout', 'pngWorker'), ('tiny-dds.stdout', 'ddsWorker')):
        measurement_require(read(files[name]) == tiny[key], 'raw tiny execution JSON differs')
    measurement_require(run['schema'] == 'troop_same_host_measurement_execution/1' and type(run['exitCode']) is int and run['exitCode'] == 0
        and run['sourceInputsBefore'] == run['sourceInputsAfter'] and run['sourceInputsBefore']
        and run['allImmutableReadHandlesClosed'] is True and len(run['closeReturns']) == len(run['sourceInputsBefore'])
        and all(type(value) is int and value == 1 for value in run['closeReturns'])
        and run['resultSHA256'] == proof['measurementSHA256'], 'actual final measurement execution/input closure missing or differs')
    measurement_require(run['producerSourceSHA256'] == sha(stage / 'src' / REL / 'measurement/run_final.py')
        and run['resourceEnvelopeSHA256'] == MEASURE_JOB_CORE == sha(files['execution/resource-envelope.py'])
        and run['limits'] == MEASURE_RUN_LIMITS and measurement_number(run['elapsedSeconds']) <= MEASURE_RUN_LIMITS['totalSeconds']
        and type(run['jobHandleCloseReturn']) is int and run['jobHandleCloseReturn'] == 1
        and run['gameStartedOrControlled'] is False and run['outputHandlesClosed'] is True,
        'actual bounded execution producer/job/output closure differs')
    for key in ('peakOwnedProcessCommitBytes', 'peakOwnedJobCommitBytes'):
        cap = MEASURE_RUN_LIMITS['processCommitBytes' if key == 'peakOwnedProcessCommitBytes' else 'jobCommitBytes']
        measurement_require(measurement_int(run['jobPeaks'][key], True) <= cap, 'final owned job peak exceeded')
    for row in run['sampledProcessPeaks']:
        measurement_int(row['pid'], True)
        for key in ('observedOsPeakWorkingSetBytes', 'observedOsPeakCommitBytes'):
            measurement_require(measurement_int(row[key], True) <= MEASURE_RUN_LIMITS['processCommitBytes'], 'observed owned process peak exceeded')
    measurement_require(run['outerInputsBefore'] == run['outerInputsAfter'] and run['outerInputsBefore']
        and all(run['sourceInputsBefore'].get(path) == value for path, value in run['outerInputsBefore'].items())
        and len(run['outerCloseReturns']) == len(run['outerInputsBefore'])
        and all(type(value) is int and value == 1 for value in run['outerCloseReturns'])
        and len(run['outputCloseReturns']) == len(logs) + 3
        and all(type(value) is int and value == 1 for value in run['outputCloseReturns']), 'outer/raw output input closure differs')
    subject = read(files['execution/subject-closure.json'])
    measurement_require(set(subject) == {'sourceInputsBefore', 'sourceInputsAfter', 'closeReturns', 'allImmutableReadHandlesClosed', 'exitCode', 'error'}
        and all(subject[key] == run[key] for key in subject), 'actual subject closure raw receipt differs')
    for name, key in (('subject-closure.json', 'subjectClosure'), ('controller-stdio.json', 'controllerStdio'), ('go.json', 'runSpecification')):
        measurement_require(run[key] == {field: proof['artifacts']['execution/' + name][field] for field in ('bytes', 'sha256')},
                            'execution companion seal differs')
    go = read(files['execution/go.json'])
    measurement_require(go['schema'] == 'troop_same_host_measurement_run/1' and go['executionApproved'] is True
        and go['limits'] == MEASURE_RUN_LIMITS and go['argv'] == run['argv'] and go['runtimeBindings'] == run['runtimeBindings']
        and all(run['outerInputsBefore'].get(path) == value for path, value in go['inputs'].items()), 'actual approved bounded caller/input pins differ')
    before = {}
    for path, value in run['sourceInputsBefore'].items():
        key = measurement_path_key(path)
        measurement_require(key not in before, 'aliased duplicate closed execution input')
        before[key] = value
        measurement_sha(value)
    closed_digest = lambda path: before.get(measurement_path_key(path))
    argv = run['argv']; measurement_require(type(argv) is list and len(argv) >= 20 and all(type(v) is str for v in argv)
        and argv[2] == 'run' and argv.count('--same-dotnet-host') == 1 and '--audit-all-once' not in argv
        and all(argv.count(key) == 1 for key in ('--worker', '--mapping', '--baseline', '--converted', '--out', '--dotnet', '--samples')),
        'exact same-host final execution argv required')
    argument = lambda flag: argv[argv.index(flag) + 1]
    measurement_require(argument('--samples') == str(count - 1)
        and closed_digest(argument('--mapping')) == plan['conversionMapping']['sha256']
        and closed_digest(str(Path(argument('--baseline')) / 'index.json')) == plan['baselineIndexSHA256'],
        'execution worker/mapping/baseline/sample pins differ')
    runtime_bindings = run['runtimeBindings']
    measurement_require(set(runtime_bindings) == {'worker', 'runtimeHost', 'corelib'}, 'three actual runtime input bindings required')
    for name, expected in zip(('worker', 'runtimeHost', 'corelib'), host[:3]):
        binding = runtime_bindings[name]
        measurement_require(set(binding) == {'path', 'sha256'} and Path(binding['path']).is_absolute() and binding['sha256'] == expected
            and closed_digest(binding['path']) == expected, 'actual runtime input closure differs')
    script = run['measurementSource']
    measurement_require(set(script) == {'path', 'sha256'} and script['path'] in argv and 'run' in argv
        and script['sha256'] == measurement['inputs']['measurement_script_sha256']
        and closed_digest(script['path']) == script['sha256'], 'actual committed measurement entry/input closure differs')
    measurement_require(set(run['rawArtifacts']) == logs and all(run['rawArtifacts'][name] == {k: proof['artifacts'][name][k] for k in ('sha256', 'bytes')}
        for name in logs), 'raw execution artifact closure differs')
    measurement_require(runtime_bindings['worker']['path'] == argument('--worker'), 'execution worker path differs from measured runtime binding')
    measurement_require(argv.count('--hash-helper') == 1 and measurement['inputs']['hash_helper_sha256'] == MEASURE_TESTED['hashHelper']
        and closed_digest(argument('--hash-helper')) == MEASURE_TESTED['hashHelper'], 'actual native hash helper input closure differs')
    for row in same['disk_samples']:
        measurement_require(all(closed_digest(row[key]) == row['sha256'] for key in ('source', 'sample')),
                            'actual selected source/sample input closure omitted')
    imaging = [value for path, value in run['sourceInputsBefore'].items() if Path(path).name.startswith('_imaging.')]
    measurement_require(len(imaging) == 1 and all(c['pillow_imaging_sha256'] == imaging[0] for c in same['rgba_calibration'].values()),
                        'actual untimed calibration input closure differs')
    for name, expected in (('System.Drawing.Common.dll', MEASURE_TESTED['drawing']), ('gdiplus.dll', MEASURE_TESTED['gdi'])):
        measurement_require([value for path, value in run['sourceInputsBefore'].items() if Path(path).name.casefold() == name.casefold()] == [expected],
                            'actual decoder dependency input closure differs')
    for name in ('Image.py', 'PngImagePlugin.py'):
        measurement_require(len([path for path in run['sourceInputsBefore'] if Path(path).name == name]) == 1,
                            'actual untimed calibration module closure omitted')
    measurement_require(closed_digest(argv[0]) == measurement_sha(measurement['inputs']['python_sha256']), 'actual Python execution input closure differs')
    for name in ('ParserBench.deps.json', 'ParserBench.runtimeconfig.json', 'Pfim.dll'):
        measurement_require(closed_digest(str(Path(argument('--worker')).parent / name)) == sha(files['worker/' + name]),
                            'actual worker runtime companion input closure differs')
    for name in ('measure.py', 'Program.cs', 'ParserBench.csproj', 'PngPreparation.cs'):
        expected = actual_sources[REL + '/measurement/' + name]
        matching = [value for path, value in run['sourceInputsBefore'].items() if path.replace('\\', '/').endswith('/measurement/' + name)]
        measurement_require(matching == [expected], 'actual four-source execution input closure differs')
    measurement_require([value for path, value in run['sourceInputsBefore'].items() if path.replace('\\', '/').endswith('/measurement/run_final.py')]
        == [run['producerSourceSHA256']], 'actual committed runner execution input closure differs')
    measurement_require(runtime_bindings['runtimeHost']['path'] == argument('--dotnet')
        and all(measurement_path_key(row['source']).startswith(measurement_path_key(str(Path(argument('--baseline' if i % 2 == 0 else '--converted')) / 'art')) + '/')
                and measurement_path_key(row['sample']).startswith(measurement_path_key(str(Path(argument('--out')) / 'ordinary-ntfs-samples')) + '/')
                for i, row in enumerate(same['disk_samples'])), 'actual native/original/sample root scope differs')
    measurement_require(argv.count('--selection') <= 1, 'ambiguous selected-pair caller')
    if '--selection' in argv:
        measurement_require(closed_digest(argument('--selection')) is not None, 'selected-pair caller input omitted')
    for index, page in enumerate(measurement['pages']):
        for mode in ('png', 'dds'):
            for sample, value in enumerate(page['samples'][mode]):
                expected = {k: v for k, v in value.items() if k not in ('child_wall_ms_including_process_start', 'cache_regime')}
                measurement_require(read(files[f'page-{index}-{mode}-{sample}.log']) == expected, 'raw measured JSON differs from result')
    measurement_require(set(measurement['hash_audits']) == {'png', 'dds'}, 'selected-only separate audits required')
    for mode in ('png', 'dds'):
        audit = measurement['hash_audits'][mode]; values = audit['samples']
        measurement_require(len(values) == count, 'audit sample count differs')
        entries = [{'path': same['disk_samples'][2 * index + (mode == 'dds')]['sample'], 'sha256': row['oldSHA256' if mode == 'png' else 'newSHA256']} for index, row in enumerate(chosen)]
        measurement_require(read(files[f'audit-{mode}-job.json']) == {'files': entries}, 'audit job exact sample membership differs')
        bytes_per_sample = sum(row['file_bytes'] for row in same['disk_samples'][(mode == 'dds')::2])
        measurement_require(measurement_int(audit['audited_bytes_per_sample']) == bytes_per_sample, 'audit byte scope differs')
        for sample, value in enumerate(values):
            measurement_require(measurement_audit_json(files[f'audit-{mode}-{sample}.log']) == {k: v for k, v in value.items() if k not in ('child_wall_ms_including_process_start', 'cache_regime')}, 'raw audit JSON differs')
            measurement_require(value['schema'] == 'troop_dds_hash_worker/1' and value['passed'] is True
                and value['provider'] == 'WindowsSha256' and measurement_int(value['stream_chunk_bytes']) == 4096
                and value['helper_sha256'] == measurement['inputs']['hash_helper_sha256']
                and measurement_int(value['audited_bytes']) == bytes_per_sample
                and value['cache_regime'] == ('first-observation-uncontrolled-not-cold' if sample == 0 else 'warm-requested-explicit-preread'),
                'actual separate full-content hash authority/cache/bytes differ')
            measurement_require(len(value['files']) == len(entries), 'audit file membership differs')
            for observed, entry, stored in zip(value['files'], entries, same['disk_samples'][(mode == 'dds')::2]):
                measurement_require(observed['file'] == Path(entry['path']).name and observed['sha256'] == entry['sha256']
                    and measurement_int(observed['bytes']) == stored['file_bytes'], 'audit file identity differs')
                measurement_number(observed['elapsed_ms'])
            measurement_number(value['total_ms'])
            measurement_number(value['child_wall_ms_including_process_start'])
        measurement_compare_stats(audit['warm_total_ms'], measurement_stats([v['total_ms'] for v in values[1:]]))



def check_asset_rows(stage, baseline, mapping, scope, art, rows, by_target, gates,
                     native_reader, native_groups, native_results, *, mask_policy=None, cache_results=None):
    for item in mapping['files']:
        source, target = item['source'], item['target']
        if (source not in art or Path(source).suffix != '.png' or Path(target).suffix != '.dds'
                or Path(source).with_suffix('.dds').as_posix() != target
                or item['oldSHA256'] != art[source]['sha256']
                or item['logicalWidth'] != art[source]['width']
                or item['logicalHeight'] != art[source]['height']
                or item['width'] != ((item['logicalWidth'] + 3) // 4) * 4
                or item['height'] != ((item['logicalHeight'] + 3) // 4) * 4):
            raise RuntimeError('DDS mapping differs from captured source/dimensions')
        if item['role'] != scope[source]['role'] or item['oldSHA256'] != scope[source]['sha256']:
            raise RuntimeError('Conversion role/source differs from committed census')
        if item['role'] == 'mask':
            if item['format'] == 'BC1_UNORM' and scope[source]['fractionalAlphaPixels'] != 0:
                raise RuntimeError('BC1 mask cannot discard captured fractional alpha')
        canonical_mask = mask_policy is not None and item['role'] == 'mask'
        if canonical_mask:
            module, binding = mask_policy
            module.require_encoding(item, binding)
            if item.get('codecException') is not None or item.get('corpusRepair') is not None:
                raise RuntimeError('Canonical R/G masks cannot inherit old codec/repair acceptance')
        elif item.get('maskEncoding') is not None:
            raise RuntimeError('Canonical mask encoding requires its explicit committed policy')
        elif item.get('colourCache') is not None:
            if (item['role'] not in ('colour', 'white-companion')
                    or item['oldSHA256'] not in (cache_results or {})
                    or item.get('codecException') is not None or item.get('corpusRepair') is not None):
                raise RuntimeError('Colour cache row lacks independent native replay or mixes provenance')
        elif item.get('corpusRepair') is not None:
            if item['oldSHA256'] not in native_groups or native_reader is None:
                raise RuntimeError('Generic row has no exact release group')
            if item['oldSHA256'] not in native_results:
                group = native_groups[item['oldSHA256']]
                native_results[item['oldSHA256']] = native_reader.verify_package(
                    stage, baseline, group['item'], gates, group['binding'])
        else:
            check_codec_exception(stage, baseline, item, gates)
        if (by_target.get(source, {}).get('kind') != 'archive'
                or by_target.get(target, {}).get('kind') != 'add'
                or by_target[source]['before'] != item['oldSHA256']
                or by_target[target]['after'] != item['newSHA256']):
            raise RuntimeError('Every DDS must pair with exact archived source PNG')
        check_dds(secure(stage / 'bundle', target), item, canonical_mask=canonical_mask)


def literal_assignment(path, name, replacements=None):
    tree = ast.parse(path.read_text(encoding='utf-8-sig'))
    values = [node.value for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    if len(values) != 1:
        raise RuntimeError('One explicit committed quality gate assignment required')
    class Replace(ast.NodeTransformer):
        def visit_Name(self, node):
            if replacements is not None and node.id in replacements:
                return ast.parse(repr(replacements[node.id]), mode='eval').body
            return node
    return ast.literal_eval(Replace().visit(values[0]))


def committed_gate_settings(frozen):
    limits = literal_assignment(frozen / REL / 'conversion/quality.py', 'LIMITS')
    return literal_assignment(frozen / REL / 'conversion/pipeline.py', 'GATE_SETTINGS', {'LIMITS': limits})


def check_conversion_reports(stage, plan, mapping, registry, baseline, art):
    reports = plan.get('conversionReports', {})
    if set(reports) != set(CONVERSION_REPORTS):
        raise RuntimeError('Every actual frame/matte/paired/standing quality report must be bound')
    for name, row in reports.items():
        path = secure(stage, row['source'])
        if sha(path) != row['sha256']:
            raise RuntimeError('Conversion quality report bytes differ')
    if (read(secure(stage, reports['frame-quality-summary.json']['source'])) != mapping['quality']
            or read(secure(stage, reports['companion-quality-summary.json']['source'])) != mapping['companionQuality']):
        raise RuntimeError('Conversion quality summaries differ from exact mapping')
    expected_frames = set()
    frame_header = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
    for relative, row in art.items():
        if Path(relative).name != 'frames.tsv':
            continue
        path = secure(baseline / 'art', relative)
        if sha(path) != row['sha256']:
            raise RuntimeError('Captured complete frame table changed')
        lines = path.read_text(encoding='utf-8-sig').splitlines()
        if not lines or lines[0] != frame_header:
            raise RuntimeError('Captured complete frame table header differs')
        bank = Path(relative).parent.as_posix()
        for line in lines[1:]:
            if not line:
                continue
            fields = line.split('\t')
            if len(fields) != 10:
                raise RuntimeError('Captured frame row differs')
            identity = (bank, int(fields[2]), int(fields[0]), int(fields[1]))
            if identity in expected_frames:
                raise RuntimeError('Duplicate captured frame identity')
            expected_frames.add(identity)
    registry_counts = {Path(r['path']).name: r['records'] for r in registry['heraldryRegistries']}
    heraldry = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    expected_standing, expected_pairs = set(), set()
    colour_by_hash = {r['oldSHA256']: r['source'] for r in mapping['files'] if r['role'] == 'colour'}
    paired_sources = {r['source']: r for r in mapping['files']}
    for filename in ('standing-frames.tsv', 'pairs.tsv'):
        relative = heraldry + filename
        if relative not in art:
            if registry_counts.get(filename, 0):
                raise RuntimeError('Captured heraldry frame/pair registry missing')
            continue
        path = secure(baseline / 'art', relative)
        if sha(path) != art[relative]['sha256']:
            raise RuntimeError('Captured heraldry frame/pair registry changed')
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            if filename == 'standing-frames.tsv':
                if len(fields) != 8:
                    raise RuntimeError('Captured standing frame registry schema differs')
                identity = (fields[0], int(fields[1]))
                identities = expected_standing
            else:
                if (len(fields) != 5 or re.fullmatch('[0-9a-fA-F]{64}', fields[0]) is None
                        or fields[0].lower() not in colour_by_hash):
                    raise RuntimeError('Captured paired-alpha registry schema/source differs')
                white_relative = fields[1].replace('\\', '/')
                if (not white_relative or white_relative.startswith('/') or ':' in white_relative
                        or '..' in white_relative.split('/')):
                    raise RuntimeError('Captured paired-alpha white source/hash/dimensions differ')
                normal_source, white_source = colour_by_hash[fields[0].lower()], heraldry + white_relative
                normal, white = paired_sources[normal_source], paired_sources.get(white_source, {})
                normal_art, white_art = art.get(normal_source, {}), art.get(white_source, {})
                try:
                    dimensions = int(fields[3]), int(fields[4])
                except ValueError as error:
                    raise RuntimeError('Captured paired-alpha white source/hash/dimensions differ') from error
                if (re.fullmatch('[0-9a-fA-F]{64}', fields[2]) is None or min(dimensions) <= 0
                        or white.get('role') != 'white-companion'
                        or white.get('oldSHA256', '').lower() != fields[2].lower()
                        or white_art.get('sha256', '').lower() != fields[2].lower()
                        or any((value.get('logicalWidth'), value.get('logicalHeight')) != dimensions
                               for value in (normal, white))
                        or any((value.get('width'), value.get('height')) != dimensions
                               for value in (normal_art, white_art))):
                    raise RuntimeError('Captured paired-alpha white source/hash/dimensions differ')
                identity = (normal_source, white_source)
                identities = expected_pairs
            if identity in identities:
                raise RuntimeError('Duplicate captured heraldry quality identity')
            identities.add(identity)
    expected = {'frame-quality.jsonl': (mapping['quality']['frameCount'], len(expected_frames)),
                'paired-alpha-quality.jsonl': (mapping['companionQuality']['pairCount'], registry_counts.get('pairs.tsv', 0)),
                'standing-frame-quality.jsonl': (mapping['companionQuality']['standingFacingCount'], registry_counts.get('standing-frames.tsv', 0))}
    for name, (mapped_count, scope_count) in expected.items():
        count, frame_ids = 0, set()
        with secure(stage, reports[name]['source']).open(encoding='utf-8') as stream:
            for line in stream:
                result = json.loads(line)
                if result.get('passed') is not True or any(r.get('passed') is not True for r in result.get('whiteFrames', [])):
                    raise RuntimeError('Actual frame/matte/companion quality report has a failed result')
                if name == 'frame-quality.jsonl':
                    identity = (result['bank'], result['page'], result['slot'], result['alternate'])
                    if identity in frame_ids:
                        raise RuntimeError('Duplicate conversion frame quality identity')
                    frame_ids.add(identity)
                if name == 'paired-alpha-quality.jsonl':
                    identity = (result['normal'], result['white'])
                    if identity in frame_ids:
                        raise RuntimeError('Duplicate paired-alpha quality identity')
                    frame_ids.add(identity)
                    white = result.get('whiteFrames', [])
                    if len(white) != 8 or {r['facing'] for r in white} != set(range(8)):
                        raise RuntimeError('White companion quality must cover all eight original facings')
                if name == 'standing-frame-quality.jsonl':
                    identity = (result['bank'], result['facing'])
                    if identity in frame_ids:
                        raise RuntimeError('Duplicate standing-frame quality identity')
                    frame_ids.add(identity)
                count += 1
        if count != mapped_count or count != scope_count:
            raise RuntimeError('Quality report coverage differs from complete committed frame/companion scope')
        if name == 'frame-quality.jsonl' and frame_ids != expected_frames:
            raise RuntimeError('Quality frame identities differ from every complete captured bank')
        if name == 'paired-alpha-quality.jsonl' and frame_ids != expected_pairs:
            raise RuntimeError('Paired-alpha quality identities differ from captured registries')
        if name == 'standing-frame-quality.jsonl' and frame_ids != expected_standing:
            raise RuntimeError('Standing-frame quality identities differ from captured registry')


def bound_receipt(stage, row):
    path = secure(stage, row['source'])
    if sha(path) != row['sha256']:
        raise RuntimeError('Loader subordinate receipt hash differs')
    return read(path)


@contextlib.contextmanager
def canonical_mask_reader(stage, mapping):
    """Only the explicit current shader policy qualifies derived mask inputs."""
    fields = ('maskPolicy', 'maskPolicySource', 'maskShaderProof')
    if not any(name in mapping for name in fields):
        yield None
        return
    if not all(name in mapping for name in fields):
        raise RuntimeError('Complete canonical mask policy/source/shader binding required')
    relative = REL + '/conversion/mask_policy.py'
    path = secure(stage / 'src', relative)
    raw = path.read_bytes()
    expected = {'source': relative, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
    if mapping['maskPolicySource'] != expected:
        raise RuntimeError('Canonical mask policy differs from exact committed export')
    proof = mapping['maskShaderProof']
    if (type(proof) is not dict or set(proof) != {'path', 'sha256', 'bytes'}
            or not Path(proof['path']).is_absolute()):
        raise RuntimeError('Canonical mask needs the exact original shader comparison reference')
    module = types.ModuleType('committed_mask_policy')
    module.__file__ = str(path)
    with (contextlib.nullcontext() if _codec_closure is not None else codec_immutable_closure()):
        codec_stamp(path, expected['sha256'], expected['bytes'])
        exec(compile(raw, str(path), 'exec'), module.__dict__)
        binding = {'policy': mapping['maskPolicy'], 'policySource': expected, 'shaderProof': proof}
        module.require_policy(binding)
        staged_proof = secure(stage, 'evidence/mask-channels/shader-proof.json')
        codec_stamp(staged_proof, proof['sha256'], proof['bytes'])
        checked = module.shader_policy(staged_proof)
        if checked['policy'] != binding['policy'] or checked['policySource'] != expected:
            raise RuntimeError('Canonical mask shader comparison/policy differs')
        yield module, binding
        codec_stamp(path, expected['sha256'], expected['bytes'])
        codec_stamp(staged_proof, proof['sha256'], proof['bytes'])


def check_mask_channels(stage, plan, mapping, baseline, art):
    row = plan['evidence']['maskChannels']
    receipt = bound_receipt(stage, row)
    canonical = any(key in mapping for key in ('maskPolicy', 'maskPolicySource', 'maskShaderProof'))
    schema = 'troop_dds_mask_channels/2' if canonical else 'troop_dds_mask_channels/1'
    if (receipt.get('schema') != schema or receipt.get('passed') is not True
            or receipt.get('failedCount') != 0 or receipt.get('failureTypes') != {} or receipt.get('firstFailures') != []
            or any(receipt.get(k) is not False for k in ('rawReportsRecomputed', 'imagesChanged', 'actualShaderExecuted',
                      'nativeGameExecuted', 'physicalMemoryOrDiskIOMeasured'))):
        raise RuntimeError('Passing supplemental mask-channel receipt with exact offline boundary required')
    paths = {'map': secure(stage, plan['conversionMapping']['source']),
             'rawFrames': secure(stage, plan['conversionReports']['frame-quality.jsonl']['source']),
             'rawStanding': secure(stage, plan['conversionReports']['standing-frame-quality.jsonl']['source']),
             'baselineIndex': baseline / 'index.json',
             'frozenQualitySource': stage / 'src' / REL / 'conversion/quality.py'}
    bindings = {k: {'sha256': sha(p), 'bytes': p.stat().st_size} for k, p in paths.items()}
    bindings.update({k: {'sha256': sha(stage / 'src' / REL / p)} for k, p in
                     (('supplementalSource', 'conversion/mask_channels.py'), ('committedCensus', 'design/ASSET_CENSUS.json'))})
    if canonical:
        with canonical_mask_reader(stage, mapping) as selected:
            module, binding = selected
            for item in mapping['files']:
                if item['role'] == 'mask':
                    module.require_encoding(item, binding)
        if (receipt.get('policy') != mapping['maskPolicy']
                or receipt.get('unreadChannelsDiagnosticOnly') != ['blue', 'alpha']):
            raise RuntimeError('Canonical mask receipt must retain the explicit shader channel boundary')
        bindings.update(shaderProof=mapping['maskShaderProof'], maskPolicySource=mapping['maskPolicySource'])
    if receipt.get('bindings') != bindings:
        raise RuntimeError('Supplemental mask-channel inputs differ from exact committed/candidate report bytes')
    limits = mapping['gateSettings']['limits']
    thresholds = ({'visibleWeightedRG': {'mae': limits['weightedMaskMae'], 'p99': limits['weightedMaskP99']}}
                  if canonical else
                  {'visibleWeightedBlueAlpha': {'mae': limits['weightedMaskMae'], 'p99': limits['weightedMaskP99']},
                   'maskPageRawAlpha': {'max': limits['alphaMax'], 'mae': limits['alphaMae'], 'p99': limits['alphaP99']}})
    if receipt.get('thresholds') != thresholds:
        raise RuntimeError('Supplemental mask-channel limits differ from original strict gates')
    frames, frame_tables, standing, standing_tables = {}, {}, {}, {}
    for name, item in sorted(art.items()):
        if Path(name).name != 'frames.tsv':
            continue
        frame_tables[name] = item['sha256']
        entries, bank = {}, Path(name).parent.as_posix()
        for line in secure(baseline / 'art', name).read_text(encoding='utf-8-sig').splitlines()[1:]:
            if line:
                fields = line.split('\t')
                identity = int(fields[2]), int(fields[0]), int(fields[1])
                entries[identity] = int(fields[5]) * int(fields[6]), bank + '/page' + str(identity[0]) + '_m.png'
        frames[bank] = entries
    heraldry = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    pages = {}
    for filename in ('standing-pages.tsv', 'standing-frames.tsv'):
        name = heraldry + filename
        if name not in art:
            continue
        standing_tables[name] = art[name]['sha256']
        for line in secure(baseline / 'art', name).read_text(encoding='utf-8-sig').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            if filename == 'standing-pages.tsv':
                pages[fields[0]] = heraldry + fields[3]
            else:
                standing[(fields[0], int(fields[1]))] = int(fields[4]) * int(fields[5]), pages[fields[0]]
    identity = hashlib.sha256()
    for bank, entries in sorted(frames.items()):
        for key, value in sorted(entries.items()):
            identity.update((json.dumps(['frame', bank, *key, *value], separators=(',', ':')) + '\n').encode())
    for key, value in sorted(standing.items()):
        identity.update((json.dumps(['standing', *key, *value], separators=(',', ':')) + '\n').encode())
    masks = [r for r in mapping['files'] if r['role'] == 'mask']
    coverage = {'frames': sum(len(r) for r in frames.values()), 'standingFacings': len(standing), 'maskPages': len(masks),
                'expectedIdentitySHA256': identity.hexdigest(), 'allExpectedIdentitiesConsumedExactlyOnce': True,
                'frameTables': frame_tables, 'standingTables': standing_tables}
    if receipt.get('coverage') != coverage:
        raise RuntimeError('Supplemental mask-channel coverage differs from every captured original identity/table')
    expected_masks = {}
    for item in masks:
        old, new = secure(baseline / 'art', item['source']), secure(stage / 'bundle', item['target'])
        expected_masks[item['source']] = {'original': {'sha256': item['oldSHA256'], 'bytes': old.stat().st_size},
                                         'candidate': {'sha256': item['newSHA256'], 'bytes': new.stat().st_size}}
    if receipt.get('maskBindings') != expected_masks:
        raise RuntimeError('Supplemental mask-channel page bytes differ from actual mapping/candidate')
    failure_path = secure(secure(stage, row['source']).parent, receipt['failureEvidence']['source'])
    if failure_path.stat().st_size != 0 or sha(failure_path) != receipt['failureEvidence']['sha256']:
        raise RuntimeError('Supplemental mask-channel failure evidence is nonempty or changed')



SOURCE_BUILD_PROVIDERS = frozenset(('ByzantineUnits', 'ByzantinePreview',
    'ByzantineBorderRiderActions', 'ByzantineIconBearerController', 'ByzantineTeamHeraldry'))
SOURCE_BUILD_RECIPE = REL + '/transform/owning-source-recipe.json'


def loader_build_kind(value):
    kind = value.get('loaderBuildKind', 'il-transform')
    if kind not in ('il-transform', 'owning-source'):
        raise RuntimeError('Unknown loader build kind')
    forbidden = ('transform', 'transformRoot') if kind == 'owning-source' else ('sourceBuild', 'sourceBuildRoot')
    if any(key in value for key in forbidden):
        raise RuntimeError('Mixed loader build kinds')
    return kind


def source_build_recipe_profile(recipe):
    """Legacy recipes retain physical bindings; closed explicit profiles opt into roles."""
    if type(recipe) is dict and recipe.get('schema') == 'troop_dds_source_build_recipe/1':
        return 'legacy'
    if (type(recipe) is dict and recipe.get('schema') == 'troop_dds_source_build_recipe/2'
            and type(recipe.get('scopeAdmission')) is dict
            and recipe['scopeAdmission'].get('sourceAuthorityProfile') == 'candidate-6d/1'
            and recipe['scopeAdmission'].get('sourceCommit') == '6d5a8112d3073f52403c314c9606891836e7ff8c'
            and recipe['scopeAdmission'].get('bindingProfile') == 'portable-candidate-6d/1'):
        return 'portable-candidate-6d'
    if (type(recipe) is dict and recipe.get('schema') == 'troop_dds_source_build_recipe/2'
            and type(recipe.get('scopeAdmission')) is dict
            and recipe['scopeAdmission'].get('sourceAuthorityProfile') == 'candidate-c1-default-off/1'
            and recipe['scopeAdmission'].get('sourceCommit') == 'f98b53eb0fa862dcfaeca90ea9ebfec1b37283ba'
            and recipe['scopeAdmission'].get('bindingProfile') == 'portable-candidate-c1-default-off/1'):
        return 'portable-candidate-c1-default-off'
    raise RuntimeError('Explicit committed source-build recipe profile required')


def source_portable_abi_tools(recipe, argv, before, pathkey):
    """Bind five fixed filenames to original argv/companion physical snapshots."""
    names = ('dotnet.exe', 'abicheck.dll', 'mono.cecil.dll',
             'abicheck.deps.json', 'abicheck.runtimeconfig.json')
    tools = recipe.get('abiToolchain')
    if (type(tools) is not dict or set(tools) != set(names)
            or any(type(v) is not str or not re.fullmatch('[0-9a-f]{64}', v) for v in tools.values())):
        raise RuntimeError('Exact five portable ABI tool identities required')
    host, checker = pathkey(argv[0]), pathkey(argv[1])
    if ntpath.basename(host) != names[0] or ntpath.basename(checker) != names[1]:
        raise RuntimeError('Portable ABI host/checker roles differ')
    paths = (host, checker, *(pathkey(ntpath.join(ntpath.dirname(checker), name)) for name in names[2:]))
    if len(set(paths)) != 5 or any(before.get(path) != tools[name] for name, path in zip(names, paths)):
        raise RuntimeError('Portable ABI tool/companion physical pins differ')
    return {path: tools[name] for name, path in zip(names, paths)}


def loader_source_paths(kind='il-transform', recipe=None):
    if kind == 'il-transform':
        paths = {REL + '/transform/' + name for name in
                 ('Program.cs', 'Metadata.cs', 'HelperMerge.cs', 'Tool.csproj', 'Templates.csproj',
                  'release.py', 'asset_gate.py', 'header_controls.py')}
        paths |= {REL + '/transform/Templates/' + name + '.cs' for name in SOURCE_BUILD_PROVIDERS}
        paths |= {REL + '/loader/' + name for name in
                  ('DdsHeader.cs', 'DdsTexture.cs', 'TrustedPageIndex.cs', 'ArtEvidence.cs', 'ArtTimeCapability.cs', 'Helpers.csproj')}
        paths.add('runtime/startup-hash-20261012/FastHash.cs')
        paths.add(REL + '/release/transaction.py')
    elif kind == 'owning-source':
        if (source_build_recipe_profile(recipe) not in ('legacy', 'portable-candidate-6d', 'portable-candidate-c1-default-off')
                or type(recipe.get('sourceFiles')) is not dict or not recipe['sourceFiles']):
            raise RuntimeError('Committed owning-source recipe/input domain required')
        binary = recipe.get('binarySources', [])
        if (type(binary) is not list or not set(binary).issubset(recipe['sourceFiles'])
                or any(Path(p).suffix in SUFFIXES for p in binary)):
            raise RuntimeError('Explicit binary compiler resources cannot relabel code/config sources')
        paths = set(recipe['sourceFiles']) | {SOURCE_BUILD_RECIPE, SOURCE_BUILD_ABI_ADAPTER, SOURCE_BUILD_SCOPE_VALIDATOR, REL + '/release/transaction.py',
            REL + '/release/build_plan.py', REL + '/transform/release.py', REL + '/transform/asset_gate.py'}
    else:
        raise RuntimeError('Unknown loader source domain')
    paths |= {REL + '/design/' + name for name in
              ('ASSET_CENSUS.json', 'MANIFEST_REGISTRY_AUDIT.json', 'METHOD_MIGRATION_SITES.json', 'PROVIDER_BASELINES.json')}
    paths.add(REL + '/release/capture_stack.py')
    if any(type(p) is not str or '\\' in p or ':' in p or p.startswith('/') or '..' in Path(p).parts for p in paths):
        raise RuntimeError('Noncanonical committed compiler source path')
    if len(paths) > 4096 or len({p.casefold() for p in paths}) != len(paths):
        raise RuntimeError('Compiler source inventory bound/collision')
    return paths


def source_build_file(root, binding):
    if (type(binding) is not dict or set(binding) != {'source', 'sha256', 'bytes'}
            or type(binding['bytes']) is not int or not 0 <= binding['bytes'] <= 64 * 1024 * 1024
            or not re.fullmatch('[0-9a-f]{64}', binding['sha256'])):
        raise RuntimeError('Exact source-build artifact declaration required')
    codec_relative(binding['source'])
    path = secure(root, binding['source'])
    if path.stat().st_size != binding['bytes'] or sha(path) != binding['sha256']:
        raise RuntimeError('Source-build artifact bytes differ')
    return path


SOURCE_BUILD_JSON_CAP = 8 * 1024 * 1024
SOURCE_BUILD_ABI_ADAPTER = REL + '/release/source_build_abi_adapter.py'
SOURCE_BUILD_SCOPE_VALIDATOR = REL + '/release/validate_owning_source_scope.py'


def source_scope_admitter(source_bindings):
    # Only the owning-source route loads this additional committed module.
    # Capture and verify its source bytes before any code is evaluated.
    path = Path(__file__).with_name('validate_owning_source_scope.py')
    info = path.lstat()
    expected = source_bindings[SOURCE_BUILD_SCOPE_VALIDATOR]['exportSHA256']
    if (not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
            or not 0 < info.st_size <= SOURCE_BUILD_JSON_CAP
            or not re.fullmatch('[0-9a-f]{64}', expected)):
        raise RuntimeError('Ordinary bounded committed source-scope validator required')
    with path.open('rb') as stream:
        raw = stream.read(SOURCE_BUILD_JSON_CAP + 1)
    if len(raw) != info.st_size or hashlib.sha256(raw).hexdigest() != expected:
        raise RuntimeError('Committed source-scope validator raw bytes differ')
    module = types.ModuleType('troop_dds_captured_owning_source_scope')
    module.__file__ = str(path)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module.validate_owning_source_scope


def source_build_json_bytes(raw):
    if type(raw) is not bytes or len(raw) > SOURCE_BUILD_JSON_CAP:
        raise RuntimeError('Source-build JSON exceeds byte bound before parsing')
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise RuntimeError('Duplicate source-build JSON key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique)


def source_build_document(root, binding):
    if (type(binding) is not dict or type(binding.get('bytes')) is not int
            or not 0 <= binding['bytes'] <= SOURCE_BUILD_JSON_CAP):
        raise RuntimeError('Source-build JSON byte bound required before initial read/parse')
    path = source_build_file(root, binding)
    with path.open('rb') as stream:
        raw = stream.read(SOURCE_BUILD_JSON_CAP + 1)
    if len(raw) != binding['bytes'] or hashlib.sha256(raw).hexdigest() != binding['sha256']:
        raise RuntimeError('Source-build JSON bytes changed while reading')
    return source_build_json_bytes(raw)


def source_build_bound_receipt(root, binding):
    if type(binding) is not dict or set(binding) not in ({'source', 'sha256'}, {'source', 'sha256', 'bytes'}):
        raise RuntimeError('Exact source-build receipt binding required')
    path = secure(root, codec_relative(binding['source']))
    actual = dict(binding, bytes=path.stat().st_size)
    if 'bytes' in binding and actual['bytes'] != binding['bytes']:
        raise RuntimeError('Source-build receipt byte declaration differs')
    return source_build_document(root, actual)


def source_build_pinned_json(path, fingerprint):
    path = canonical_absolute(path)
    return source_build_document(path.parent, {'source': path.name,
        'sha256': fingerprint, 'bytes': path.stat().st_size})


def source_static_abi_facts(report, execution, providers, stack, recipe, report_sha):
    """Validate unchanged raw AbiCheck/1 data; no assembly load or target call."""
    def fingerprint(value):
        if type(value) is not str or not re.fullmatch('[0-9a-fA-F]{64}', value):
            raise RuntimeError('ABI SHA-256 required')
        return value.lower()
    def pathkey(value):
        if (type(value) is not str or not value or len(value) > 4096 or chr(0) in value
                or not ntpath.isabs(value)):
            raise RuntimeError('ABI path must be explicit absolute metadata')
        return ntpath.normcase(ntpath.normpath(value))
    def pins(value):
        if type(value) is not dict or not 1 <= len(value) <= 4096:
            raise RuntimeError('Bounded actual ABI input snapshots required')
        result = {}
        for path, value in value.items():
            key = pathkey(path)
            if key in result:
                raise RuntimeError('ABI snapshot path collision')
            result[key] = fingerprint(value)
        return result
    if (type(report) is not dict or report.get('Tool') != 'AbiCheck/1'
            or type(execution) is not dict or execution.get('schema') != 'root_dds_five_abi_actual/1'
            or execution.get('exitCode') != 0 or execution.get('stopCause') is not None
            or execution.get('stable') is not True or execution.get('reportSHA256') != report_sha
            or execution.get('metadataOnly') is not True or execution.get('nativeExecutionOrGameOrInstall') is not False
            or execution.get('externalTimeoutSeconds') != 30
            or type(execution.get('elapsedSeconds')) not in (int, float)
            or not 0 < execution['elapsedSeconds'] < 30):
        raise RuntimeError('Closed exact actual ABI report/execution required')
    before, after = pins(execution.get('pinsBefore')), pins(execution.get('pinsAfter'))
    if before != after:
        raise RuntimeError('ABI input snapshots changed')
    argv = execution.get('argv')
    if (type(argv) is not list or not 4 <= len(argv) <= 128
            or any(type(a) is not str or not a or len(a) > 4096 or chr(0) in a for a in argv)):
        raise RuntimeError('Bounded exact actual ABI argv required')
    options, native = {}, False
    i = 2
    while i < len(argv):
        option = argv[i]
        if option == '--native':
            if native:
                raise RuntimeError('Duplicate ABI native flag')
            native = True
            i += 1
        elif option == '--quiet':
            if option in options:
                raise RuntimeError('Duplicate ABI quiet flag')
            options[option] = []
            i += 1
        elif option in ('--game', '--se-dir', '--baseline-se-dir', '--plugin', '--env', '--json'):
            if i + 1 >= len(argv):
                raise RuntimeError('Incomplete ABI argument')
            options.setdefault(option, []).append(argv[i + 1])
            i += 2
        else:
            raise RuntimeError('Unknown/filtered ABI argv is not admitted')
    if (not native or any(len(options.get(k, [])) != 1 for k in ('--game', '--se-dir', '--json'))
            or len(options.get('--baseline-se-dir', [])) > 1
            or any(len(options.get(k, [])) != 5 for k in ('--plugin', '--env'))):
        raise RuntimeError('Exact five plugin/env roles and native check required')
    game, se_dir = options['--game'][0], options['--se-dir'][0]
    report_output = pathkey(options['--json'][0])
    profile = source_build_recipe_profile(recipe)
    if profile in ('portable-candidate-6d', 'portable-candidate-c1-default-off'):
        if recipe.get('abiReportOutputRole') != 'actual-json-option' or 'abiReportOutputPath' in recipe:
            raise RuntimeError('Exact portable ABI output role required')
    elif report_output != pathkey(recipe.get('abiReportOutputPath')):
        raise RuntimeError('ABI physical JSON output differs from committed recipe/original trace')
    if pathkey(report['GamePath']) != pathkey(game) or pathkey(report['SeDir']) != pathkey(se_dir):
        raise RuntimeError('ABI game/SE argv differs from raw report')
    if (options.get('--baseline-se-dir', []) != ([] if report.get('BaselineSeDir') is None else [report['BaselineSeDir']])):
        raise RuntimeError('ABI baseline-SE argument differs from raw report')
    toolchain = (source_portable_abi_tools(recipe, argv, before, pathkey)
                 if profile in ('portable-candidate-6d', 'portable-candidate-c1-default-off') else pins(recipe.get('abiToolchain')))
    required_tools = ('dotnet.exe', 'abicheck.dll', 'mono.cecil.dll',
                      'abicheck.deps.json', 'abicheck.runtimeconfig.json')
    if (not 5 <= len(toolchain) <= 16 or any(not any(ntpath.basename(p) == name for p in toolchain) for name in required_tools)
            or pathkey(argv[0]) not in toolchain or pathkey(argv[1]) not in toolchain
            or ntpath.basename(pathkey(argv[0])) != 'dotnet.exe' or ntpath.basename(pathkey(argv[1])) != 'abicheck.dll'
            or any(before.get(p) != value for p, value in toolchain.items())):
        raise RuntimeError('Actual ABI host/tool/Cecil/config pins differ from committed recipe')
    se_key = 'BepInEx/plugins/000shcdese/SHCDESE.dll'
    native_key = 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'
    se_path = pathkey(ntpath.join(se_dir, 'SHCDESE.dll'))
    native_path = pathkey(ntpath.join(game, native_key))
    if (fingerprint(report.get('SeSha256')) != stack.get(se_key)
            or before.get(se_path) != stack.get(se_key)
            or report.get('NativeDll') != native_key
            or fingerprint(report.get('NativeSha256')) != stack.get(native_key)
            or before.get(native_path) != stack.get(native_key)
            or type(report.get('SeHookPatterns')) is not int or report['SeHookPatterns'] <= 0
            or report.get('SeHookMatches') != report['SeHookPatterns']):
        raise RuntimeError('Actual staged SE/native hash or positive native pattern coverage differs')
    if type(providers) is not list or len(providers) != 5:
        raise RuntimeError('Finite exact five source-build provider rows required')
    if type(stack) is not dict or not 1 <= len(stack) <= 4096:
        raise RuntimeError('Bounded explicit current executable stack required')
    rows = {row['provider']: row for row in providers}
    for name, row in rows.items():
        target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
        if (name not in SOURCE_BUILD_PROVIDERS or row.get('target') != target
                or row.get('beforeSHA256') != stack.get(target)
                or fingerprint(row.get('afterSHA256')) != row['afterSHA256']):
            raise RuntimeError('Static ABI target/current-before/candidate rows differ')
    plugins = report.get('Plugins')
    if (len(rows) != 5 or set(rows) != SOURCE_BUILD_PROVIDERS or len(providers) != 5
            or type(plugins) is not list or len(plugins) != 5):
        raise RuntimeError('Exactly five managed ABI provider targets required')
    found, facts, warnings = {}, [], []
    for plugin in plugins:
        if type(plugin) is not dict or type(plugin.get('Assembly')) is not str:
            raise RuntimeError('Managed ABI assembly identity missing')
        name, separator, version = plugin['Assembly'].partition(' ')
        if not separator or name not in rows or name in found:
            raise RuntimeError('Unknown/duplicate ABI assembly name')
        row = rows[name]
        parts = row['version'].split('.')
        if not 2 <= len(parts) <= 4 or any(not p.isdecimal() for p in parts):
            raise RuntimeError('Reviewed assembly version must be numeric')
        expected_version = '.'.join(parts + ['0'] * (4 - len(parts)))
        errors, notices, references = plugin.get('Errors'), plugin.get('Warnings'), plugin.get('References')
        if (version != expected_version or fingerprint(plugin.get('Sha256')) != row['afterSHA256']
                or errors != [] or type(notices) is not list or len(notices) > 256
                or plugin.get('Status') != ('OK-WITH-WARNINGS' if notices else 'OK')
                or type(plugin.get('NativeSites')) is not int or plugin['NativeSites'] < 0
                or type(references) is not list or not 1 <= len(references) <= 512):
            raise RuntimeError('ABI managed status/version/candidate identity differs')
        raw_path = plugin['Path']
        resolved_path = pathkey(raw_path if ntpath.isabs(raw_path) else ntpath.join(game, raw_path))
        if before.get(resolved_path) != row['afterSHA256']:
            raise RuntimeError('Actual ABI candidate input pin differs')
        found[name] = resolved_path
        facts.append({'provider': name, 'path': resolved_path, 'sha256': row['afterSHA256'],
                      'assembly': plugin['Assembly'], 'status': plugin['Status'], 'nativeSites': plugin['NativeSites']})
        for notice in notices:
            if (type(notice) is not dict or set(notice) != {'Kind', 'Member', 'UsedBy'}
                    or notice['Kind'] != 'NATIVE-SITE-SHARED' or type(notice['Member']) is not str
                    or len(notice['Member']) > 16384 or notice['UsedBy'] is not None
                    or 'present with the baseline SE too' not in notice['Member']):
                raise RuntimeError('Unclassified ABI warning requires a separate source decision')
            warnings.append({'provider': name, 'classification': 'baseline-shared-native-site', 'problem': notice})
    plugin_args = [pathkey(p) for p in options['--plugin']]
    env_args = [pathkey(p) for p in options['--env']]
    if (set(found) != SOURCE_BUILD_PROVIDERS or len(set(plugin_args)) != 5 or len(set(env_args)) != 5
            or set(plugin_args) != set(found.values()) or set(env_args) != set(found.values())):
        raise RuntimeError('ABI plugin/env arguments do not identify exact five candidate images')
    expected_stack = {}
    for role, value in stack.items():
        codec_relative(role)
        folded = role.casefold()
        if folded in expected_stack:
            raise RuntimeError('Case-colliding current stack reference role')
        expected_stack[folded] = (role, fingerprint(value))
    game_prefix = ntpath.join(pathkey(game), '')
    se_prefix = ntpath.join(pathkey(se_dir), '')
    reference_bindings, version_changes = [], []
    def version(value):
        if (type(value) is not str or len(value.split('.')) != 4 or
                any(not part.isascii() or not part.isdecimal() or int(part) > 65535 for part in value.split('.'))):
            raise RuntimeError('ABI reference metadata version must have four unsigned components')
        return value
    for plugin in plugins:
        seen_refs = set()
        provider = plugin['Assembly'].split(' ', 1)[0]
        for reference in plugin['References']:
            if (type(reference) is not dict or not reference.get('Name') or reference['Name'] in seen_refs
                    or not reference.get('Resolved')):
                raise RuntimeError('ABI reference resolution missing/ambiguous')
            target = reference['Name']
            seen_refs.add(target)
            raw_path = reference['Resolved']
            # Runtime facades have no physical input hash; they require a separate
            # reviewed policy, never an invented current-stack image binding.
            if raw_path == '(runtime facade)':
                raise RuntimeError('Unbound ABI runtime facade requires separate admission')
            resolved = pathkey(raw_path if ntpath.isabs(raw_path) else ntpath.join(game, raw_path))
            requested, loaded = version(reference.get('Version')), version(reference.get('ResolvedVersion'))
            if target in found:
                if resolved != found[target]:
                    raise RuntimeError('ABI selected a different candidate peer image')
                stack_role, expected_sha, basis = rows[target]['target'], rows[target]['afterSHA256'], 'candidate-env'
                expected_version = next(item['assembly'].split(' ', 1)[1] for item in facts if item['provider'] == target)
                if loaded != expected_version:
                    raise RuntimeError('ABI candidate peer resolved version differs')
            else:
                if resolved.startswith(se_prefix):
                    relative = ntpath.relpath(resolved, pathkey(se_dir)).replace(chr(92), '/')
                    role, basis = 'BepInEx/plugins/000shcdese/' + relative, 'staged-SE-bundle'
                elif resolved.startswith(game_prefix):
                    role = ntpath.relpath(resolved, pathkey(game)).replace(chr(92), '/')
                    basis = 'current-game-stack'
                else:
                    raise RuntimeError('ABI reference escaped current game/candidate/declared SE bundle')
                codec_relative(role)
                if role.casefold() not in expected_stack:
                    raise RuntimeError('ABI resolved reference has no exact current-stack role')
                stack_role, expected_sha = expected_stack[role.casefold()]
            if before.get(resolved) != expected_sha:
                raise RuntimeError('ABI resolved reference hash absent/different in stable actual snapshots')
            if target == 'SHCDESE' and (resolved != se_path or loaded != report['SeVersion']):
                raise RuntimeError('ABI SE reference selected a different path/version')
            difference = requested != loaded
            expected_note = 'version differs (simple-name binding)' if difference else None
            if reference.get('Note') != expected_note:
                raise RuntimeError('ABI reference version note differs from raw tool semantics')
            if difference:
                version_changes.append({'provider': provider, 'reference': target,
                                        'requested': requested, 'resolved': loaded})
            reference_bindings.append({'provider': provider, 'reference': target,
                'requestedVersion': requested, 'resolvedVersion': loaded, 'path': resolved,
                'stackRole': stack_role, 'sha256': expected_sha, 'basis': basis,
                'versionBinding': 'reviewed-simple-name-binding' if difference else 'exact'})
        if 'SHCDESE' not in seen_refs:
            raise RuntimeError('ABI SE reference absent')
    version_changes.sort(key=lambda row: (row['provider'], row['reference']))
    if recipe.get('abiReferenceVersionOverrides') != version_changes:
        raise RuntimeError('ABI version differences do not match exact reviewed recipe pairs')
    reference_bindings.sort(key=lambda row: (row['provider'], row['reference']))
    warnings.sort(key=lambda row: (row['provider'], row['problem']['Member']))
    summary = {'Targets': 5, 'Broken': 0, 'Errors': 0, 'Warnings': len(warnings)}
    if (report.get('Summary') != summary or execution.get('summary') != summary
            or recipe.get('abiWarningsSHA256') != digest(warnings)):
        raise RuntimeError('Raw ABI summary/classified warning inventory differs')
    return {'providers': sorted(facts, key=lambda row: row['provider']), 'summary': summary,
            'seSHA256': stack[se_key], 'seVersion': report['SeVersion'], 'sePath': se_path,
            'nativeSHA256': stack[native_key], 'nativePatterns': report['SeHookPatterns'],
            'nativeMatches': report['SeHookMatches'], 'warnings': warnings,
            'rawReportOriginalPath': report_output, 'toolchain': toolchain,
            'referenceBindings': reference_bindings}


def source_candidate_stack_context(root, context_ref, original, installation, recipe, source_bindings, stack=None):
    """Resolve an explicit offline candidate through the exact source-bound helper."""
    expected_keys = {'path', 'indexSHA256', 'schema'}
    if (type(original) is not dict or set(original) != expected_keys
            or original.get('schema') != 'troop_dds_baseline/1'
            or type(installation) is not dict or set(installation) != expected_keys
            or installation.get('schema') != 'troop_dds_installation_stack_baseline/1'):
        raise RuntimeError('Explicit original and actual installed parent bindings required')
    context_path = source_build_file(root, context_ref)
    if (recipe.get('candidateStackContextSHA256') != context_ref['sha256']
            or not re.fullmatch('[0-9a-f]{64}', recipe.get('candidateStackAuthorizationSHA256', ''))):
        raise RuntimeError('Candidate context/authority differs from committed source recipe')
    helper_path = canonical_absolute(Path(__file__).with_name('capture_stack.py'))
    helper_role = REL + '/release/capture_stack.py'
    helper_stamp = codec_file_identity(helper_path)
    helper_bytes = helper_path.read_bytes()
    helper_sha = hashlib.sha256(helper_bytes).hexdigest()
    if (source_bindings.get(helper_role, {}).get('exportSHA256') != helper_sha
            or recipe.get('sourceFiles', {}).get(helper_role) != helper_sha):
        raise RuntimeError('Candidate helper is not the committed recipe/export source')
    helper = types.ModuleType('exact_source_build_candidate_context')
    helper.__file__ = str(helper_path)
    exec(compile(helper_bytes, str(helper_path), 'exec'), helper.__dict__)
    policy_role = REL + '/release/' + helper.CANDIDATE_AUTHORIZATION_FILE
    policy_path = canonical_absolute(helper_path.with_name(helper.CANDIDATE_AUTHORIZATION_FILE))
    policy_stamp = codec_file_identity(policy_path)
    if (sha(policy_path) != helper.CANDIDATE_AUTHORIZATION_SHA
            or source_bindings.get(policy_role, {}).get('exportSHA256') != helper.CANDIDATE_AUTHORIZATION_SHA
            or recipe.get('sourceFiles', {}).get(policy_role) != helper.CANDIDATE_AUTHORIZATION_SHA
            or recipe['candidateStackAuthorizationSHA256'] != helper.CANDIDATE_AUTHORIZATION_SHA):
        raise RuntimeError('Candidate authority is not exact committed policy DATA')
    effective, selected = helper.validate_source_build_candidate(original['path'], installation['path'],
        installation['indexSHA256'], context_path, context_ref['sha256'],
        recipe['candidateStackAuthorizationSHA256'])
    if (original['indexSHA256'] != selected['originalArtBaselineIndexSHA256']
            or selected['installationParent'] != installation or (stack is not None and effective != stack)):
        raise RuntimeError('Candidate effective stack or actual parent differs')
    if (sha(helper_path) != helper_sha or sha(policy_path) != helper.CANDIDATE_AUTHORIZATION_SHA
            or codec_file_identity(helper_path) != helper_stamp or codec_file_identity(policy_path) != policy_stamp):
        raise RuntimeError('Candidate helper/policy changed during selection')
    source_build_file(root, context_ref)
    return effective, selected


def source_candidate_abi_paths(report, facts, selected):
    """Candidate path roles must match selection, in addition to existing ABI hashes."""
    key = lambda p: ntpath.normcase(ntpath.normpath(p))
    paths = selected['selectedPaths']
    if (key(report.get('GamePath', '')) != key(paths['gamePath'])
            or key(report.get('SeDir', '')) != key(paths['seDir'])):
        raise RuntimeError('Candidate ABI game/SE physical role differs')
    physical = selected['physicalDependencies']
    for row in facts['referenceBindings']:
        if row['basis'] != 'candidate-env':
            if row['stackRole'] not in physical or key(row['path']) != key(physical[row['stackRole']]):
                raise RuntimeError('Candidate ABI reference selected a different physical dependency')


def source_static_abi_control(root, control, stack, providers, recipe, document, source_bindings, stack_index, candidate=None):
    required = {'schema', 'evidenceKind', 'installationStackIndexSHA256',
                'adapterSourceSHA256', 'validatorSourceSHA256', 'rawReport', 'execution', 'facts'}
    schema = 'troop_dds_source_static_abi_control/1'
    if type(control) is not dict:
        raise RuntimeError('Exact source-bound static ABI control required')
    if candidate is not None:
        required.add('candidateStackContextSHA256')
        schema = 'troop_dds_source_static_abi_control/2'
        if control.get('candidateStackContextSHA256') != candidate['candidateStackContext']['sha256']:
            raise RuntimeError('Static ABI candidate selection differs')
    if (type(control) is not dict or set(control) != required
            or control.get('schema') != schema
            or control.get('evidenceKind') != 'actual-closed-AbiCheck-report'
            or control.get('installationStackIndexSHA256') != stack_index
            or control.get('adapterSourceSHA256') != source_bindings[SOURCE_BUILD_ABI_ADAPTER]['exportSHA256']
            or control.get('validatorSourceSHA256') != source_bindings[REL + '/release/transaction.py']['exportSHA256']):
        raise RuntimeError('Exact source-bound static ABI control required')
    report, execution = document(control['rawReport']), document(control['execution'])
    facts = source_static_abi_facts(report, execution, providers, stack, recipe, control['rawReport']['sha256'])
    if candidate is not None:
        source_candidate_abi_paths(report, facts, candidate)
    if control.get('facts') != facts:
        raise RuntimeError('Canonical ABI facts do not match unchanged raw actual records')
    return facts


def source_compiler_commit_evidence(receipt, recipe, actual_compiler_commit):
    """Keep actual compiler origin distinct from a later helper-only commit."""
    mode = recipe.get('scopeAdmission', {}).get('currentCompilerInputClosure')
    explicit = 'compilerSourceCommit' in receipt
    if mode is None:
        if explicit:
            raise RuntimeError('Compiler source commit requires current input closure authority')
        return
    shipping = receipt.get('sourceCommit')
    declared = receipt.get('compilerSourceCommit', shipping)
    if (type(shipping) is not str or re.fullmatch('[0-9a-f]{40}', shipping) is None
            or type(declared) is not str or re.fullmatch('[0-9a-f]{40}', declared) is None
            or (explicit and receipt.get('productionSourceCommit') != declared)
            or actual_compiler_commit != declared):
        raise RuntimeError('Actual compiler source commit differs from explicit source-build origin')


def source_compiler_build_evidence(root, receipt, stack, mapping_sha, source_bindings, *, allow_candidate=False):
    if type(allow_candidate) is not bool or ('candidateStackContext' in receipt and not allow_candidate):
        raise RuntimeError('Candidate compiler context requires explicit offline admission')
    if 'candidateStackContext' in receipt and any(receipt.get(k, False) is not False
            for k in ('installed', 'gameWrites', 'liveAcceptance')):
        raise RuntimeError('Candidate compiler record cannot claim installed/live execution')
    if (loader_build_kind(receipt) != 'owning-source'
            or receipt.get('schema') != 'troop_dds_source_compiler_builds/1' or receipt.get('mode') != 'source-build'
            or any(k in receipt for k in ('deployable', 'finalQA', 'qa', 'compilerBuilds', 'entrypoints', 'corpus',
                                         'sourceBuildReceipt', 'sourceBuildReceiptSHA256'))
            or receipt.get('assetContractSHA256') != mapping_sha):
        raise RuntimeError('Pre-QA actual compiler/build record required')
    artifacts = receipt.get('artifacts')
    if type(artifacts) is not list or not artifacts or len(artifacts) > 512:
        raise RuntimeError('Bounded complete source-build artifact set required')
    if sum(item.get('bytes', 0) for item in artifacts) > 256 * 1024 * 1024:
        raise RuntimeError('Source-build proof byte bound exceeded')
    declared = {}
    for item in artifacts:
        path = source_build_file(root, item)
        if item['source'].casefold() in {p.casefold() for p in declared}:
            raise RuntimeError('Duplicate/colliding source-build artifact')
        declared[item['source']] = item
    def document(binding):
        if declared.get(binding.get('source')) != binding or binding['bytes'] > 8 * 1024 * 1024:
            raise RuntimeError('Source-build document outside exact artifact inventory')
        return source_build_document(root, binding)
    recipe = document(receipt['sourceRecipe'])
    selected_context = None
    if 'candidateStackContext' in receipt:
        document(receipt['candidateStackContext'])
        _, selected_context = source_candidate_stack_context(root, receipt['candidateStackContext'],
            receipt['originalArtBaseline'], receipt['installationStackBaseline'], recipe, source_bindings, stack)
    paths = loader_source_paths('owning-source', recipe)
    if (set(receipt.get('sourceHashes', {})) != paths or
            any(p not in source_bindings or receipt['sourceHashes'][p] != source_bindings[p]['exportSHA256'] for p in paths)
            or receipt['sourceRecipe']['sha256'] != source_bindings[SOURCE_BUILD_RECIPE]['exportSHA256']):
        raise RuntimeError('Exact owning-source committed/export input union differs')
    if any(recipe['sourceFiles'][p] != source_bindings[p]['exportSHA256'] for p in recipe['sourceFiles']):
        raise RuntimeError('Compiler recipe source fingerprints differ')
    admit_scope = source_scope_admitter(source_bindings)
    if (type(recipe.get('providers')) is not list or len(recipe['providers']) != 5
            or type(receipt.get('providers')) is not list or len(receipt['providers']) != 5):
        raise RuntimeError('Bounded exactly five source recipe/build provider rows required')
    expected = {p['provider']: p for p in recipe['providers']}
    providers = {p['provider']: p for p in receipt['providers']}
    if (set(expected) != SOURCE_BUILD_PROVIDERS or len(expected) != len(recipe['providers'])
            or set(providers) != SOURCE_BUILD_PROVIDERS or len(providers) != len(receipt['providers'])):
        raise RuntimeError('Exactly five owning-source projects/providers required')
    protected = recipe.get('protectedRoles', {})
    if set(protected) != {'Hoplite', 'Roster'}:
        raise RuntimeError('Explicit current protected Hoplite/Roster roles required')
    for binding in protected.values():
        if binding['target'] not in stack or stack[binding['target']] != binding['sha256']:
            raise RuntimeError('Protected current role differs')
    for name in sorted(SOURCE_BUILD_PROVIDERS):
        row, wanted = providers[name], expected[name]
        target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
        if (row['target'] != target or wanted['target'] != target or row['beforeSHA256'] != stack.get(target)
                or row['project'] != wanted['project'] or row['project'] not in recipe['sourceFiles']
                or row['version'] != wanted['version'] or row['informationalVersion'] != wanted['informationalVersion']
                or target in {p['target'] for p in protected.values()}):
            raise RuntimeError('Owning-source project/current target/version differs')
        candidate = secure(root, name + '/candidate/' + name + '.dll')
        if (sha(candidate) != row['afterSHA256'] or row['afterSHA256'] == row['beforeSHA256']
                or declared.get(name + '/candidate/' + name + '.dll') !=
                   {'source': name + '/candidate/' + name + '.dll', 'sha256': row['afterSHA256'], 'bytes': candidate.stat().st_size}):
            raise RuntimeError('Owning-source candidate byte identity/inventory differs')
        provider_recipe = document(row['recipe'])
        scope = document(row['sourceScope'])
        closure = document(row['compilerClosure'])
        if (row['recipeSHA256'] != row['recipe']['sha256'] or row['sourceScopeSHA256'] != row['sourceScope']['sha256']
                or provider_recipe != wanted or not wanted.get('sourceFiles') or
                any(p not in recipe['sourceFiles'] or recipe['sourceFiles'][p] != h for p, h in wanted['sourceFiles'].items())
                or scope.get('schema') != 'troop_dds_owning_source_scope/2'
                or scope.get('provider') != name or scope.get('beforeSHA256') != row['beforeSHA256']
                or scope.get('afterSHA256') != row['afterSHA256'] or scope.get('recipeSHA256') != row['recipeSHA256']
                or scope.get('compilerClosureSHA256') != row['compilerClosure']['sha256']):
            raise RuntimeError('Actual owning-source scope/recipe differs')
        if (closure.get('schema') != 'troop_dds_evaluated_compiler_closure/1'
                or closure.get('project') != row['project'] or closure.get('sourceFiles') != wanted['sourceFiles']
                or closure.get('inputsBefore') != closure.get('inputsAfter')
                or type(closure.get('inputsBefore')) is not dict or not closure['inputsBefore']
                or len(closure['inputsBefore']) > 4096
                or closure.get('captureTargetSHA256') != wanted['captureTargetSHA256']
                or closure.get('argumentInputPaths') is None or closure.get('importPaths') is None):
            raise RuntimeError('Actual evaluated compiler closure required')
        before = closure['inputsBefore']
        for path, item in before.items():
            if (not Path(path).is_absolute() or set(item) != {'sha256', 'bytes'} or type(item['bytes']) is not int
                    or item['bytes'] < 0 or not re.fullmatch('[0-9a-f]{64}', item['sha256'])):
                raise RuntimeError('Compiler input path/hash/length differs')
        executions = [document(b) for b in row['builds']]
        if len(executions) != 2 or [b.get('tag') for b in executions] != ['build1', 'build2']:
            raise RuntimeError('Two distinct actual deterministic build records required')
        args, files = [], []
        for execution in executions:
            if (execution.get('schema') != 'troop_dds_source_owner_build_execution/1'
                    or execution.get('exitCode') != 0 or execution.get('stopCause') is not None
                    or execution.get('compilerInvoked') is not True or execution.get('skipCompilerExecution') is not False
                    or execution.get('project') != row['project'] or execution.get('recipeSHA256') != row['recipeSHA256']
                    or execution.get('compilerClosureSHA256') != row['compilerClosure']['sha256']
                    or execution.get('outputDLLSHA256') != row['afterSHA256']
                    or not re.fullmatch('[0-9a-f]{64}', execution.get('outputPDBSHA256', ''))):
                raise RuntimeError('Capture-only/failed/unbound build cannot be promoted')
            arg_path = source_build_file(root, execution['arguments'])
            file_path = source_build_file(root, execution['files'])
            if declared.get(execution['arguments']['source']) != execution['arguments'] or declared.get(execution['files']['source']) != execution['files']:
                raise RuntimeError('Compiler capture artifacts not inventoried')
            args.append(arg_path.read_bytes()); files.append(file_path.read_bytes())
        if not args[0] or args[0] != args[1] or files[0] != files[1] or executions[0]['outputPDBSHA256'] != executions[1]['outputPDBSHA256']:
            raise RuntimeError('Deterministic compiler arguments/inputs/outputs differ')
        def decoded_lines(data):
            return [base64.b64decode(line, validate=True).decode('utf-8')
                    for line in data.decode('utf-8-sig').splitlines()]
        decoded_arguments = decoded_lines(args[0])
        evaluated_paths = decoded_lines(files[0])
        if (not decoded_arguments or len(decoded_arguments) > 4096 or len(evaluated_paths) > 4096
                or set(evaluated_paths) | set(closure['argumentInputPaths']) | set(closure['importPaths']) != set(before)
                or len({p.casefold() for p in before}) != len(before)):
            raise RuntimeError('Captured compiler/import/response path union differs')
        committed_paths = closure.get('committedInputPaths', {})
        if (set(committed_paths) != set(wanted['sourceFiles']) or
                any(path not in before or before[path]['sha256'] != wanted['sourceFiles'][relative]
                    for relative, path in committed_paths.items())):
            raise RuntimeError('Compiled owning-source bytes differ from committed source domain')
        capture = document(closure['capture'])
        if (capture.get('schema') != 'troop_dds_compiler_capture_execution/1' or capture.get('tag') != 'capture'
                or capture.get('exitCode') != 0 or capture.get('skipCompilerExecution') is not True
                or capture.get('compilerInvoked') is not False or capture.get('project') != row['project']
                or source_build_file(root, capture['arguments']).read_bytes() != args[0]
                or source_build_file(root, capture['files']).read_bytes() != files[0]):
            raise RuntimeError('Exact capture-first before real compiler invocation required')
        # Actual collector admission must reconcile SDK captures, nested response files,
        # imports and all source/ref/analyzer/resource/tool inputs, not a Compile regex.
        admission = document(closure['admission'])
        if (admission.get('schema') != 'troop_dds_compiler_capture_admission/1' or admission.get('passed') is not True
                or admission.get('captureTargetSHA256') != wanted['captureTargetSHA256']
                or admission.get('argumentsSHA256') != executions[0]['arguments']['sha256']
                or admission.get('filesSHA256') != executions[0]['files']['sha256']
                or admission.get('inputsSHA256') != digest(before)
                or admission.get('sourceFiles') != wanted['sourceFiles']):
            raise RuntimeError('Actual compiler capture reconciliation not admitted')
        derived_scope = admit_scope(scope, row, wanted, recipe, source_bindings, document)
        source_compiler_commit_evidence(receipt, recipe, derived_scope.get('actualCompilerSourceCommit'))
        actual_scope_admission = document(row['sourceScopeAdmission'])
        expected_scope_admission = {
            'schema': 'troop_dds_owning_source_scope_admission/1',
            'provider': name, 'sourceScope': row['sourceScope'],
            'validatorSource': SOURCE_BUILD_SCOPE_VALIDATOR,
            'validatorSourceSHA256': source_bindings[SOURCE_BUILD_SCOPE_VALIDATOR]['exportSHA256'],
            'facts': derived_scope}
        if actual_scope_admission != expected_scope_admission:
            raise RuntimeError('Actual source-scope admission does not match recomputed exact raw evidence')
    control = document(receipt['staticABI'])
    source_static_abi_control(root, control, stack, receipt['providers'], recipe, document,
                              source_bindings, receipt['installationStackBaseline']['indexSHA256'], selected_context)
    # Scope facts were independently recomputed for all five actual providers;
    # later source_build_evidence still requires both completed lifecycle QA gates.
    return recipe

def source_build_evidence(root, receipt, stack, mapping_sha, source_bindings, *, allow_candidate=False):
    candidate = 'candidateStackContext' in receipt
    if type(allow_candidate) is not bool or (candidate and not allow_candidate):
        raise RuntimeError('Candidate release is offline-only and not installation evidence')
    expected_schema = ('troop_dds_source_build_candidate_release/2' if candidate
                       else 'troop_dds_source_build_release/1')
    if (loader_build_kind(receipt) != 'owning-source' or receipt.get('schema') != expected_schema
            or receipt.get('mode') != 'source-build' or receipt.get('deployable') is not (not candidate)
            or (candidate and (receipt.get('contextKind') != 'offline-source-build-candidate'
                or any(receipt.get(k) is not False for k in ('installed', 'gameWrites', 'liveAcceptance'))))):
        raise RuntimeError('Final owning-source release receipt required')
    artifacts = receipt.get('artifacts')
    if (type(artifacts) is not list or not artifacts or len(artifacts) > 512
            or sum(item.get('bytes', 0) for item in artifacts) > 256 * 1024 * 1024):
        raise RuntimeError('Bounded final source-build artifact inventory required')
    declared = {}
    for item in artifacts:
        source_build_file(root, item)
        if item['source'].casefold() in {p.casefold() for p in declared}:
            raise RuntimeError('Final source-build artifact collision')
        declared[item['source']] = item
    def document(binding):
        if declared.get(binding.get('source')) != binding or binding['bytes'] > 8 * 1024 * 1024:
            raise RuntimeError('Final source-build document not inventoried')
        return source_build_document(root, binding)
    compiler = document(receipt['compilerBuilds'])
    if ('candidateStackContext' in compiler) != candidate:
        raise RuntimeError('Candidate compiler/release context profiles differ')
    recipe = source_compiler_build_evidence(root, compiler, stack, mapping_sha, source_bindings,
                                            allow_candidate=allow_candidate)
    fields = ('sourceCommit', 'compilerSourceCommit', 'productionSourceCommit',
              'baselineIndexSHA256', 'originalArtBaseline', 'installationStackBaseline',
              'assetContractSHA256', 'sourceRecipe', 'sourceHashes', 'providers', 'staticABI')
    if candidate:
        fields += ('candidateStackContext',)
    if any(receipt.get(k) != compiler.get(k) for k in fields):
        raise RuntimeError('Final release differs from immutable pre-QA compiler/build evidence')
    if any(declared.get(item['source']) != item for item in compiler['artifacts']):
        raise RuntimeError('Final release omits/changes pre-QA compiler artifacts')
    if candidate:
        source_candidate_qa_evidence(root, receipt, compiler, recipe, stack, mapping_sha, source_bindings, document)
        for item in artifacts:
            source_build_file(root, item)
        return recipe
    qa = receipt.get('qa', {})
    if set(qa) != {'entrypoints', 'corpus'}:
        raise RuntimeError('Both completed current owning-source QA receipts required')
    for key, schema in (('entrypoints', 'troop_dds_owning_source_entrypoint_checks/1'),
                        ('corpus', 'troop_dds_owning_source_metadata_corpus_checks/1')):
        result = document(qa[key])
        if (result.get('schema') != schema or result.get('passed') is not True
                or result.get('source_and_module_identities_stable') is not True
                or result.get('sourceCompilerBuildsSHA256') != receipt['compilerBuilds']['sha256']
                or result.get('sourceCompilerBuilds') != receipt['compilerBuilds']):
            raise RuntimeError('QA does not bind exact pre-QA compiler/build record')
    return recipe

def check_loader_evidence(stage, plan, by_target, stack, baseline, art):
    aggregate = (source_build_bound_receipt(stage, plan['evidence']['loader'])
                 if loader_build_kind(plan) == 'owning-source' else bound_receipt(stage, plan['evidence']['loader']))
    if (aggregate.get('schema') != 'troop_dds_loader_release_evidence/1'
            or aggregate.get('sourceCommit') != plan['sourceCommit']
            or aggregate.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
            or aggregate.get('conversionMappingSHA256') != plan['conversionMapping']['sha256']
            or aggregate.get('operationsSHA256') != plan['operationsSHA256']
            or aggregate.get('liveAcceptance') != 'PENDING'
            or aggregate.get('nativeGameExecution') is not False):
        raise RuntimeError('Loader aggregate is not bound to exact source/plan/offline boundary')
    kind = loader_build_kind(plan)
    if loader_build_kind(aggregate) != kind:
        raise RuntimeError('Loader build kind differs from plan')
    if kind == 'owning-source':
        build_binding = aggregate['sourceBuild']
        build_root = secure(stage, build_binding['source']).parent
        build = source_build_bound_receipt(stage, build_binding)
        if (build.get('sourceCommit') != plan['sourceCommit']
                or build.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
                or build.get('originalArtBaseline', {}).get('indexSHA256') != plan['baselineIndexSHA256']
                or aggregate.get('installationStackBaseline') != plan.get('installationStackBaseline')
                or build.get('installationStackBaseline', {}).get('indexSHA256') != plan['installationStackBaseline']['indexSHA256']):
            raise RuntimeError('Owning-source original/current stack context differs')
        source_build_evidence(build_root, build, stack, plan['conversionMapping']['sha256'], plan['sourceBindings'])
        dll_rows = {k: r for k, r in by_target.items() if Path(k).suffix == '.dll'}
        expected = {r['target']: r for r in build['providers']}
        scopes = {r['target']: r for r in aggregate['scopes']}
        if set(dll_rows) != set(expected) or len(scopes) != len(aggregate['scopes']) or set(scopes) != set(expected):
            raise RuntimeError('Owning-source provider operations/scopes differ')
        for target, row in dll_rows.items():
            provider = expected[target]
            if (row['before'] != provider['beforeSHA256'] or row['after'] != provider['afterSHA256']
                    or row['version'] != provider['version']
                    or scopes[target]['sha256'] != provider['sourceScopeSHA256']
                    or secure(stage, scopes[target]['source']) != secure(build_root, provider['sourceScope']['source'])):
                raise RuntimeError('Owning-source candidate/scope differs from operations')
        for key in ('entrypoints', 'corpus'):
            result = source_build_bound_receipt(stage, aggregate[key])
            if (aggregate[key]['sha256'] != build['qa'][key]['sha256']
                    or result.get('sourceCompilerBuildsSHA256') != build['compilerBuilds']['sha256']
                    or result.get('sourceCompilerBuilds') != build['compilerBuilds']):
                raise RuntimeError('Current owning-source QA differs from final release/pre-QA compiler evidence')
    else:
        transform = bound_receipt(stage, aggregate['transform'])
        if (transform.get('schema') != 'troop_dds_transform_release/1' or transform.get('mode') != 'build'
                or transform.get('deployable') is not True
                or transform.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
                or transform.get('assetContractSHA256') != plan['conversionMapping']['sha256']):
            raise RuntimeError('Exact loader transform build receipt required')
        if plan.get('installationStackBaseline') is not None:
            current = plan['installationStackBaseline']
            if (aggregate.get('installationStackBaseline') != current
                    or transform.get('originalArtBaseline', {}).get('indexSHA256') != plan['baselineIndexSHA256']
                    or transform.get('installationStackBaseline', {}).get('indexSHA256') != current['indexSHA256']
                    or transform.get('installationStackBaseline', {}).get('schema') != current['schema']):
                raise RuntimeError('Loader evidence original/current stack context differs')
        required_inputs = loader_source_paths()
        if set(transform.get('sourceHashes', {})) != required_inputs:
            raise RuntimeError('Complete committed transform/helper input hash set differs')
        for relative, fingerprint in transform['sourceHashes'].items():
            if relative not in plan['sourceBindings'] or sha(secure(stage / 'src', relative)) != fingerprint:
                raise RuntimeError('Transform build source differs from frozen committed source')
        dll_rows = {k: r for k, r in by_target.items() if Path(k).suffix == '.dll'}
        provider_rows = {r['target']: r for r in transform['providers']}
        if not dll_rows or len(provider_rows) != len(transform['providers']) or set(provider_rows) != set(dll_rows):
            raise RuntimeError('Transform candidate DLL set differs from exact operations')
        for target, row in dll_rows.items():
            provider = provider_rows[target]
            if provider['beforeSHA256'] != row['before'] or provider['afterSHA256'] != row['after']:
                raise RuntimeError('Transform candidate DLL hashes differ')
        scopes = {r['target']: r for r in aggregate['scopes']}
        if len(scopes) != len(aggregate['scopes']) or set(scopes) != set(dll_rows):
            raise RuntimeError('Exact per-provider transform scope receipts required')
        for target, row in scopes.items():
            scope = bound_receipt(stage, row)
            provider = provider_rows[target]
            if (row['sha256'] != provider['scopeSHA256']
                    or scope.get('schema') != 'troop_dds_transform_scope/1' or scope.get('result') != 'PASS'
                    or scope.get('beforeSHA256') != provider['beforeSHA256']
                    or scope.get('afterSHA256') != provider['afterSHA256']
                    or scope.get('helperSHA256') != provider['helperSHA256']
                    or scope.get('recipeSHA256') != provider['recipeSHA256']
                    or scope.get('AssetContractSHA256') != plan['conversionMapping']['sha256']
                    or scope.get('AfterVersion') != dll_rows[target]['version']
                    or scope.get('originalTokensLayoutsApiMetadataResourcesReferencesPreserved') is not True
                    or scope.get('originalStaticInitializersAndNativeHooksPreserved') is not True
                    or scope.get('exactInjectedAndReusedSourceVerified') is not True):
                raise RuntimeError('Provider transform scope differs from exact reviewed candidate')
    adapter_stack = stack
    if plan.get('installationStackBaseline') is not None:
        context_build = build if kind == 'owning-source' else transform
        current_context = context_build.get('installationStackBaseline', {})
        _, _, adapter_stack = installation_context(
            stage, plan, baseline, current_context.get('path'),
            plan['installationStackBaseline'].get('indexSHA256'))
    adapter = (source_build_bound_receipt(stage, aggregate['adapter']) if kind == 'owning-source'
               else bound_receipt(stage, aggregate['adapter']))
    if (adapter.get('schema') != 'troop_dds_loader_checks/1' or adapter.get('passed') is not True
            or adapter.get('actual_helper_source_compiled') is not True
            or adapter.get('exact_se_reference_compile') is not True
            or adapter.get('source_adapter_fixture') is not True
            or adapter.get('installed_transform_coverage') is not False
            or adapter.get('stack', {}).get('se_sha256') != adapter_stack['BepInEx/plugins/000shcdese/SHCDESE.dll']):
        raise RuntimeError('Actual loader adapter checks/boundaries failed or changed')
    expected_adapter = {p[len(REL + '/loader/'):] for p in plan['sourceBindings'] if p.startswith(REL + '/loader/')}
    adapter_inputs = adapter.get('inputs')
    if type(adapter_inputs) is not dict:
        raise RuntimeError('Loader adapter input hash map required')
    portable_adapter_inputs = {}
    for relative, fingerprint in adapter_inputs.items():
        if type(relative) is not str:
            raise RuntimeError('Loader adapter input path must be a string')
        portable_relative = relative.replace('\\', '/')
        if portable_relative in portable_adapter_inputs:
            raise RuntimeError('Loader adapter input path normalization collision')
        portable_adapter_inputs[portable_relative] = fingerprint
    if set(portable_adapter_inputs) != expected_adapter:
        raise RuntimeError('Complete loader adapter input hash set differs')
    for relative, fingerprint in portable_adapter_inputs.items():
        path = REL + '/loader/' + relative
        if path not in plan['sourceBindings'] or sha(secure(stage / 'src', path)) != fingerprint:
            raise RuntimeError('Loader adapter source differs from frozen committed source')
    for key, path in (('deferred_art_source_sha256', 'runtime/startup-art-20261012/DeferredArt.cs'),
                      ('fast_hash_source_sha256', 'runtime/startup-hash-20261012/FastHash.cs')):
        if adapter.get(key) != sha(secure(stage / 'src', path)):
            raise RuntimeError('External loader fixture source differs')
    check_entrypoint_evidence(stage, plan, aggregate['entrypoints'], dll_rows)
    check_corpus_evidence(stage, plan, aggregate['corpus'], by_target, baseline, art)
    required_claims = {'exactSourceBuildScopes' if kind == 'owning-source' else 'exactTransformScopes',
                       'loaderAdapterChecks', 'productionFiveProviderEntryPoints', 'completeMetadataCorpus'}
    if set(aggregate.get('claims', {})) != required_claims or any(v is not True for v in aggregate['claims'].values()):
        raise RuntimeError('Explicit loader evidence claims missing/failed')


def check_entrypoint_evidence(stage, plan, binding, dll_rows):
    combined = (source_build_bound_receipt(stage, binding) if loader_build_kind(plan) == 'owning-source'
                else bound_receipt(stage, binding))
    expected_schema = ('troop_dds_owning_source_entrypoint_checks/1' if loader_build_kind(plan) == 'owning-source'
                       else 'troop_dds_actual_entrypoint_checks/1')
    if (combined.get('schema') != expected_schema or combined.get('passed') is not True
            or combined.get('source_and_module_identities_stable') is not True):
        raise RuntimeError('Combined actual five-provider entrypoint receipt required')
    providers = {'ByzantinePreview', 'ByzantineUnits', 'ByzantineBorderRiderActions',
                 'ByzantineIconBearerController', 'ByzantineTeamHeraldry'}
    expected_inputs = {p[len(REL + '/fixtures/'):] for p in plan['sourceBindings'] if p.startswith(REL + '/fixtures/')}
    if not expected_inputs or set(combined.get('source_inputs', {})) != expected_inputs:
        raise RuntimeError('Complete committed actual-entrypoint fixture input set differs')
    for name, fingerprint in combined['source_inputs'].items():
        if sha(secure(stage / 'src', REL + '/fixtures/' + name)) != fingerprint:
            raise RuntimeError('Actual entrypoint fixture source differs from committed export')
    expected_runs = {(p, outcome) for p in providers for outcome in ('original-red', 'candidate-green')}
    expected_runs.add(('ByzantineBorderRiderActions', 'material-order-original-red'))
    actual_runs = {(r['provider'], r['outcome']) for r in combined['runs']}
    if actual_runs != expected_runs or len(actual_runs) != len(combined['runs']):
        raise RuntimeError('Every changed provider needs exactly its captured RED and shipping GREEN')
    if {Path(p).stem for p in dll_rows} != providers:
        raise RuntimeError('Actual fixture/DLL provider scope differs')
    receipt_root = secure(stage, binding['source']).parent
    for run in combined['runs']:
        green = run['outcome'] == 'candidate-green'
        material_red = run['outcome'] == 'material-order-original-red'
        target = 'BepInEx/plugins/' + run['provider'] + '/' + run['provider'] + '.dll'
        fingerprint = dll_rows[target]['after' if green else 'before']
        if (run.get('target') != target or run.get('input_sha256') != fingerprint
                or run.get('passed') is not True or run.get('expected_red') is not (not green)
                or (green and (run.get('checks', 0) <= 0 or run.get('final_live_owned_stub_resources') != 0))
                or (material_red and run.get('final_live_owned_stub_resources') != 1)):
            raise RuntimeError('Actual provider run does not bind exact RED/GREEN candidate identity')
        entry_path = secure(receipt_root, run['report'])
        if sha(entry_path) != run['report_sha256']:
            raise RuntimeError('Actual provider detailed report hash differs')
        entry = (source_build_pinned_json(entry_path, run['report_sha256'])
                 if loader_build_kind(plan) == 'owning-source' else read(entry_path))
        if (entry.get('schema') != ('troop_dds_owning_source_entrypoint_clr_fixture/1' if loader_build_kind(plan) == 'owning-source' else 'troop_dds_actual_entrypoint_clr_fixture/1')
                or entry.get('provider') != run['provider'] or entry.get('passed') is not True
                or entry.get('candidate') is not green or entry.get('expectedRed') is not (not green)
                or type(entry.get('inputSha256')) is not str
                or re.fullmatch('[0-9A-Fa-f]{64}', entry['inputSha256']) is None
                or entry['inputSha256'].lower() != fingerprint
                or entry.get('fixtureHostPlatform', {}).get('CapturedPlatformAssembliesLoaded') is not False
                or any(entry.get(k) is not False for k in ('loaderBodyReplacedByFixture', 'parserBodyReplacedByFixture',
                           'getterBodyReplacedByFixture', 'previewReleaseBodyReplacedByFixture'))
                or (green and (entry.get('demandLoaded') is not True or entry.get('behaviorPassed') is not True
                               or entry.get('finalBoundarySnapshot', {}).get('Live') != 0))):
            raise RuntimeError('Actual production entrypoint detailed fixture failed or boundary differs')
        if green and (len(entry.get('checks', [])) != run['checks'] or any(c.get('passed') is not True for c in entry['checks'])):
            raise RuntimeError('Actual provider detailed GREEN checks missing/failed')
        if material_red and (entry.get('materialGapRed') is not True or entry.get('finalBoundarySnapshot', {}).get('Live') != 1):
            raise RuntimeError('Captured Border material-order regression RED witness differs')


def check_corpus_evidence(stage, plan, binding, by_target, baseline, art):
    """Bind the declared metadata corpus without promoting fixture timing to live evidence."""
    combined = (source_build_bound_receipt(stage, binding) if loader_build_kind(plan) == 'owning-source'
                else bound_receipt(stage, binding))
    expected_schema = ('troop_dds_owning_source_metadata_corpus_checks/1' if loader_build_kind(plan) == 'owning-source'
                       else 'troop_dds_metadata_corpus_checks/1')
    if (combined.get('schema') != expected_schema or combined.get('passed') is not True
            or combined.get('baseline_index_sha256') != plan['baselineIndexSHA256']
            or combined.get('mapping_sha256') != plan['conversionMapping']['sha256']
            or combined.get('full_file_hash_length_and_independent_digest_checks_passed') is not True
            or combined.get('source_and_module_identities_stable') is not True):
        raise RuntimeError('Complete exact-candidate metadata corpus receipt required')
    expected_inputs = {p[len(REL + '/fixtures/'):] for p in plan['sourceBindings'] if p.startswith(REL + '/fixtures/')}
    if not expected_inputs or set(combined.get('source_inputs', {})) != expected_inputs:
        raise RuntimeError('Complete committed corpus fixture input set differs')
    for name, fingerprint in combined['source_inputs'].items():
        if sha(secure(stage / 'src', REL + '/fixtures/' + name)) != fingerprint:
            raise RuntimeError('Corpus fixture source differs from committed export')
    bank_counts = {'ByzantinePreview': 123, 'ByzantineUnits': 34}
    expected_runs = {(p, o, n) for p in bank_counts for o in ('original', 'candidate') for n in range(4)}
    actual_runs = {(r['provider'], r['outcome'], r['sample']) for r in combined['runs']}
    if len(combined['runs']) != 16 or actual_runs != expected_runs:
        raise RuntimeError('Corpus requires one uncontrolled and three warm-requested serial samples per provider/candidate')
    receipt_root = secure(stage, binding['source']).parent
    coverage, trace, visited = {}, {}, {'original': set(), 'candidate': set()}
    assets = combined.get('asset_inputs', {})
    if set(assets) != set(visited):
        raise RuntimeError('Corpus must bind every visited original and candidate asset')
    count_fields = ('file_opens', 'read_calls', 'returned_bytes', 'full_byte_array_reads', 'hash_calls', 'hashed_bytes')
    for run in combined['runs']:
        provider, outcome, sample = run['provider'], run['outcome'], run['sample']
        target = 'BepInEx/plugins/' + provider + '/' + provider + '.dll'
        fingerprint = by_target[target]['after' if outcome == 'candidate' else 'before']
        if (run.get('target') != target or run.get('input_sha256') != fingerprint or run.get('passed') is not True
                or run.get('coverage_banks') != bank_counts[provider]
                or run.get('cache_request') != ('uncontrolled' if sample == 0 else 'warm-requested')):
            raise RuntimeError('Corpus sample identity/coverage/cache declaration differs')
        detail_path = secure(receipt_root, run['report'])
        if sha(detail_path) != run['report_sha256']:
            raise RuntimeError('Corpus detailed report hash differs')
        report = (source_build_pinned_json(detail_path, run['report_sha256'])
                  if loader_build_kind(plan) == 'owning-source' else read(detail_path))
        if (report.get('schema') != ('troop_dds_owning_source_metadata_corpus_run/1' if loader_build_kind(plan) == 'owning-source' else 'troop_dds_metadata_corpus_run/1') or report.get('passed') is not True
                or report.get('trace_observation_controls_passed') is not True
                or report.get('provider') != provider or report.get('input_sha256') != fingerprint
                or report.get('host_platform', {}).get('captured_platform_assemblies_loaded') is not False
                or any(report.get('native_boundary_snapshot', {}).get(k) != 0 for k in ('Textures', 'Materials', 'Sprites', 'Decodes', 'Live'))
                or any(report.get(k) != run.get(k) for k in ('elapsed_us', 'trace_totals', 'memory'))):
            raise RuntimeError('Corpus detailed candidate identity, accounting or no-art boundary differs')
        banks = report.get('coverage', [])
        if len(banks) != bank_counts[provider] or [r.get('order') for r in banks] != list(range(len(banks))):
            raise RuntimeError('Corpus complete ordered bank coverage differs')
        signature = digest(banks)
        if provider in coverage and coverage[provider] != signature:
            raise RuntimeError('Corpus original/candidate metadata counts, aliases or call order differ')
        coverage[provider] = signature
        totals, visits = report['trace_totals'], report.get('file_hash_visits', [])
        if (not visits or totals.get('algorithms') != ['ByzantineStartupHash.WindowsSha256']
                or totals.get('unique_paths') != len({v['path'] for v in visits})
                or len({(v['path'], v['entrypoint']) for v in visits}) != len(visits)):
            raise RuntimeError('Corpus actual file/hash route or unique visit accounting differs')
        for key in count_fields:
            if any(type(v.get(key)) is not int or v[key] < 0 for v in visits) or totals.get(key) != sum(v[key] for v in visits):
                raise RuntimeError('Corpus per-path file/hash accounting differs from totals')
        for visit in visits:
            path = visit['path']
            if path.startswith('<'):
                if (path != '<unattributed-buffer>' or visit['file_opens'] or visit['returned_bytes']
                        or 'ByzantineStartupHash.FastHash::Create()' not in visit['entrypoint']):
                    raise RuntimeError('Corpus unattributed file reads refused')
                continue
            secure(stage, path)
            visited[outcome].add(path)
            if path not in assets[outcome]:
                raise RuntimeError('Corpus observed asset is unbound')
            if visit['hash_calls'] and (visit.get('algorithms') != ['ByzantineStartupHash.WindowsSha256']
                    or visit.get('digests') != [assets[outcome][path]['sha256'].upper()]
                    or visit['hashed_bytes'] != assets[outcome][path]['bytes'] * visit['hash_calls']):
                raise RuntimeError('Corpus actual file hash differs from bound bytes')
        signature = digest({'totals': totals, 'visits': visits})
        key = provider, outcome
        if key in trace and trace[key] != signature:
            raise RuntimeError('Corpus repeated file/hash accounting differs')
        trace[key] = signature
    # Asset identities are checked against the immutable indexed baseline and
    # plan bytes; check_assets already verified those files and the bundle.
    for outcome, names in visited.items():
        if set(assets[outcome]) != names:
            raise RuntimeError('Corpus asset inventory differs from actual visited union')
        for name, row in assets[outcome].items():
            if outcome == 'candidate' and name in by_target:
                operation = by_target[name]
                if operation['after'] is None:
                    raise RuntimeError('Candidate corpus visited an archived PNG')
                path, fingerprint = secure(stage / 'bundle', name), operation['after']
                size = path.stat().st_size
            else:
                if name not in art:
                    raise RuntimeError('Corpus asset is outside captured provider art')
                path, fingerprint, size = secure(baseline / 'art', name), art[name]['sha256'], art[name]['bytes']
            if row != {'sha256': fingerprint, 'bytes': size} or sha(path) != fingerprint:
                raise RuntimeError('Corpus asset bytes differ from captured/mapped exact candidate')


def check_mask_exception(stage, item, gate_settings=None):
    exception = item.get('codecException', {})
    if not exception.get('reason') or not isinstance(exception.get('settings'), dict) or not exception['settings']:
        raise RuntimeError('BC7 mask requires exact reviewed reason/settings')
    receipts = []
    for key, passed, fmt in (('failedControl', False, 'BC3_UNORM'),
                             ('successfulControl', True, 'BC7_UNORM')):
        row = exception.get(key, {})
        if not row.get('source') or not row.get('sha256'):
            raise RuntimeError('BC7 mask requires failed/success control receipt bindings')
        path = secure(stage, row['source'])
        if sha(path) != row['sha256']:
            raise RuntimeError('BC7 mask control receipt hash differs')
        receipt = read(path)
        if (receipt.get('schema') != 'troop_dds_mask_codec_control/1'
                or receipt.get('passed') is not passed or receipt.get('format') != fmt
                or receipt.get('source') != item['source']
                or receipt.get('sourceSHA256') != item['oldSHA256']
                or not receipt.get('gateSettings')
                or receipt.get('gateSettingsSHA256') != digest(receipt['gateSettings'])
                or (gate_settings is not None and receipt['gateSettings'] != gate_settings)):
            raise RuntimeError('BC7 mask control differs from exact source/format/gates')
        receipts.append(receipt)
    if (receipts[0]['gateSettings'] != receipts[1]['gateSettings']
            or receipts[1].get('settings') != exception['settings']
            or receipts[1].get('candidateSHA256') != item['newSHA256']):
        raise RuntimeError('BC7 exception must preserve quality gates and bind actual encoder/candidate')


def codec_relative(value):
    if (not isinstance(value, str) or not value or '\\' in value or ':' in value or '\0' in value
            or value.startswith('/') or any(p in ('', '.', '..') or p[-1:] in ('.', ' ')
                                           for p in value.split('/'))):
        raise RuntimeError('Noncanonical codec relative path')
    if any(re.fullmatch(r'(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?', p)
           for p in value.split('/')):
        raise RuntimeError('Reserved codec path')
    return value


def codec_stored_trace_cap(row):
    # Absolute protocol envelope: 256 mask requests,108 candidates,raw
    # receipt/log,64KiB manifest and518 fixed ZIP bytes. Validate even if the
    # portable role's physical filename differs from logical traces.zip.
    maximum = (1024 + 256 * 281) + (1024 + 256 * (264 + 452 * 108)) + 1024 ** 2 + 8192 + 65536 + 518
    if type(row.get('bytes')) is not int or not 0 < row['bytes'] <= maximum:
        raise RuntimeError('Stored worker archive exceeds absolute protocol envelope before hashing')


def codec_resource_caps(package, paths=None):
    if package.get('kind') == 'corpus-native-bc7-repair' or 'generic' in package:
        for relative, role in package.get('generic', {}).get('outputs', {}).items():
            if relative.endswith('/traces.zip'):
                row = package['namedInputs'][role]
                codec_stored_trace_cap(row)
                if paths is not None and paths[role].stat().st_size != row['bytes']:
                    raise RuntimeError('Stored worker archive length differs before hashing')


def codec_ref(root, row):
    codec_relative(row.get('source'))
    if not re.fullmatch('[0-9a-f]{64}', row.get('sha256', '')):
        raise RuntimeError('Codec binding lacks exact SHA256')
    if type(row.get('bytes')) is not int or row['bytes'] < 0:
        raise RuntimeError('Codec binding lacks exact byte length')
    if row['source'].rsplit('/', 1)[-1] == 'traces.zip':
        codec_stored_trace_cap(row)
    path = secure(root, row['source'])
    if path.stat().st_size != row['bytes']:
        raise RuntimeError('Codec bound file length differs before hashing')
    codec_stamp(path, row['sha256'], row['bytes'])
    return path


def codec_read(path):
    if path.stat().st_size > 64 * 1024 * 1024:
        raise RuntimeError('Codec JSON metadata size bound exceeded')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise RuntimeError('Duplicate codec JSON key')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)


def codec_package(root, item):
    exception = item.get('codecException', {})
    binding = exception.get('proof', {})
    if not exception.get('reason') or not isinstance(binding.get('source'), str) or not binding['source'].startswith('evidence/codec/'):
        raise RuntimeError('Codec provenance requires exact reason/proof namespace')
    path = codec_ref(root, binding)
    package = codec_read(path)
    codec_ref(root, binding)
    if (package.get('schema') != 'troop_dds_codec_provenance/1'
            or package.get('kind') != exception['kind'] or package.get('source') != item['source']
            or package.get('sourceSHA256') != item['oldSHA256'] or package.get('role') != item['role']
            or package.get('candidateSHA256') != item['newSHA256']):
        raise RuntimeError('Codec package differs from exact mapped row')
    inputs = package.get('namedInputs', {})
    if not inputs or any(not re.fullmatch('[A-Za-z][A-Za-z0-9_-]*', name) for name in inputs):
        raise RuntimeError('Codec named inputs missing/noncanonical')
    codec_resource_caps(package)
    evidence = [binding['source']]
    for row in inputs.values():
        codec_relative(row.get('source'))
        if row.get('basis') not in ('baseline-art', 'baseline-index', 'source-export', 'proof-evidence'):
            raise RuntimeError('Unknown codec input basis')
        if row['basis'] == 'baseline-index' and row['source'] != 'index.json':
            raise RuntimeError('Codec baseline-index basis is limited to index.json')
        if row['basis'] == 'proof-evidence':
            if not row['source'].startswith('evidence/codec/'):
                raise RuntimeError('Codec input outside proof namespace')
            codec_ref(root, row)
            evidence.append(row['source'])
    # Repeated roles may share one exact artifact; conflicting aliases cannot.
    identities = {}
    for row in [binding, *[r for r in inputs.values() if r['basis'] == 'proof-evidence']]:
        key = row['source'].casefold()
        if key in identities and identities[key] != row:
            raise RuntimeError('Codec evidence alias/case collision')
        identities[key] = row
    return package, set(evidence)


def codec_evidence_files(root, item):
    kind = item.get('codecException', {}).get('kind')
    if kind in ('official-bc7-block-selection', 'owned-bc7-block-repair'):
        return codec_package(root, item)[1]
    return set()


def codec_inputs(stage, baseline, package):
    result = {}
    for name, row in package['namedInputs'].items():
        root = {'baseline-art': baseline / 'art', 'baseline-index': baseline,
                'source-export': stage / 'src', 'proof-evidence': stage}[row['basis']]
        result[name] = codec_ref(root, row)
    return result


def check_codec_dependency_inputs(paths, inputs, package, role, inventory):
    files = inventory.get('files', {})
    correspondence = package.get('dependencyInputs', {}).get(role, {})
    if not files or set(correspondence) != set(files):
        raise RuntimeError('Codec portable dependency correspondence incomplete')
    if 'inventorySHA256' in inventory and inventory['inventorySHA256'] != digest(files):
        raise RuntimeError('Codec producer dependency inventory digest differs')
    for original, name in correspondence.items():
        fingerprint = files[original] if isinstance(files[original], str) else files[original].get('sha256')
        if (name not in paths or inputs[name].get('basis') != 'proof-evidence'
                or inputs[name].get('sha256') != fingerprint):
            raise RuntimeError('Codec portable dependency bytes differ')


def check_codec_binding_inputs(inputs, package, role, original):
    correspondence = package.get('bindingInputs', {}).get(role, {})
    if not original or set(correspondence) != set(original):
        raise RuntimeError('Codec complete actual input correspondence missing')
    for path, name in correspondence.items():
        if name not in inputs or inputs[name].get('ddsSHA256', inputs[name]['sha256']) != original[path]:
            raise RuntimeError('Codec actual bound input identity differs')


def codec_input_item(binding, item):
    width, height = binding.get('ddsWidth', item['width']), binding.get('ddsHeight', item['height'])
    if type(width) is not int or type(height) is not int or width % 4 or height % 4:
        raise RuntimeError('Codec input physical dimensions invalid')
    return {**item, 'width': width, 'height': height, 'payloadBytes': width // 4 * (height // 4) * 16}


def check_codec_archives(paths, inputs, item, package):
    for name, binding in inputs.items():
        dds_item = codec_input_item(binding, item)
        if binding.get('storage') == 'raw':
            with codec_dds_stream(paths[name], binding, dds_item):
                pass
            continue
        if binding.get('storage') != 'zip':
            continue
        if binding.get('archiveReceipt') not in paths or binding.get('archiveWriter') not in inputs:
            raise RuntimeError('Lossless codec archive lacks writer/receipt roles')
        receipt = codec_read(paths[binding['archiveReceipt']])
        writer = inputs[binding['archiveWriter']]
        expected_input = {'sha256': binding['ddsSHA256'], 'bytes': binding['ddsBytes'],
                          'headerSHA256': binding['headerSHA256']}
        output = receipt.get('output', {})
        keys = ('storage', 'sha256', 'bytes', 'ddsSHA256', 'ddsBytes', 'headerSHA256', 'member', 'crc32')
        if (receipt.get('schema') != 'troop_dds_lossless_dds_archive/1' or receipt.get('passed') is not True
                or writer.get('basis') != 'source-export' or writer.get('source') != REL + '/release/build_plan.py'
                or receipt.get('writer') != {'source': writer['source'], 'sha256': writer['sha256']}
                or receipt.get('input') != expected_input
                or receipt.get('dimensions') != {'width': dds_item['width'], 'height': dds_item['height']}
                or any(output.get(k) != binding.get(k) for k in keys)
                or output.get('method') not in ('stored', 'deflated')
                or output.get('compressionLevel') != (9 if output['method'] == 'deflated' else None)
                or receipt.get('sourceInputsBeforeAfterStable') is not True
                or receipt.get('sourceRetained') is not True or receipt.get('extractionPerformed') is not False
                or receipt.get('gameWrites') is not False or not receipt.get('dependenciesBefore')
                or receipt.get('dependenciesBefore') != receipt.get('dependenciesAfter')):
            raise RuntimeError('Lossless codec archive actual writer/receipt differs')
        check_codec_dependency_inputs(paths, inputs, package, binding['archiveReceipt'], receipt['dependenciesBefore'])
        with codec_dds_stream(paths[name], binding, dds_item):
            pass


@contextlib.contextmanager
def codec_dds_stream(path, binding, item):
    """Bound raw/one-member lossless DDS; no extraction or unbounded inflate."""
    size = 148 + item['width'] // 4 * (item['height'] // 4) * 16
    if (item['format'] != 'BC7_UNORM' or binding.get('ddsBytes') != size
            or not 4 <= item['width'] <= 4096 or not 4 <= item['height'] <= 4096):
        raise RuntimeError('Codec DDS dimensions/length differ')
    if not re.fullmatch('[0-9a-f]{64}', binding.get('ddsSHA256', '')) or not re.fullmatch('[0-9a-f]{64}', binding.get('headerSHA256', '')):
        raise RuntimeError('Codec DDS content/header hash missing')
    before = path.stat()
    if before.st_size != binding['bytes'] or sha(path) != binding['sha256']:
        raise RuntimeError('Codec DDS archive/raw binding differs')
    storage = binding.get('storage')
    archive = None
    if storage == 'raw':
        if binding['bytes'] != size or binding['sha256'] != binding['ddsSHA256']:
            raise RuntimeError('Raw codec DDS identity differs')
        stream = path.open('rb')
    elif storage == 'zip':
        if before.st_size > size + 65536 or binding.get('member') != 'payload.dds':
            raise RuntimeError('Codec archive size/member bound differs')
        try:
            archive = zipfile.ZipFile(path)
        except zipfile.BadZipFile as error:
            raise RuntimeError('Malformed codec DDS archive') from error
        members = archive.infolist()
        if len(members) != 1:
            archive.close()
            raise RuntimeError('Codec archive requires exactly one regular member')
        entry = members[0]
        mode = entry.external_attr >> 16
        if (entry.filename != 'payload.dds' or entry.is_dir() or not stat.S_ISREG(mode)
                or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or entry.flag_bits & ~0x800 or entry.file_size != size
                or entry.compress_size > size + 65536 or entry.extra or entry.comment or archive.comment
                or type(binding.get('crc32')) is not int or entry.CRC != binding['crc32']):
            archive.close()
            raise RuntimeError('Codec archive member/type/method/CRC/size invalid')
        stream = archive.open(entry, 'r')
    else:
        raise RuntimeError('Unsupported codec DDS storage')
    class BoundStream:
        def __init__(self):
            self.used = 0
            self.hash = hashlib.sha256()
        def read(self, count):
            if type(count) is not int or count < 0 or count > size - self.used:
                raise RuntimeError('Codec DDS streaming bound exceeded')
            data = stream.read(count)
            if len(data) != count:
                raise RuntimeError('Truncated codec DDS stream')
            self.used += count
            self.hash.update(data)
            return data
    bound = BoundStream()
    try:
        header = bound.read(148)
        class HeaderFile:
            def open(self, _):
                return io.BytesIO(header)
            def stat(self):
                return types.SimpleNamespace(st_size=size)
        check_dds(HeaderFile(), item)
        if hashlib.sha256(header).hexdigest() != binding['headerSHA256']:
            raise RuntimeError('Codec DDS header hash differs')
        yield bound, header
        while bound.used < size:
            bound.read(min(1024 * 1024, size - bound.used))
        if stream.read(1) or bound.hash.hexdigest() != binding['ddsSHA256']:
            raise RuntimeError('Codec DDS overflow/content SHA differs')
    except (zipfile.BadZipFile, EOFError) as error:
        raise RuntimeError('Codec DDS archive stream/CRC invalid') from error
    finally:
        stream.close()
        if archive is not None:
            archive.close()
    after = path.stat()
    if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
            or sha(path) != binding['sha256']):
        raise RuntimeError('Codec DDS input changed during streaming')


def codec_raw_binding(path, item):
    with path.open('rb') as stream:
        header = stream.read(148)
    return {'storage': 'raw', 'sha256': sha(path), 'bytes': path.stat().st_size,
            'ddsSHA256': sha(path), 'ddsBytes': path.stat().st_size,
            'ddsWidth': item['width'], 'ddsHeight': item['height'],
            'headerSHA256': hashlib.sha256(header).hexdigest()}


def check_codec_selection(paths, inputs, selection, target, target_binding, item, require_pass, gates, package):
    proof = codec_read(paths[selection['proof']])
    producer = inputs[selection['producerSource']]
    quality = inputs[selection['frozenQuality']]
    recipe = inputs[selection['recipe']]
    encoder = inputs[selection['encoderPin']]
    recipe_value = codec_read(paths[selection['recipe']])
    encoder_value = codec_read(paths[selection['encoderPin']])
    if (producer.get('basis') != 'source-export' or producer.get('source') != REL + '/conversion/block_select.py'
            or quality.get('basis') != 'source-export' or quality.get('source') != REL + '/conversion/quality.py'
            or encoder.get('basis') != 'source-export' or encoder.get('source') != REL + '/conversion/encoder-pin.json'
            or proof.get('encoderSHA256') != encoder_value.get('sha256')
            or proof.get('selectorSHA256') != producer['sha256'] or proof.get('frozenQualitySHA256') != quality['sha256']
            or proof.get('recipeSHA256') != recipe['sha256'] or proof.get('gateSettings') != gates
            or proof.get('gateSettingsSHA256') != digest(gates)):
        raise RuntimeError('Official selection actual producer/quality/recipe differs')
    if (proof.get('schema') != 'troop_dds_mask_block_selection_proof/1' or item['role'] != 'mask'
            or proof.get('source') != item['source'] or proof.get('sourceSHA256') != item['oldSHA256']
            or proof.get('candidateSHA256') != target_binding['ddsSHA256']
            or proof.get('candidateHeaderSHA256') != target_binding['headerSHA256']
            or proof.get('everySelectedBlockEqualsOfficialSameNativeOffset') is not True
            or proof.get('everyDecodedPixelEqualsSelectedOfficialBlock') is not True
            or proof.get('everyBlockRawAlphaMaxAtMost64') is not True
            or (require_pass and (proof.get('passed') is not True or proof.get('originalFailedFrames') != 0
                                 or proof.get('supplementalFailedFrames') != 0 or proof.get('maskRawAlphaPassed') is not True))):
        raise RuntimeError('Actual official selection proof differs/failed')
    check_codec_dependency_inputs(paths, inputs, package, selection['proof'], proof.get('dependencies', {}))
    check_codec_binding_inputs(inputs, package, selection['proof'], proof.get('inputs', {}))
    candidates = selection.get('candidates', [])
    if (len(candidates) != 6 or len({r['id'] for r in candidates}) != 6
            or len({r['dds'] for r in candidates}) != 6
            or len(proof.get('candidateEncodes', [])) != 6):
        raise RuntimeError('Official selection requires exact six-source ensemble')
    choice_path = paths[selection['choiceMap']]
    count = item['width'] // 4 * (item['height'] // 4)
    choices = choice_path.read_bytes()
    if len(choices) != count or any(v >= 6 for v in choices) or sha(choice_path) != proof.get('chosenNativeIndicesSHA256'):
        raise RuntimeError('Official native choice-map count/indices/hash differ')
    for index, (candidate, actual) in enumerate(zip(candidates, proof['candidateEncodes'])):
        name, control_name = candidate['dds'], candidate['control']
        descriptor = inputs[name]
        control = codec_read(paths[control_name])
        recipe_candidates = recipe_value.get('encodes', [])
        if len(recipe_candidates) != 6 or recipe_candidates[index].get('id') != candidate['id']:
            raise RuntimeError('Official selection recipe candidate order differs')
        original = recipe_candidates[index]
        names = original.get('bindingNames', {})
        control_bindings = control.get('bindings', {})
        roles = {'encoder': encoder_value['sha256'], 'sourceMask': item['oldSHA256'],
                 'sourceColour': recipe_value.get('colourSourceSHA256'),
                 'frozenQuality': quality['sha256'], 'preparedInput': recipe_value.get('preparedFileSHA256')}
        settings = control.get('settings', {})
        required_settings = {'format': 'BC7_UNORM', 'mipLevels': 1, 'forceDx10': True, 'vflip': True,
                             'ignoreSrgb': True, 'separateAlpha': False, 'premultiply': False, 'backend': 'gpu',
                             'adapterIndex': 0, 'compressionBackend': 'gpu', 'alphaModeFromEncoder': 1,
                             'headerNormalized': False, 'uniformBcWeights': False, 'singleProc': True,
                             'blockCompressionFlags': 'x', 'extraBC7Modes': [0, 2]}
        if (candidate['id'] != actual['id'] or descriptor['ddsSHA256'] != actual['sha256']
                or inputs[control_name]['sha256'] != actual['control']['sha256']
                or control.get('schema') != 'troop_dds_mask_codec_control/1'
                or control.get('source') != item['source'] or control.get('sourceSHA256') != item['oldSHA256']
                or control.get('candidateSHA256') != descriptor['ddsSHA256']
                or control.get('format') != 'BC7_UNORM' or control.get('settings') != actual['settings']
                or control.get('gateSettings') != proof.get('gateSettings')
                or control.get('gateSettingsSHA256') != digest(gates)
                or original.get('sha256') != descriptor['ddsSHA256']
                or original.get('control', {}).get('sha256') != inputs[control_name]['sha256']
                or set(names) != set(roles) or any(control_bindings.get(names[k]) != v for k, v in roles.items())
                or any(not re.fullmatch('[0-9a-f]{64}', v or '') for v in roles.values())
                or any(settings.get(k) != v for k, v in required_settings.items())
                or settings.get('alphaWeight') != original.get('alphaWeight')):
            raise RuntimeError('Official selection ensemble/control identity differs')
        with codec_dds_stream(paths[name], descriptor, item) as (official, header), \
                codec_dds_stream(target, target_binding, item) as (selected, selected_header):
            if header != selected_header:
                raise RuntimeError('Official selection header/layout differs')
            for start in range(0, count, 65536):
                length = min(65536, count - start)
                source_bytes, target_bytes = official.read(length * 16), selected.read(length * 16)
                for block in range(length):
                    if choices[start + block] == index and source_bytes[block * 16:block * 16 + 16] != target_bytes[block * 16:block * 16 + 16]:
                        raise RuntimeError('Selected block is not official at same native offset')
        if proof.get('chosenCounts', {}).get(candidate['id']) != choices.count(index):
            raise RuntimeError('Official selection contribution counts differ')
    return proof


def check_codec_replacements(paths, inputs, package, proof, target, target_binding, item):
    base_name, patch_name = package['base'], package['patches']
    base_binding, base = inputs[base_name], paths[base_name]
    records = proof.get('replacements', [])
    offsets = [r.get('nativeByteOffset') for r in records]
    if (not records or any(type(v) is not int for v in offsets) or offsets != sorted(set(offsets))
            or any(v < 148 or (v - 148) % 16 or v + 16 > target_binding['ddsBytes'] for v in offsets)):
        raise RuntimeError('Owned patch native offsets duplicate/out of range')
    patch = paths[patch_name].read_bytes()
    if len(patch) != len(records) * 16:
        raise RuntimeError('Owned patch payload count/length differs')
    by_index = {(r['nativeByteOffset'] - 148) // 16: (r, patch[n * 16:n * 16 + 16]) for n, r in enumerate(records)}
    official_names = {r['dds'] for r in package['selection']['candidates']}
    official_checks = {}
    reconstructed = hashlib.sha256()
    with codec_dds_stream(base, base_binding, item) as (original, header), \
            codec_dds_stream(target, target_binding, item) as (final, final_header):
        if header != final_header:
            raise RuntimeError('Owned repair changed original header')
        reconstructed.update(header)
        count = item['width'] // 4 * (item['height'] // 4)
        for start in range(0, count, 65536):
            length = min(65536, count - start)
            a, b = original.read(length * 16), final.read(length * 16)
            expected = bytearray(a)
            for n in range(length):
                index = start + n
                before, after = a[n * 16:n * 16 + 16], b[n * 16:n * 16 + 16]
                if index not in by_index:
                    if before != after:
                        raise RuntimeError('Owned repair changed unlisted native block')
                    continue
                row, payload = by_index[index]
                if (before == payload or after != payload or hashlib.sha256(before).hexdigest() != row.get('oldPayloadSHA256')
                        or hashlib.sha256(payload).hexdigest() != row.get('payloadSHA256')
                        or row.get('payloadHex') != payload.hex()):
                    raise RuntimeError('Owned changed-set/payload identity differs')
                if row.get('blockTopDown') != {'x': index % (item['width'] // 4),
                                              'y': item['height'] // 4 - 1 - index // (item['width'] // 4)}:
                    raise RuntimeError('Owned native offset/orientation differs')
                if row.get('kind') == 'owned':
                    mode = row.get('mode')
                    if type(mode) is not int or mode not in (4, 5) or payload[0] & ((1 << (mode + 1)) - 1) != 1 << mode:
                        raise RuntimeError('Owned BC7 mode/prefix invalid')
                    if not re.fullmatch('[0-9a-f]{64}', row.get('sourceNativePixelSHA256', '')):
                        raise RuntimeError('Owned patch lacks original pixel identity')
                    if item['role'] == 'mask' and not re.fullmatch('[0-9a-f]{64}', row.get('pairedAlphaNativeSHA256', '')):
                        raise RuntimeError('Owned mask patch lacks paired alpha identity')
                elif row.get('kind') == 'official':
                    name = next((r['dds'] for r in package['selection']['candidates'] if r['id'] == row.get('officialId')), None)
                    if name not in official_names:
                        raise RuntimeError('Official repair contribution lacks ensemble provenance')
                    official_checks.setdefault(name, {})[index] = payload
                else:
                    raise RuntimeError('Unknown owned repair contribution kind')
                expected[n * 16:n * 16 + 16] = payload
            if bytes(expected) != b:
                raise RuntimeError('Owned repair byte replay differs')
            reconstructed.update(expected)
    if reconstructed.hexdigest() != item['newSHA256']:
        raise RuntimeError('Owned final reconstructed SHA differs')
    for name, blocks in official_checks.items():
        with codec_dds_stream(paths[name], inputs[name], item) as (official, header):
            if header != final_header:
                raise RuntimeError('Official repair contribution header differs')
            for start in range(0, count, 65536):
                length = min(65536, count - start)
                data = official.read(length * 16)
                for n in range(length):
                    if start + n in blocks and blocks[start + n] != data[n * 16:n * 16 + 16]:
                        raise RuntimeError('Official repair block not at same native offset')


def check_colour_codec_proof(paths, inputs, package, proof, target, target_binding, item, gates):
    """Actual colour assembler contract; fixed-mask RED is retained explicitly."""
    source, codec = inputs[package['producerSource']], inputs[package['codecSource']]
    roles = package.get('producerInputs', {})
    output = package.get('colour', {})
    frame_proof = proof.get('frameProof', {})
    if (item['role'] != 'colour' or proof.get('schema') != 'troop_dds_colour_repair/1'
            or proof.get('role') != 'colour' or proof.get('baseKind') != 'official_gpu_wholepage'
            or proof.get('source') != item['source'] or proof.get('sourceSHA256') != item['oldSHA256']
            or proof.get('producerSHA256') != source['sha256'] or proof.get('codecSHA256') != codec['sha256']
            or source['source'] != REL + '/conversion/colour_repair.py' or source['basis'] != 'source-export'
            or codec['source'] != REL + '/conversion/block_codec.py' or codec['basis'] != 'source-export'
            or proof.get('originalCodecSHA256') != hashlib.sha256(paths[package['codecSource']].read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            or literal_assignment(paths[package['producerSource']], 'SOURCE') != item['source']
            or proof.get('gateSettingsSHA256') != digest(gates)
            or proof.get('portableInputsSchema') != 'troop_dds_portable_inputs/3'
            or not re.fullmatch('[0-9a-f]{40}', proof.get('sourceCommit', '')) or proof.get('sourceCommit') == '0' * 40
            or proof.get('originalArtBaselineIndexSHA256') != package['baselineIndexSHA256']
            or proof.get('targetSHA256') != item['newSHA256'] or proof.get('headerSHA256') != target_binding['headerSHA256']
            or proof.get('validateOnly') is not False or proof.get('validatedSourceProvenance') is not True
            or proof.get('sourceInputsDependenciesUnchanged') is not True or proof.get('headerUnchanged') is not True
            or proof.get('everyBlockExactReviewedMember') is not True or proof.get('assembledPayloads') != 1
            or proof.get('softwareCompressedPayloadProof') is not True or proof.get('colourFrameMetricProof') is not True
            or any(proof.get(k) is not False for k in ('combinedPairProof', 'fullCorpusProof', 'releaseProof', 'installed'))
            or proof.get('liveAcceptancePending') is not True or proof.get('sourcePixelChanges') != 0 or proof.get('gateChanges') != 0
            or proof.get('encodes') != 0
            or frame_proof.get('colourFailedFrames') != 0 or frame_proof.get('colourFrameMetricProof') is not True
            or frame_proof.get('combinedPairProof') is not False or frame_proof.get('fullPagePillowDecode') is not True
            or frame_proof.get('fullVersusTiledDecodeParityStrips') != (item['height'] + 127) // 128
            or not re.fullmatch('[0-9a-f]{64}', proof.get('expectedTopDownRgbaSHA256', ''))
            or frame_proof.get('topDownRgbaSHA256') != proof.get('expectedTopDownRgbaSHA256')):
        raise RuntimeError('Actual role-aware colour proof is incomplete/failed or claims combined acceptance')
    if set(roles) != set(proof.get('namedInputs', {})) or not roles:
        raise RuntimeError('Colour portable producer roles incomplete')
    for role, name in roles.items():
        row = proof['namedInputs'][role]
        codec_relative(row.get('source'))
        if row.get('container') != 'raw' or inputs[name].get('ddsSHA256', inputs[name]['sha256']) != row.get('sha256'):
            raise RuntimeError('Colour original named input identity differs')
    if (inputs[roles['sourceColour']].get('basis') != 'baseline-art'
            or inputs[roles['sourceColour']].get('source') != item['source']
            or inputs[roles['quality']].get('basis') != 'source-export'
            or inputs[roles['quality']].get('source') != REL + '/conversion/quality.py'
            or inputs[roles['quality']]['sha256'] != proof.get('qualitySHA256')):
        raise RuntimeError('Colour original art/frozen quality binding differs')
    recipe = codec_read(paths[output['recipe']])
    if (recipe.get('schema') != 'troop_dds_colour_repair_recipe/1' or inputs[output['recipe']]['sha256'] != proof.get('recipeSHA256')
            or recipe.get('role') != 'colour' or recipe.get('baseKind') != proof['baseKind']
            or recipe.get('source') != item['source'] or recipe.get('sourceCommit') != proof['sourceCommit']
            or recipe.get('originalArtBaselineIndexSHA256') != package['baselineIndexSHA256']
            or recipe.get('originalCodecSHA256') != proof['originalCodecSHA256']
            or recipe.get('virtualTopDownRgbaSHA256') != proof['expectedTopDownRgbaSHA256']
            or recipe.get('gateSettingsSHA256') != proof['gateSettingsSHA256']
            or recipe.get('dependencyInventorySHA256') != proof.get('dependencyInventorySHA256')
            or recipe.get('sourceBindings') != proof.get('sourceBindings') or recipe.get('namedInputs') != proof['namedInputs']):
        raise RuntimeError('Colour actual recipe/source inventory differs')
    if set(proof.get('sourceBindings', {})) != {'colour_repair.py', 'block_codec.py'}:
        raise RuntimeError('Colour actual executed source set differs')
    for filename, name in (('colour_repair.py', package['producerSource']), ('block_codec.py', package['codecSource'])):
        row = proof['sourceBindings'][filename]
        codec_relative(row.get('source'))
        if row.get('sha256') != inputs[name]['sha256']:
            raise RuntimeError('Colour actual executed source differs')
    before, after = codec_read(paths[output['bindingsBefore']]), codec_read(paths[output['bindingsAfter']])
    if not before or before != after:
        raise RuntimeError('Colour actual source before/end inventory differs')
    check_codec_binding_inputs(inputs, package, package['producerProof'], {p: r['sha256'] for p, r in before.items()})
    dependencies = proof.get('dependencyInventory', {})
    if digest(dependencies) != proof.get('dependencyInventorySHA256'):
        raise RuntimeError('Colour dependency digest differs')
    check_codec_dependency_inputs(paths, inputs, package, package['producerProof'], {'files': dependencies})
    for filename, name in (('bindings-before.json', output['bindingsBefore']), ('bindings-after.json', output['bindingsAfter']),
                           ('selected-block-provenance.json', output['selectedProvenance']),
                           ('changed-native-offsets.json', output['changedOffsets']), ('frame-metrics.jsonl', output['frameReport'])):
        if proof.get('files', {}).get(filename) != inputs[name]['sha256']:
            raise RuntimeError('Colour actual output evidence differs')
    if proof.get('files', {}).get(proof.get('target')) != item['newSHA256']:
        raise RuntimeError('Colour actual output DDS inventory differs')
    full = literal_assignment(paths[package['producerSource']], 'FULL_NAMES')
    tiny = literal_assignment(paths[package['producerSource']], 'TINY_NAMES')
    options = list(full) + list(tiny) + ['owned21-mode5', 'owned21-mode4', 'tail-fit-mode4-selector0', 'tail-fit-mode4-selector1', 'tail-fit-mode5']
    if len(full) != 4 or len(tiny) != 4 or len(set(options)) != len(options):
        raise RuntimeError('Colour actual producer option contract differs')
    grid, special = codec_read(paths[roles['winningGrid']]), codec_read(paths[roles['winningSpecial']])
    bw, bh = item['width'] // 4, item['height'] // 4
    if (grid.get('options') != options or grid.get('width') != bw or grid.get('height') != bh
            or grid.get('blockSize') != 4 or grid.get('sourceTopLeftBlockRows') is not True
            or len(grid.get('choice', [])) != bh or any(len(r) != bw for r in grid['choice'])
            or any(type(c) is not int or not 0 <= c < len(options) for row in grid['choice'] for c in row)
            or inputs[roles['winningGrid']]['sha256'] != proof.get('winningGridSHA256')
            or inputs[roles['winningSpecial']]['sha256'] != proof.get('winningSpecialSHA256')):
        raise RuntimeError('Colour complete native choice grid differs')
    prior = {'owned21-mode5': codec_read(paths[roles['priorMode5']])['blocks'],
             'owned21-mode4': codec_read(paths[roles['priorMode4']])['blocks']}
    if paths[roles['fitCandidates']].stat().st_size > 64 * 1024 * 1024:
        raise RuntimeError('Colour fit metadata size bound exceeded')
    with paths[roles['fitCandidates']].open(encoding='utf-8-sig') as fitted_input:
        fitted = [json.loads(line) for line in fitted_input]
    payloads, actual_provenance = {}, []
    tiny_data = {}
    for kind in tiny:
        name = roles[kind + 'DDS']; descriptor = inputs[name]
        tiny_item = codec_input_item(descriptor, item)
        if (tiny_item['width'], tiny_item['height']) != (32, 32):
            raise RuntimeError('Colour tiny official source layout differs')
        with codec_dds_stream(paths[name], descriptor, tiny_item) as (stream, _):
            tiny_data[kind] = stream.read(descriptor['ddsBytes'] - 148)
    seen = set()
    for row in sorted(special['blocks'], key=lambda r: tuple(r['sourceTopLeft'])):
        left, top = row['sourceTopLeft']; key = (left, top)
        if (key in seen or type(left) is not int or type(top) is not int or left % 4 or top % 4
                or not 0 <= left < item['width'] or not 0 <= top < item['height']):
            raise RuntimeError('Colour special native source alias/coordinates differ')
        seen.add(key); choice = grid['choice'][top // 4][left // 4]
        kind = row['proof']['sourceKind']
        if kind != options[choice]:
            raise RuntimeError('Colour selected source kind differs from native grid')
        index = (bh - 1 - top // 4) * bw + left // 4; offset = 148 + index * 16
        if row.get('originalDDSByteOffset') != offset or row.get('nativeBottomLeft') != [left, item['height'] - top - 4]:
            raise RuntimeError('Colour selected native orientation/offset differs')
        member = row['proof']
        if kind in full:
            actual_provenance.append({'sourceTopLeft': [left, top], 'nativeBottomLeft': row['nativeBottomLeft'],
                'offset': offset, 'sourcePixelsSHA256': row['sourcePixelsSHA256'], 'kind': kind, 'payloadSHA256': None})
            continue  # fullpage membership is checked for every native block below
        if kind in tiny:
            x, y = member['diagnosticTopLeft']
            if type(x) is not int or type(y) is not int or x % 4 or y % 4 or not 0 <= x < 32 or not 0 <= y < 32:
                raise RuntimeError('Colour tiny native source offset differs')
            start = ((7 - y // 4) * 8 + x // 4) * 16
            payload = tiny_data[kind][start:start + 16]
            if member.get('inputSHA256') != inputs[roles[kind + 'DDS']]['ddsSHA256']:
                raise RuntimeError('Colour tiny official DDS membership differs')
        else:
            if kind in prior:
                candidates = next((r['candidates'] for r in prior[kind] if tuple(r['sourceTopLeft']) == key), None)
            else:
                line = member.get('fitCandidateLineIndex')
                candidates = fitted[line]['candidates'] if type(line) is int and 0 <= line < len(fitted) else None
                if candidates is not None and tuple(fitted[line]['original']['sourceTopLeft']) != key:
                    candidates = None
            n = member.get('candidateIndex')
            if candidates is None or type(n) is not int or not 0 <= n < len(candidates):
                raise RuntimeError('Colour owned reviewed source member missing')
            candidate = candidates[n]; payload = bytes.fromhex(candidate['payloadHex'])
            if len(payload) != 16 or member.get('payloadHex') != payload.hex() or member.get('payloadSHA256') != hashlib.sha256(payload).hexdigest():
                raise RuntimeError('Colour owned intact reviewed payload differs')
        payloads[index] = payload
        actual_provenance.append({'sourceTopLeft': [left, top], 'nativeBottomLeft': row['nativeBottomLeft'],
            'offset': offset, 'sourcePixelsSHA256': row['sourcePixelsSHA256'], 'kind': kind,
            'payloadSHA256': hashlib.sha256(payload).hexdigest()})
    counts = dict.fromkeys(options, 0); changes = []
    full_special = {(r['offset'] - 148) // 16: r for r in actual_provenance if r['kind'] in full}
    with contextlib.ExitStack() as opened:
        sources = [opened.enter_context(codec_dds_stream(paths[roles[k + 'DDS']], inputs[roles[k + 'DDS']], item)) for k in full]
        final, header = opened.enter_context(codec_dds_stream(target, target_binding, item))
        if any(h != header for _, h in sources):
            raise RuntimeError('Colour official base/final header differs')
        count = bw * bh
        for start in range(0, count, 65536):
            length = min(65536, count - start)
            blocks = [s.read(length * 16) for s, _ in sources]; final_blocks = final.read(length * 16)
            for n in range(length):
                index = start + n; choice = grid['choice'][bh - 1 - index // bw][index % bw]; kind = options[choice]
                expected = blocks[choice][n * 16:n * 16 + 16] if choice < 4 else payloads.get(index)
                actual = final_blocks[n * 16:n * 16 + 16]
                if expected is None or expected != actual:
                    raise RuntimeError('Colour native block is not its exact reviewed member')
                if index in full_special:
                    full_special[index]['payloadSHA256'] = hashlib.sha256(expected).hexdigest()
                counts[kind] += 1
                if blocks[0][n * 16:n * 16 + 16] != actual:
                    changes.append(148 + index * 16)
    changed = codec_read(paths[output['changedOffsets']])
    declared = codec_read(paths[output['selectedProvenance']])
    if declared != {'role': 'colour', 'blocks': actual_provenance}:
        raise RuntimeError('Colour actual selected-block provenance differs')
    if (changed != {'headerBytes': 148, 'offsets': changes} or proof.get('changedNativeBlocks') != len(changes)
            or proof.get('unchangedNativeBlocks') != bw * bh - len(changes) or proof.get('chosenBlockCounts') != counts):
        raise RuntimeError('Colour exact changed native set/counts differ')
    original_frames = colour_frame_table(paths, inputs, roles, item, proof)
    with paths[output['frameReport']].open(encoding='utf-8-sig') as actual, paths[roles['winningFrames']].open(encoding='utf-8-sig') as winning:
        frames = mask_failed = 0
        for line in actual:
            row = json.loads(line); expected_line = winning.readline()
            if (not expected_line or row != json.loads(expected_line) or any(not f.startswith('mask:') for f in row['failures'])
                    or frames >= len(original_frames) or any(row.get(k) != v for k, v in original_frames[frames].items())
                    or row.get('passed') is not (not bool(row['failures']))):
                raise RuntimeError('Colour complete actual frame replay differs/failed')
            frames += 1; mask_failed += int(bool(row['failures']))
        if winning.readline():
            raise RuntimeError('Colour frame report omitted winning frames')
    if (frames <= 0 or frames != frame_proof.get('frames') or frames != proof.get('selectedOriginalFrames')
            or mask_failed != frame_proof.get('fixedMaskFailedFrames') or mask_failed != frame_proof.get('allGateFailedFrames')):
        raise RuntimeError('Colour full-frame/fixed-mask failure boundary differs')


def colour_frame_table(paths, inputs, roles, item, proof):
    """Bind complete original bank geometry before selecting this page's proof."""
    manifest = codec_read(paths[roles['bankManifest']])
    parent = item['source'].rsplit('/', 1)[0] + '/'
    if (inputs[roles['frames']].get('basis') != 'baseline-art' or inputs[roles['frames']].get('source') != parent + 'frames.tsv'
            or inputs[roles['bankManifest']].get('basis') != 'baseline-art'
            or inputs[roles['bankManifest']].get('source') != parent + 'manifest.json'
            or manifest.get('framesSha256', '').lower() != inputs[roles['frames']]['sha256']
            or manifest.get('frames') != proof.get('completeOriginalBankFrames')
            or manifest.get('frames') != manifest.get('normal', -1) + manifest.get('alternate', -1)):
        raise RuntimeError('Colour complete original manifest/table binding differs')
    sizes = {}
    for page, row in enumerate(manifest.get('pages', [])):
        names = ('sourceColour', 'sourceMask') if page == 0 else ('contextPage' + str(page) + 'Colour', 'contextPage' + str(page) + 'Mask')
        if row.get('name') != 'page' + str(page) + '.png' or row.get('mask') != 'page' + str(page) + '_m.png':
            raise RuntimeError('Colour original bank page naming differs')
        for role, filename, field in zip(names, ('name', 'mask'), ('sha256', 'maskSha256')):
            binding = inputs[roles[role]]
            if (binding.get('basis') != 'baseline-art' or binding.get('source') != parent + row[filename]
                    or binding.get('sha256') != row[field].lower()):
                raise RuntimeError('Colour original bank page identity differs')
        width, height = row.get('width'), row.get('height')
        if type(width) is not int or type(height) is not int or not 0 < width <= 4096 or not 0 < height <= 4096:
            raise RuntimeError('Colour original bank dimensions differ')
        sizes[page] = (width, height)
    if sizes.get(0) != (item['logicalWidth'], item['logicalHeight']):
        raise RuntimeError('Colour selected original bank dimensions differ')
    selected, seen, total = [], set(), 0
    with paths[roles['frames']].open(encoding='utf-8-sig') as stream:
        if stream.readline().rstrip('\r\n') != 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu':
            raise RuntimeError('Colour original frame table header differs')
        for line in stream:
            fields = line.rstrip('\r\n').split('\t')
            if len(fields) != 10:
                raise RuntimeError('Colour original frame table columns differ')
            slot, alternate, page, x, y, width, height = map(int, fields[:7])
            px, py, ppu = map(float, fields[7:])
            if (page not in sizes or slot < 0 or alternate < 0 or (slot, alternate) in seen
                    or x < 0 or y < 0 or width <= 0 or height <= 0
                    or x + width > sizes[page][0] or y + height > sizes[page][1]
                    or not all(map(math.isfinite, (px, py, ppu))) or ppu <= 0):
                raise RuntimeError('Colour original frame identities/bounds differ')
            seen.add((slot, alternate)); total += 1
            if page == 0:
                selected.append(dict(zip(('slot', 'alternate', 'page', 'x', 'y', 'width', 'height'),
                                         (slot, alternate, page, x, y, width, height))))
    if total != proof.get('completeOriginalBankFrames') or len(selected) != proof.get('selectedOriginalFrames'):
        raise RuntimeError('Colour complete original frame coverage differs')
    return selected


def owned_mask_frame_identities(paths, inputs, package, item):
    """Select identities from the captured full original table, never a report."""
    name = package.get('producerInputs', {}).get('frames')
    binding = inputs.get(name, {})
    parent, leaf = item['source'].rsplit('/', 1)
    page_name = re.fullmatch(r'page([0-9]+)_m\.png', leaf)
    if (item['role'] != 'mask' or page_name is None or leaf != 'page' + str(int(page_name[1])) + '_m.png'
            or binding.get('basis') != 'baseline-art' or binding.get('source') != parent + '/frames.tsv'):
        raise RuntimeError('Owned mask proof requires its captured original frame table/page')
    page_number = int(page_name[1])
    selected, seen = [], set()
    with paths[name].open(encoding='utf-8-sig') as stream:
        if stream.readline().rstrip('\r\n') != 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu':
            raise RuntimeError('Owned mask original frame table header differs')
        for line in stream:
            fields = line.rstrip('\r\n').split('\t')
            if len(fields) != 10:
                raise RuntimeError('Owned mask original frame columns differ')
            slot, alternate, page, x, y, width, height = map(int, fields[:7])
            px, py, ppu = map(float, fields[7:])
            if (min(slot, alternate, page, x, y) < 0 or (slot, alternate) in seen
                    or width <= 0 or height <= 0 or x + width > 4096 or y + height > 4096
                    or not all(map(math.isfinite, (px, py, ppu))) or ppu <= 0):
                raise RuntimeError('Owned mask original frame identities/geometry differ')
            seen.add((slot, alternate))
            if page == page_number:
                if x + width > item['logicalWidth'] or y + height > item['logicalHeight']:
                    raise RuntimeError('Owned mask selected original frame exceeds source page')
                selected.append({'slot': slot, 'alternate': alternate, 'page': page})
    if not selected:
        raise RuntimeError('Owned mask original table has no selected page frames')
    return selected


def check_codec_exception(stage, baseline, item, gates):
    exception = item.get('codecException', {})
    kind = exception.get('kind')
    if kind is None or kind == 'uniform-official':
        if item['role'] == 'mask' and item['format'] == 'BC7_UNORM':
            check_mask_exception(stage, item, gates)
        elif exception:
            raise RuntimeError('Unexpected uniform exception on color/white/nonBC7 page')
        return
    if kind not in ('official-bc7-block-selection', 'owned-bc7-block-repair') or item['format'] != 'BC7_UNORM':
        raise RuntimeError('Unknown codec provenance kind/format')
    package, _ = codec_package(stage, item)
    inputs = package['namedInputs']
    paths = codec_inputs(stage, baseline, package)
    check_codec_archives(paths, inputs, item, package)
    before = {name: (sha(path), path.stat().st_size, path.stat().st_mtime_ns) for name, path in paths.items()}
    original = inputs.get('original', {})
    if (original.get('basis') != 'baseline-art' or original.get('source') != item['source']
            or original.get('sha256') != item['oldSHA256']
            or package.get('gateSettings') != gates or package.get('gateSettingsSHA256') != digest(gates)):
        raise RuntimeError('Codec original source/gates differ')
    dimensions = {'logicalWidth': item['logicalWidth'], 'logicalHeight': item['logicalHeight'],
                  'physicalWidth': item['width'], 'physicalHeight': item['height']}
    if package.get('dimensions') != dimensions:
        raise RuntimeError('Codec original layout differs')
    producer = codec_read(paths[package['producerProof']])
    source = inputs[package['producerSource']]
    source_name = ('block_select.py' if kind == 'official-bc7-block-selection' else
                   'colour_repair.py' if item['role'] == 'colour' else 'block_repair.py')
    if source['basis'] != 'source-export' or source['source'] != REL + '/conversion/' + source_name:
        raise RuntimeError('Codec producer must bind actual committed export')
    producer_baseline = (producer.get('baselineIndexSHA256') if kind == 'official-bc7-block-selection' else
                         producer.get('originalArtBaselineIndexSHA256') if item['role'] == 'colour' else
                         producer.get('namedInputs', {}).get('baselineIndex', {}).get('sha256'))
    if (package.get('baselineIndexSHA256') != sha(baseline / 'index.json')
            or producer_baseline != package['baselineIndexSHA256']):
        raise RuntimeError('Codec proof baseline index differs')
    target = secure(stage / 'bundle', item['target'])
    target_binding = codec_raw_binding(target, item)
    if target_binding['ddsSHA256'] != item['newSHA256']:
        raise RuntimeError('Codec exact final DDS differs')
    if kind == 'official-bc7-block-selection':
        if source['sha256'] != producer.get('selectorSHA256') or package['selection']['proof'] != package['producerProof']:
            raise RuntimeError('Official selector executing source differs')
        if producer.get('gateSettings') != gates or producer.get('gateSettingsSHA256') != digest(gates):
            raise RuntimeError('Official selection gate settings differ')
        check_codec_selection(paths, inputs, package['selection'], target, target_binding, item, True, gates, package)
    elif item['role'] == 'colour':
        check_colour_codec_proof(paths, inputs, package, producer, target, target_binding, item, gates)
    else:
        if (producer.get('schema') != 'troop_dds_owned_block_repair_proof/1' or producer.get('passed') is not True
                or producer.get('nativePayloadProof') is not True or producer.get('DIAGNOSTIC_ONLY') is not False
                or producer.get('role') != item['role'] or producer.get('source', {}).get('path') != item['source']
                or producer.get('source', {}).get('sha256') != item['oldSHA256']
                or producer.get('producerSHA256') != source['sha256'] or producer.get('sourceInputsBeforeAfterStable') is not True
                or producer.get('gateSettings') != gates or producer.get('gateSettingsSHA256') != digest(gates)
                or producer.get('candidate', {}).get('sha256') != item['newSHA256']
                or producer.get('candidate', {}).get('headerUnchanged') is not True
                or producer.get('candidate', {}).get('unlistedBlocksUnchanged') is not True
                or producer.get('candidate', {}).get('changedSetExactlyListed') is not True
                or not re.fullmatch('[0-9a-f]{64}', producer.get('candidate', {}).get('decodedPixelSHA256', ''))
                or not producer.get('dependenciesBefore') or producer.get('dependenciesBefore') != producer.get('dependenciesAfter')
                or producer.get('gates', {}).get('originalFailures') != 0
                or producer.get('gates', {}).get('supplementFailures') != 0):
            raise RuntimeError('Actual owned repair proof failed/differs from final source/gates')
        check_codec_dependency_inputs(paths, inputs, package, package['producerProof'], producer['dependenciesBefore'])
        check_codec_binding_inputs(inputs, package, package['producerProof'], producer.get('bindingsBefore', {}))
        codec = inputs[package['codecSource']]
        if (codec['basis'] != 'source-export' or codec['source'] != REL + '/conversion/block_codec.py'
                or producer.get('codec', {}).get('sha256') != codec['sha256']
                or producer.get('codec', {}).get('originalFrozenSHA256')
                   != hashlib.sha256(paths[package['codecSource']].read_bytes().replace(b'\r\n', b'\n')).hexdigest()):
            raise RuntimeError('Owned Python codec export identity differs')
        if (producer.get('codecSHA256') != codec['sha256']
                or producer.get('sourceBindings') != {'block_repair.py': source['sha256'], 'block_codec.py': codec['sha256']}
                or producer.get('inputBindingsUnchanged') is not True
                or not producer.get('bindingsBefore') or producer.get('bindingsBefore') != producer.get('bindingsAfter')
                or producer.get('baseKind') != 'official-selected'
                or literal_assignment(paths[package['producerSource']], 'SOURCE') != item['source']
                or literal_assignment(paths[package['producerSource']], 'SOURCE_SHA') != item['oldSHA256']):
            raise RuntimeError('Owned actual source/before-after/base contract differs')
        if (producer.get('source', {}).get('logicalWidth') != item['logicalWidth']
                or producer.get('source', {}).get('logicalHeight') != item['logicalHeight']
                or producer.get('dimensions') != {'physicalWidth': item['width'], 'physicalHeight': item['height']}
                or not re.fullmatch('[0-9a-f]{64}', producer.get('source', {}).get('pixelSHA256', ''))
                or producer.get('selectorSHA256') != inputs[package['selection']['producerSource']]['sha256']
                or producer.get('frozenQualitySHA256') != inputs[package['selection']['frozenQuality']]['sha256']):
            raise RuntimeError('Owned actual source-pixel/layout/selector identity differs')
        correspondence = package.get('producerInputs', {})
        if set(correspondence) != set(producer.get('namedInputs', {})) or not correspondence:
            raise RuntimeError('Owned portable input correspondence incomplete')
        for role, name in correspondence.items():
            declared = producer['namedInputs'][role]
            codec_relative(declared.get('source'))
            fingerprint = inputs[name].get('ddsSHA256', inputs[name]['sha256'])
            if (declared.get('container') != 'raw' or declared.get('sha256') != fingerprint
                    or fingerprint not in producer['bindingsBefore'].values()):
                raise RuntimeError('Owned actual input/provenance correspondence differs')
        if (producer.get('replacementPayload', {}).get('sha256') != inputs[package['patches']]['sha256']
                or producer.get('replacementPayload', {}).get('length') != inputs[package['patches']]['bytes']
                or producer.get('frameReport', {}).get('sha256') != inputs[package['frameReport']]['sha256']
                or producer.get('recipeSHA256') != inputs[package['producerRecipe']]['sha256']):
            raise RuntimeError('Owned raw proof/patch/recipe files differ')
        original_frames = owned_mask_frame_identities(paths, inputs, package, item)
        frame_count = 0
        with paths[package['frameReport']].open(encoding='utf-8-sig') as stream:
            for line in stream:
                frame = json.loads(line)
                if frame.get('passed') is not True or frame.get('supplementalFailures') != []:
                    raise RuntimeError('Owned actual frame proof has failed/missing gates')
                if (frame_count >= len(original_frames)
                        or any(type(frame.get(key)) is not int or frame[key] != value for key, value in original_frames[frame_count].items())):
                    raise RuntimeError('Owned mask frame proof identities/order differ from original table')
                frame_count += 1
        if (type(producer['gates'].get('frameCount')) is not int or frame_count != len(original_frames)
                or frame_count != producer['gates']['frameCount']):
            raise RuntimeError('Owned complete page frame count differs')
        if item['role'] == 'mask':
            paired = inputs.get('pairedOriginal', {})
            if (paired.get('basis') != 'baseline-art' or paired.get('sha256') != producer.get('pairedColour', {}).get('sha256')
                    or paired.get('source') != item['source'].replace('_m.png', '.png')
                    or producer['gates'].get('maskRawAlphaPassed') is not True):
                raise RuntimeError('Owned mask pair/raw alpha differs')
            paired_candidate = inputs[package['pairedCandidate']]
            paired_target = secure(stage / 'bundle', paired['source'][:-4] + '.dds')
            if paired_candidate.get('ddsSHA256') != sha(paired_target):
                raise RuntimeError('Owned proof uses stale final paired color DDS')
        base = inputs[package['base']]
        if producer.get('base', {}).get('sha256') != base['ddsSHA256']:
            raise RuntimeError('Owned repair base differs')
        if (producer['base'].get('proofSHA256') != inputs[package['selection']['proof']]['sha256']
                or producer['base'].get('headerSHA256') != base['headerSHA256']):
            raise RuntimeError('Owned base proof/header identity differs')
        check_codec_selection(paths, inputs, package['selection'], paths[package['base']], base, item, False, gates, package)
        check_codec_replacements(paths, inputs, package, producer, target, target_binding, item)
    if before != {name: (sha(path), path.stat().st_size, path.stat().st_mtime_ns) for name, path in paths.items()}:
        raise RuntimeError('Codec bound input changed during guard')
    if codec_package(stage, item)[0] != package or codec_inputs(stage, baseline, package) != paths:
        raise RuntimeError('Codec package/input bindings changed during guard')


def required_source_paths(repo, commit, owning_source=False):
    files = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only',
                                     commit, '--', REL], text=True, encoding='utf-8').splitlines()
    required = {p for p in files if p.endswith(SUFFIXES) and
                not any(part in ('bin', 'obj', '__pycache__') for part in Path(p).parts)} | set(EXTRA)
    if not {REL + '/release/capture.py', REL + '/release/transaction.py', REL + '/release/build_plan.py'}.issubset(required):
        raise RuntimeError('Committed release sources incomplete')
    coverage = subprocess.check_output(['git', '-C', str(repo), 'ls-tree', '-r', '--name-only',
                                        commit, '--', 'tools/art_coverage'], text=True, encoding='utf-8').splitlines()
    original_manifest = subprocess.check_output(['git', '-C', str(repo), 'show', commit + ':' + COVERAGE_MANIFEST])
    if (hashlib.sha256(original_manifest.replace(b'\r\n', b'\n')).hexdigest() != COVERAGE_MANIFEST_SHA
            or not {'tools/art_coverage/coverage_gate.py', 'tools/art_coverage/registry.json'}.issubset(coverage)
            or REL + '/release/dds_coverage.py' not in required):
        raise RuntimeError('Exact retained-art transport contract and complete coverage sources required')
    if owning_source:
        recipe = source_build_json_bytes(subprocess.check_output(['git', '-C', str(repo), 'show', commit + ':' + SOURCE_BUILD_RECIPE]))
        required |= loader_source_paths('owning-source', recipe)
    return required | set(coverage)


def check_source(repo, stage, plan):
    frozen = stage / 'src'
    owning = loader_build_kind(plan) == 'owning-source'
    required = required_source_paths(repo, plan['sourceCommit'], owning)
    binary_sources = set(source_build_bound_receipt(frozen, {'source': SOURCE_BUILD_RECIPE,
        'sha256': plan['sourceBindings'][SOURCE_BUILD_RECIPE]['exportSHA256']}).get('binarySources', [])) if owning else set()
    if not binary_sources.issubset(required):
        raise RuntimeError('Binary compiler resource source outside committed union')
    if set(plan['sourceBindings']) != required:
        raise RuntimeError('Complete child/tool source inventory differs')
    dirty_tools = subprocess.check_output(['git', '-C', str(repo), 'status', '--porcelain', '--', *EXTRA, 'tools/art_coverage'],
                                         text=True, encoding='utf-8')
    if dirty_tools.strip():
        raise RuntimeError('Shared executing tools must be committed and clean')
    for relative in sorted(required):
        blob = subprocess.check_output(['git', '-C', str(repo), 'show', plan['sourceCommit'] + ':' + relative])
        exported = secure(frozen, relative).read_bytes()
        binding = {'blobSHA256': hashlib.sha256(blob).hexdigest(), 'exportSHA256': hashlib.sha256(exported).hexdigest()}
        equal = blob == exported if relative in binary_sources else blob.replace(b'\r\n', b'\n') == exported.replace(b'\r\n', b'\n')
        if (not equal or (relative not in binary_sources and b'\0' in blob) or plan['sourceBindings'][relative] != binding):
            raise RuntimeError('Committed/export source differs: ' + relative)
        if (relative in EXTRA or relative.startswith('tools/art_coverage/')) and (repo / relative).read_bytes().replace(b'\r\n', b'\n') != exported.replace(b'\r\n', b'\n'):
            raise RuntimeError('Executing shared tool differs from reviewed export')
    if sha(__file__) != sha(frozen / REL / 'release/transaction.py'):
        raise RuntimeError('Execute the committed exported transaction guard')


def check_review(review, source_commit, plan_sha, operations_sha):
    text = review.read_text(encoding='utf-8')
    for label, expected in (('Result', '**PASS**'), ('Source commit', '`' + source_commit + '`'),
                            ('Plan SHA-256', '`' + plan_sha + '`'), ('Operations SHA-256', '`' + operations_sha + '`')):
        values = re.findall(r'^\s*' + re.escape(label) + r':\s*(.*?)\s*$', text, re.M | re.I)
        if len(values) != 1 or values[0].lower() != expected.lower():
            raise RuntimeError('Independent review must bind exact ' + label)


def check_owned(game, rows, after=False, mixed=False):
    for row in rows:
        current = file_hash(game, row['target'])
        permitted = (row['before'], row['after']) if mixed else (row['after'] if after else row['before'],)
        if current not in permitted:
            raise RuntimeError('Unexpected owned target bytes: ' + row['target'])


def check_rollback_state(game, baseline, protected, stack, rows):
    """Permit only this receipt's exact before/after bytes, including a resume."""
    check_owned(game, rows, mixed=True)
    expected = dict(protected)
    substitutes = {}
    for row in rows:
        current = file_hash(game, row['target'])
        if current is None:
            expected.pop(row['target'], None)
        else:
            expected[row['target']] = current
        if Path(row['target']).suffix == '.dll':
            substitutes[row['target']] = current
    check_stack(game, baseline, stack, substitutes)
    if inventory(game) != expected:
        raise RuntimeError('Rollback protected/full inventory differs')


def ensure_space(path, required_bytes, phase, reserve_bytes=RESERVE_BYTES):
    free = shutil.disk_usage(path).free
    if free < required_bytes + reserve_bytes:
        raise RuntimeError('Insufficient space for ' + phase + ': required=' + str(required_bytes)
                           + ', reserve=' + str(reserve_bytes) + ', free=' + str(free))
    return {'requiredBytes': required_bytes, 'reserveBytes': reserve_bytes, 'freeBytes': free}


def install_disk_projection(game, stage, rows):
    before = sum(secure(game, r['target']).stat().st_size for r in rows if r['before'] is not None)
    after = sum(secure(stage / 'bundle', r['source']).stat().st_size for r in rows if r['after'] is not None)
    # Original backups remain; additions/staging occupy at most the complete
    # after set. Rollback preserves replacements and stages one original at a
    # time, so allow their retained after set plus the largest original.
    replaced = [r for r in rows if r['kind'] == 'replace']
    rollback = sum(secure(stage / 'bundle', r['source']).stat().st_size for r in replaced)
    rollback += max((secure(game, r['target']).stat().st_size for r in replaced), default=0)
    result = ensure_space(game, before + after + rollback, 'backup, install and retained rollback')
    result.update(beforeBytes=before, afterBytes=after, rollbackScratchBytes=rollback)
    return result


def prepare_backup(game, backup, rows, guard):
    guard.game_closed()
    guard.no_other_installer()
    backup.mkdir(parents=True, exist_ok=False)
    for row in rows:
        if row['before'] is None:
            continue
        guard.game_closed()
        guard.no_other_installer()
        target = secure(game, row['target'])
        if file_hash(game, row['target']) != row['before']:
            raise RuntimeError('Backup source changed before copy')
        ensure_space(game, target.stat().st_size, 'original backup copy')
        dest = secure(backup / 'before', row['target'])
        dest.parent.mkdir(parents=True, exist_ok=True)
        with target.open('rb') as src, dest.open('xb') as out:
            shutil.copyfileobj(src, out, length=1024 * 1024)
        if sha(dest) != row['before'] or sha(target) != row['before']:
            raise RuntimeError('Exact backup failed/source changed')


def install_files(game, stage, backup, rows, guard, boundary=None):
    # Candidate copies are staged outside scanning, so failed/partial copies do
    # not create unknown bytes in a live plugin directory.
    for row in rows:
        guard.game_closed()
        guard.no_other_installer()
        if file_hash(game, row['target']) != row['before']:
            raise RuntimeError('Target changed immediately before operation')
        target = secure(game, row['target'])
        if row['kind'] == 'archive':
            dest = secure(backup / 'withdrawn', row['target'])
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                raise RuntimeError('Unexpected withdrawn destination')
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) != row['before']:
                raise RuntimeError('PNG changed before archive move')
            os.rename(target, dest)
            if sha(dest) != row['before']:
                raise RuntimeError('Withdrawn PNG hash differs')
        else:
            source = secure(stage / 'bundle', row['source'])
            ensure_space(game, source.stat().st_size, 'independent candidate copy')
            temp = secure(backup / 'staged', row['target'])
            temp.parent.mkdir(parents=True, exist_ok=True)
            with source.open('rb') as src, temp.open('xb') as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(temp) != row['after'] or sha(source) != row['after']:
                raise RuntimeError('Candidate changed during staging')
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) != row['before']:
                raise RuntimeError('Target changed before atomic replacement')
            target.parent.mkdir(parents=True, exist_ok=True)
            if row['kind'] == 'add':
                # Windows rename refuses existing destinations. Promotion is
                # Windows-only; never use replace for a supposedly absent add.
                if os.name != 'nt':
                    raise RuntimeError('DDS addition needs Windows exclusive rename semantics')
                os.rename(temp, target)
            else:
                os.replace(temp, target)
            if sha(target) != row['after']:
                raise RuntimeError('Installed candidate hash differs')
        if boundary:
            boundary(row)


def restore_files(game, backup, rows, guard, boundary=None):
    guard.game_closed()
    guard.no_other_installer()
    check_owned(game, rows, mixed=True)
    # Verify the whole original set before restoring any one file.
    for row in rows:
        if row['before'] is not None and file_hash(backup / 'before', row['target']) != row['before']:
            raise RuntimeError('Rollback backup differs')
        if row['kind'] == 'archive' and file_hash(game, row['target']) is None:
            if file_hash(backup / 'withdrawn', row['target']) != row['before']:
                raise RuntimeError('Withdrawn PNG differs; no unexplained recreation')
    attempt = backup / ('recovery-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
    attempt.mkdir(exist_ok=False)
    restored = []
    for row in reversed(rows):
        target = secure(game, row['target'])
        current = file_hash(game, row['target'])
        if current == row['before']:
            continue
        if current != row['after']:
            raise RuntimeError('Target changed during restoration')
        guard.game_closed()
        guard.no_other_installer()
        if row['kind'] == 'archive':
            original = secure(backup / 'withdrawn', row['target'])
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) is not None or sha(original) != row['before']:
                raise RuntimeError('Archive/current target changed during restoration')
            if os.name != 'nt':
                raise RuntimeError('Restoration needs Windows exclusive rename semantics')
            os.rename(original, target)
            if sha(target) != row['before']:
                raise RuntimeError('Restored original PNG hash differs')
            restored.append(row['target'])
            if boundary:
                boundary(row)
            continue
        temp = None
        if row['before'] is not None:
            temp = secure(attempt / 'staged', row['target'])
            temp.parent.mkdir(parents=True, exist_ok=True)
            ensure_space(game, secure(backup / 'before', row['target']).stat().st_size,
                         'original restoration staging')
            with secure(backup / 'before', row['target']).open('rb') as src, temp.open('xb') as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(temp) != row['before']:
                raise RuntimeError('Restoration staging hash differs')
        if current is not None:
            kept = secure(attempt / 'failed-candidates', row['target'])
            kept.parent.mkdir(parents=True, exist_ok=True)
            if kept.exists():
                raise RuntimeError('Unexpected failed candidate destination')
            if row['kind'] == 'add':
                guard.game_closed()
                guard.no_other_installer()
                if file_hash(game, row['target']) != row['after']:
                    raise RuntimeError('Addition changed before rollback move; no overwrite')
                os.rename(target, kept)
            else:
                # Preserve a replacement before atomically restoring the prior
                # bytes; a failed backup/staging copy never removes the live DLL.
                ensure_space(game, target.stat().st_size, 'retained failed replacement')
                with target.open('rb') as src, kept.open('xb') as out:
                    shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(kept) != row['after']:
                raise RuntimeError('Retained candidate hash differs')
        if row['before'] is not None:
            guard.game_closed()
            guard.no_other_installer()
            if file_hash(game, row['target']) != row['after']:
                raise RuntimeError('Replacement changed before restoration; no overwrite')
            os.replace(temp, target)
            if sha(target) != row['before']:
                raise RuntimeError('Restored target hash differs')
        restored.append(row['target'])
        if boundary:
            boundary(row)
    check_owned(game, rows)
    return restored


def run(command, log):
    p = subprocess.run(list(map(str, command)), capture_output=True, text=True, encoding='utf-8', errors='replace')
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(p.stdout + p.stderr, encoding='utf-8')
    if p.returncode:
        raise RuntimeError('Gate failed: ' + log.name + '\n' + p.stdout[-1600:] + p.stderr[-1600:])
    return p


def candidate_environment(stage, rows):
    """Reuse only an exact, verified DLL environment; never refresh it silently."""
    env = secure(stage, 'candidate-env')
    expected = {}
    for row in rows:
        if Path(row['target']).suffix == '.dll':
            name = Path(row['target']).name
            if name.casefold() in {n.casefold() for n in expected}:
                raise RuntimeError('Candidate assembly filename collision')
            expected[name] = row
    if not env.exists():
        ensure_space(stage, sum(secure(stage / 'bundle', r['source']).stat().st_size
                               for r in expected.values()), 'candidate ABI environment')
        env.mkdir(exist_ok=False)
        for name, row in expected.items():
            source = secure(stage / 'bundle', row['source'])
            dest = secure(env, name)
            with source.open('rb') as src, dest.open('xb') as out:
                shutil.copyfileobj(src, out, length=1024 * 1024)
            if sha(dest) != row['after'] or sha(source) != row['after']:
                raise RuntimeError('Candidate ABI environment copy changed')
    actual = set()
    for p in env.rglob('*'):
        relative = p.relative_to(env).as_posix()
        secure(env, relative)
        if p.is_file():
            actual.add(relative)
    if actual != set(expected):
        raise RuntimeError('Candidate ABI environment has undeclared/missing files')
    for name, row in expected.items():
        if file_hash(env, name) != row['after']:
            raise RuntimeError('Existing candidate ABI environment differs; no refresh')
    return env


def _load_coverage_factory(stage, plan):
    path = secure(stage / 'src', REL + '/release/dds_coverage.py')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != plan['sourceBindings'][REL + '/release/dds_coverage.py']['exportSHA256']:
        raise RuntimeError('Exported coverage factory binding changed before execution')
    module = types.ModuleType('dds_coverage'); module.__file__ = str(path)
    sys.modules['dds_coverage'] = module
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def _main():
    global _coverage_context
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('verify', 'install', 'rollback'))
    ap.add_argument('--repo', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--plan', required=True)
    ap.add_argument('--baseline', required=True)
    ap.add_argument('--installation-stack-baseline')
    ap.add_argument('--installation-stack-hash')
    ap.add_argument('--review', required=True)
    ap.add_argument('--receipt')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    repo, game, baseline = map(canonical_absolute, (a.repo, a.game, a.baseline))
    planfile, review = map(canonical_absolute, (a.plan, a.review))
    stage, plan = planfile.parent, read(planfile)
    if stage.is_relative_to(game) or baseline.is_relative_to(game) or os.name != 'nt':
        raise RuntimeError('Windows promotion with staging/baseline outside game is required')
    if (a.installation_stack_baseline is None) != (a.installation_stack_hash is None):
        raise RuntimeError('Installation stack root/hash flags must be supplied together')
    if canonical_absolute(read(baseline / 'index.json')['game']) != game:
        raise RuntimeError('Transaction game differs from captured canonical installation')
    plan_sha, review_sha = sha(planfile), sha(review)
    check_review(review, plan['sourceCommit'], plan_sha, plan['operationsSHA256'])
    check_source(repo, stage, plan)
    if a.mode == 'rollback':
        protected, stack = check_assets(stage, plan, baseline)
    else:
        factory = _load_coverage_factory(stage, plan)
        _coverage_context = factory.create(repo, stage, planfile, baseline, review)
        protected, stack = _coverage_context.protected, _coverage_context.stack
    install_baseline, protected, stack = installation_context(stage, plan, baseline,
        a.installation_stack_baseline, a.installation_stack_hash)
    if install_baseline.is_relative_to(game):
        raise RuntimeError('Installation stack capture must remain outside the game')
    sys.path.insert(0, str(repo / 'tools/abi'))
    sys.path.insert(0, str(repo / 'tools/game_install'))
    import install_abi_migration as guard
    import install_lock as lock
    guard.game_closed()
    guard.no_other_installer()
    rows = plan['operations']
    owned = {r['target'] for r in rows}
    after_inventory = {k: v for k, v in protected.items() if k not in owned}
    after_inventory.update({r['target']: r['after'] for r in rows if r['after'] is not None})
    substitutes = {r['target']: r['after'] for r in rows if Path(r['target']).suffix == '.dll'}
    backup, backup_started, began = None, False, False
    attempt = None
    coverage_candidate = coverage_locked = coverage_installed = None
    if a.mode != 'rollback':
        candidate_dir = secure(stage, 'gates/coverage-candidate-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        candidate_dir.mkdir(parents=True, exist_ok=False)
        coverage_candidate = _coverage_context.check(game, 'candidate', candidate_dir)
    token = lock.acquire(str(game), 'Sol troop DDS 20261012', 'Exact reviewed DDS/metadata/loaders/PNG archives; preserve unrelated files')
    if not token:
        raise RuntimeError('Shared install lock held; no writes')
    try:
        attempt = secure(stage, 'gates/' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        attempt.mkdir(parents=True, exist_ok=False)
        guard.game_closed()
        guard.no_other_installer()
        check_source(repo, stage, plan)
        if installation_context(stage, plan, baseline, a.installation_stack_baseline,
                                a.installation_stack_hash) != (install_baseline, protected, stack):
            raise RuntimeError('Installation stack context changed under lock')
        currency_path = attempt / 'currency-promote.json'
        run(['pwsh', '-NoProfile', '-File', stage / 'src' / 'tools/dependencies/check_script_extender.ps1', '-GamePath', game,
             '-OutputPath', currency_path], attempt / 'currency-promote.log')
        currency = read(currency_path)
        if currency.get('current') is not True or currency.get('passed') is not True or currency['installedSha256'].lower() != stack['BepInEx/plugins/000shcdese/SHCDESE.dll']:
            raise RuntimeError('Fresh official SE gate/current build hash failed')
        abi_project = stage / 'src/tools/abi/AbiCheck/AbiCheck.csproj'
        ensure_space(stage, 0, 'ABI build scratch reserve')
        run(['dotnet', 'build', abi_project, '-c', 'Release', '-nologo', '-v', 'q'], attempt / 'abi-build.log')
        abi_dll = abi_project.parent / 'bin/Release/net9.0/AbiCheck.dll'

        def abi(name, candidate=False):
            guard.game_closed()
            guard.no_other_installer()
            command = ['dotnet', abi_dll, '--game', game, '--native', '--quiet', '--json', attempt / (name + '.json')]
            if candidate:
                command += ['--env', candidate_environment(stage, rows)]
            p = run(command, attempt / (name + '.log'))
            line = next((s for s in p.stdout.splitlines() if s.startswith('PASS:')), None)
            if line is None:
                raise RuntimeError('Missing whole-install native ABI PASS')
            return line

        if a.mode == 'rollback':
            if not a.receipt:
                raise RuntimeError('Rollback requires exact installation receipt')
            receipt = read(canonical_absolute(a.receipt))
            if (receipt['schema'] != 'troop_dds_install_receipt/1' or receipt['planSHA256'] != plan_sha
                    or receipt['operations'] != rows or canonical_absolute(receipt['game']) != game
                    or receipt.get('sourceCommit') != plan['sourceCommit']
                    or receipt.get('baselineIndexSHA256') != plan['baselineIndexSHA256']
                    or receipt.get('installationStackBaseline') != plan.get('installationStackBaseline')
                    or receipt.get('reviewSHA256') != review_sha
                    or receipt.get('state') not in ('BACKED_UP', 'INSTALLED')):
                raise RuntimeError('Unexpected rollback receipt')
            if not re.fullmatch(r'BepInEx/plugins_archive/troop-dds-\d{8}-\d{6}-\d{6}', receipt['backup']):
                raise RuntimeError('Rollback backup is outside this transaction namespace')
            backup = secure(game, receipt['backup'])
            if not backup.is_relative_to(game / 'BepInEx/plugins_archive'):
                raise RuntimeError('Rollback backup outside archive')
            check_rollback_state(game, install_baseline, protected, stack, rows)
            for r in rows:
                if r['before'] is not None and file_hash(backup / 'before', r['target']) != r['before']:
                    raise RuntimeError('Rollback original backup differs')
                if (r['kind'] == 'archive' and file_hash(game, r['target']) is None
                        and file_hash(backup / 'withdrawn', r['target']) != r['before']):
                    raise RuntimeError('Rollback withdrawn original differs')
            if a.dry_run:
                print('ROLLBACK DRY RUN PASS: exact owned set, backups and complete protected stack')
                return
            began = True
            restored = restore_files(game, backup, rows, guard)
            final_abi = abi('rollback-abi-after')
            if installation_context(stage, plan, baseline, a.installation_stack_baseline,
                                    a.installation_stack_hash) != (install_baseline, protected, stack):
                raise RuntimeError('Installation stack context changed during rollback')
            check_stack(game, install_baseline, stack)
            if inventory(game) != protected:
                raise RuntimeError('Rollback full protected inventory differs')
            note = {'schema': 'troop_dds_rollback_receipt/1', 'planSHA256': plan_sha,
                    'baselineIndexSHA256': plan['baselineIndexSHA256'],
                    'installationStackBaseline': plan.get('installationStackBaseline'),
                    'restored': restored, 'abi': final_abi, 'gateDirectory': str(attempt), 'gameStartedOrControlled': False}
            write(attempt / 'rollback-receipt.json', note)
            lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'rollback',
                'summary': 'Exact DDS additions archived; previous PNG/manifests/loaders restored', 'receipt': str(attempt / 'rollback-receipt.json'), 'abicheck': final_abi})
            print('ROLLBACK PASS:', final_abi)
            return
        if inventory(game) != protected:
            raise RuntimeError('Full plugin/config baseline churn; replan, do not refresh implicitly')
        check_stack(game, install_baseline, stack)
        check_owned(game, rows)
        before_abi, candidate_abi = abi('abi-before'), abi('abi-candidate', candidate=True)
        if sha(planfile) != plan_sha or sha(review) != review_sha:
            raise RuntimeError('Plan/review changed')
        _coverage_context.revalidate()
        check_source(repo, stage, plan)
        coverage_locked = _coverage_context.check(game, 'under-lock', attempt)
        if installation_context(stage, plan, baseline, a.installation_stack_baseline,
                                a.installation_stack_hash) != (install_baseline, protected, stack):
            raise RuntimeError('Installation stack context changed during gated planning')
        check_stack(game, install_baseline, stack)
        if inventory(game) != protected:
            raise RuntimeError('Full baseline changed during gated planning')
        if a.mode == 'verify' or a.dry_run:
            print('DRY RUN PASS: exact DDS adds/PNG archives/metadata/loaders;', candidate_abi)
            return
        if not a.receipt:
            raise RuntimeError('Install requires fresh receipt path')
        receipt_path = canonical_absolute(a.receipt)
        if receipt_path.exists() or receipt_path.is_relative_to(game):
            raise RuntimeError('Use fresh receipt outside game')
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
        backup = secure(game, 'BepInEx/plugins_archive/troop-dds-' + stamp)
        guard.game_closed()
        guard.no_other_installer()
        disk = install_disk_projection(game, stage, rows)
        backup_started = True
        prepare_backup(game, backup, rows, guard)
        check_owned(game, rows)
        if inventory(game) != protected:
            raise RuntimeError('Baseline changed while preparing backup')
        intent = {'schema': 'troop_dds_install_receipt/1', 'state': 'BACKED_UP',
                  'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha, 'reviewSHA256': review_sha,
                  'baselineIndexSHA256': plan['baselineIndexSHA256'], 'game': str(game),
                  'installationStackBaseline': plan.get('installationStackBaseline'),
                  'backup': backup.relative_to(game).as_posix(), 'operations': rows,
                  'beforeABI': before_abi, 'candidateABI': candidate_abi,
                  'artCoverage': _coverage_context.summary(coverage_candidate, coverage_locked),
                  'gameStartedOrControlled': False, 'liveAcceptance': 'pending author startup/artwork/gameplay verdict'}
        write(receipt_path, intent)
        write(backup / 'receipt.json', intent)
        intent_sha = sha(receipt_path)
        began = True
        lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'write-begin',
            'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha, 'ownedOperations': len(rows)})
        install_files(game, stage, backup, rows, guard)
        check_owned(game, rows, after=True)
        final_abi = abi('abi-after')
        if installation_context(stage, plan, baseline, a.installation_stack_baseline,
                                a.installation_stack_hash) != (install_baseline, protected, stack):
            raise RuntimeError('Installation stack context changed during installation')
        check_stack(game, install_baseline, stack, substitutes)
        check_source(repo, stage, plan)
        if sha(planfile) != plan_sha or sha(review) != review_sha:
            raise RuntimeError('Exact reviewed plan changed during live writes')
        if inventory(game) != after_inventory:
            raise RuntimeError('Unrelated plugin/config changed; no broad recovery')
        for r in rows:
            if r['before'] is not None and file_hash(backup / 'before', r['target']) != r['before']:
                raise RuntimeError('Final rollback backup changed')
        if sha(receipt_path) != intent_sha or sha(backup / 'receipt.json') != intent_sha:
            raise RuntimeError('Owned rollback intent receipt changed; no overwrite')
        coverage_installed = _coverage_context.check(game, 'installed', attempt, expect=coverage_locked)
        coverage_summary = _coverage_context.summary(coverage_candidate, coverage_locked, coverage_installed)
        _coverage_context.close()
        _coverage_context = None
        receipt = {'schema': 'troop_dds_install_receipt/1', 'state': 'INSTALLED',
                   'installedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                   'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha, 'reviewSHA256': review_sha,
                   'baselineIndexSHA256': plan['baselineIndexSHA256'], 'game': str(game),
                   'installationStackBaseline': plan.get('installationStackBaseline'),
                   'backup': backup.relative_to(game).as_posix(), 'operations': rows,
                   'protectedFiles': len(protected) - sum(r['before'] is not None for r in rows),
                   'executableFiles': len(stack), 'dependencyCurrency': currency,
                   'diskBudget': disk, 'gateDirectory': str(attempt),
                   'beforeABI': before_abi, 'candidateABI': candidate_abi, 'afterABI': final_abi,
                   'artCoverage': coverage_summary, 'coverageReadHandlesClosed': True,
                   'gameStartedOrControlled': False, 'liveAcceptance': 'pending author startup/artwork/gameplay verdict'}
        write(receipt_path, receipt)
        write(backup / 'receipt.json', receipt)
        lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'verified',
            'summary': 'Exact DDS/metadata/loaders installed; PNG sources archived; whole native ABI and preserved complete stack PASS',
            'receipt': str(receipt_path), 'abicheck': final_abi})
        print('INSTALLED;', final_abi)
    except BaseException as error:
        if began or backup_started:
            note = {'schema': 'troop_dds_install_failure/1', 'error': str(error),
                    'sourceCommit': plan['sourceCommit'], 'planSHA256': plan_sha,
                    'baselineIndexSHA256': plan['baselineIndexSHA256'],
                    'installationStackBaseline': plan.get('installationStackBaseline'),
                    'backup': backup.relative_to(game).as_posix(), 'operations': rows,
                    'mode': a.mode, 'liveWriteStarted': began, 'gateDirectory': str(attempt)}
            try:
                if began and a.mode != 'rollback':
                    note['restored'] = restore_files(game, backup, rows, guard)
                else:
                    # Backup-only failures must leave the original active set.
                    # A failed explicit rollback is measured and reported as-is;
                    # no unknown target or foreign change is overwritten.
                    check_owned(game, rows, mixed=(a.mode == 'rollback'))
            except BaseException as recovery_error:
                note['recoveryError'] = str(recovery_error)
            # Run the whole native checker after every attempted live write,
            # even when narrow recovery itself refused an unexpected state.
            try:
                note['abi'] = abi('abi-restored')
                if installation_context(stage, plan, baseline, a.installation_stack_baseline,
                                        a.installation_stack_hash) != (install_baseline, protected, stack):
                    raise RuntimeError('Installation stack context changed during restoration')
                check_owned(game, rows)
                check_stack(game, install_baseline, stack)
                if inventory(game) != protected:
                    raise RuntimeError('Protected full inventory differs after restoration')
                note['state'] = 'FAILED; exact baseline verified restored'
            except BaseException as verification_error:
                note['recoveryError'] = (note.get('recoveryError', '') + '\n' + str(verification_error)).strip()
            if note.get('recoveryError'):
                note['state'] = 'FAILED; recovery incomplete'
            write(attempt / 'promotion-failure.json', note)
            lock.journal(str(game), {'session': 'Sol troop DDS 20261012', 'action': 'failure',
                'summary': note['state'], 'receipt': str(attempt / 'promotion-failure.json'), 'abicheck': note.get('abi')})
            if note.get('recoveryError'):
                raise RuntimeError(str(error) + '\nRecovery: ' + note['recoveryError']) from error
        raise
    finally:
        if not lock.release(str(game), token):
            raise RuntimeError('Owned transaction lock release failed')


def main():
    global _coverage_context
    first = None
    try:
        return _main()
    except BaseException as error:
        first = error
        raise
    finally:
        if _coverage_context is not None:
            try: _coverage_context.close()
            except BaseException as cleanup:
                if first is None: raise
                first.add_note('Coverage final closure: ' + str(cleanup))
            finally: _coverage_context = None


def source_candidate_module_roles(root, compiler, selected):
    """Derive three module roles from authenticated context and actual pre-QA rows."""
    original = compiler['originalArtBaseline']
    baseline = canonical_absolute(original['path'])
    index_path = baseline / 'index.json'
    if (original.get('schema') != 'troop_dds_baseline/1'
            or original['indexSHA256'] != compiler['baselineIndexSHA256']
            or original['indexSHA256'] != selected['originalArtBaselineIndexSHA256']):
        raise RuntimeError('Candidate historical baseline differs from authenticated context')
    index = source_build_pinned_json(index_path, original['indexSHA256'])
    if index.get('schema') != 'troop_dds_baseline/1' or index.get('complete') is not True:
        raise RuntimeError('Complete authenticated historical baseline required')
    records = {r['source']: r for r in index['records']}
    if (len(records) != len(index['records'])
            or len({p.casefold() for p in records}) != len(records)):
        raise RuntimeError('Historical baseline record collision')
    providers = {r['provider']: r for r in compiler['providers']}
    if len(providers) != 5 or len(compiler['providers']) != 5 or set(providers) != SOURCE_BUILD_PROVIDERS:
        raise RuntimeError('Exact five pre-QA providers required for candidate module roles')
    roles, paths = {}, set()
    for name, row in sorted(providers.items()):
        target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
        old = records.get(target)
        if row['target'] != target or not old or old['copy'] != 'stack/' + target:
            raise RuntimeError('Historical/current provider role differs')
        values = [('historicalPng', secure(baseline, old['copy']), old['sha256'], old['bytes']),
                  ('currentDds', canonical_absolute(selected['physicalDependencies'][target]), row['beforeSHA256'], None),
                  ('candidateDds', secure(root, name + '/candidate/' + name + '.dll'), row['afterSHA256'], None)]
        roles[name] = {}
        for label, path, fingerprint, size in values:
            folded = str(path).casefold()
            actual_size = path.stat().st_size
            if (folded in paths or sha(path) != fingerprint
                    or size is not None and size != actual_size):
                raise RuntimeError('Candidate module-role physical bytes/path mismatch')
            paths.add(folded)
            roles[name][label] = {'sha256': fingerprint, 'bytes': actual_size}
    return roles


def source_candidate_dependency_binding(value, selected, stack):
    """Bind declared fixture metadata dependencies to the selected physical map.

    FixtureContext still refuses executable SE/game/BepInEx. This records selected
    metadata authority; it does not certify those executables ran in the host.
    """
    if (canonical_absolute(value['dependencyRoot']) != canonical_absolute(selected['selectedPaths']['gamePath'])
            or value.get('dependencyContextSHA256') != selected['candidateStackContext']['sha256']
            or value.get('runtimeTimeCapabilityAccepted') is not False):
        raise RuntimeError('Candidate QA dependency root/context/runtime boundary differs')
    refs = value.get('dependencySelection')
    if type(refs) is not dict or not refs or len(refs) > 512:
        raise RuntimeError('Bounded selected physical metadata dependency table required')
    names, paths = {}, set()
    for role, ref in refs.items():
        codec_relative(role)
        if (role not in selected['physicalDependencies'] or role not in stack
                or set(ref) != {'path', 'sha256', 'bytes'}
                or type(ref['bytes']) is not int or ref['bytes'] < 0):
            raise RuntimeError('Selected metadata dependency role/descriptor differs')
        path = canonical_absolute(ref['path'])
        if (path != canonical_absolute(selected['physicalDependencies'][role])
                or ref['sha256'] != stack[role] or sha(path) != ref['sha256']
                or path.stat().st_size != ref['bytes'] or str(path).casefold() in paths):
            raise RuntimeError('Selected metadata dependency physical bytes/path differs')
        paths.add(str(path).casefold())
        names.setdefault(path.name.casefold(), []).append(role)
    for name in ('shcdese.dll', 'bepinex.dll', 'mscorlib.dll', 'unityengine.coremodule.dll'):
        if len(names.get(name, [])) != 1:
            raise RuntimeError('Exact selected SE/BepInEx/corelib/Unity metadata roles required')
    return refs


def _source_candidate_entry_descriptor(value):
    if (type(value) is not dict or set(value) != {'source', 'sha256', 'bytes'}
            or not _source_candidate_entry_relative(value.get('source'))
            or type(value.get('sha256')) is not str
            or re.fullmatch('[0-9a-f]{64}', value['sha256']) is None
            or type(value.get('bytes')) is not int
            or not 0 <= value['bytes'] <= 8 * 1024 * 1024):
        raise RuntimeError('Candidate entry evidence requires a canonical bounded inventoried descriptor')
    return value


def _source_candidate_entry_relative(value):
    return (type(value) is str and 0 < len(value) <= 1024 and '\\' not in value
            and ':' not in value and not value.startswith('/')
            and all(part not in ('', '.', '..') for part in value.split('/')))


def source_candidate_entrypoint_evidence(root, combined, document, roles,
                                        compiler_binding, selected, fixture_inputs):
    """Join exact sixteen /2 runs to already-authenticated candidate authorities.

    ``root`` is the evidence root captured by ``document``. Both combined and
    detailed JSON are read only through that callback, never by an unbound read.
    Report paths are canonical names relative to combined.source's directory.
    No installed/deployment profile invokes this separate candidate consumer.
    """
    _source_candidate_entry_descriptor(combined)
    _source_candidate_entry_descriptor(compiler_binding)
    providers = frozenset(('ByzantinePreview', 'ByzantineUnits',
        'ByzantineBorderRiderActions', 'ByzantineIconBearerController', 'ByzantineTeamHeraldry'))
    role_names = frozenset(('historicalPng', 'currentDds', 'candidateDds'))
    if type(roles) is not dict or set(roles) != providers:
        raise RuntimeError('Candidate entry module authority must cover the exact five providers')
    for role_table in roles.values():
        if type(role_table) is not dict or set(role_table) != role_names:
            raise RuntimeError('Candidate entry requires all three independently authenticated module roles')
        for identity in role_table.values():
            if (type(identity) is not dict or set(identity) != {'sha256', 'bytes'}
                    or type(identity.get('sha256')) is not str
                    or re.fullmatch('[0-9a-f]{64}', identity['sha256']) is None
                    or type(identity.get('bytes')) is not int or identity['bytes'] <= 0):
                raise RuntimeError('Candidate entry module role SHA/length authority is invalid')
    if (type(fixture_inputs) is not dict or not fixture_inputs or len(fixture_inputs) > 128
            or any(not _source_candidate_entry_relative(name) or type(value) is not str
                   or re.fullmatch('[0-9a-f]{64}', value) is None
                   for name, value in fixture_inputs.items())
            or len({name.casefold() for name in fixture_inputs}) != len(fixture_inputs)):
        raise RuntimeError('Candidate entry exact canonical fixture hash authority is invalid')
    try:
        baseline_sha = selected['originalArtBaselineIndexSHA256']
        context_sha = selected['candidateStackContext']['sha256']
        dependency_root = selected['selectedPaths']['gamePath']
    except (KeyError, TypeError):
        raise RuntimeError('Candidate entry requires the authenticated selected context') from None
    if (any(type(value) is not str or re.fullmatch('[0-9a-f]{64}', value) is None
            for value in (baseline_sha, context_sha))
            or type(dependency_root) is not str or not ntpath.isabs(dependency_root)):
        raise RuntimeError('Candidate entry selected context identities are invalid')
    receipt = document(combined)
    if (type(receipt) is not dict
            or receipt.get('schema') != 'troop_dds_owning_source_entrypoint_checks/2'
            or receipt.get('kind') != 'actual-owning-source'
            or receipt.get('loaderBuildKind') != 'owning-source'
            or receipt.get('passed') is not True
            or receipt.get('source_and_module_identities_stable') is not True
            or receipt.get('legacyGraftReceiptReused') is not False
            or receipt.get('providerTokenPreservationClaimed') is not False
            or receipt.get('sourceCompilerBuilds') != compiler_binding
            or receipt.get('sourceCompilerBuildsSHA256') != compiler_binding['sha256']
            or receipt.get('source_inputs') != fixture_inputs
            or receipt.get('moduleRoleSchema') != 'historical-png-current-dds-candidate-dds/1'
            or receipt.get('moduleRoles') != roles
            or receipt.get('historicalBaselineIndexSHA256') != baseline_sha):
        raise RuntimeError('Candidate /2 entry receipt differs from authenticated compiler/role/source authorities')
    # bool compares equal to int in Python; validate byte types independently of
    # dictionary equality so caller-supplied true cannot impersonate length one.
    published_roles = receipt['moduleRoles']
    if any(type(published_roles[name][role].get('bytes')) is not int
           for name in providers for role in role_names):
        raise RuntimeError('Candidate entry published module lengths must be integers')
    vector = {
        'historical-png-red': ('historicalPng', 'owning-source-historical-png', False, False),
        'current-dds-green': ('currentDds', 'owning-source-current-dds', True, False),
        'candidate-dds-green': ('candidateDds', 'owning-source-candidate-dds', True, False),
        'historical-png-material-red': ('historicalPng', 'owning-source-historical-material-red', False, True)}
    expected = {(name, outcome) for name in providers
                for outcome in ('historical-png-red', 'current-dds-green', 'candidate-dds-green')}
    expected.add(('ByzantineBorderRiderActions', 'historical-png-material-red'))
    runs = receipt.get('runs')
    if type(runs) is not list or len(runs) != 16 or any(type(run) is not dict for run in runs):
        raise RuntimeError('Candidate entry requires exactly sixteen distinct captured role runs')
    pairs = [(run.get('provider'), run.get('outcome')) for run in runs]
    if any(type(p) is not str or type(o) is not str for p, o in pairs):
        raise RuntimeError('Candidate entry run provider/outcome must be explicit strings')
    if set(pairs) != expected or len(set(pairs)) != len(pairs):
        raise RuntimeError('Candidate entry exact historical/current/candidate/material run coverage differs')
    reports = set()
    counts = {}
    for run in runs:
        name, outcome = run['provider'], run['outcome']
        module_role, host_role, green, material = vector[outcome]
        fingerprint = roles[name][module_role]['sha256']
        target = 'BepInEx/plugins/' + name + '/' + name + '.dll'
        checks = run.get('checks')
        live = run.get('final_live_owned_stub_resources')
        duplicates = run.get('duplicate_destroy_requests')
        if (run.get('target') != target or run.get('input_sha256') != fingerprint
                or run.get('moduleRole') != module_role or run.get('passed') is not True
                or run.get('expected_red') is not (not green)
                or type(checks) is not int or checks < 0 or checks > 65536
                or type(live) is not int or live < 0
                or type(duplicates) is not int or duplicates < 0
                or (green and (checks <= 0 or live != 0))
                or (material and live != 1)
                or type(run.get('dependencyRoot')) is not str
                or ntpath.normcase(ntpath.normpath(run['dependencyRoot'])) != ntpath.normcase(ntpath.normpath(dependency_root))
                or run.get('dependencyContextSHA256') != context_sha
                or run.get('runtimeTimeCapabilityAccepted') is not False):
            raise RuntimeError('Candidate entry run role, module, cleanup or selected dependency binding differs')
        report = run.get('report')
        if not _source_candidate_entry_relative(report):
            raise RuntimeError('Candidate entry detailed report path is not canonical relative evidence')
        source = (Path(combined['source']).parent / report).as_posix()
        if source.casefold() in reports:
            raise RuntimeError('Candidate entry runs reuse a detailed report artifact')
        reports.add(source.casefold())
        ref = _source_candidate_entry_descriptor({'source': source,
            'sha256': run.get('report_sha256'), 'bytes': run.get('report_bytes')})
        entry = document(ref)
        if (type(entry) is not dict
                or entry.get('schema') != 'troop_dds_owning_source_entrypoint_clr_fixture/2'
                or entry.get('provider') != name or entry.get('inputKind') != host_role
                or entry.get('moduleRole') != module_role or entry.get('passed') is not True
                # candidate is the legacy DDS-helper predicate, true for BOTH DDS roles.
                or entry.get('candidate') is not green or entry.get('expectedRed') is not (not green)
                or type(entry.get('inputSha256')) is not str
                or re.fullmatch('[0-9A-Fa-f]{64}', entry['inputSha256']) is None
                or entry['inputSha256'].lower() != fingerprint
                or entry.get('artEvidenceMode') is not False
                or entry.get('materialGapRed') is not material
                or entry.get('providerTokenPreservationClaimed') is not False
                or any(entry.get(key) is not False for key in ('loaderBodyReplacedByFixture',
                    'parserBodyReplacedByFixture', 'getterBodyReplacedByFixture', 'previewReleaseBodyReplacedByFixture',
                    'expectedArtEvidenceRed', 'guardUnaccountedRed', 'expectedGuardUnaccountedRed'))
                or type(entry.get('fixtureHostPlatform')) is not dict
                or entry['fixtureHostPlatform'].get('CapturedPlatformAssembliesLoaded') is not False
                or entry.get('timeCapabilityEvidence') != 'unproven; managed art fixture, no production owner/start/native time session'):
            raise RuntimeError('Candidate entry raw detailed role, input, preserved body or managed boundary differs')
        detail_checks = entry.get('checks')
        snapshot = entry.get('finalBoundarySnapshot')
        if (type(detail_checks) is not list or len(detail_checks) != checks
                or any(type(check) is not dict or set(check) != {'name', 'passed'}
                       or type(check.get('name')) is not str or not check['name']
                       or type(check.get('passed')) is not bool for check in detail_checks)
                or type(snapshot) is not dict or type(snapshot.get('Live')) is not int
                or snapshot['Live'] != live
                or type(entry.get('duplicateDestroyRequests')) is not int
                or entry['duplicateDestroyRequests'] != duplicates):
            raise RuntimeError('Candidate entry raw detailed check/count/resource accounting differs')
        if green:
            if (entry.get('demandLoaded') is not True or entry.get('behaviorPassed') is not True
                    or entry.get('failure') is not None or not detail_checks
                    or any(check['passed'] is not True for check in detail_checks)):
                raise RuntimeError('Candidate entry detailed DDS GREEN checks or cleanup failed')
        else:
            failure = entry.get('failure')
            reasons = (('Expected baseline material ownership RED',) if material else
                       ('expected page', 'no pages', 'No page0.png', 'PNG decoding is forbidden'))
            if (type(failure) is not str or not any(reason in failure for reason in reasons)
                    or entry.get('behaviorPassed') is not False):
                raise RuntimeError('Candidate entry historical RED is not the intended source/material refusal')
        counts[outcome] = counts.get(outcome, 0) + 1
    return {'schema': 'troop_dds_source_candidate_entrypoint_facts/2',
        'runs': 16, 'outcomeCounts': counts, 'sourceCompilerBuildsSHA256': compiler_binding['sha256'],
        'historicalBaselineIndexSHA256': baseline_sha, 'candidateStackContextSHA256': context_sha,
        'moduleRoles': roles, 'runtimeTimeCapabilityAccepted': False}


def source_candidate_qa_evidence(root, receipt, compiler, recipe, stack, mapping_sha,
                                 source_bindings, document):
    """Deep /2 QA admission, called only by explicit nondeployable candidate mode."""
    _, selected = source_candidate_stack_context(root, compiler['candidateStackContext'],
        compiler['originalArtBaseline'], compiler['installationStackBaseline'], recipe, source_bindings, stack)
    roles = source_candidate_module_roles(root, compiler, selected)
    fixtures = {p[len(REL + '/fixtures/'):]: h for p, h in compiler['sourceHashes'].items()
                if p.startswith(REL + '/fixtures/')}
    qa = receipt.get('qa', {})
    if set(qa) != {'entrypoints', 'corpus'}:
        raise RuntimeError('Both distinct candidate role QA receipts required')
    entry, corpus = (document(qa[key]) for key in ('entrypoints', 'corpus'))
    artifacts = receipt.get('artifacts')
    if type(artifacts) is not list:
        raise RuntimeError('Candidate corpus rewritten copies require the source-build artifact inventory')
    host_reference = _source_candidate_corpus_host_reference(qa['corpus'], corpus)
    if sum(item == host_reference for item in artifacts) != 1:
        raise RuntimeError('Candidate corpus host must occur exactly once in the artifact inventory')
    for run in corpus.get('runs', []):
        reference = _source_candidate_corpus_rewritten_reference(qa['corpus'], run)
        if sum(item == reference for item in artifacts) != 1:
            raise RuntimeError('Candidate corpus rewritten copy must occur exactly once in the artifact inventory')
    for value in (entry, corpus):
        source_candidate_dependency_binding(value, selected, stack)
    if entry['dependencySelection'] != corpus['dependencySelection']:
        raise RuntimeError('Entry/corpus selected physical metadata dependencies differ')
    binding = corpus.get('corpusBinding')
    if type(binding) is not dict or set(binding) != {'baselineIndex', 'mapping', 'convertedRoot', 'banks', 'skippedCatalogEntries'}:
        raise RuntimeError('Exact candidate corpus roots/named bank authority required')
    original = compiler['originalArtBaseline']
    baseline = canonical_absolute(original['path'])
    for key, expected_sha in (('baselineIndex', original['indexSHA256']), ('mapping', mapping_sha)):
        ref = binding[key]
        if (type(ref) is not dict or set(ref) != {'path', 'source', 'sha256', 'bytes'}
                or type(ref['bytes']) is not int or not 0 < ref['bytes'] <= SOURCE_BUILD_JSON_CAP
                or ref['sha256'] != expected_sha):
            raise RuntimeError('Candidate corpus baseline/mapping descriptor differs')
        codec_relative(ref['source'])
        path = canonical_absolute(ref['path'])
        if path.stat().st_size != ref['bytes'] or (key == 'baselineIndex' and path != baseline / 'index.json'):
            raise RuntimeError('Candidate corpus baseline/mapping physical identity differs')
    index = source_build_pinned_json(binding['baselineIndex']['path'], original['indexSHA256'])
    mapping = source_build_pinned_json(binding['mapping']['path'], mapping_sha)
    converted = canonical_absolute(binding['convertedRoot'])
    if not converted.is_dir() or converted == baseline or converted.is_relative_to(baseline) or baseline.is_relative_to(converted):
        raise RuntimeError('Candidate converted DDS root must be separate from original art')
    runtime = entry.get('entry_runtime_inputs')
    contract = {k: binding['mapping'][k] for k in ('path', 'sha256', 'bytes')}
    if (type(runtime) is not dict or runtime.get('schema') != 'entry_runtime_environment_inputs/1'
            or runtime.get('contract') != contract
            or runtime.get('owningInputSchema') != 'current5_owning_source_qa_inputs/2'
            or runtime.get('requiredByCurrentOwningInput') is not True
            or runtime.get('environmentOverrideNames') != ['PREVIEW_TRUSTED_PAGE_CONTRACT']
            or runtime.get('explicitEnvironmentAndNamedInputsStable') is not True
            or runtime.get('environmentValuesRecorded') is not False
            or runtime.get('processEnvironmentMutated') is not False
            or any(type(runtime.get(k)) is not str or re.fullmatch('[0-9a-f]{64}', runtime[k]) is None
                   for k in ('environmentSHA256', 'inheritedEnvironmentSHA256'))):
        raise RuntimeError('Candidate entry explicit accepted contract environment is unbound')
    runtime_recipe = runtime.get('recipe', {})
    physical_compiler = runtime_recipe.get('compilerBuilds', {})
    if (runtime_recipe.get('mapping') != binding['mapping']
            or {k: physical_compiler.get(k) for k in ('source', 'sha256', 'bytes')} != receipt['compilerBuilds']
            or sha(canonical_absolute(physical_compiler.get('path', ''))) != receipt['compilerBuilds']['sha256']
            or canonical_absolute(physical_compiler['path']).stat().st_size != receipt['compilerBuilds']['bytes']):
        raise RuntimeError('Candidate entry environment recipe differs from pre-QA compiler/mapping')
    pins = runtime.get('sourcePins', {})
    if (type(pins) is not dict or len(pins) != 2
            or {Path(p).name for p in pins} != {'entry_checks.py', 'EntryHost.cs'}
            or any(h != fixtures.get(Path(p).name) or sha(canonical_absolute(p)) != h for p, h in pins.items())):
        raise RuntimeError('Candidate entry environment source authority differs')
    entry_facts = source_candidate_entrypoint_evidence(root, qa['entrypoints'], document, roles,
        receipt['compilerBuilds'], selected, fixtures)
    corpus_facts = source_candidate_corpus_evidence(root, qa['corpus'], document, roles,
        receipt['compilerBuilds'], selected, fixtures, index, mapping)
    if (source_build_pinned_json(binding['baselineIndex']['path'], original['indexSHA256']) != index
            or source_build_pinned_json(binding['mapping']['path'], mapping_sha) != mapping
            or sha(canonical_absolute(physical_compiler['path'])) != receipt['compilerBuilds']['sha256']
            or canonical_absolute(physical_compiler['path']).stat().st_size != receipt['compilerBuilds']['bytes']
            or any(sha(canonical_absolute(p)) != h for p, h in pins.items())):
        raise RuntimeError('Candidate QA baseline/mapping/environment source authority changed')
    # Re-run actual selected authority and physical/module bookends after details.
    _, after = source_candidate_stack_context(root, compiler['candidateStackContext'],
        compiler['originalArtBaseline'], compiler['installationStackBaseline'], recipe, source_bindings, stack)
    if after != selected or source_candidate_module_roles(root, compiler, after) != roles:
        raise RuntimeError('Candidate QA selected context/module roles changed during admission')
    for value in (entry, corpus):
        source_candidate_dependency_binding(value, after, stack)
    return {'entrypoints': entry_facts, 'corpus': corpus_facts, 'runtimeTimeCapabilityAccepted': False}




def _source_candidate_corpus_relative(value):
    from pathlib import PurePosixPath
    if (type(value) is not str or not value or ':' in value or '\\' in value
            or any(p in ('', '.', '..') for p in value.split('/'))
            or PurePosixPath(value).is_absolute() or PurePosixPath(value).as_posix() != value):
        raise RuntimeError('Candidate corpus path must be canonical relative metadata')
    return value


def _source_candidate_corpus_hash(value):
    import re
    if type(value) is not str or not re.fullmatch('[0-9a-f]{64}', value):
        raise RuntimeError('Candidate corpus lowercase SHA-256 required')
    return value


def _source_candidate_corpus_digest(value):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _source_candidate_corpus_authority(mapping, baseline_index):
    if (mapping.get('schema') != 'troop_dds_conversion/1' or mapping.get('complete') is not True
            or baseline_index.get('schema') != 'troop_dds_baseline/1' or baseline_index.get('complete') is not True):
        raise RuntimeError('Candidate corpus requires authenticated complete map and historical index')
    frozen = {r['source']: r for r in baseline_index['records'] if r['copy'].startswith('art/')}
    result, folded = {}, set()
    def add(name, fingerprint, size, kind):
        _source_candidate_corpus_relative(name)
        if (name.casefold() in folded or type(fingerprint) is not str
                or (size is not None and (type(size) is not int or size < 0))):
            raise RuntimeError('Candidate corpus accepted asset alias/length')
        fingerprint = _source_candidate_corpus_hash(fingerprint.lower())
        folded.add(name.casefold()); result[name] = {'sha256': fingerprint, 'bytes': size, 'kind': kind}
    for row in mapping['files']:
        header, payload = row['dds']['headerBytes'], row['dds']['payloadBytes']
        if (not row['target'].endswith('.dds') or type(header) is not int or header not in (128, 148)
                or type(payload) is not int or payload <= 0
                or ('payloadBytes' in row and row['payloadBytes'] != payload)):
            raise RuntimeError('Candidate corpus accepted DDS size differs')
        add(row['target'], row['newSHA256'], header + payload, 'converted-dds')
    for row in mapping['metadata']:
        add(row['target'], row['newSHA256'], None, 'regenerated-metadata')
    for name, fingerprint in mapping['preserved'].items():
        original = frozen.get(name)
        if original is None or original['sha256'].lower() != fingerprint.lower():
            raise RuntimeError('Candidate corpus preserved asset lacks historical binding')
        add(name, fingerprint, original['bytes'], 'preserved')
    return result


def _source_candidate_corpus_host_reference(combined_binding, combined):
    """Bind the distinct actual compiled host under the same corpus receipt."""
    from pathlib import PurePosixPath
    reference = combined.get('hostBinary')
    if (type(reference) is not dict or set(reference) != {'source', 'sha256', 'bytes'}
            or reference['source'] != 'host/bin/TroopDdsCorpus.dll'
            or type(reference['bytes']) is not int or not 0 < reference['bytes'] <= 64 * 1024**2):
        raise RuntimeError('Candidate corpus exact canonical host reference required')
    fingerprint = _source_candidate_corpus_hash(reference['sha256'])
    if combined.get('host_dll_sha256') != fingerprint:
        raise RuntimeError('Candidate corpus host scalar differs from its physical reference')
    source = PurePosixPath(_source_candidate_corpus_relative(combined_binding['source']))
    return dict(reference, source=(source.parent / reference['source']).as_posix())


def _source_candidate_corpus_rewritten_reference(combined_binding, run):
    """Expand one canonical /2 verification-copy reference under its receipt."""
    from pathlib import PurePosixPath
    provider, outcome, sample = run.get('provider'), run.get('outcome'), run.get('sample')
    if (provider not in ('ByzantinePreview', 'ByzantineUnits')
            or outcome not in ('current-dds', 'candidate-dds')
            or type(sample) is not int or not 0 <= sample < 4):
        raise RuntimeError('Candidate corpus rewritten copy has a noncanonical role/sample')
    reference = run.get('rewrittenFixture')
    relative = f'sample-{sample}/{provider}/{outcome}/NONDEPLOYABLE-CORPUS.dll'
    if (type(reference) is not dict or set(reference) != {'source', 'sha256', 'bytes'}
            or reference['source'] != relative
            or type(reference['bytes']) is not int or not 0 < reference['bytes'] <= 64 * 1024**2):
        raise RuntimeError('Candidate corpus exact canonical rewritten-copy reference required')
    _source_candidate_corpus_hash(reference['sha256'])
    source = PurePosixPath(_source_candidate_corpus_relative(combined_binding['source']))
    return dict(reference, source=(source.parent / relative).as_posix())


def source_candidate_corpus_evidence(root, combined_binding, document, roles, compiler_binding,
                                     selected, fixture_inputs, baseline_index, mapping):
    """Recompute candidate /2 corpus facts under the caller's exact document/context authority."""
    import hashlib
    import math
    import ntpath
    from pathlib import Path, PurePosixPath
    import stat
    import statistics
    key = lambda value: ntpath.normcase(ntpath.normpath(value))
    providers = {'ByzantinePreview', 'ByzantineUnits', 'ByzantineBorderRiderActions',
                 'ByzantineIconBearerController', 'ByzantineTeamHeraldry'}
    role_names = {'historicalPng', 'currentDds', 'candidateDds'}
    if type(roles) is not dict or set(roles) != providers:
        raise RuntimeError('Candidate corpus exact five module-role authorities required')
    for provider_roles in roles.values():
        if type(provider_roles) is not dict or set(provider_roles) != role_names:
            raise RuntimeError('Candidate corpus exact three module roles required')
        for identity in provider_roles.values():
            if (type(identity) is not dict or set(identity) != {'sha256', 'bytes'}
                    or type(identity['bytes']) is not int or identity['bytes'] < 0):
                raise RuntimeError('Candidate corpus module identity malformed')
            _source_candidate_corpus_hash(identity['sha256'])
    combined = document(combined_binding)
    context_sha = _source_candidate_corpus_hash(selected['candidateStackContext']['sha256'])
    baseline_sha = _source_candidate_corpus_hash(selected['originalArtBaselineIndexSHA256'])
    dependency_root = selected['selectedPaths']['gamePath']
    if (combined.get('schema') != 'troop_dds_owning_source_metadata_corpus_checks/2'
            or combined.get('passed') is not True or combined.get('kind') != 'actual-owning-source'
            or combined.get('loaderBuildKind') != 'owning-source'
            or combined.get('sourceCompilerBuilds') != compiler_binding
            or combined.get('sourceCompilerBuildsSHA256') != compiler_binding['sha256']
            or combined.get('moduleRoles') != roles
            or combined.get('historicalBaselineIndexSHA256') != baseline_sha
            or combined.get('baseline_index_sha256') != baseline_sha
            or combined.get('source_inputs') != fixture_inputs
            or combined.get('source_and_module_identities_stable') is not True
            or combined.get('full_file_hash_length_and_independent_digest_checks_passed') is not True
            or combined.get('legacyGraftReceiptReused') is not False
            or combined.get('providerTokenPreservationClaimed') is not False
            or combined.get('runtimeTimeCapabilityAccepted') is not False
            or combined.get('ancillaryRealCorpusAccepted') is not False
            or combined.get('dependencyContextSHA256') != context_sha
            or type(combined.get('dependencyRoot')) is not str
            or key(combined['dependencyRoot']) != key(dependency_root)):
        raise RuntimeError('Candidate corpus outer profile/source/module/context authority differs')
    for fingerprint in fixture_inputs.values(): _source_candidate_corpus_hash(fingerprint)
    host_reference = _source_candidate_corpus_host_reference(combined_binding, combined)
    source_build_file(root, host_reference)
    host_sha = host_reference['sha256']
    corpus = combined.get('corpusBinding')
    if (type(corpus) is not dict or corpus['baselineIndex']['sha256'] != baseline_sha
            or corpus['mapping']['sha256'] != combined.get('mapping_sha256')
            or type(corpus.get('convertedRoot')) is not str
            or type(combined.get('convertedRoot')) is not str
            or key(corpus['convertedRoot']) != key(combined['convertedRoot'])):
        raise RuntimeError('Candidate corpus accepted roots/mapping declaration differs')
    _source_candidate_corpus_hash(corpus['mapping']['sha256'])
    counts = {'ByzantinePreview': 123, 'ByzantineUnits': 34}
    if set(corpus['banks']) != set(counts) or set(corpus['skippedCatalogEntries']) - set(counts):
        raise RuntimeError('Candidate corpus exact Units/Preview declaration required')
    for provider, count in counts.items():
        if (type(corpus['banks'][provider]) is not list or len(corpus['banks'][provider]) != count
                or any(type(n) is not str for n in corpus['banks'][provider])
                or len(set(corpus['banks'][provider])) != count):
            raise RuntimeError('Candidate corpus complete named bank declaration differs')
    authority = _source_candidate_corpus_authority(mapping, baseline_index)
    expected_runs = {(p, o, n) for p in counts for o in ('current-dds', 'candidate-dds') for n in range(4)}
    runs = combined.get('runs')
    if (type(runs) is not list or len(runs) != 16
            or {(r['provider'], r['outcome'], r['sample']) for r in runs} != expected_runs
            or any(type(r['sample']) is not int for r in runs)):
        raise RuntimeError('Candidate corpus exact sixteen role/sample runs required')
    combined_source = PurePosixPath(_source_candidate_corpus_relative(combined_binding['source']))
    report_sources, coverage, trace = set(), {}, {}
    visited = {'current-dds': set(), 'candidate-dds': set()}
    assets = combined.get('asset_inputs')
    if type(assets) is not dict or set(assets) != set(visited):
        raise RuntimeError('Candidate corpus asset labels differ')
    fields = ('file_opens', 'read_calls', 'returned_bytes', 'full_byte_array_reads', 'hash_calls', 'hashed_bytes')
    algorithm = ['ByzantineStartupHash.WindowsSha256']
    for run in runs:
        provider, outcome, sample = run['provider'], run['outcome'], run['sample']
        role = 'currentDds' if outcome == 'current-dds' else 'candidateDds'
        identity = roles[provider][role]
        if (run.get('moduleRole') != role or run.get('input_sha256') != identity['sha256']
                or type(run.get('input')) is not dict
                or {k: run['input'].get(k) for k in ('sha256', 'bytes')} != identity
                or run.get('target') != 'BepInEx/plugins/' + provider + '/' + provider + '.dll'
                or run.get('passed') is not True or run.get('coverage_banks') != counts[provider]
                or run.get('cache_request') != ('uncontrolled' if sample == 0 else 'warm-requested')
                or run.get('runtimeTimeCapabilityAccepted') is not False
                or run.get('dependencyContextSHA256') != context_sha
                or type(run.get('dependencyRoot')) is not str
                or key(run['dependencyRoot']) != key(dependency_root)
                or type(run.get('report_bytes')) is not int or not 0 < run['report_bytes'] <= 8 * 1024**2):
            raise RuntimeError('Candidate corpus run role/identity/context/cache differs')
        relative = f'sample-{sample}/{provider}/{outcome}/report.json'
        if run.get('report') != relative:
            raise RuntimeError('Candidate corpus detail report is not its canonical sample/role path')
        source = (combined_source.parent / relative).as_posix()
        if source.casefold() in report_sources: raise RuntimeError('Candidate corpus detail reused')
        report_sources.add(source.casefold())
        reference = {'source': source, 'sha256': _source_candidate_corpus_hash(run['report_sha256']), 'bytes': run['report_bytes']}
        report = document(reference)
        rewritten = _source_candidate_corpus_rewritten_reference(combined_binding, run)
        source_build_file(root, rewritten)
        owner_boundary = ({'kind': 'relocated-corpus-generated-owner-root-only',
            'method': 'System.String ByzantineTroopDds.TrustedPageIndexData::OwnerRoot()',
            'original': 'dirname(executing assembly.Location)',
            'replacement': str((Path(combined['convertedRoot']) / 'BepInEx' / 'plugins' / provider).resolve()),
            'productionRowsLookupDimensionsAndCctorUnchanged': True,
            'productionArtCopiedOrModified': False}
            if provider == 'ByzantinePreview' and role == 'candidateDds' else None)
        if ('trustedOwnerRootBoundary' not in run or 'trusted_owner_root_boundary' not in report
                or run['trustedOwnerRootBoundary'] != owner_boundary
                or report['trusted_owner_root_boundary'] != owner_boundary
                or (owner_boundary is not None and any(
                    type(value) is not dict or type(value.get('productionRowsLookupDimensionsAndCctorUnchanged')) is not bool
                    or type(value.get('productionArtCopiedOrModified')) is not bool
                    for value in (run['trustedOwnerRootBoundary'], report['trusted_owner_root_boundary'])))):
            raise RuntimeError('Candidate corpus explicit generated owner-root boundary differs')
        if (report.get('schema') != 'troop_dds_owning_source_metadata_corpus_run/1'
                or report.get('passed') is not True or report.get('inputKind') != 'actual-owning-source'
                or report.get('failure') is not None
                or report.get('provider') != provider or report.get('input_sha256') != identity['sha256']
                or report.get('host_sha256') != host_sha
                or report.get('fixture_sha256') != rewritten['sha256']
                or report.get('moduleRole') != role
                or ('runtimeTimeCapabilityAccepted' in report and report['runtimeTimeCapabilityAccepted'] is not False)
                or report.get('trace_observation_controls_passed') is not True
                or report.get('host_platform', {}).get('captured_platform_assemblies_loaded') is not False
                or any(type(report.get('native_boundary_snapshot', {}).get(k)) is not int
                       or report['native_boundary_snapshot'][k] != 0 for k in ('Textures', 'Materials', 'Sprites', 'Decodes', 'Live'))
                or any(report.get(k) != run.get(k) for k in ('elapsed_us', 'trace_totals', 'memory'))):
            raise RuntimeError('Candidate corpus actual detailed identity/platform/no-art/accounting differs')
        if (type(run['elapsed_us']) not in (int, float) or not math.isfinite(run['elapsed_us']) or run['elapsed_us'] <= 0
                or type(run['memory']) is not dict
                or set(run['memory']) != {'initial_private_bytes', 'end_private_bytes', 'peak_working_set_bytes', 'peak_virtual_bytes'}
                or any(type(v) is not int or v < 0 for v in run['memory'].values())):
            raise RuntimeError('Candidate corpus detailed time/memory metadata malformed')
        banks = report.get('coverage')
        if (type(banks) is not list or len(banks) != counts[provider]
                or [v.get('order') for v in banks] != list(range(len(banks)))
                or any(type(v.get('order')) is not int for v in banks)
                or any(v.get('provider') != provider for v in banks)
                or sorted(v['folder'] for v in banks) != sorted(corpus['banks'][provider])
                or report.get('skipped_catalog_entries') != corpus['skippedCatalogEntries'].get(provider, [])):
            raise RuntimeError('Candidate corpus named/ordered complete coverage differs')
        for bank in banks:
            numbers = ('normal_count', 'alternate_count', 'normal_length', 'alternate_length', 'wrapper_references', 'unique_wrappers', 'alias_references')
            if (any(type(bank.get(k)) is not int or bank[k] < 0 for k in numbers)
                    or type(bank.get('flags')) is not list or any(type(v) is not bool for v in bank['flags'])
                    or bank['unique_wrappers'] > bank['wrapper_references']
                    or bank['alias_references'] != bank['wrapper_references'] - bank['unique_wrappers']
                    or bank['wrapper_references'] > bank['normal_length'] + bank['alternate_length']):
                raise RuntimeError('Candidate corpus frame/flag/alias accounting malformed')
        signature = _source_candidate_corpus_digest(banks)
        if provider in coverage and coverage[provider] != signature:
            raise RuntimeError('Candidate corpus role/repeated complete coverage differs')
        coverage[provider] = signature
        totals, visits = report['trace_totals'], report.get('file_hash_visits')
        if (type(totals) is not dict or type(visits) is not list or not visits
                or totals.get('algorithms') != algorithm or type(totals.get('unique_paths')) is not int
                or totals['unique_paths'] != len({v['path'] for v in visits})
                or len({(v['path'], v['entrypoint']) for v in visits}) != len(visits)):
            raise RuntimeError('Candidate corpus trace routes/unique paths differ')
        for field in fields:
            if (any(type(v.get(field)) is not int or v[field] < 0 for v in visits)
                    or type(totals.get(field)) is not int or totals[field] != sum(v[field] for v in visits)):
                raise RuntimeError('Candidate corpus trace count sum differs')
        union_algorithms = set()
        for visit in visits:
            path = visit['path']; algorithms, digests = visit.get('algorithms'), visit.get('digests')
            if type(path) is not str or type(visit.get('entrypoint')) is not str:
                raise RuntimeError('Candidate corpus trace path/entrypoint malformed')
            if visit['hash_calls']:
                if (algorithms != algorithm or type(digests) is not list or not digests
                        or len(set(digests)) != len(digests) or len(digests) > visit['hash_calls']):
                    raise RuntimeError('Candidate corpus observed hash provider/digests differ')
                for value in digests: _source_candidate_corpus_hash(value.lower())
            elif algorithms != [] or digests != [] or visit['hashed_bytes']:
                raise RuntimeError('Candidate corpus unhashed visit claims a hash')
            union_algorithms.update(algorithms)
            if path.startswith('<'):
                if (path != '<unattributed-buffer>' or any(visit[k] for k in fields[:4])
                        or 'ByzantineStartupHash.FastHash::Create()' not in visit['entrypoint']):
                    raise RuntimeError('Candidate corpus unattributed file read refused')
                continue
            _source_candidate_corpus_relative(path); visited[outcome].add(path)
            identity_asset = assets[outcome].get(path)
            if identity_asset is None: raise RuntimeError('Candidate corpus visited asset unbound')
            if visit['hash_calls'] and (digests != [identity_asset['sha256'].upper()]
                    or visit['hashed_bytes'] != identity_asset['bytes'] * visit['hash_calls']):
                raise RuntimeError('Candidate corpus observed digest/length differs from accepted bytes')
        if sorted(union_algorithms) != algorithm: raise RuntimeError('Candidate corpus trace algorithm union differs')
        signature = _source_candidate_corpus_digest({'totals': totals, 'visits': visits})
        route = provider, outcome
        if route in trace and trace[route] != signature: raise RuntimeError('Candidate corpus repeated trace differs')
        trace[route] = signature
    converted = Path(combined['convertedRoot'])
    if not converted.is_absolute() or not converted.is_dir(): raise RuntimeError('Candidate corpus converted root missing')
    for outcome, names in visited.items():
        if set(assets[outcome]) != names or not any(p.endswith('.dds') for p in names):
            raise RuntimeError('Candidate corpus complete visited DDS asset union differs')
        for name, identity in assets[outcome].items():
            _source_candidate_corpus_relative(name)
            expected = authority.get(name)
            if (type(identity) is not dict or set(identity) != {'sha256', 'bytes'}
                    or type(identity['bytes']) is not int or identity['bytes'] < 0
                    or expected is None or identity['sha256'] != expected['sha256']
                    or (expected['bytes'] is not None and identity['bytes'] != expected['bytes'])
                    or (name.endswith('.dds') and expected['kind'] != 'converted-dds')):
                raise RuntimeError('Candidate corpus asset is outside exact accepted map/baseline authority')
            path = converted / name
            for ancestor in (path, *path.parents):
                info = ancestor.lstat()
                if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                    raise RuntimeError('Candidate corpus asset reparse ancestry refused')
                if ancestor == converted: break
            before = path.stat()
            if not stat.S_ISREG(before.st_mode) or before.st_size != identity['bytes']:
                raise RuntimeError('Candidate corpus asset is not exact regular bytes')
            with path.open('rb') as stream: fingerprint = hashlib.file_digest(stream, 'sha256').hexdigest()
            after = path.stat()
            if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                    or fingerprint != identity['sha256']):
                raise RuntimeError('Candidate corpus accepted physical asset changed')
    summaries = []
    for provider in counts:
        medians = {label: statistics.median(r['elapsed_us'] for r in runs if r['provider'] == provider
                   and r['outcome'] == label and r['sample'] > 0) for label in visited}
        summaries.append({'provider': provider, 'warm_requested_median_us': medians,
                          'currentDDS_over_candidateDDS': medians['current-dds'] / medians['candidate-dds']})
    if combined.get('summary') != summaries: raise RuntimeError('Candidate corpus warm DDS-only summary differs')
    return combined


if __name__ == '__main__':
    main()


