"""Isolated DDS conversion and validation; never modifies the live game.

The source must be the owner's immutable baseline art directory, whose paths
are game-relative. Output is a new isolated directory. Large pages are always
processed sequentially. No resize, repacking, mipmap, gamma or alpha transform.
"""
import argparse
from collections import defaultdict
import copy
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import struct
import subprocess
import time
from types import ModuleType

import numpy as np
from PIL import Image
from quality import frame_report, paired_alpha_report, LIMITS
from mask_policy import MASK_POLICY, canonical_mask, pixel_sha, shader_policy, require_policy, require_encoding

PROVIDERS = {'ByzantinePreview': 'units', 'ByzantineUnits': 'units', 'ByzantineTeamHeraldry': '.',
             'ByzantineBorderRiderActions': 'art', 'ByzantineIconBearerController': '.'}
HEADER = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'
FORMAT_CODES = {71: ('BC1_UNORM', 8), 77: ('BC3_UNORM', 16), 98: ('BC7_UNORM', 16)}
GATE_SETTINGS = {'schema': 'troop_dds_frame_gate/1', 'limits': LIMITS,
                 'coverageAlpha': 128, 'opaqueOriginalAlpha': 224,
                 'erasedDecodedAlpha': 160, 'clearHaloAlpha': 64}
GATE_SHA = hashlib.sha256(json.dumps(GATE_SETTINGS, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')


def within(root, relative):
    result = (root / relative).resolve()
    if not result.is_relative_to(root.resolve()):
        raise ValueError('Path escapes isolated root: ' + str(relative))
    return result


def png_size(path):
    with path.open('rb') as stream:
        data = stream.read(24)
    if len(data) != 24 or data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise ValueError('Invalid PNG header: ' + str(path))
    return struct.unpack('>II', data[16:24])


def page_role(path):
    return 'mask' if path.stem.endswith('_m') else 'white-companion' if path.stem.endswith('_white') else 'colour'


def dds_info(path):
    with path.open('rb') as stream:
        header = stream.read(148)
    if len(header) < 128 or header[:4] != b'DDS ' or struct.unpack_from('<I', header, 4)[0] != 124:
        raise ValueError('Invalid DDS header')
    flags, height, width = struct.unpack_from('<III', header, 8)
    mipmaps = struct.unpack_from('<I', header, 28)[0]
    if (not width or not height or width % 4 or height % 4 or mipmaps not in (0, 1)
            or struct.unpack_from('<I', header, 76)[0] != 32):
        raise ValueError('Invalid dimensions, pixel format or mip chain')
    if header[84:88] == b'DX10':
        if len(header) != 148:
            raise ValueError('Truncated DX10 header')
        code, dimension, misc, array, alpha = struct.unpack_from('<IIIII', header, 128)
        if code not in FORMAT_CODES or dimension != 3 or misc != 0 or array != 1:
            raise ValueError('Unsupported DDS format, array or cube')
        if alpha not in (0, 1, 3):
            raise ValueError('DDS alpha metadata must be unknown, straight or opaque')
        format_name, block_bytes = FORMAT_CODES[code]
        offset = 148
    else:
        raise ValueError('Only the reviewed DX10 BC1, BC3 and BC7 DDS contract is allowed')
    caps2 = struct.unpack_from('<I', header, 112)[0]
    if caps2 or struct.unpack_from('<I', header, 24)[0] not in (0, 1):
        raise ValueError('DDS must be a single two-dimensional texture')
    payload = ((width + 3) // 4) * ((height + 3) // 4) * block_bytes
    if path.stat().st_size != offset + payload:
        raise ValueError('DDS payload length differs from exact single level')
    return {'width': width, 'height': height, 'format': format_name, 'headerBytes': offset,
            'payloadBytes': payload, 'mipLevels': 1, 'alphaMode': alpha,
            'theoreticalRgbaBytes': width * height * 4, 'flags': flags}


def validate_frames(path, pages):
    text = path.read_text(encoding='utf-8-sig').splitlines()
    if not text or text[0] != HEADER:
        raise ValueError('Unexpected frames.tsv header')
    seen, frames = set(), []
    for line in text[1:]:
        if not line:
            continue
        row = line.split('\t')
        if len(row) != 10:
            raise ValueError('Unexpected frame column count')
        slot, alternate, page, x, y, width, height = map(int, row[:7])
        px, py, ppu = map(float, row[7:])
        if slot < 0 or alternate not in (0, 1) or (slot, alternate) in seen or page not in pages:
            raise ValueError('Invalid or duplicate frame identity')
        pw, ph = pages[page]
        if (width <= 0 or height <= 0 or x < 0 or y < 0 or x + width > pw or y + height > ph
                or not all(map(math.isfinite, (px, py, ppu))) or ppu <= 0):
            raise ValueError('Frame rectangle/metadata outside original page')
        seen.add((slot, alternate))
        frames.append({'slot': slot, 'alternate': alternate, 'page': page,
                       'x': x, 'y': y, 'width': width, 'height': height})
    if not frames:
        raise ValueError('No frames')
    return frames


def histogram_metrics(histograms):
    result = []
    for histogram in histograms:
        count = int(histogram.sum())
        cumulative = histogram.cumsum()
        result.append({'samples': count,
                       'mae': float(histogram @ np.arange(256) / count) if count else 0,
                       'p99': int(np.searchsorted(cumulative, math.ceil(count * .99))) if count else 0,
                       'max': int(np.flatnonzero(histogram)[-1]) if count else 0})
    return result


def difference_metrics(before, after, roi=None):
    # Tiled integer arithmetic keeps allocation bounded even on large pages.
    histogram = np.zeros((4, 256), dtype=np.int64)
    for y in range(0, before.shape[0], 128):
        original, decoded = before[y:y + 128], after[y:y + 128]
        difference = np.abs(original.astype(np.int16) - decoded.astype(np.int16)).astype(np.uint8)
        select = roi[y:y + 128] if roi is not None else None
        for channel in range(4):
            values = difference[:, :, channel] if select is None else difference[:, :, channel][select]
            histogram[channel] += np.bincount(values.ravel(), minlength=256)
    return histogram_metrics(histogram)


def decode_dds_top_down(path):
    # Pillow is an independent software decoder, not the encoder or native Unity.
    with Image.open(path) as image:
        image.load()
        return np.asarray(image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM))


def validate_page(source, candidate, role):
    with Image.open(source) as image:
        original = np.asarray(image.convert('RGBA'))
    physical = decode_dds_top_down(candidate)
    pad_top = physical.shape[0] - original.shape[0]
    pad_right = physical.shape[1] - original.shape[1]
    if pad_top not in range(4) or pad_right not in range(4):
        raise ValueError('Decoded DDS padding exceeds the approved block rounding')
    decoded = physical[pad_top:, :original.shape[1]]
    if original.shape != decoded.shape:
        raise ValueError('Decoded logical DDS dimensions changed')
    roi = original[:, :, 3] > 0 if role != 'mask' else np.any(original != 0, axis=2)
    return {'allPixels': difference_metrics(original, decoded),
            'nonzeroSourcePixels': difference_metrics(original, decoded, roi),
            'orientation': 'DDS rows stored bottom-up; decoder flipped for comparison',
            'logicalCrop': {'top': pad_top, 'left': 0, 'width': original.shape[1], 'height': original.shape[0]},
            'padding': {'top': pad_top, 'right': pad_right, 'originalPixelsResampled': False},
            'sourceAlphaOpaque': bool(np.all(original[:, :, 3] == 255)),
            'decoder': 'Pillow ' + Image.__version__}


def process_memory(process):
    if os.name != 'nt':
        return None
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
            'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
            'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(process._handle),
                                                   ctypes.byref(counters), counters.cb):
        return None
    return {'observedOsPeakWorkingSetBytes': int(counters.PeakWorkingSetSize),
            'observedOsPeakCommitBytes': int(counters.PeakPagefileUsage)}


def run_encoder(encoder, source, output, format_name, backend, alpha_weight):
    output.mkdir(parents=True, exist_ok=False)
    command = [str(encoder), '-nologo', '-m', '1', '-f', format_name, '-dx10',
               '-vflip', '--ignore-srgb', '-o', str(output),
               '--single-proc', '-nogpu' if backend == 'cpu' else '-gpu']
    if backend != 'cpu':
        command.append('0')
        if format_name == 'BC7_UNORM':
            command += ['-aw', str(alpha_weight)]
    if format_name in ('BC1_UNORM', 'BC3_UNORM'):
        command += ['-bc', 'u']
    command.append(str(source))
    start = time.perf_counter()
    peak = {}
    with (output / 'encoder.log').open('w', encoding='utf-8') as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                                   env=dict(os.environ, OMP_NUM_THREADS='1', OMP_THREAD_LIMIT='1'), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        while process.poll() is None:
            sample = process_memory(process)
            for key, value in (sample or {}).items():
                peak[key] = max(peak.get(key, 0), value)
            if peak.get('observedOsPeakCommitBytes', 0) > 1024 ** 3:
                process.kill()
                process.wait()
                raise RuntimeError('Isolated texconv exceeded the 1-GiB encoder commit limit')
            if time.perf_counter() - start > 120:
                process.kill()  # Only this positively identified private child.
                process.wait()
                raise RuntimeError('Isolated texconv exceeded the 120-second per-page limit')
            time.sleep(.1)
    if process.returncode:
        raise RuntimeError('Pinned texconv failed: ' + (output / 'encoder.log').read_text(encoding='utf-8')[-2000:])
    result = output / (source.stem + '.dds')
    info = dds_info(result)
    return result, {'elapsedSeconds': time.perf_counter() - start, 'backend': backend, 'bc7AlphaWeight': alpha_weight,
                    'settings': {'format': format_name, 'mipLevels': 1, 'forceDx10': True, 'vflip': True,
                        'ignoreSrgb': True, 'separateAlpha': False, 'premultiply': False,
                        'backend': backend, 'adapterIndex': 0 if backend == 'gpu' else None,
                        'compressionBackend': 'gpu' if backend == 'gpu' and format_name == 'BC7_UNORM' else 'cpu',
                        'alphaModeFromEncoder': info['alphaMode'], 'headerNormalized': False,
                        'alphaWeight': alpha_weight if format_name == 'BC7_UNORM' and backend == 'gpu' else None,
                        'uniformBcWeights': format_name in ('BC1_UNORM', 'BC3_UNORM'), 'singleProc': True},
                    'cpuWorkerCap': 1, 'largePagesSequential': True, 'encoderProcessMemory': peak,
                    'memoryScope': 'Encoder process OS peak counters sampled every100ms; GPU allocations and parent Python memory are not measured'}


def benchmark(source, candidate, samples=3):
    result = {'scope': 'Warm repeated local reads and software PNG decode vs DDS header/payload preparation; no GPU upload or live process measurement',
              'samples': samples, 'pngBytes': source.stat().st_size, 'ddsBytes': candidate.stat().st_size}
    times = defaultdict(list)
    for _ in range(samples):
        start = time.perf_counter()
        data = source.read_bytes()
        times['pngRead'].append(time.perf_counter() - start)
        start = time.perf_counter()
        with Image.open(source) as image:
            image.load()
            rgba = image.convert('RGBA').tobytes()
        times['pngDecodeUploadPreparation'].append(time.perf_counter() - start)
        del data, rgba
        start = time.perf_counter()
        data = candidate.read_bytes()
        times['ddsRead'].append(time.perf_counter() - start)
        start = time.perf_counter()
        info = dds_info(candidate)
        payload = memoryview(data)[info['headerBytes']:]
        if len(payload) != info['payloadBytes']:
            raise ValueError('Preparation payload changed')
        times['ddsHeaderUploadPreparation'].append(time.perf_counter() - start)
        del payload, data
    result['medianSeconds'] = {key: statistics.median(values) for key, values in times.items()}
    result['theoreticalMemory'] = {'pngRgbaBytes': info['theoreticalRgbaBytes'],
                                    'compressedGpuPayloadBytes': info['payloadBytes'],
                                    'actualGpuMemoryMeasured': False, 'actualLiveMemoryMeasured': False}
    return result


def discover(source):
    files = []
    for provider, art_folder in PROVIDERS.items():
        folder = source / 'BepInEx/plugins' / provider
        folder /= art_folder
        if not folder.is_dir():
            raise ValueError('Missing captured provider data: ' + provider)
        files.extend(path for path in sorted(folder.rglob('*.png'))
                     if path.name not in ('button.png', 'portrait.png'))
    rows = []
    for path in files:
        width, height = png_size(path)
        rows.append({'source': path.relative_to(source).as_posix(), 'oldSHA256': sha(path),
                     'width': width, 'height': height,
                     'role': page_role(path),
                     'blockAligned': width % 4 == 0 and height % 4 == 0})
    return rows


def convert_one(source, out, encoder, row, backend, alpha_weight=32, timing_probe=False, force_format=None,
                mask_policy=None):
    path = within(source, row['source'])
    if sha(path) != row['oldSHA256']:
        raise ValueError('Immutable source changed before encoding')
    format_name = 'BC7_UNORM'
    if row['role'] == 'mask':
        require_policy(mask_policy)
    if force_format:
        if force_format != 'BC7_UNORM' or row['role'] != 'mask':
            raise ValueError('Only the explicitly gated BC7 mask exception is allowed')
        format_name = force_format
    physical_width, physical_height = (row['width'] + 3) // 4 * 4, (row['height'] + 3) // 4 * 4
    padded_dir = out / 'padded-input'
    padded_dir.mkdir(parents=True, exist_ok=False)
    padded = padded_dir / path.name
    mask_encoding = None
    with Image.open(path) as original:
        original = original.convert('RGBA')
        image = Image.new('RGBA', (physical_width, physical_height), (0, 0, 0, 0))
        image.paste(original, (0, physical_height - row['height']))
        original_pixels_sha = hashlib.sha256(original.tobytes()).hexdigest()
        cropped_pixels_sha = hashlib.sha256(image.crop((0, physical_height - row['height'],
                                                        row['width'], physical_height)).tobytes()).hexdigest()
        if original_pixels_sha != cropped_pixels_sha:
            raise ValueError('Padding changed or moved original logical pixels')
        if row['role'] == 'mask':
            original_pixels = np.asarray(original)
            original_padded = np.asarray(image)
            derived = canonical_mask(original_padded)
            logical = derived[physical_height - row['height']:, :row['width']]
            mask_encoding = {'schema': 'troop_dds_canonical_mask_encoding/1',
                'policy': MASK_POLICY, 'shaderProof': mask_policy['shaderProof'],
                'policySource': mask_policy['policySource'],
                'originalSourceSHA256': row['oldSHA256'],
                'originalLogicalRGBA_SHA256': original_pixels_sha,
                'originalPaddedRGBA_SHA256': pixel_sha(original_padded),
                'originalLogicalRG_SHA256': pixel_sha(original_pixels[:, :, :2]),
                'derivedLogicalRGBA_SHA256': pixel_sha(logical),
                'derivedLogicalRG_SHA256': pixel_sha(logical[:, :, :2]),
                'derivedPhysicalRGBA_SHA256': pixel_sha(derived),
                'derivedBlue': 0, 'derivedAlpha': 255,
                'originalPaddingPreservesLogicalRGBA': True,
                'paddingTop': physical_height - row['height'], 'paddingRight': physical_width - row['width'],
                'encoderInputPreservesAllLogicalRGBA': False, 'sourceArtChanged': False}
            image = Image.fromarray(derived)
        image.save(padded, compress_level=1)
    image.close()
    original.close()
    if mask_encoding is not None:
        del original_pixels, original_padded, derived, logical
    if mask_encoding is not None:
        mask_encoding['derivedInputPNG_SHA256'] = sha(padded)
    encoded, timing = run_encoder(encoder, padded, out / 'encoder', format_name, backend, alpha_weight)
    encoded_sha = sha(encoded)
    info = dds_info(encoded)
    if (info['width'], info['height'], info['format']) != (physical_width, physical_height, format_name):
        raise ValueError('Encoded DDS metadata changed')
    quality = validate_page(path, encoded, row['role'])
    if sha(encoded) != encoded_sha:
        raise ValueError('Independent validation changed DDS header/payload bytes')
    if mask_encoding is not None:
        if sha(padded) != mask_encoding['derivedInputPNG_SHA256']:
            raise ValueError('Canonical mask encoder input changed')
        mask_encoding['ddsHeaderPayloadUnmodified'] = True
    if sha(path) != row['oldSHA256']:
        raise ValueError('Immutable source changed during encoding')
    return dict(row, target=str(Path(row['source']).with_suffix('.dds')).replace('\\', '/'),
                logicalWidth=row['width'], logicalHeight=row['height'],
                width=physical_width, height=physical_height,
                newSHA256=encoded_sha, format=format_name, dds=info, encoderTiming=timing,
                payloadBytes=info['payloadBytes'], logicalPixelSHA256=original_pixels_sha,
                paddingPreservesAllLogicalPixels=row['role'] != 'mask', maskEncoding=mask_encoding,
                quality=quality, benchmark=benchmark(path, encoded) if timing_probe else None)


def baseline_records(source, index_path, fingerprint):
    if sha(index_path) != fingerprint:
        raise ValueError('Baseline index changed from its agreed immutable hash')
    index = read_json(index_path)
    if index.get('schema') != 'troop_dds_baseline/1' or index.get('complete') is not True:
        raise ValueError('Baseline capture is incomplete')
    if source != (index_path.parent / 'art').resolve():
        raise ValueError('Art source is not the indexed immutable baseline')
    records = {}
    for row in index['records']:
        if not row['copy'].startswith('art/'):
            continue
        if (row['stableDuringCopy'] is not True or row['copyMatchesSource'] is not True
                or row['sourceSha256Before'] != row['sha256']
                or row['sourceSha256After'] != row['sha256']):
            raise ValueError('Unstable indexed source file')
        relative = row['copy'][4:]
        if relative != row['source'] or relative in records:
            raise ValueError('Ambiguous indexed art path')
        if sha(within(source, relative)) != row['sha256']:
            raise ValueError('Frozen art differs from index: ' + relative)
        records[relative] = row['sha256']
    return records


def logical_pixels(path, row):
    decoded = decode_dds_top_down(path)
    return decoded[row['height'] - row['logicalHeight']:, :row['logicalWidth']]


def design_scope(source, rows, records):
    """Bind scope to the committed census, rather than discovering new artwork."""
    design = Path(__file__).resolve().parent.parent / 'design'
    census_path, audit_path = design / 'ASSET_CENSUS.json', design / 'MANIFEST_REGISTRY_AUDIT.json'
    census, audit = read_json(census_path), read_json(audit_path)
    expected = {r['path']: r for r in census['assets']}
    if len(expected) != 983 or set(expected) != {r['source'] for r in rows}:
        raise ValueError('Source set differs from the exact committed 983-page census')
    for row in rows:
        original = expected[row['source']]
        if (row['oldSHA256'] != original['sha256'] or records.get(row['source']) != original['sha256']
                or [row['width'], row['height']] != original['dimensions']
                or row['role'] != original['role']):
            raise ValueError('Conversion source differs from committed census: ' + row['source'])
    metadata = {r['path']: r['sha256'] for key in ('manifests', 'hashInventories') for r in audit[key]}
    metadata.update({r['path']: r['sha256'] for r in audit['heraldryRegistries']
                     if Path(r['path']).name != 'standing-frames.tsv'})
    if len(metadata) != 168:
        raise ValueError('Unexpected committed metadata scope')
    for relative, fingerprint in metadata.items():
        if records.get(relative) != fingerprint or sha(within(source, relative)) != fingerprint:
            raise ValueError('Metadata source differs from committed audit: ' + relative)
    return {'censusSha256': sha(census_path), 'auditSha256': sha(audit_path),
            'baselineIndexSha256': census['baselineIndexSha256'], 'metadata': metadata}


def regenerate_metadata(source, candidate, mapping, scope=None):
    by_path = {row['source']: row for row in mapping}
    colour_hashes = {}
    for row in mapping:
        if row['role'] != 'colour':
            continue
        old = row['oldSHA256'].lower()
        if old in colour_hashes and colour_hashes[old]['newSHA256'] != row['newSHA256']:
            raise ValueError('Content-identical colour bytes produced different DDS identities')
        colour_hashes[old] = row
    changed, frames = [], {}
    for path in source.rglob('manifest.json'):
        manifest = read_json(path)
        if not isinstance(manifest.get('pages'), list):
            continue
        original = copy.deepcopy(manifest)
        sizes = {}
        for index, page in enumerate(manifest['pages']):
            for name_field, hash_field in (('name', 'sha256'), ('mask', 'maskSha256')):
                key = (path.parent / page[name_field]).relative_to(source).as_posix()
                row = by_path[key]
                if row['oldSHA256'].lower() != page[hash_field].lower():
                    raise ValueError('Original manifest hash mismatch: ' + key)
                if (row['logicalWidth'], row['logicalHeight']) != (page['width'], page['height']):
                    raise ValueError('Original manifest dimensions mismatch: ' + key)
                page[name_field] = Path(row['target']).name
                page[hash_field] = row['newSHA256'].upper()
            colour = by_path[(path.parent / original['pages'][index]['name']).relative_to(source).as_posix()]
            mask = by_path[(path.parent / original['pages'][index]['mask']).relative_to(source).as_posix()]
            if (colour['width'], colour['height']) != (mask['width'], mask['height']):
                raise ValueError('Paired DDS dimensions differ')
            page['width'], page['height'] = colour['width'], colour['height']
            sizes[index] = (colour['logicalWidth'], colour['logicalHeight'])
        table = path.with_name('frames.tsv')
        if sha(table).lower() != manifest['framesSha256'].lower():
            raise ValueError('Original frames.tsv manifest binding differs')
        frame_rows = validate_frames(table, sizes)
        if len(frame_rows) != manifest['normal'] + manifest['alternate']:
            raise ValueError('Manifest/frame counts differ')
        frames[path.parent.relative_to(source).as_posix()] = frame_rows
        target = within(candidate, path.relative_to(source))
        write_json(target, manifest)
        # Only listed page names/hashes and physical dimensions may change.
        reverted = copy.deepcopy(manifest)
        reverted['pages'] = original['pages']
        if reverted != original:
            raise ValueError('Non-art manifest metadata changed')
        changed.append({'source': path.relative_to(source).as_posix(),
                        'target': path.relative_to(source).as_posix(),
                        'oldSHA256': sha(path), 'newSHA256': sha(target),
                        'kind': 'atlas-manifest', 'framesPreserved': len(frame_rows)})
    # Preview's private banks and Border Rider action banks have frames.tsv but
    # no manifest. Their declared bottom-left rectangles receive the same gate.
    for table in source.rglob('frames.tsv'):
        bank = table.parent.relative_to(source).as_posix()
        if bank in frames:
            continue
        pages = {}
        for row in mapping:
            if Path(row['source']).parent.as_posix() == bank and row['role'] == 'colour':
                stem = Path(row['source']).stem
                if stem.startswith('page') and stem[4:].isdigit():
                    pages[int(stem[4:])] = (row['logicalWidth'], row['logicalHeight'])
        frames[bank] = validate_frames(table, pages)
    heraldry = 'BepInEx/plugins/ByzantineTeamHeraldry'
    for name in ('pairs.tsv', 'standing-pages.tsv', 'standing-rules.tsv'):
        relative = heraldry + '/' + name
        path, output = source / relative, candidate / relative
        lines = []
        for line in path.read_text(encoding='utf-8').splitlines(keepends=True):
            if not line.strip() or line.startswith('#'):
                lines.append(line)
                continue
            ending = '\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
            row = line.rstrip('\r\n').split('\t')
            if name == 'pairs.tsv':
                normal = colour_hashes[row[0].lower()]
                white = by_path[heraldry + '/' + row[1].replace('\\', '/')]
                if row[2].lower() != white['oldSHA256']:
                    raise ValueError('Companion white source hash differs')
                if (normal['logicalWidth'], normal['logicalHeight']) != (int(row[3]), int(row[4])):
                    raise ValueError('Companion source dimensions differ')
                if (normal['width'], normal['height']) != (white['width'], white['height']):
                    raise ValueError('Normal/white physical padding differs')
                row[0], row[1], row[2] = normal['newSHA256'], Path(row[1]).with_suffix('.dds').as_posix(), white['newSHA256']
                row[3], row[4] = str(normal['width']), str(normal['height'])
            elif name == 'standing-pages.tsv':
                for field in (1, 3):
                    page = by_path[heraldry + '/' + row[field].replace('\\', '/')]
                    if row[field + 1].lower() != page['oldSHA256']:
                        raise ValueError('Standing source page hash differs')
                    row[field], row[field + 1] = Path(row[field]).with_suffix('.dds').as_posix(), page['newSHA256']
            else:
                row[0] = colour_hashes[row[0].lower()]['newSHA256']
            lines.append('\t'.join(row) + ending)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(lines), encoding='utf-8', newline='')
        changed.append({'source': relative, 'target': relative, 'oldSHA256': sha(path),
                        'newSHA256': sha(output), 'kind': 'byte-identity-registry'})
    # The installed inventories also bind manifests and non-art companion files.
    # Preserve every non-art line exactly; migrate PNG names and changed hashes.
    inventory_paths = ('BepInEx/plugins/ByzantineBorderRiderActions/art/sha256.tsv',
                       'BepInEx/plugins/ByzantinePreview/units/Hoplite/assets.sha256')
    changed_by_path = {r['source']: r for r in changed}
    for relative in inventory_paths:
        path, output = source / relative, candidate / relative
        lines = []
        for line in path.read_text(encoding='utf-8').splitlines(keepends=True):
            if not line.strip() or line.startswith('#'):
                lines.append(line)
                continue
            ending = '\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
            fingerprint, name = line.rstrip('\r\n').split('\t')
            original = within(source, path.parent.relative_to(source) / name.replace('\\', '/'))
            if sha(original) != fingerprint.lower():
                raise ValueError('Original inventory reference differs: ' + name)
            key = original.relative_to(source).as_posix()
            if key in by_path:
                migrated = by_path[key]
                name = str(Path(name.replace('\\', '/')).with_suffix('.dds'))
                if '\\' in line:
                    name = name.replace('/', '\\')
                lines.append(migrated['newSHA256'] + '\t' + name + ending)
            elif key in changed_by_path:
                lines.append(changed_by_path[key]['newSHA256'] + '\t' + name + ending)
            else:
                lines.append(line)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(''.join(lines), encoding='utf-8', newline='')
        changed.append({'source': relative, 'target': relative, 'oldSHA256': sha(path),
                        'newSHA256': sha(output), 'kind': 'hash-inventory'})
    if scope is not None:
        if {r['source']: r['oldSHA256'] for r in changed} != scope['metadata']:
            raise ValueError('Regenerated metadata differs from the exact committed scope')
    return changed, frames


def page_reports(a, b, m, n, entries, logical_height):
    reports = []
    for index, entry in enumerate(entries):
        x, y, w, h = (entry[k] for k in ('x', 'y', 'width', 'height'))
        top = logical_height - y - h
        rect = (slice(top, top + h), slice(x, x + w))
        result = frame_report(a[rect], b[rect], m[rect], n[rect],
                              palettes=index in (0, len(entries) // 2, len(entries) - 1))
        result.update({k: entry[k] for k in entry if k not in ('x', 'y', 'width', 'height')})
        reports.append(result)
    return reports


def mask_exception_allowed(reports, format_name):
    failed = [r for r in reports if not r['passed']]
    return bool(failed) and format_name == 'BC3_UNORM' and all(
        failure in ('mask:redTeamTint', 'mask:greenChop') for r in failed for failure in r['failures'])


def gated_page(source, candidate, colour, mask, entries, out, encoder, backend, alpha_weight):
    a = np.asarray(Image.open(source / colour['source']).convert('RGBA'))
    b = logical_pixels(candidate / colour['target'], colour)
    m = np.asarray(Image.open(source / mask['source']).convert('RGBA'))
    n = logical_pixels(candidate / mask['target'], mask)
    reports = page_reports(a, b, m, n, entries, colour['logicalHeight'])
    if mask.get('maskEncoding') is not None:
        # The direct shader-R/G route never invokes historical B/A-driven fits or codec exceptions.
        return reports
    if not mask_exception_allowed(reports, mask['format']) or encoder is None:
        return reports
    # The author authorized this narrow fallback after a failed uniform BC3
    # control. The numerical gate is identical before and after the substitution.
    identity = hashlib.sha256(mask['source'].encode()).hexdigest()[:16]
    controls = out / 'quality-controls' / identity
    attempt = 1
    while controls.exists():
        controls = out / 'quality-controls' / (identity + '-retry-' + str(attempt))
        attempt += 1
    controls.mkdir(parents=True, exist_ok=False)
    def control(results, codec, fingerprint, settings):
        return {'schema': 'troop_dds_mask_codec_control/1', 'source': mask['source'],
                'sourceSHA256': mask['oldSHA256'], 'candidateSHA256': fingerprint,
                'format': codec, 'settings': settings, 'gateSettings': GATE_SETTINGS,
                'gateSettingsSHA256': GATE_SHA, 'passed': all(r['passed'] for r in results),
                'frames': results, 'actualShaderExecuted': False}
    failed_path = controls / 'failed-bc3.json'
    write_json(failed_path, control(reports, mask['format'], mask['newSHA256'], mask['encoderTiming']['settings']))
    row = dict(mask, width=mask['logicalWidth'], height=mask['logicalHeight'])
    replacement = convert_one(source, controls / 'work', encoder, row, backend, alpha_weight,
                              force_format='BC7_UNORM')
    generated = controls / 'work/encoder' / (Path(mask['source']).stem + '.dds')
    n = logical_pixels(generated, replacement)
    reports = page_reports(a, b, m, n, entries, colour['logicalHeight'])
    passed_path = controls / 'successful-bc7.json'
    write_json(passed_path, control(reports, replacement['format'], replacement['newSHA256'],
                                   replacement['encoderTiming']['settings']))
    if not all(r['passed'] for r in reports):
        raise ValueError('BC7 mask exception also failed unchanged fidelity bounds: ' + mask['source'])
    target = candidate / mask['target']
    shutil.copy2(generated, target)
    mask.update(replacement)
    mask['codecException'] = {'reason': 'Uniform BC3 failed frame-visible R/G bounds; BC7 passed the identical gate',
        'settings': replacement['encoderTiming']['settings'],
        'failedControl': {'source': failed_path.relative_to(out).as_posix(), 'sha256': sha(failed_path)},
        'successfulControl': {'source': passed_path.relative_to(out).as_posix(), 'sha256': sha(passed_path)}}
    if sha(target) != mask['newSHA256']:
        raise ValueError('BC7 exception copy differs')
    partial_path = out / 'mapping-partial.json'
    if partial_path.is_file():
        partial = read_json(partial_path)
        matches = [index for index, row in enumerate(partial['files']) if row['source'] == mask['source']]
        if len(matches) != 1:
            raise ValueError('Exception does not match exactly one partial mapping row')
        partial['files'][matches[0]] = dict(mask)
        write_json(partial_path, partial)
    generated.unlink()
    (controls / 'work/padded-input' / Path(mask['source']).name).unlink()
    return reports


def validate_frame_fidelity(source, candidate, mapping, frames, out, encoder=None, backend='gpu', alpha_weight=32):
    by_path = {r['source']: r for r in mapping}
    count, failed = 0, []
    with (out / 'frame-quality.jsonl').open('w', encoding='utf-8') as report:
        for bank, entries in frames.items():
            grouped = defaultdict(list)
            for entry in entries:
                grouped[entry['page']].append(entry)
            for page, page_frames in grouped.items():
                colour = by_path[bank + '/page' + str(page) + '.png']
                mask = by_path[bank + '/page' + str(page) + '_m.png']
                for result in gated_page(source, candidate, colour, mask, page_frames, out, encoder, backend, alpha_weight):
                    result.update(bank=bank, page=page)
                    report.write(json.dumps(result, separators=(',', ':')) + '\n')
                    count += 1
                    if not result['passed']:
                        failed.append({k: result[k] for k in ('bank', 'page', 'slot', 'alternate', 'failures')})
    result = {'frameCount': count, 'failedFrameCount': len(failed), 'failures': failed,
              'limits': LIMITS, 'passed': not failed, 'actualShaderExecuted': False}
    write_json(out / 'frame-quality-summary.json', result)
    if failed:
        raise ValueError('Frame-local fidelity gate failed for ' + str(len(failed)) + ' frames; inspect frame-quality report')
    return result


def validate_pairs_and_standing(source, candidate, mapping, out, encoder=None, backend='gpu', alpha_weight=32):
    by_path = {row['source']: row for row in mapping}
    by_hash = {row['oldSHA256']: row for row in mapping if row['role'] == 'colour'}
    root = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    standing_rectangles, standing_names = defaultdict(list), {}
    for line in (source / root / 'standing-frames.tsv').read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            fields = line.split('\t')
            if len(fields) != 8:
                raise ValueError('Invalid standing frame schema')
            x, y, width, height = map(int, fields[2:6])
            if not all(math.isfinite(float(v)) for v in fields[6:8]):
                raise ValueError('Invalid standing pivot')
            standing_rectangles[fields[0]].append({'x': x, 'y': y, 'width': width,
                                                  'height': height, 'facing': int(fields[1])})
    for line in (source / root / 'standing-pages.tsv').read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            fields = line.split('\t')
            standing_names[root + fields[1]] = fields[0]
    failures, pair_count, facing_count = [], 0, 0
    with (out / 'paired-alpha-quality.jsonl').open('w', encoding='utf-8') as report:
        for line in (source / root / 'pairs.tsv').read_text(encoding='utf-8').splitlines():
            if not line or line.startswith('#'):
                continue
            fields = line.split('\t')
            normal, white = by_hash[fields[0].lower()], by_path[root + fields[1]]
            a = np.asarray(Image.open(source / normal['source']).convert('RGBA'))
            b = np.asarray(Image.open(source / white['source']).convert('RGBA'))
            n = logical_pixels(candidate / normal['target'], normal)
            w = logical_pixels(candidate / white['target'], white)
            result = paired_alpha_report(a, b, n, w)
            entries = standing_rectangles[standing_names[normal['source']]]
            # White companion RGB and alpha receive frame-local matte/shape
            # bounds too, independently of normal/white paired-alpha agreement.
            white_frames = page_reports(b, w, np.zeros_like(b), np.zeros_like(w),
                                        entries, white['logicalHeight'])
            result['whiteFrames'] = white_frames
            result['passed'] = result['passed'] and all(r['passed'] for r in white_frames)
            result.update(normal=normal['source'], white=white['source'])
            pair_count += 1
            report.write(json.dumps(result, separators=(',', ':')) + '\n')
            if not result['passed']:
                failures.append({'normal': normal['source'], 'white': white['source'], 'kind': 'paired-alpha'})
            del a, b, n, w
    pages = {}
    for line in (source / root / 'standing-pages.tsv').read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            fields = line.split('\t')
            pages[fields[0]] = (by_path[root + fields[1]], by_path[root + fields[3]])
    grouped = defaultdict(list)
    for line in (source / root / 'standing-frames.tsv').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        fields = line.split('\t')
        if len(fields) != 8:
            raise ValueError('Invalid standing frame schema')
        grouped[fields[0]].append(fields)
    with (out / 'standing-frame-quality.jsonl').open('w', encoding='utf-8') as report:
        for name, entries in grouped.items():
            colour, mask = pages[name]
            if {int(entry[1]) for entry in entries} != set(range(8)) or len(entries) != 8:
                raise ValueError('Standing page does not have exactly eight facings')
            page_entries = []
            for fields in entries:
                x, y, width, height = map(int, fields[2:6])
                if (x < 0 or y < 0 or width <= 0 or height <= 0 or
                        x + width > colour['logicalWidth'] or y + height > colour['logicalHeight']):
                    raise ValueError('Standing frame outside original logical page')
                page_entries.append({'x': x, 'y': y, 'width': width, 'height': height, 'facing': int(fields[1])})
            for result in gated_page(source, candidate, colour, mask, page_entries, out, encoder, backend, alpha_weight):
                result.update(bank=name)
                report.write(json.dumps(result, separators=(',', ':')) + '\n')
                facing_count += 1
                if not result['passed']:
                    failures.append({'bank': name, 'facing': result['facing'], 'kind': 'standing-frame',
                                     'failures': result['failures']})
    result = {'pairCount': pair_count, 'standingFacingCount': facing_count,
              'failedCount': len(failures), 'failures': failures, 'passed': not failures}
    write_json(out / 'companion-quality-summary.json', result)
    if failures:
        raise ValueError('Paired or standing frame fidelity gate failed; inspect companion quality reports')
    return result


def registry_identity_gate(source, candidate, mapping):
    """Mirror unchanged Heraldry duplicate and exact-folder rule contracts."""
    root = 'BepInEx/plugins/ByzantineTeamHeraldry/'
    def rows(tree, name):
        return [line.split('\t') for line in (tree / root / name).read_text(encoding='utf-8').splitlines()
                if line and not line.startswith('#')]
    original_pairs, new_pairs = rows(source, 'pairs.tsv'), rows(candidate, 'pairs.tsv')
    signatures = {}
    for fields in new_pairs:
        signature = (fields[2], int(fields[3]), int(fields[4]))
        if fields[0] in signatures and signatures[fields[0]] != signature:
            raise ValueError('Distinct PNG identities collapsed into ambiguous Heraldry companion hashes')
        signatures[fields[0]] = signature
    old_pairs = {row[0] for row in original_pairs}
    by_new = defaultdict(list)
    for row in mapping:
        if row['role'] == 'colour':
            by_new[row['newSHA256']].append(row)
            if (row['oldSHA256'] in old_pairs) != (row['newSHA256'] in signatures):
                raise ValueError('DDS identity collapse changed paired-art registry membership: ' + row['source'])
    pages = rows(candidate, 'standing-pages.tsv')
    if len({r[0] for r in pages}) != len(pages):
        raise ValueError('Duplicate standing page key')
    original_rules, rules = rows(source, 'standing-rules.tsv'), rows(candidate, 'standing-rules.tsv')
    if [r[1:] for r in original_rules] != [r[1:] for r in rules]:
        raise ValueError('Standing ambiguity selectors or exact folder contexts changed')
    for index, r in enumerate(rules):
        if len(r) != 6 or not r[5].startswith('units/') or int(r[2]) < 0 or int(r[3]) < int(r[2]):
            raise ValueError('Invalid migrated standing rule')
        for old in rules[:index]:
            if (old[0] == r[0] and old[5] == r[5] and old[1] == r[1]
                    and int(old[2]) <= int(r[3]) and int(r[2]) <= int(old[3]) and old[4] != r[4]):
                raise ValueError('DDS identity collapse introduced ambiguous standing binding')
    # A previously undeclared page must not acquire a rule just because its DDS
    # bytes match another source; native Capture uses hash AND exact context.
    for members in by_new.values():
        for row in members:
            parts = Path(row['source']).parts
            if 'units' not in parts:
                continue
            context = '/'.join(parts[parts.index('units'):-1])
            before = {tuple(r[1:]) for r in original_rules if r[0] == row['oldSHA256'] and r[5] == context}
            after = {tuple(r[1:]) for r in rules if r[0] == row['newSHA256'] and r[5] == context}
            if before != after:
                raise ValueError('DDS identity collapse changed a context-bound standing selector: ' + row['source'])
    collapses = [{'newSHA256': fingerprint, 'oldSHA256': sorted({r['oldSHA256'] for r in members}),
                  'paths': [r['source'] for r in members]}
                 for fingerprint, members in sorted(by_new.items()) if len({r['oldSHA256'] for r in members}) > 1]
    return {'passed': True, 'newIdentityCollapseGroups': len(collapses), 'collapses': collapses,
            'duplicatePairsCompatible': True, 'standingFolderAndAmbiguitySelectorsPreserved': True}


def load_colour_cache(index_path, fingerprint, rows):
    if not fingerprint or sha(index_path) != fingerprint:
        raise ValueError('Colour-cache index must have its exact Root-approved SHA256')
    index = read_json(index_path)
    helper_path = Path(__file__).resolve().parent.parent / 'release/colour_cache.py'
    helper_raw = helper_path.read_bytes()
    declared = index.get('helperSource', {})
    if (declared.get('source') != 'runtime/troop-dds-20261012/release/colour_cache.py'
            or declared.get('sha256') != hashlib.sha256(helper_raw).hexdigest()
            or declared.get('bytes') != len(helper_raw)):
        raise ValueError('Colour-cache verifier differs from the committed stage source')
    helper = ModuleType('direct_conversion_colour_cache')
    helper.__file__ = str(helper_path)
    exec(compile(helper_raw, str(helper_path), 'exec'), helper.__dict__)
    planned_rows = [dict(row, target=Path(row['source']).with_suffix('.dds').as_posix(),
                        logicalWidth=row['width'], logicalHeight=row['height'],
                        width=(row['width'] + 3) // 4 * 4, height=(row['height'] + 3) // 4 * 4)
                    for row in rows]
    cache = helper.load_cache(index_path, planned_rows)
    if sha(index_path) != fingerprint or cache['binding']['sha256'] != fingerprint:
        raise ValueError('Colour-cache index changed during validation')
    return cache


def batch(source, output, encoder, backend, alpha_weight, records, pin, rows, scope, environment,
          colour_cache=None):
    expected_bytes = sum(((r['width'] + 3) // 4) * ((r['height'] + 3) // 4) * 16 + 148 for r in rows)
    if shutil.disk_usage(output).free < expected_bytes + 4 * 1024 ** 3:
        raise ValueError('Insufficient space for candidate DDS plus 4-GiB reserve')
    candidate = output / 'art'
    candidate.mkdir()
    converted = {row['source'] for row in rows}
    for relative, fingerprint in records.items():
        if relative in converted:
            continue
        target = within(candidate, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, target)
        if sha(target) != fingerprint:
            raise ValueError('Non-art bytes changed during capture copy')
    mapping, cache, reused_colours, encoder_invocations = [], {}, set(), 0
    colour_entries = colour_cache['entries'] if colour_cache else {}
    if colour_cache:
        environment['colourCache'] = colour_cache['binding']
    for index, row in enumerate(rows):
        if shutil.disk_usage(output).free < 4 * 1024 ** 3:
            raise ValueError('Conversion stopped before the 4-GiB free-space reserve')
        if row['source'] not in records or records[row['source']] != row['oldSHA256']:
            raise ValueError('Conversion input not bound to canonical capture')
        cache_key = (row['oldSHA256'], row['role'])
        if cache_key in cache:
            prior = cache[cache_key]
            result = dict(prior, source=row['source'],
                          target=Path(row['source']).with_suffix('.dds').as_posix(),
                          reusedExactSourceIdentity=prior['source'])
        elif row['role'] != 'mask' and row['oldSHA256'] in colour_entries:
            entry = colour_entries[row['oldSHA256']]
            prior = copy.deepcopy(entry['row'])
            if (entry['sourceSHA256'] != row['oldSHA256'] or prior.get('oldSHA256') != row['oldSHA256']
                    or prior['role'] != row['role'] or prior['format'] != 'BC7_UNORM'
                    or (prior['logicalWidth'], prior['logicalHeight']) != (row['width'], row['height'])
                    or sha(entry['candidatePath']) != entry['candidateSHA256']
                    or prior['newSHA256'] != entry['candidateSHA256']
                    or dds_info(entry['candidatePath']) != prior['dds']):
                raise ValueError('Reused colour differs from exact original-source/layout/DDS identity')
            for historical in ('corpusRepair', 'codecException', 'priorEncoderTiming', 'reusedExactSourceIdentity'):
                prior.pop(historical, None)
            result = dict(prior, source=row['source'], target=Path(row['source']).with_suffix('.dds').as_posix(),
                colourCache={'sourceSHA256': entry['sourceSHA256'], 'proofSHA256': entry['proofSHA256']},
                quality=validate_page(source / row['source'], entry['candidatePath'], row['role']))
            cache[cache_key] = result
            reused_colours.add(row['oldSHA256'])
        else:
            work = output / 'work' / str(index)
            result = convert_one(source, work, encoder, row, backend, alpha_weight,
                                 mask_policy=environment.get('maskPolicy'))
            encoder_invocations += 1
            cache[cache_key] = result
        target = within(candidate, result['target'])
        target.parent.mkdir(parents=True, exist_ok=True)
        if cache_key in cache and 'reusedExactSourceIdentity' in result:
            shutil.copy2(candidate / cache[cache_key]['target'], target)
        elif result.get('colourCache'):
            prior_path = colour_entries[row['oldSHA256']]['candidatePath']
            shutil.copy2(prior_path, target)
            if sha(prior_path) != result['newSHA256'] or sha(target) != result['newSHA256']:
                raise ValueError('Fresh colour-cache copy changed exact DDS bytes')
        else:
            generated = work / 'encoder' / (Path(row['source']).stem + '.dds')
            shutil.copy2(generated, target)
            if sha(target) != result['newSHA256']:
                raise ValueError('Candidate copy differs')
            # Only positively identified generated private temporary files are
            # removed. Logs and the final candidate remain; no recursive cleanup.
            generated.unlink()
            (work / 'padded-input' / Path(row['source']).name).unlink()
        mapping.append(result)
        write_json(output / 'conversion-progress.json', {'completed': index + 1, 'total': len(rows),
                   'uniqueEncodes': len(cache), 'latest': result['target']})
        print('CONVERT', index + 1, '/', len(rows), result['format'], result['target'], flush=True)
    metadata, frames = regenerate_metadata(source, candidate, mapping, scope)
    if colour_cache and reused_colours != set(colour_entries):
        raise ValueError('Not all exact reviewed colour-cache source identities were reused')
    environment['encoderInvocations'] = encoder_invocations
    environment['reusedColourSourceIdentities'] = len(reused_colours)
    write_json(output / 'mapping-partial.json', {'schema': 'troop_dds_conversion/1',
                'complete': False, 'files': mapping, 'metadata': metadata, 'encoder': pin,
                'designScope': scope, 'backend': backend, 'encoderEnvironment': environment,
                'colourCache': colour_cache['binding'] if colour_cache else None})
    return finish(source, output, encoder, backend, alpha_weight, records, pin, mapping, scope,
                  environment, len(cache), frames)


def finish(source, output, encoder, backend, alpha_weight, records, pin, mapping, scope,
           environment, unique_encodes, frames):
    policy = environment.get('maskPolicy')
    require_policy(policy)
    if shader_policy(policy['shaderProof']['path']) != policy:
        raise ValueError('Current shader proof changed during conversion')
    for row in mapping:
        if row['role'] == 'mask':
            require_encoding(row, policy)
    candidate = output / 'art'
    converted = {row['source'] for row in mapping}
    quality = validate_frame_fidelity(source, candidate, mapping, frames, output, encoder, backend, alpha_weight)
    companions = validate_pairs_and_standing(source, candidate, mapping, output, encoder, backend, alpha_weight)
    # Codec exceptions change DDS hashes, so freeze all registries/manifests only
    # after the final passing page controls.
    metadata, _ = regenerate_metadata(source, candidate, mapping, scope)
    identities = registry_identity_gate(source, candidate, mapping)
    preserved = {relative: fingerprint for relative, fingerprint in records.items()
                 if relative not in converted and relative not in {row['source'] for row in metadata}}
    for relative, fingerprint in preserved.items():
        if sha(candidate / relative) != fingerprint:
            raise ValueError('Protected non-art output changed')
    for relative, fingerprint in records.items():
        if sha(source / relative) != fingerprint:
            raise ValueError('Immutable source changed during conversion')
    for row in mapping:
        if sha(candidate / row['target']) != row['newSHA256'] or dds_info(candidate / row['target']) != row['dds']:
            raise ValueError('Final candidate DDS bytes/header changed after comparison')
    plan = {'schema': 'troop_dds_conversion/1', 'complete': True, 'files': mapping, 'metadata': metadata,
            'preserved': preserved, 'quality': quality, 'encoder': pin, 'backend': backend,
            'designScope': scope, 'encoderEnvironment': environment,
            'maskPolicy': MASK_POLICY, 'maskShaderProof': policy['shaderProof'],
            'maskPolicySource': policy['policySource'],
            'colourCache': environment.get('colourCache'),
            'gateSettings': GATE_SETTINGS, 'gateSettingsSHA256': GATE_SHA,
            'uniqueEncodes': unique_encodes, 'sourcePngRetainedInCapture': True,
            'companionQuality': companions,
            'identityQuality': identities,
            'unchangedFrameTables': True,
            'padding': 'Right/top only in Unity bottom-left coordinates: original RGBA and colour input transparent; canonical mask input R/G unchanged, B0/A255 including padding',
            'installed': False, 'liveAcceptance': 'PENDING'}
    write_json(output / 'mapping.json', plan)
    return plan


def finalize(source, output, encoder, backend, alpha_weight, records, pin, rows, scope, environment, repair_page=None):
    if shutil.disk_usage(output).free < 4 * 1024 ** 3:
        raise ValueError('Finalize requires the 4-GiB free-space reserve')
    if (output / 'mapping.json').exists():
        raise ValueError('A complete candidate cannot be modified by finalize')
    partial = read_json(output / 'mapping-partial.json')
    if (partial.get('schema') != 'troop_dds_conversion/1' or partial.get('complete') is not False
            or partial.get('encoder') != pin or partial.get('designScope') != scope):
        raise ValueError('Partial output is not bound to the exact source/audit/encoder')
    mapping = partial['files']
    policy = environment.get('maskPolicy')
    if any(row['role'] == 'mask' for row in mapping):
        require_policy(policy)
        if partial.get('encoderEnvironment', {}).get('maskPolicy') != policy:
            raise ValueError('Partial output is not a canonical shader-R/G conversion')
    expected = {r['source']: r for r in rows}
    if len(mapping) != len(expected) or {r['source'] for r in mapping} != set(expected):
        raise ValueError('Incomplete or foreign partial candidate source set')
    if repair_page is None or repair_page == '':
        repair_pages = []
    elif isinstance(repair_page, str):
        repair_pages = [repair_page]
    elif isinstance(repair_page, (list, tuple)):
        repair_pages = list(repair_page)
    else:
        raise ValueError('Explicit repair pages must be exact PNG source strings')
    requested = {}
    for page in repair_pages:
        if not isinstance(page, str) or page not in expected:
            raise ValueError('Explicit repair page is outside the committed census')
        original = expected[page]
        identity = (original['oldSHA256'], original['role'])
        aliases = [row for row in mapping if (row['oldSHA256'], row['role']) == identity]
        if any('colourCache' in row for row in aliases):
            raise ValueError('Explicit repair cannot reencode a fixed colour-cache identity')
        requested.setdefault(identity, page)
    repair_pages = list(requested.values())
    candidate = output / 'art'
    metadata_paths = set(scope['metadata'])
    targets = set()
    for row in mapping:
        old = expected[row['source']]
        target = Path(row['source']).with_suffix('.dds').as_posix()
        if (row['oldSHA256'] != old['oldSHA256'] or row['target'] != target
                or (row['logicalWidth'], row['logicalHeight']) != (old['width'], old['height'])
                or (row['width'], row['height']) != ((old['width'] + 3) // 4 * 4, (old['height'] + 3) // 4 * 4)
                or row['role'] != old['role'] or target in targets):
            raise ValueError('Partial row differs from the exact conversion input')
        targets.add(target)
        path = within(candidate, target)
        info = dds_info(path)
        if (sha(path) != row['newSHA256'] or info != row['dds']
                or (info['width'], info['height'], info['format']) != (row['width'], row['height'], row['format'])):
            raise ValueError('Partial candidate bytes/header changed: ' + target)
        if row['role'] != 'mask' and row['format'] != 'BC7_UNORM':
            raise ValueError('Partial colour/white page changed from BC7')
        if row['role'] == 'mask':
            require_encoding(row, policy)
            if row.get('codecException'):
                raise ValueError('Canonical R/G route cannot import historical codec-exception claims')
        if row.get('codecException'):
            controls = row['codecException']
            reports = []
            for key in ('failedControl', 'successfulControl'):
                receipt = within(output, controls[key]['source'])
                if sha(receipt) != controls[key]['sha256']:
                    raise ValueError('Partial codec receipt changed')
                reports.append(read_json(receipt))
            if (reports[0]['passed'] is not False or reports[1]['passed'] is not True
                    or reports[0]['format'] != 'BC3_UNORM' or reports[1]['format'] != 'BC7_UNORM'
                    or any(r['sourceSHA256'] != row['oldSHA256'] or r['gateSettingsSHA256'] != GATE_SHA for r in reports)
                    or reports[1]['candidateSHA256'] != row['newSHA256']):
                raise ValueError('Partial codec exception lost exact source/gate binding')
    originals = set(records) - set(expected)
    if {p.relative_to(candidate).as_posix() for p in candidate.rglob('*') if p.is_file()} != targets | originals:
        raise ValueError('Partial art tree contains missing or undeclared files')
    for relative in originals - metadata_paths:
        if sha(within(candidate, relative)) != records[relative]:
            raise ValueError('Partial protected non-art bytes changed')
    for repair_page in repair_pages:
        row = next(r for r in mapping if r['source'] == repair_page)
        work = output / 'work' / ('repair-' + str(time.time_ns()))
        replacement = convert_one(source, work, encoder, expected[repair_page], backend, alpha_weight,
                                  mask_policy=policy)
        generated = work / 'encoder' / (Path(repair_page).stem + '.dds')
        # CaptureBytes registries identify exact source bytes. Keep all copies
        # of that same source identity coherent with this one explicit repair.
        aliases = [r for r in mapping if r['oldSHA256'] == row['oldSHA256'] and r['role'] == row['role']]
        for alias in aliases:
            revised = dict(replacement, source=alias['source'], target=alias['target'],
                repairControl={'requestedSource': repair_page, 'priorSHA256': alias['newSHA256'],
                               'sourceSHA256': alias['oldSHA256'], 'gateSettingsSHA256': GATE_SHA})
            shutil.copy2(generated, candidate / revised['target'])
            if sha(candidate / revised['target']) != revised['newSHA256']:
                raise ValueError('Explicit source-identity repair copy differs')
            alias.clear(); alias.update(revised)
        partial['files'] = mapping
        write_json(output / 'mapping-partial.json', partial)
        generated.unlink()
        (work / 'padded-input' / Path(repair_page).name).unlink()
    # Preserve failed reports before a full fresh comparison overwrites them.
    for name in ('frame-quality.jsonl', 'frame-quality-summary.json', 'paired-alpha-quality.jsonl',
                 'standing-frame-quality.jsonl', 'companion-quality-summary.json'):
        path = output / name
        if path.exists():
            path.rename(output / (name + '.prior-' + str(time.time_ns())))
    _, frames = regenerate_metadata(source, candidate, mapping, scope)
    return finish(source, output, encoder, backend, alpha_weight, records, pin, mapping, scope,
                  partial['encoderEnvironment'], len({r['oldSHA256'] for r in mapping}), frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('inventory', 'probe', 'convert', 'finalize'))
    parser.add_argument('--source', required=True, help='Complete immutable baseline art root')
    parser.add_argument('--out', required=True, help='Fresh isolated output outside source/game')
    parser.add_argument('--encoder')
    parser.add_argument('--page', action='append', help='Exact PNG source: one probe input or repeatable finalize repairs')
    parser.add_argument('--backend', choices=('cpu', 'gpu'), default='cpu')
    parser.add_argument('--alpha-weight', type=float, default=32)
    parser.add_argument('--mask-shader-proof', help='Exact current installed Unlit/TeamColour comparison JSON')
    parser.add_argument('--colour-cache', type=Path, help='Optional separately reviewed 49-colour cache index')
    parser.add_argument('--colour-cache-sha', help='Exact Root-approved colour-cache index SHA256')
    parser.add_argument('--index', help='Canonical baseline index, convert mode only')
    parser.add_argument('--baseline-sha', help='Agreed SHA256 of the complete baseline index')
    args = parser.parse_args()
    source, output = Path(args.source).resolve(), Path(args.out).resolve()
    if output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError('Conversion output and immutable source must be disjoint')
    if args.mode == 'finalize':
        if not output.is_dir():
            raise ValueError('Finalize requires an existing isolated partial output')
    else:
        output.mkdir(parents=True, exist_ok=False)
    if args.mode == 'probe':
        if not args.page or len(args.page) != 1:
            raise ValueError('Probe requires exactly one --page')
        args.page = args.page[0]
        path = within(source, args.page)
        width, height = png_size(path)
        rows = [{'source': args.page, 'oldSHA256': sha(path), 'width': width, 'height': height,
                 'role': page_role(path),
                 'blockAligned': width % 4 == 0 and height % 4 == 0}]
    else:
        rows = discover(source)
        if args.mode == 'finalize' and args.page:
            expected_pages = {row['source'] for row in rows}
            if any(page not in expected_pages for page in args.page):
                raise ValueError('Explicit repair page is outside the committed census')
    if args.mode != 'finalize':
        write_json(output / 'inventory.json', {'schema': 'troop_dds_source_inventory/1', 'files': rows,
                    'unaligned': [r['source'] for r in rows if not r['blockAligned']]})
    if args.mode == 'inventory':
        print('INVENTORY:', len(rows), 'PNGs;', sum(not r['blockAligned'] for r in rows), 'unaligned')
        return
    if not args.encoder or (args.mode == 'probe' and not args.page):
        raise ValueError('Conversion requires pinned --encoder; probe also requires --page')
    pin = read_json(Path(__file__).with_name('encoder-pin.json'))
    encoder = Path(args.encoder).resolve()
    if sha(encoder) != pin['sha256']:
        raise ValueError('Encoder differs from the verified official Microsoft pin')
    adapters = None
    if args.backend == 'gpu':
        result = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
            'Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,DriverDate | ConvertTo-Json -Compress'],
            capture_output=True, text=True, check=True)
        adapters = json.loads(result.stdout)
    environment = {'gpuAdapters': adapters, 'adapterIndex': 0 if args.backend == 'gpu' else None,
                   'encoderSha256': pin['sha256'], 'alphaWeight': args.alpha_weight,
                   'crossGpuDriverBitwiseReproducibilityClaimed': False}
    if any(row['role'] == 'mask' for row in rows):
        if not args.mask_shader_proof:
            raise ValueError('Masks require --mask-shader-proof for the explicit canonical R/G policy')
        environment['maskPolicy'] = shader_policy(args.mask_shader_proof)
    if args.mode in ('convert', 'finalize'):
        if not args.index or not args.baseline_sha:
            raise ValueError('Full conversion requires immutable --index and --baseline-sha')
        records = baseline_records(source, Path(args.index).resolve(), args.baseline_sha)
        scope = design_scope(source, rows, records)
        if scope['baselineIndexSha256'] != args.baseline_sha:
            raise ValueError('Committed census references a different capture')
        runner = batch if args.mode == 'convert' else finalize
        extra = {'repair_page': args.page} if args.mode == 'finalize' else {}
        if bool(args.colour_cache) != bool(args.colour_cache_sha):
            raise ValueError('Colour cache requires both index path and SHA256')
        if args.colour_cache:
            cache = load_colour_cache(args.colour_cache, args.colour_cache_sha, rows)
            environment['colourCache'] = cache['binding']
            if args.mode == 'convert':
                extra['colour_cache'] = cache
        result = runner(source, output, encoder, args.backend, args.alpha_weight, records, pin, rows, scope, environment, **extra)
        print('CONVERSION PASS:', len(result['files']), 'DDS files;', result['uniqueEncodes'], 'unique encodes')
        return
    row = next(r for r in rows if r['source'] == args.page)
    report = convert_one(source, output, encoder, row, args.backend, args.alpha_weight, timing_probe=True,
                         mask_policy=environment.get('maskPolicy'))
    write_json(output / 'probe.json', {'schema': 'troop_dds_probe/1', 'encoder': pin, 'file': report,
                                      'encoderEnvironment': environment,
                                      'installed': False, 'liveAcceptance': 'PENDING'})
    print('PROBE:', report['format'], report['encoderTiming'], report['benchmark']['medianSeconds'])


if __name__ == '__main__':
    main()
