"""Bounded offline PNG versus actual installed Pfim native DDS preparation.

Own child workers only; no game, desktop, cache flushing or process enumeration.
"""
import argparse
import ctypes
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
import shutil
import stat
import statistics
import struct
import subprocess
import sys
import time


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def within(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Path escapes input root')
    return path


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def memory():
    class Counters(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint32), ('page_faults', ctypes.c_uint32)] + [
            (name, ctypes.c_size_t) for name in ('peak_working_set', 'working_set',
                'quota_peak_paged_pool', 'quota_paged_pool', 'quota_peak_nonpaged_pool',
                'quota_nonpaged_pool', 'pagefile_usage', 'peak_pagefile_usage', 'private_usage')]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_uint32]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int
    counters = Counters(size=ctypes.sizeof(Counters))
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.size):
        raise ctypes.WinError(ctypes.get_last_error())
    return {'working_set_bytes': counters.working_set,
            'peak_working_set_bytes': counters.peak_working_set,
            'private_commit_bytes': counters.private_usage,
            'peak_commit_bytes': counters.peak_pagefile_usage}


def ordinary(path):
    path = Path(path).absolute()
    if '..' in path.parts:
        raise ValueError('Lexically canonical measurement path required')
    for member in (path, *path.parents):
        info = member.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('Measurement input/sample has reparse ancestry')
    return path


def uncompressed_ntfs(path):
    path = ordinary(path); info = path.stat()
    if os.name != 'nt' or not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & (0x800 | 0x200):
        raise ValueError('Ordinary noncompressed nonsparse NTFS sample required')
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetVolumePathNameW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
    kernel.GetVolumePathNameW.restype = ctypes.c_int
    kernel.GetVolumeInformationW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_wchar_p, ctypes.c_uint32]
    kernel.GetVolumeInformationW.restype = ctypes.c_int
    root, filesystem = ctypes.create_unicode_buffer(1024), ctypes.create_unicode_buffer(32)
    if not kernel.GetVolumePathNameW(str(path), root, len(root)) or not kernel.GetVolumeInformationW(
            root.value, None, 0, None, None, None, filesystem, len(filesystem)):
        raise ctypes.WinError(ctypes.get_last_error())
    if filesystem.value != 'NTFS':
        raise ValueError('Same-host measured copies must be on ordinary NTFS')
    return {'filesystem': filesystem.value, 'file_attributes': info.st_file_attributes,
            'ntfs_compressed': False, 'sparse': False}


class OrdinarySamples:
    """Own only fresh selected samples; source/compressed full corpus is untouched."""
    def __init__(self):
        self.pins, self.handles, self.samples = {}, [], []
        self.close_returns = []
        self.closed = False
        self.kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        self.kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
            ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
        self.kernel.CreateFileW.restype = ctypes.c_void_p
        self.kernel.CloseHandle.argtypes = [ctypes.c_void_p]; self.kernel.CloseHandle.restype = ctypes.c_int

    def bind(self, path, expected=None):
        path = ordinary(path)
        if path not in self.pins:
            handle = self.kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x80, None)
            if handle in (None, ctypes.c_void_p(-1).value):
                raise ValueError('Measurement input/sample immutable read lock refused')
            self.handles.append(handle)
            info = path.stat()
            if not stat.S_ISREG(info.st_mode):
                raise ValueError('Ordinary measurement input required')
            value = (sha(path), info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)
            self.pins[path] = value
        if expected is not None and self.pins[path][0] != expected:
            raise ValueError('Selected sample/source identity differs')
        return path

    def copy(self, source, expected, target):
        source = self.bind(source, expected)
        target = Path(target).absolute()
        # Only our newly created parent is accepted; never change compression of source files.
        ordinary(target.parent)
        with source.open('rb') as old, target.open('xb') as new:
            shutil.copyfileobj(old, new, 256 * 1024)
        storage = uncompressed_ntfs(target)
        self.bind(target, expected)
        self.samples.append(dict(source=str(source), sample=str(target), sha256=expected,
                                 file_bytes=target.stat().st_size, storage=storage))
        return target

    def close(self):
        if self.closed: return
        self.closed = True; first = None
        try:
            for path, before in self.pins.items():
                path = ordinary(path); info = path.stat()
                if before != (sha(path), info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev):
                    raise ValueError('Measurement source/sample changed before final closure')
            for row in self.samples:
                if uncompressed_ntfs(row['sample']) != row['storage']:
                    raise ValueError('Measured NTFS sample storage changed')
        except BaseException as error: first = error
        for handle in reversed(self.handles):
            closed = self.kernel.CloseHandle(handle); self.close_returns.append(closed)
            if closed != 1:
                if first is None: first = ValueError('Measurement CloseHandle refused')
                else: first.add_note('Secondary measurement CloseHandle refused')
        self.handles.clear()
        if first is not None: raise first


def png_worker(path, expected):
    from PIL import Image, __version__ as pillow_version
    from PIL import _imaging, PngImagePlugin
    if Path(path).stat().st_size > 128 * 1024 * 1024:
        raise ValueError('Worker file bound exceeded')
    before = memory()
    start = time.perf_counter_ns()
    encoded = Path(path).read_bytes()
    read_ms = (time.perf_counter_ns() - start) / 1e6
    start = time.perf_counter_ns()
    with Image.open(io.BytesIO(encoded)) as source:
        if not (0 < source.width <= 4096 and 0 < source.height <= 4096):
            raise ValueError('Worker dimensions exceed actual deployed 4K bound')
        source.load()
        rgba = source.convert('RGBA')
    decode_ms = (time.perf_counter_ns() - start) / 1e6
    start = time.perf_counter_ns()
    raw = rgba.tobytes()
    prep_ms = (time.perf_counter_ns() - start) / 1e6
    after = memory()
    width, height = rgba.size
    digest = hashlib.sha256(encoded).hexdigest()
    if digest != expected or len(raw) != width * height * 4:
        raise ValueError('PNG identity or RGBA byte count differs')
    print(json.dumps({'schema': 'troop_png_worker/1', 'passed': True,
        'python': platform.python_version(), 'pillow': pillow_version,
        'pillow_imaging_sha256': sha(_imaging.__file__), 'file_sha256': digest,
        'pillow_image_module_sha256': sha(Image.__file__),
        'pillow_png_plugin_sha256': sha(PngImagePlugin.__file__),
        'file_bytes': len(encoded), 'width': width, 'height': height,
        'rgba_buffer_bytes': len(raw), 'read_ms': read_ms, 'png_decode_ms': decode_ms,
        'upload_preparation_ms': prep_ms, 'total_preparation_ms': read_ms + decode_ms + prep_ms,
        'memory_before': before, 'memory_after': after,
        'limits': 'Pinned Pillow decoding/straight RGBA export proxy. No Unity LoadImage, '
                  'GPU transfer, orientation conversion, material/sprite work or driver. '
                  'Worker peaks include Python/Pillow, encoded bytes, image storage and '
                  'RGBA export retained through observation.'}))


def png_size(path):
    with path.open('rb') as stream:
        data = stream.read(24)
    if len(data) != 24 or data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise ValueError('Invalid PNG header')
    return struct.unpack('>II', data[16:24])


def dds_header(path):
    with path.open('rb') as stream:
        data = stream.read(148)
    if len(data) < 128 or data[:4] != b'DDS ' or struct.unpack_from('<I', data, 4)[0] != 124:
        raise ValueError('Invalid DDS header')
    height, width = struct.unpack_from('<II', data, 12)
    fourcc = data[84:88]
    formats = {b'DXT1': ('BC1_UNORM', 8), b'DXT5': ('BC3_UNORM', 16)}
    header = 128
    if fourcc == b'DX10':
        if len(data) < 148:
            raise ValueError('Truncated DX10')
        formats_dxgi = {71: ('BC1_UNORM', 8), 77: ('BC3_UNORM', 16), 98: ('BC7_UNORM', 16)}
        dxgi, dimension, misc, arrays, alpha = struct.unpack_from('<IIIII', data, 128)
        if dimension != 3 or misc != 0 or arrays != 1 or alpha not in (0, 1, 3):
            raise ValueError('Expected straight-alpha single 2D DDS')
        format_name, block = formats_dxgi[dxgi]
        header = 148
    else:
        format_name, block = formats[fourcc]
    if not width or not height or width % 4 or height % 4 or struct.unpack_from('<I', data, 28)[0] > 1:
        raise ValueError('Expected padded single base level')
    payload = ((width + 3) // 4) * ((height + 3) // 4) * block
    if path.stat().st_size != header + payload or struct.unpack_from('<I', data, 20)[0] != payload:
        raise ValueError('DDS byte length differs from block math')
    return {'width': width, 'height': height, 'format': format_name,
            'block_bytes': block, 'header_bytes': header, 'payload_bytes': payload}


def inventory(baseline, converted, mapping_path):
    baseline_index = json.loads((baseline / 'index.json').read_text())
    if baseline_index.get('schema') != 'troop_dds_baseline/1' or baseline_index.get('complete') is not True:
        raise ValueError('Canonical complete baseline required')
    mapping = json.loads(mapping_path.read_text())
    if mapping.get('schema') != 'troop_dds_conversion/1' or not mapping.get('files'):
        raise ValueError('Complete conversion mapping required')
    records = {r['source']: r for r in baseline_index['records']}
    files = []
    sources, targets = set(), set()
    for row in mapping['files']:
        source, target = row['source'], row['target']
        if source in sources or target in targets:
            raise ValueError('Duplicate mapping identity')
        sources.add(source); targets.add(target)
        old = within(baseline / 'art', source)
        new = within(converted / 'art', target)
        record = records[source]
        if record['sha256'] != row['oldSHA256'] or old.stat().st_size != record['bytes']:
            raise ValueError('Source differs from canonical capture')
        logical = png_size(old)
        header = dds_header(new)
        physical = tuple(((n + 3) // 4) * 4 for n in logical)
        if logical != (row['logicalWidth'], row['logicalHeight']) or physical != (row['width'], row['height']):
            raise ValueError('Logical/physical padding differs')
        if physical != (header['width'], header['height']) or row['format'] != header['format'] or row['payloadBytes'] != header['payload_bytes']:
            raise ValueError('Mapped DDS payload differs from actual header')
        files.append(dict(row, source_bytes=old.stat().st_size, target_bytes=new.stat().st_size,
            original_rgba_payload_bytes=logical[0] * logical[1] * 4,
            padded_rgba_payload_bytes=physical[0] * physical[1] * 4, header=header))
    return files, {'baseline_index_sha256': sha(baseline / 'index.json'),
                   'mapping_sha256': sha(mapping_path), 'files': len(files),
                   'source_png_disk_bytes': sum(x['source_bytes'] for x in files),
                   'candidate_dds_disk_bytes': sum(x['target_bytes'] for x in files),
                   'original_rgba_base_level_bytes_if_all_mapped_pages_loaded': sum(x['original_rgba_payload_bytes'] for x in files),
                   'padded_rgba_base_level_bytes_if_all_mapped_pages_loaded': sum(x['padded_rgba_payload_bytes'] for x in files),
                   'compressed_base_level_bytes_if_all_mapped_pages_loaded': sum(x['payloadBytes'] for x in files),
                   'full_startup_hash_traffic_measured': False,
                   'conversion_scope_completeness_verified_by_measurement': False,
                   'limits': 'Disk sizes measured from files, DDS payload from exact padded block math. '
                             'One private texture per mapped page, all-pages-loaded hypothetical; no sharing or driver alignment. '
                             'Header/stat audit only; full corpus SHA/fidelity/geometry gates belong to conversion/release. '
                             'Actual startup can audit the same file more than once and also validates tables/registries; '
                             'unique mapped image disk bytes are not the full production hash traffic or complete package bytes. '
                             'Mapping completeness is a separate conversion/release gate.'}


def selected_pairs(files):
    by_source = {f['source']: f for f in files}
    pairs = []
    for row in files:
        if row['role'] != 'colour':
            continue
        path = Path(row['source'])
        mask = by_source.get(path.with_name(path.stem + '_m.png').as_posix())
        if mask:
            pairs.append([row, mask])
    if not pairs:
        raise ValueError('No exact colour/mask pairs; provide a reviewed selection file')
    ordered = sorted(pairs, key=lambda pair: (sum(r['original_rgba_payload_bytes'] for r in pair), pair[0]['source']))
    selected = [ordered[0], ordered[len(ordered) // 2], ordered[-1]]
    for format_name in ('BC1_UNORM', 'BC3_UNORM'):
        matching = [pair for pair in ordered if pair[1]['format'] == format_name]
        if matching:
            selected.append(matching[-1])
    unique = {pair[0]['source']: pair for pair in selected}
    # At most three actual pair decodes, no full decoded corpus.
    return list(unique.values())[-3:]


def stats(values):
    ordered = sorted(values)
    return {'samples': len(values), 'median': statistics.median(values),
            'p95_nearest_rank': ordered[math.ceil(.95 * len(ordered)) - 1],
            'minimum': ordered[0], 'maximum': ordered[-1]}


def prefetch(paths):
    for path in paths:
        with path.open('rb') as stream:
            while stream.read(256 * 1024):
                pass


def child(command, log, env):
    start = time.perf_counter_ns()
    result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', env=env, timeout=60)
    log.write_text(result.stdout + result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError('Owned worker failed: ' + str(log))
    report = json.loads(result.stdout.splitlines()[-1])
    report['child_wall_ms_including_process_start'] = (time.perf_counter_ns() - start) / 1e6
    if report['passed'] is not True:
        raise RuntimeError('Worker did not pass')
    return report


def _run(args, sample_owner=None):
    baseline, converted, mapping = Path(args.baseline).resolve(), Path(args.converted).resolve(), Path(args.mapping).resolve()
    if sample_owner is not None:
        for name in ('measure.py', 'Program.cs', 'ParserBench.csproj', 'PngPreparation.cs'):
            sample_owner.bind(Path(__file__).with_name(name))
        for path in (baseline / 'index.json', mapping):
            sample_owner.bind(path)
        if args.selection:
            sample_owner.bind(Path(args.selection).absolute())
    output = Path(args.out).resolve()
    if any(output.is_relative_to(p) or p.is_relative_to(output) for p in (baseline, converted)):
        raise ValueError('Fresh measurement output must be disjoint from immutable inputs')
    output.mkdir(parents=True, exist_ok=False)
    files, totals = inventory(baseline, converted, mapping)
    pairs = selected_pairs(files)
    if args.selection:
        selection = json.loads(Path(args.selection).read_text())
        by_source = {r['source']: r for r in files}
        pairs = [[by_source[name] for name in item['sources']] for item in selection['pairs']]
        if not pairs or len(pairs) > 3 or any(len(pair) != 2 for pair in pairs):
            raise ValueError('Selection must contain one to three exact two-page pairs')
    chosen = [row for pair in pairs for row in pair]
    for pair in pairs:
        if {r['role'] for r in pair} != {'colour', 'mask'} or len({(r['logicalWidth'], r['logicalHeight'], r['width'], r['height']) for r in pair}) != 1:
            raise ValueError('Selected pairs must be same-layout colour and mask pages')
    if any(max(r['logicalWidth'], r['logicalHeight']) > 4096 for r in chosen):
        raise ValueError('Benchmark bound is actual <=4K source pages')
    if not 3 <= args.samples <= 7:
        raise ValueError('Use three to seven bounded warm samples')
    env = dict(os.environ, DOTNET_PROCESSOR_COUNT='1', OMP_NUM_THREADS='1')
    worker, helper = Path(args.worker).resolve(), Path(args.hash_helper).resolve()
    sample_paths = {}
    calibration = {}
    if sample_owner is not None:
        if args.audit_all_once:
            raise ValueError('Same-host selected sample measurement cannot label differently stored full corpus audits comparable')
        for path in (worker, worker.with_suffix('.deps.json'), worker.with_suffix('.runtimeconfig.json'),
                     worker.with_name('Pfim.dll'), helper):
            sample_owner.bind(path)
        sample_root = output / 'ordinary-ntfs-samples'; sample_root.mkdir(exist_ok=False)
        from PIL import Image, __version__ as pillow_version
        from PIL import _imaging, PngImagePlugin
        for path in (Image.__file__, _imaging.__file__, PngImagePlugin.__file__): sample_owner.bind(path)
        for index, row in enumerate(chosen):
            for mode in ('png', 'dds'):
                origin = within(baseline / 'art' if mode == 'png' else converted / 'art', row['source' if mode == 'png' else 'target'])
                expected = row['oldSHA256' if mode == 'png' else 'newSHA256']
                sample_paths[(row['source'], mode)] = sample_owner.copy(origin, expected, sample_root / (str(index) + '.' + mode))
            # Untimed calibration is independent of both measured .NET operations.
            with Image.open(sample_paths[(row['source'], 'png')]) as image:
                image.load()
                with image.convert('RGBA') as rgba:
                    pixels = rgba.tobytes()
                    calibration[row['source']] = {'rgba_sha256': hashlib.sha256(pixels).hexdigest(),
                        'rgba_bytes': len(pixels), 'pillow': pillow_version, 'pillow_imaging_sha256': sha(_imaging.__file__)}
            del pixels
    pages = []
    for index, row in enumerate(chosen):
        source = within(baseline / 'art', row['source']); target = within(converted / 'art', row['target'])
        samples = {'png': [], 'dds': []}
        # First observation cannot be called cold: copying/encoding may have warmed OS caches.
        for sample in range(args.samples + 1):
            for mode in (('png', 'dds') if sample % 2 == 0 else ('dds', 'png')):
                path, digest = (source, row['oldSHA256']) if mode == 'png' else (target, row['newSHA256'])
                if sample_owner is not None: path = sample_paths[(row['source'], mode)]
                if sample:
                    prefetch([path])
                command = ([args.dotnet, str(worker), 'png' if mode == 'png' else 'parse-uncompressed', str(path), digest]
                           if sample_owner is not None else
                           [sys.executable, __file__, 'png-worker', str(path), digest] if mode == 'png'
                           else [args.dotnet, str(worker), 'parse', str(path), digest])
                report = child(command, output / f'page-{index}-{mode}-{sample}.log', env)
                report['cache_regime'] = 'first-observation-uncontrolled-not-cold' if not sample else 'warm-requested-explicit-preread'
                if (report['width'], report['height']) != ((row['logicalWidth'], row['logicalHeight']) if mode == 'png' else (row['width'], row['height'])):
                    raise ValueError('Worker dimensions differ')
                if sample_owner is not None and mode == 'png':
                    if (report.get('schema') != 'troop_png_dotnet_worker/1' or report.get('worker_sha256') != sha(worker)
                            or report.get('rgba_sha256') != calibration[row['source']]['rgba_sha256']
                            or report.get('rgba_buffer_bytes') != calibration[row['source']]['rgba_bytes']):
                        raise ValueError('Actual .NET PNG export differs from exact pinned Pillow RGBA calibration')
                samples[mode].append(report)
        if sample_owner is not None:
            identities={(r['runtime'],r['worker_sha256'],r['runtime_host_sha256'],r['corelib_sha256'],r['process_architecture'])
                        for values in samples.values() for r in values}
            if len(identities)!=1 or any(r['worker_sha256']!=sha(worker) or r.get('ordinary_uncompressed_ntfs_sample') is not True
                    for values in samples.values() for r in values):
                raise ValueError('PNG and DDS must use the exact same worker, runtime host, corelib, architecture and uncompressed NTFS contract')
        summary = {}
        for mode, reports in samples.items():
            warm = reports[1:]
            summary[mode] = {field: stats([r[field] for r in warm]) for field in
                ('read_ms', 'upload_preparation_ms', 'total_preparation_ms', 'child_wall_ms_including_process_start')}
            summary[mode]['decode_or_parse_ms'] = stats([r['png_decode_ms' if mode == 'png' else 'parse_ms'] for r in warm])
            memory_field = 'memory_after_disposal_before_serialization' if sample_owner is not None else 'memory_after'
            summary[mode]['peak_working_set_bytes'] = stats([r[memory_field]['peak_working_set_bytes'] for r in warm])
            summary[mode]['peak_commit_bytes'] = stats([r[memory_field]['peak_commit_bytes'] for r in warm])
        pages.append({'source': row['source'], 'target': row['target'], 'role': row['role'],
                      'format': row['format'], 'samples': samples, 'warm_summary': summary})
        print('PAGE PASS', index + 1, 'of', len(chosen), flush=True)
    jobs, audits = {}, {}
    for mode in ('png', 'dds'):
        entries = [{'path': str(sample_paths[(r['source'], mode)] if sample_owner is not None else
                    within(baseline / 'art' if mode == 'png' else converted / 'art', r['source' if mode == 'png' else 'target'])),
                    'sha256': r['oldSHA256' if mode == 'png' else 'newSHA256']} for r in chosen]
        job = output / f'audit-{mode}-job.json'; write(job, {'files': entries}); jobs[mode] = entries
        reports = []
        for sample in range(args.samples + 1):
            if sample:
                prefetch([Path(r['path']) for r in entries])
            report = child([args.dotnet, str(worker), 'hash', str(job), str(helper)], output / f'audit-{mode}-{sample}.log', env)
            report['cache_regime'] = 'first-observation-uncontrolled-not-cold' if not sample else 'warm-requested-explicit-preread'
            reports.append(report)
        audits[mode] = {'audited_bytes_per_sample': sum(Path(r['path']).stat().st_size for r in entries),
                       'samples': reports, 'warm_total_ms': stats([r['total_ms'] for r in reports[1:]])}
    if args.audit_all_once:
        for mode in ('png', 'dds'):
            entries = [{'path': str(within(baseline / 'art' if mode == 'png' else converted / 'art',
                r['source' if mode == 'png' else 'target'])), 'sha256': r['oldSHA256' if mode == 'png' else 'newSHA256']} for r in files]
            job = output / f'audit-all-{mode}-job.json'; write(job, {'files': entries})
            audits['complete-' + mode] = child([args.dotnet, str(worker), 'hash', str(job), str(helper)], output / f'audit-all-{mode}.log', env)
            audits['complete-' + mode]['cache_regime'] = 'uncontrolled-single-observation-no-cold-or-warm-claim'
    scenarios = [{'name': 'selected-pair-' + str(index + 1), 'sources': [r['source'] for r in pair],
        'original_rgba_base_level_bytes': sum(r['original_rgba_payload_bytes'] for r in pair),
        'compressed_base_level_bytes': sum(r['payloadBytes'] for r in pair),
        'logical_dimensions': [[r['logicalWidth'], r['logicalHeight']] for r in pair],
        'physical_dimensions': [[r['width'], r['height']] for r in pair]} for index, pair in enumerate(pairs)]
    result = {'schema': 'troop_dds_offline_measurement/1', 'passed': True, 'totals': totals,
        'pages': pages, 'hash_audits': audits, 'pagepair_scenarios': scenarios,
        'inputs': {'measurement_script_sha256': sha(__file__), 'worker_sha256': sha(worker),
                   'measurement_program_source_sha256': sha(Path(__file__).with_name('Program.cs')),
                   'measurement_project_source_sha256': sha(Path(__file__).with_name('ParserBench.csproj')),
                   'hash_helper_sha256': sha(helper), 'python_sha256': sha(sys.executable)},
        'live_acceptance': 'PENDING', 'game_started_or_controlled': False,
        'limits': 'No genuinely cold-cache run: cache flushing is deliberately absent. Warm-requested runs use an explicit parent pre-read. '
                  'Fresh worker per sample; process start excluded from operation timers and reported separately. '
                  + ('Windows PNG/GDI+ and Pfim execute in the same .NET worker/runtime; neither is Unity LoadImage or driver upload. ' if sample_owner is not None else
                   'Pillow and .NET/Pfim are distinct CPU/allocator proxies, not Unity LoadImage or driver upload. ')+
                  'Preparation timers exclude integrity hashing, measured in separate full-stream audits; '
                  'do not add those audit times to preparation and double-count their separate file reads. '
                  'OS peak working set and peak commit cover each whole worker lifetime; commit is not physical RAM, '
                  'and runtime baselines are reported without subtracting them to invent isolated texture memory. '
                  'Payload math excludes mipmaps, driver alignment, sharing, materials and actual demand/residency. '
                  'A complete optional hash pass visits each mapped file once, not the actual metadata/registry production path. '
                  'No whole launch, Unity/GPU memory, renderer fidelity or author acceptance claim.'}
    if sample_owner is not None:
        sample_owner.close()  # A late storage/hash/handle failure cannot publish PASS.
        result['same_dotnet_host'] = {'enabled': True, 'worker_sha256': sha(worker),
            'runtime': pages[0]['samples']['png'][0]['runtime'], 'disk_samples': sample_owner.samples,
            'rgba_calibration': calibration, 'immutable_read_handles_closed': True,
            'png_preparation_source_sha256': sha(Path(__file__).with_name('PngPreparation.cs')),
            'limits': 'Same .NET worker/runtime and ordinary uncompressed NTFS selected copies; actual PNG/Pfim preparation proxies. '
                      'Not Unity, GPU, complete startup or isolated texture memory. Post-observation serializer/disposal peak remains unmeasured.'}
    write(output / 'result.json', result)
    lines = ['# Bounded offline troop DDS measurement', '', 'Stage: OFFLINE MEASURED; live acceptance pending.', '',
        f"Mapped disk bytes: PNG {totals['source_png_disk_bytes']:,}; DDS {totals['candidate_dds_disk_bytes']:,}.",
        f"Hypothetical all-mapped-page base levels: original RGBA {totals['original_rgba_base_level_bytes_if_all_mapped_pages_loaded']:,}; compressed blocks {totals['compressed_base_level_bytes_if_all_mapped_pages_loaded']:,} bytes.", '',
        '| Selected page | Format | PNG warm prep median/p95 ms | DDS warm prep median/p95 ms | PNG/DDS worker peak commit medians bytes |',
        '|---|---|---:|---:|---:|']
    for page in pages:
        a, b = page['warm_summary']['png'], page['warm_summary']['dds']
        lines.append(f"| {page['source']} | {page['format']} | {a['total_preparation_ms']['median']:.3f} / {a['total_preparation_ms']['p95_nearest_rank']:.3f} | {b['total_preparation_ms']['median']:.3f} / {b['total_preparation_ms']['p95_nearest_rank']:.3f} | {a['peak_commit_bytes']['median']:,.0f} / {b['peak_commit_bytes']['median']:,.0f} |")
    lines += ['', ('Same .NET worker/runtime and uncompressed NTFS samples. Peaks include decoder/runtime and retained buffers; their difference is not actual Unity memory savings; post-observation tail peaks remain unknown.' if sample_owner is not None else
                   'Per-worker peak counters include runtime/JIT and all retained encoded/parsed/exported buffers. Different hosts/allocators preclude treating their difference as actual Unity memory savings.'), '',
        f"Selected full-content audits: PNG {audits['png']['audited_bytes_per_sample']:,} bytes, warm median {audits['png']['warm_total_ms']['median']:.3f}ms; DDS {audits['dds']['audited_bytes_per_sample']:,} bytes, warm median {audits['dds']['warm_total_ms']['median']:.3f}ms.", '', result['limits'], '', 'Raw timings, cache labels, pin hashes and scenario payload sums: result.json.']
    (output / 'REPORT.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('OFFLINE MEASUREMENT PASS', output / 'result.json', flush=True)


def run(args):
    owner = OrdinarySamples() if getattr(args, 'same_dotnet_host', False) else None
    first = None
    try: return _run(args, owner)
    except BaseException as error:
        first = error
        raise
    finally:
        if owner is not None:
            try: owner.close()
            except BaseException as cleanup:
                if first is None: raise
                first.add_note('Measurement closure: ' + str(cleanup))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    worker = sub.add_parser('png-worker'); worker.add_argument('path'); worker.add_argument('expected')
    bench = sub.add_parser('run')
    for name in ('baseline', 'converted', 'mapping', 'out', 'worker', 'hash-helper'):
        bench.add_argument('--' + name, required=True)
    bench.add_argument('--dotnet', default='dotnet'); bench.add_argument('--samples', type=int, default=5)
    bench.add_argument('--selection'); bench.add_argument('--audit-all-once', action='store_true')
    bench.add_argument('--same-dotnet-host', action='store_true', help='Actual pinned Windows PNG and Pfim in one worker/runtime; fresh uncompressed NTFS copies required')
    args = parser.parse_args()
    if args.mode == 'png-worker':
        png_worker(args.path, args.expected)
    else:
        run(args)


if __name__ == '__main__':
    main()
