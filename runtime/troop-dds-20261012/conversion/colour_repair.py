"""Exact reviewed Vanguard colour composition; no encoder or game operation.

Validation is read-only. Assembly requires an explicit committed-source recipe,
creates one fresh private DDS, and proves bytes, pixels and unchanged colour
frame gates. Fixed-mask failures remain separate; no corpus/live acceptance.
"""
import sys
sys.dont_write_bytecode = True
import argparse, hashlib, importlib.util, io, json, math, os, re, stat, struct, types
from collections import Counter
from pathlib import Path

SCHEMA = 'troop_dds_colour_repair_recipe/1'
SOURCE = 'BepInEx/plugins/ByzantineUnits/units/Vanguard/shields/triangular/diagonal_gold/body_skirmisher/page0.png'
CODEC_ORIGINAL_SHA = 'e78316766594da52ed9b393b234e15fdb96494936541b1cb107801930fa6850f'
QUALITY_SHA = '325b16559ba9a57d33f0f078b1391afbe42e03c28a5742ee888d3def029fa492'
GATE_SHA = '5e218c49d970e7aee298c7443ffbb0bbec5ebc7d56e5224353a72634db6843c3'
VIRTUAL_RGBA_SHA = '0f5f3dccd27e612acadd071223276e126350626317dfab8f539e835705914ce2'
PINS = {
    'baselineIndex': '43343f686598ff6fa44f3c2792f3aeeabfcef693c870054467255f0d95a43064',
    'sourceColour': '54383f9d0a713b4747f2fb3ebd3718f501e7f114b0812386437b99c574989c7a',
    'sourceMask': '3193017822761040d128a38a6c5ff7c3d1ee33f1797e61a6b0d4c610176cb465',
    'fixedMaskDDS': 'aad5e4f0c1a75c4e6feb5d99f781d70267806d0d128aebb4565a60d5fc9cf766',
    'frames': 'ebb1e595b3b751da2f41b08e46e5da4bd3d5165716f74eef8dfd98424582e315',
    'virtualReport': 'd2444616d1c575a441a938b447f894c063f0d3ffb3006a85f4f8f25fff994bea',
    'winningGrid': '97c1246a92ceeb81cf901cace38ed7d4c4cf14fd86dadb86ac57895a90ce6b52',
    'winningSpecial': 'b24faeb3d18374b73083d6e739531b4b7cae6eeda6f8f93d1eece1300e8680f3',
    'winningFrames': '111d93229a19452b70e50c022ddd8c070efdbf65b08383e0f7285efe827045db',
    'virtualPixelProof': '943bea0bafe9f27c94f0d293abae3160536d85518c6e9af0bb0f37149a61120d',
    'fitReport': 'bf8cc0a6aae172489c448b8d240ee0a2a3c86ba7af56c2f0524713ff8ed7a2e9',
    'fitCandidates': '5f8f71429a33d8a8c714340dafd892afc5be36969861b15673a3c8c5396bb872',
    'sourceBlocks': '096e1bc324fe141a3007c0602049bdad961c6d5a5266832024e32ce771866fa1',
    'tinyCpuReport': '70d194da49b2df2cac31f02a7ad9bae892476ca5f29bc8f5517d25b22ffde53f',
    'tinyGpuReport': '559901d44de09f19a90f217c36c7e2c5978f0c884d0ac4ad6b42464f7c34c163',
    'tinySource': '5fa742445f7e0973375329735f17b5efefd1380ff5fb6e873a450cfde8a07961',
    'priorMode5': '36df872d1de9dd5bef0a54b68cd1b1b18d26c3c6202e4cd9292a163d02cd0e3c',
    'priorMode4': '6f0566d0b80244dd00cfa1710708833b2c1f4c946c0b66c6897cdb95c62baa45',
    'quality': QUALITY_SHA,
    'virtualBindings': '2138e3230d10a6292dfecf8aa69207bb6384edb435261c58370de6b052c996c9',
    'fitBindingsBefore': '3b61f028f1264dbb456d10c4b5f0b682d58048b7a7ff2f674dcfb6a855cb07be',
    'fitBindingsAfter': '3b61f028f1264dbb456d10c4b5f0b682d58048b7a7ff2f674dcfb6a855cb07be',
    'bankManifest': '264d2b0ebdc0da42d49e74f77c220a87d13109f1206a618291ba05fc2abb7eba',
    'contextPage1Colour': 'e3fae253f8347a66193dbca66fe6032819cd53d361c2b4aad34a96bbd15279f2',
    'contextPage1Mask': 'c3c4dd3f168b8be092822bccb919ed46efd3b084540a2db618d98d3e45bcac65',
}
FULL_NAMES = ('production-aw32', 'aw1-x', 'aw4-x', 'aw32-x')
TINY_NAMES = ('cpu-x', 'aw8-x', 'aw16-x', 'aw64-x')
FULL_PINS = ('0c5fd8b64f57bb41c9bac4733d088c73789b22527391544b914dd6d1853faeec',
             'e62ae8990d2f26f1599805dfc2b5ab171215a32cf515709de97422effe7d2733',
             '0bd1f81198e4a7699bf69cde7570128d5d77d20677f6a45f9b9bfd6f1fa2cbb2',
             '07eab1ae1c1d60ac04f28164b7477103794f138bed32f5284e377ddfb45bbd69')
ENCODER_SHA = '563d9eca9882207438fe9bf39a03802c987692360da86f1aacab361f40ba904c'
CONTROL_PINS = ('e1333996a1c62af7371620a19f6782d30358dc02508b233341d85a137f0fea80',
                '936054746e69812995ea19b89beaab977823f15155134f2a7481a4c6e2cd946b',
                '2ce959c91679be0d30fe96ab2d763a832eae09cb581bffd8c44c43b9e218c1e5',
                '97a8ddb40627a98de038f00b7946a0b3e13e1793c4cb5945240ab5a3cc334607')
TINY_PINS = ('6ac4830d81e65d07782689889c7b73efdb9905c56fcc49f892610e0b1dbfa19d',
             '2423fe3e514565b9d3f9e706d45a520c6f93312be8d604aaad6f341c31cf4fff',
             '3142a53f7b1ac6daec074795d664d199498e51aa05d3564f17d241c6a19e4990',
             '561c05ad6eab13a4e8fe2a5e36c221a38377548dabc28d5f455115330a7fda31')
OPTIONS = FULL_NAMES + TINY_NAMES + ('owned21-mode5', 'owned21-mode4',
                                    'tail-fit-mode4-selector0', 'tail-fit-mode4-selector1', 'tail-fit-mode5')
SOURCE_RGBA_SHA = '10d6bb279b39cccd1d2c11d7432c016ab6965773b30c3fd1cce466c5b6022b4f'
FRAME_HEADER = 'slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu'

def require(value, message):
    if not value: raise ValueError(message)

def digest(data): return hashlib.sha256(data).hexdigest()

def lexical(path):
    path = Path(path)
    require('..' not in path.parts, 'Parent traversal refused')
    absolute = Path(os.path.abspath(path))
    for item in (*reversed(absolute.parents), absolute):
        try: info = item.lstat()
        except FileNotFoundError: continue
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
                'Symlink/reparse ancestry refused')
    return absolute

def snapshot(path):
    path = lexical(path); first = path.stat(); data = path.read_bytes(); last = path.stat()
    require((first.st_size, first.st_mtime_ns) == (last.st_size, last.st_mtime_ns), 'Input changed during capture')
    return {'sha256': digest(data), 'bytes': len(data), 'mtimeNs': last.st_mtime_ns}, data

def inside(root, relative):
    rel = Path(relative)
    require(not rel.is_absolute() and str(rel) not in ('', '.') and '..' not in rel.parts, 'Portable contained path required')
    result = lexical(root / rel)
    require(result.is_relative_to(root) and result.is_file(), 'Missing/escaped/nonregular input')
    return result

def read_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'Duplicate JSON key'); result[key] = value
        return result
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=pairs)

def recipe_contract(recipe):
    require(set(recipe) == {'schema', 'role', 'source', 'baseKind', 'originalArtBaselineIndexSHA256',
            'virtualTopDownRgbaSHA256', 'gateSettingsSHA256', 'sourceCommit', 'sourceBindings',
            'originalCodecSHA256', 'namedInputs', 'dependencyInventorySHA256'}, 'Unexpected/incomplete recipe contract')
    require(recipe.get('schema') == SCHEMA and recipe.get('role') == 'colour' and recipe.get('source') == SOURCE,
            'Exact reviewed colour page scope required')
    require(recipe.get('baseKind') == 'official_gpu_wholepage' and recipe.get('originalArtBaselineIndexSHA256') == PINS['baselineIndex'],
            'Original art context/base kind differs')
    require(recipe.get('virtualTopDownRgbaSHA256') == VIRTUAL_RGBA_SHA and recipe.get('gateSettingsSHA256') == GATE_SHA,
            'Original virtual pixel/gate contract differs')
    require(re.fullmatch('[0-9a-f]{40}', str(recipe.get('sourceCommit', ''))), 'Committed source identity required')
    require(set(recipe.get('sourceBindings', {})) == {'colour_repair.py', 'block_codec.py'}, 'Exact producer/codec source set required')
    require(recipe.get('originalCodecSHA256') == CODEC_ORIGINAL_SHA, 'Frozen codec identity differs')
    named = recipe.get('namedInputs', {})
    required = set(PINS) | {n + 'DDS' for n in FULL_NAMES + TINY_NAMES} | {n + 'Control' for n in FULL_NAMES}
    require(set(named) == required, 'Complete exact portable input inventory required')
    paths = []
    for role, row in named.items():
        require(set(row) == {'source', 'sha256', 'container'} and row['container'] == 'raw', 'Explicit raw regular input required')
        require(re.fullmatch('[0-9a-f]{64}', str(row['sha256'])), 'Malformed input hash')
        if role in PINS: require(row['sha256'] == PINS[role], 'Reviewed input pin differs: ' + role)
        paths.append(str(Path(row['source'])).replace('\\', '/').casefold())
    require(len(set(paths)) == len(paths), 'Input aliases refused')
    for name, pin in zip(FULL_NAMES, FULL_PINS): require(named[name + 'DDS']['sha256'] == pin, 'Wholepage source differs')
    for name, pin in zip(FULL_NAMES, CONTROL_PINS): require(named[name + 'Control']['sha256'] == pin, 'Official recipe proof differs')
    for name, pin in zip(TINY_NAMES, TINY_PINS): require(named[name + 'DDS']['sha256'] == pin, 'Tiny official source differs')
    require(named['sourceColour']['source'] == 'baseline/art/' + SOURCE and
            named['sourceMask']['source'] == 'baseline/art/' + SOURCE.replace('.png', '_m.png') and
            named['frames']['source'] == 'baseline/art/' + SOURCE.rsplit('/', 1)[0] + '/frames.tsv', 'Original paired layout context differs')
    bank = 'baseline/art/' + SOURCE.rsplit('/', 1)[0] + '/'
    require(named['bankManifest']['source'] == bank + 'manifest.json' and
            named['contextPage1Colour']['source'] == bank + 'page1.png' and named['contextPage1Mask']['source'] == bank + 'page1_m.png',
            'Other-page original bank metadata context differs')
    require(re.fullmatch('[0-9a-f]{64}', str(recipe.get('dependencyInventorySHA256', ''))), 'Exact decoder dependency identity required')
    return named

def header_contract(header, size, width=None, height=None, code=98):
    require(len(header) == 148 and header[:4] == b'DDS ', 'Complete DX10 header required')
    words = struct.unpack('<37I', header); w, h = words[4], words[3]
    payload = ((w + 3) // 4) * ((h + 3) // 4) * (8 if code == 71 else 16)
    require(words[1] == 124 and 0 < w <= 4096 and 0 < h <= 4096 and w % 4 == h % 4 == 0, 'Physical page dimensions differ')
    require((width is None or w == width) and (height is None or h == height), 'Exact layout dimensions differ')
    require(words[2] & 0x81007 == 0x81007 and not words[2] & ~0xA1007 and words[5] == payload and words[6] in (0, 1)
            and words[7] <= 1 and (not words[2] & 0x20000 or words[7] == 1), 'Flags/depth/mips differ')
    require(not any(words[8:19]) and words[19] == 32 and words[20] in (4, 5) and header[84:88] == b'DX10'
            and not any(words[22:27]) and words[27] == 0x1000 and not any(words[28:32])
            and words[32:] == (code, 3, 0, 1, 1) and size == 148 + payload, 'Format/caps/payload contract differs')
    return w, h

def block_offset(left, top, width=4096, height=4016):
    require(type(left) is int and type(top) is int and left % 4 == top % 4 == 0 and 0 <= left <= width - 4 and 0 <= top <= height - 4,
            'Exact original 4x4 coordinates required')
    return 148 + ((height - top - 4) // 4 * (width // 4) + left // 4) * 16

def write_json(path, value): path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

def source_tree():
    files = {}
    roots = {}
    for name in ('PIL', 'numpy'):
        spec = importlib.util.find_spec(name)
        require(spec is not None and spec.origin is not None, 'Missing production decoder dependency')
        roots[name] = lexical(spec.origin).parent
    for name in ('numpy.libs', 'pillow.libs'):
        root = roots['numpy'].parent / name
        if root.exists(): roots[name] = lexical(root)
    for role, root in roots.items():
        for path in sorted(root.rglob('*')):
            lexical(path)
            if path.is_file() and '__pycache__' not in path.parts and path.suffix.lower() not in ('.pyc', '.pyo'):
                record, _ = snapshot(path); files[role + '/' + path.relative_to(root).as_posix()] = record['sha256']
    for path in (Path(sys.executable), Path(sys.executable).with_name('python313.dll')):
        record, _ = snapshot(path); files['python/' + path.name] = record['sha256']
    return files, roots

def output_contract(root, output, paths):
    namespace = root / 'conversion/block-proofs'
    require(output != namespace and output.is_relative_to(namespace) and not output.exists(), 'Fresh private proof output required')
    for path in paths: require(not output.is_relative_to(path) and not path.is_relative_to(output), 'Output/input overlap refused')
    return output

def load_captured(path, source, name):
    module = types.ModuleType(name); module.__file__ = str(path)
    exec(compile(source, str(path), 'exec'), module.__dict__)
    return module


def source_binding_contract(root, recipe, actual_path, actual_record):
    result = {}
    for name, row in recipe['sourceBindings'].items():
        require(set(row) == {'source', 'sha256'} and re.fullmatch('[0-9a-f]{64}', str(row['sha256'])), 'Malformed source binding')
        path = inside(root, row['source']); record, source = snapshot(path)
        require(record['sha256'] == row['sha256'] and path.name == name, 'Producer/codec source pin differs')
        if name == 'colour_repair.py':
            require(path == actual_path and record == actual_record, 'Executed producer path/bytes differ from declared source')
        else:
            # Git exports may change only LF to CRLF. The original frozen codec
            # byte stream is required after this explicit representation check.
            require(digest(source.replace(b'\r\n', b'\n')) == CODEC_ORIGINAL_SHA, 'Reviewed codec body differs')
        result[name] = (path, record, source)
    require(len({str(v[0]).casefold() for v in result.values()}) == len(result), 'Source aliases refused')
    return result


def same_inputs(before):
    after = {path: snapshot(Path(path))[0] for path in before}
    require(after == before, 'Source/input/dependency changed during execution')
    return after


def bank_metadata_contract(raw, manifest):
    require(manifest['schema'] == 'byzantine_preview_assets/1' and manifest['unit'] == 'Vanguard' and manifest['file'] == 'body_skirmisher'
            and manifest['appearance'] == 'diagonal_gold' and manifest['framesSha256'].lower() == PINS['frames']
            and manifest['frames'] == manifest['normal'] + manifest['alternate'], 'Original complete bank metadata differs')
    require(len(manifest['pages']) == 2, 'Original complete page inventory differs')
    sizes = {}
    for index, page in enumerate(manifest['pages']):
        require(page['name'] == 'page' + str(index) + '.png' and page['mask'] == 'page' + str(index) + '_m.png', 'Original page naming/order differs')
        roles = ('sourceColour', 'sourceMask') if index == 0 else ('contextPage1Colour', 'contextPage1Mask')
        for role, field in zip(roles, ('sha256', 'maskSha256')):
            data = raw[role]
            require(digest(data) == page[field].lower() == PINS[role] and data[:8] == b'\x89PNG\r\n\x1a\n'
                    and data[8:16] == b'\x00\x00\x00\rIHDR' and data[24:29] == b'\x08\x06\x00\x00\x00', 'Original page hash/RGBA header differs')
            sizes[index] = struct.unpack('>II', data[16:24])
            require(sizes[index] == (page['width'], page['height']) and all(0 < v <= 4096 for v in sizes[index]), 'Original page metadata/header dimensions differ')
    require(sizes[0] == (4096, 4016), 'Selected original page dimensions differ')
    return sizes, manifest['frames']


def frame_rows(data, sizes, full_count):
    lines = data.decode('utf-8-sig').splitlines()
    require(lines and lines[0] == FRAME_HEADER, 'Original frame layout header differs')
    rows = []
    seen = set()
    for line in lines[1:]:
        fields = line.split('\t'); require(len(fields) == 10, 'Frame column count differs')
        slot, alt, page, x, y, w, h = map(int, fields[:7])
        pivot_x, pivot_y, ppu = map(float, fields[7:])
        require(page in sizes and slot >= 0 and alt >= 0 and w > 0 and h > 0 and x >= 0 and y >= 0
                and x + w <= sizes[page][0] and y + h <= sizes[page][1]
                and all(map(math.isfinite, (pivot_x, pivot_y, ppu))) and ppu > 0,
                'Original frame bounds differ')
        key = (slot, alt); require(key not in seen, 'Duplicate frame identity'); seen.add(key)
        if page == 0: rows.append({'slot': slot, 'alternate': alt, 'page': page, 'x': x, 'y': y, 'width': w, 'height': h})
    require(len(lines) - 1 == full_count, 'Complete frozen bank table inventory required')
    require(len(rows) == 2506, 'Exact original complete frame inventory required')
    return rows


def original_block_contract(row, source, np):
    left, top = row['sourceTopLeft']; offset = block_offset(left, top)
    require(row['nativeBottomLeft'] == [left, 4016 - top - 4] and row['originalDDSByteOffset'] == offset,
            'Original native orientation/offset differs')
    pixels = np.asarray(source.crop((left, top, left + 4, top + 4)), dtype=np.uint8)
    require(pixels.shape == (4, 4, 4) and digest(pixels.tobytes()) == row['sourcePixelsSHA256'], 'Original block pixel identity differs')
    if 'sourcePixels' in row: require(np.array_equal(pixels, np.asarray(row['sourcePixels'])), 'Captured top-down source pixels differ')
    if 'sourcePixelsTopDown' in row: require(np.array_equal(pixels, np.asarray(row['sourcePixelsTopDown'])), 'Captured top-down source pixels differ')
    if 'sourceRGBANativeRows' in row:
        native = pixels[::-1].copy()
        require(np.array_equal(native, np.asarray(row['sourceRGBANativeRows'])) and
                digest(native.tobytes()) == row['sourceNativeSHA256'], 'Captured native source pixels differ')
    return pixels


def command_contract(command, alpha_weight=None, cpu=False):
    require(isinstance(command, list) and all(type(v) is str for v in command), 'Exact official argv required')
    # Path operands are evidence only: the producer never invokes an encoder.
    expected = ['-nologo', '-m', '1', '-f', 'BC7_UNORM', '-dx10', '-vflip', '--ignore-srgb', '-o']
    require(command[1:10] == expected and len(command) >= 12 and command[11] == '--single-proc', 'Official straight BC7 argv differs')
    tail = ['-nogpu', '-bc', 'x'] if cpu else ['-gpu', '0', '-aw', str(float(alpha_weight)), '-bc', 'x']
    require(command[12:-1] == tail, 'Official backend/weight/modes argv differs')
    require(Path(command[0]).name.casefold() == 'texconv.exe' and Path(command[-1]).suffix.casefold() == '.png', 'Official executable/source context differs')


def official_contract(raw, docs):
    for index, name in enumerate(FULL_NAMES):
        control = docs[name + 'Control']
        require(control['schema'] == 'troop_dds_colour_codec_diagnostic/1' and control['source'] == SOURCE
                and control['sourceSHA256'] == PINS['sourceColour'] and control['candidateSHA256'] == FULL_PINS[index]
                and control['logicalPixelSHA256'] == SOURCE_RGBA_SHA and control['gateSettingsSHA256'] == GATE_SHA
                and control['encoderPin']['sha256'] == ENCODER_SHA and control['decoder']['version'] == '12.2.0', 'Wholepage official provenance differs')
        timing = control['frozenBaseline']['encoderTiming'] if index == 0 else control['timing']
        settings = timing['settings']
        expected = {'format': 'BC7_UNORM', 'mipLevels': 1, 'forceDx10': True, 'vflip': True, 'ignoreSrgb': True,
                    'separateAlpha': False, 'premultiply': False, 'backend': 'gpu', 'adapterIndex': 0,
                    'compressionBackend': 'gpu', 'alphaModeFromEncoder': 1, 'headerNormalized': False,
                    'alphaWeight': (32., 1., 4., 32.)[index], 'uniformBcWeights': False, 'singleProc': True}
        require(all(settings.get(key) == value for key, value in expected.items()), 'Official wholepage pixel/recipe settings differ')
        if index == 0: require('blockCompressionFlags' not in settings, 'Original GPU base recipe differs')
        else:
            require(settings.get('blockCompressionFlags') == 'x' and control['canonicalInputsUnchanged'] is True
                    and control['copiedInputSHA256'] == PINS['sourceColour'], 'Extra-mode wholepage source provenance differs')
            command_contract(timing['command'], (1, 4, 32)[index - 1])
        header_contract(raw[name + 'DDS'][:148], len(raw[name + 'DDS']), 4096, 4016)
    cpu, gpu = docs['tinyCpuReport'], docs['tinyGpuReport']
    require(cpu['schema'] == 'troop_dds_colour_cpu64_diagnostic/1' and gpu['schema'] == 'troop_dds_colour_tiny_weights_diagnostic/1'
            and cpu['source'] == SOURCE and cpu['sourceSHA256'] == PINS['sourceColour'] and cpu['noFabricatedPixels'] is True
            and cpu['sourceCandidateHashesUnchanged'] is True and gpu['sourceCandidateDependenciesUnchanged'] is True,
            'Tiny official original-source provenance differs')
    for report in (cpu, gpu):
        require(report['gateSettingsSHA256'] == GATE_SHA and report['frozenQualitySourceSHA256'] == QUALITY_SHA
                and report['inputSHA256'] == PINS['tinySource'], 'Tiny official gate/source differs')
    require(cpu['summary']['GPUBlockLocalityAll64'] is True and cpu['gpuParity']['all64CompressedBlocksByteIdenticalOriginalPage'] is True,
            'Tiny native block locality proof missing')
    command_contract(cpu['cpu']['command'], cpu=True)
    require(cpu['cpu']['SHA256'] == TINY_PINS[0] and cpu['cpu']['GPUParityAlphaWeight'] is None, 'CPU provenance/alpha semantics differ')
    require(len(gpu['timings']) == 3, 'Tiny GPU recipe inventory differs')
    for index, (weight, timing) in enumerate(zip((8, 16, 64), gpu['timings'])):
        command_contract(timing['command'], weight)
        require(timing['SHA256'] == TINY_PINS[index + 1], 'Tiny GPU payload pin differs')
    for name in TINY_NAMES: header_contract(raw[name + 'DDS'][:148], len(raw[name + 'DDS']), 32, 32)


def decode_crop(data, left, top, width, height, Image, np):
    page_w, page_h = struct.unpack_from('<I', data, 16)[0], struct.unpack_from('<I', data, 12)[0]
    require(left >= 0 and top >= 0 and width > 0 and height > 0 and left + width <= page_w and top + height <= page_h,
            'Decoder crop bounds differ')
    block_top, block_bottom = top // 4 * 4, (top + height + 3) // 4 * 4
    native_first = (page_h - block_bottom) // 4
    start = 148 + native_first * (page_w // 4) * 16
    payload = data[start:start + (block_bottom - block_top) * page_w]
    header = bytearray(data[:148]); struct.pack_into('<I', header, 12, block_bottom - block_top); struct.pack_into('<I', header, 20, len(payload))
    with Image.open(io.BytesIO(bytes(header) + payload)) as image:
        pixels = np.asarray(image.convert('RGBA'), dtype=np.uint8)[::-1]
        return pixels[top - block_top:top - block_top + height, left:left + width].copy()


def decode_block(header, payload, Image, np):
    require(len(payload) == 16, 'Intact BC7 block required')
    small = bytearray(header)
    for offset, value in ((12, 4), (16, 4), (20, 16)): struct.pack_into('<I', small, offset, value)
    with Image.open(io.BytesIO(bytes(small) + payload)) as image:
        return np.asarray(image.convert('RGBA'), dtype=np.uint8)[::-1].copy()


def owned_candidate_contract(candidate, header, codec, Image, np):
    require(candidate.get('independentPillowParity') is True and candidate.get('fullFrameProof') is False,
            'Reviewed owned block proof boundary differs')
    payload = bytes.fromhex(candidate['payloadHex']); require(len(payload) == 16, 'Owned block length differs')
    word = int.from_bytes(payload, 'little'); mode = (word & -word).bit_length() - 1
    rotation = (word >> (mode + 1)) & 3; selector = (word >> (mode + 3)) & 1 if mode == 4 else 0
    require((mode, rotation, selector) == (candidate['mode'], candidate['rotation'], candidate['indexSelector']), 'Owned payload configuration differs')
    native = np.asarray(candidate['decodedNativeRows'], dtype=np.uint8)
    require(native.shape == (4, 4, 4), 'Owned decoder shape differs')
    require((candidate['mode'], candidate['rotation'], candidate['indexSelector']) in ((4, 0, 0), (4, 0, 1), (5, 0, 0)), 'Owned codec scope differs')
    decoded = decode_block(header, payload, Image, np)
    require(np.array_equal(decoded[::-1], native), 'Independent production Pillow block parity failed')
    require(np.array_equal(np.asarray(codec.decode(payload), dtype=np.uint8).reshape(4, 4, 4), native), 'Frozen owned codec decode parity failed')
    return payload, decoded


def grid_contract(grid, special):
    require(grid.get('DIAGNOSTIC_ONLY') is True and tuple(grid['options']) == OPTIONS and
            (grid['width'], grid['height'], grid['blockSize']) == (1024, 1004, 4)
            and grid.get('sourceTopLeftBlockRows') is True, 'Winning selection layout differs')
    rows = grid['choice']; require(len(rows) == 1004, 'Winning selection rows differ')
    require(all(len(row) == 1024 and all(type(v) is int and 0 <= v < len(OPTIONS) for v in row) for row in rows), 'Unlisted/invalid block option')
    require(special.get('DIAGNOSTIC_ONLY') is True and special['preset'] == 'min-sse', 'Winning selection policy differs')
    special_by_coord = {}
    for row in special['blocks']:
        key = tuple(row['sourceTopLeft']); block_offset(*key)
        require(key not in special_by_coord, 'Duplicate special block/alias refused'); special_by_coord[key] = row
        require(row['proof']['sourceKind'] == OPTIONS[rows[key[1] // 4][key[0] // 4]], 'Selection proof/grid differs')
    selected_special = {(x * 4, y * 4) for y, row in enumerate(rows) for x, code in enumerate(row) if code >= len(FULL_NAMES)}
    require(selected_special <= set(special_by_coord), 'Selected native block has no source proof')
    return special_by_coord


def assemble_bytes(fullpages, grid, special_payloads):
    width, height = header_contract(fullpages[0][:148], len(fullpages[0]))
    require(len(grid['choice']) == height // 4 and all(len(row) == width // 4 for row in grid['choice']), 'Assembly grid dimensions differ')
    for data in fullpages: header_contract(data[:148], len(data), width, height)
    result = bytearray(fullpages[0]); counts = Counter(); changed = []
    for by, row in enumerate(grid['choice']):
        for bx, code in enumerate(row):
            require(type(code) is int and 0 <= code < len(OPTIONS), 'Unlisted selected block option')
            left, top = bx * 4, by * 4; offset = block_offset(left, top, width, height)
            if code < len(fullpages): payload = fullpages[code][offset:offset + 16]
            else:
                require((left, top) in special_payloads, 'Unlisted selected block refused')
                payload = special_payloads[(left, top)]
            require(len(payload) == 16, 'Intact selected block required')
            counts[OPTIONS[code]] += 1
            if payload != fullpages[0][offset:offset + 16]: changed.append(offset)
            result[offset:offset + 16] = payload
    return bytes(result), {name: counts[name] for name in OPTIONS}, sorted(changed)


def verify_assembly(candidate, fullpages, grid, special_payloads, changed):
    require(candidate[:148] == fullpages[0][:148] and len(candidate) == len(fullpages[0]), 'Original official header/layout changed')
    width, height = header_contract(candidate[:148], len(candidate))
    actual = []
    for by, row in enumerate(grid['choice']):
        for bx, code in enumerate(row):
            offset = block_offset(bx * 4, by * 4, width, height)
            expected = fullpages[code][offset:offset + 16] if code < len(fullpages) else special_payloads[(bx * 4, by * 4)]
            require(candidate[offset:offset + 16] == expected, 'Unlisted/wrong-offset compressed block differs')
            if candidate[offset:offset + 16] != fullpages[0][offset:offset + 16]: actual.append(offset)
    require(sorted(actual) == changed and len(set(changed)) == len(changed), 'Changed native block set differs')
    return True


def reviewed_owned_reports(docs):
    fit = docs['fitReport']
    require(fit['schema'] == 'owned_bc7_colour_tail_block_fit/1' and fit['source'] == SOURCE
            and fit['sourceSHA256'] == PINS['sourceColour'] and fit['codecSHA256'] == CODEC_ORIGINAL_SHA
            and fit['qualitySHA256'] == QUALITY_SHA and fit['diagnosticOnly'] is True and fit['fullFrameProof'] is False
            and fit['configurations'] == [[4, 0, 0], [4, 0, 1], [5, 0, 0]] and fit['starts'] == 6 and fit['iterations'] == 8
            and fit['sourceBeforeEndUnchanged'] is True and fit['dependenciesBeforeEndUnchanged'] is True
            and fit['coverageCompleteWithinBudget'] is True and fit['independentPillowParity'] is True,
            'Reviewed owned fit source/configuration/boundary differs')
    require(docs['fitBindingsBefore'] == docs['fitBindingsAfter'] and fit['files']['bindings-before.json'] == PINS['fitBindingsBefore']
            and fit['files']['bindings-after.json'] == PINS['fitBindingsAfter'] and fit['files']['candidates.jsonl'] == PINS['fitCandidates']
            and fit['inputSHA256'] == PINS['sourceBlocks'], 'Owned fit original before/end/data provenance differs')
    codecs = [row['sha256'] for path, row in docs['fitBindingsBefore'].items() if Path(path).name == 'block_encoder.py']
    require(codecs == [CODEC_ORIGINAL_SHA], 'Fit codec input binding differs')
    for role, configs in (('priorMode5', [[5, 0, 0]]), ('priorMode4', [[4, 0, 1]])):
        report = docs[role]
        require(report['schema'] == 'owned_bc7_exact_block_probe/1' and report['source'] == SOURCE
                and report['sourceSHA256'] == PINS['sourceColour'] and report['diagnosticOnly'] is True
                and report['fullFrameProof'] is False and report['configurations'] == configs
                and report['inputBindingsUnchanged'] is True and report['bindingsBefore'] == report['bindingsAfter'],
                'Reviewed prior owned source/configuration/boundary differs')
        require([pin for path, pin in report['bindingsBefore'].items() if Path(path).name == 'block_encoder.py'] == [CODEC_ORIGINAL_SHA],
                'Prior owned codec input binding differs')


def selected_payload_contract(proof, candidate):
    payload = bytes.fromhex(proof['payloadHex'])
    require(payload == bytes.fromhex(candidate['payloadHex']) and len(payload) == 16 and digest(payload) == proof['payloadSHA256'],
            'Selected payload is not intact reviewed member')
    return payload


def provenance(raw, docs, paths, quality, codec, Image, np):
    official_contract(raw, docs); reviewed_owned_reports(docs)
    header_contract(raw['fixedMaskDDS'][:148], len(raw['fixedMaskDDS']), 4096, 4016, code=77)
    sizes, full_count = bank_metadata_contract(raw, docs['bankManifest'])
    frames = frame_rows(raw['frames'], sizes, full_count)
    grid = docs['winningGrid']; special = grid_contract(grid, docs['winningSpecial'])
    report = docs['virtualReport']; pixel_proof = docs['virtualPixelProof']
    summary = next(row for row in report['summaries'] if row['preset'] == 'min-sse')
    require(report['source'] == SOURCE and report['sourceSHA256'] == PINS['sourceColour'] and
            report['sourceInputsDependenciesUnchanged'] is True and report['gateSettingsSHA256'] == GATE_SHA
            and summary['frames'] == len(frames) and summary['colourFailedFrames'] == 0 and
            summary['colourFrameMetricProof'] is True and summary['fixedMaskFailedFrames'] == 1555,
            'Winning full-frame virtual proof differs')
    require(pixel_proof['virtualTopDownRgbaSHA256'] == VIRTUAL_RGBA_SHA and
            pixel_proof['virtualResultSHA256'] == PINS['virtualReport'] and pixel_proof['choiceSHA256'] == PINS['winningGrid']
            and pixel_proof['specialSHA256'] == PINS['winningSpecial'] and pixel_proof['sourceInputsDependenciesUnchanged'] is True,
            'Winning pixel proof/context differs')
    require(quality.LIMITS == report['gateSettings']['limits'], 'Original quality limits changed')
    require(digest(json.dumps(report['gateSettings'], sort_keys=True, separators=(',', ':')).encode()) == GATE_SHA, 'Original complete gate settings changed')
    expected_frames = [read_json(line) for line in raw['winningFrames'].splitlines()]
    require(len(expected_frames) == len(frames) and all({k: expected[k] for k in frame} == frame
            for frame, expected in zip(frames, expected_frames)), 'Original full-frame ordering/layout differs')
    require(all(not [f for f in row['failures'] if not f.startswith('mask:')] for row in expected_frames), 'Pinned winning color proof contains failures')
    with Image.open(io.BytesIO(raw['sourceColour'])) as original:
        require(original.mode == 'RGBA' and original.size == (4096, 4016), 'Original RGBA source layout differs')
        original.load()
        h = hashlib.sha256()
        for top in range(0, 4016, 128): h.update(original.crop((0, top, 4096, min(top + 128, 4016))).tobytes())
        require(h.hexdigest() == SOURCE_RGBA_SHA, 'Original wholepage RGBA bytes differ')
        with Image.open(io.BytesIO(raw['tinySource'])) as tiny:
            require(tiny.mode == 'RGBA' and tiny.size == (32, 32), 'Tiny original source layout differs'); tiny.load()
            require(digest(tiny.tobytes()) == docs['tinyCpuReport']['inputPixelSHA256'] == docs['tinyGpuReport']['inputPixelSHA256'],
                    'Tiny original source pixel identity differs')
            tiny_by_coord = {}; tile_coords = set()
            cpu_rows, gpu_rows = docs['tinyCpuReport']['blocks'], docs['tinyGpuReport']['blocks']
            require(len(cpu_rows) == len(gpu_rows) == 64, 'Complete tiny original-block inventory required')
            for row, gpu_row in zip(cpu_rows, gpu_rows):
                key = tuple(row['sourceTopLeft']); pixels = original_block_contract(row, original, np)
                original_block_contract(gpu_row, original, np)
                require(key not in tiny_by_coord and row['sourceTopLeft'] == gpu_row['sourceTopLeft']
                        and row['diagnosticTopLeft'] == gpu_row['diagnosticTopLeft'], 'Tiny original block alias/layout differs')
                tx, ty = row['diagnosticTopLeft']; block_offset(tx, ty, 32, 32)
                require((tx, ty) not in tile_coords, 'Tiny source tile alias refused'); tile_coords.add((tx, ty))
                require(np.array_equal(pixels, np.asarray(tiny.crop((tx, ty, tx + 4, ty + 4)))), 'Tiny block source changed/reordered')
                tiny_by_coord[key] = row
            require(len(tile_coords) * 16 == 32 * 32, 'Tiny tile source coverage differs')
        prior = {}
        parity_count = 0; header = raw[FULL_NAMES[0] + 'DDS'][:148]
        for role, kind in (('priorMode5', 'owned21-mode5'), ('priorMode4', 'owned21-mode4')):
            rows = docs[role]['blocks']; require(len(rows) == 21, 'Complete prior owned original-block inventory required')
            by_coord = {}
            for row in rows:
                key = tuple(row['sourceTopLeft']); original_block_contract(row, original, np)
                require(key not in by_coord, 'Prior owned source block alias'); by_coord[key] = row
                for candidate in row['candidates']:
                    owned_candidate_contract(candidate, header, codec, Image, np); parity_count += 1
            prior[kind] = by_coord
        require(set(prior['owned21-mode5']) == set(prior['owned21-mode4']), 'Prior owned source inventories differ')
        pack = docs['sourceBlocks']
        require(pack['diagnosticOnly'] is True and pack['source'] == SOURCE and pack['sourceSHA256'] == PINS['sourceColour'], 'Fit original source package context differs')
        packed = {tuple(row['sourceTopLeft']): row for row in pack['blocks']}
        require(len(packed) == len(pack['blocks']) == pack['count'], 'Fit source package alias/count differs')
        fitted = {}; options = 0
        for index, line in enumerate(raw['fitCandidates'].splitlines()):
            row = read_json(line); original_row = row['original']; key = tuple(original_row['sourceTopLeft'])
            require(row['index'] == index and key not in fitted and key in packed and packed[key] == original_row
                    and row['sourceNativeSHA256'] == original_row['sourceNativeSHA256'], 'Fit original source row/order/alias differs')
            original_block_contract(original_row, original, np)
            for candidate in row['candidates']:
                owned_candidate_contract(candidate, header, codec, Image, np); options += 1; parity_count += 1
            fitted[key] = row
        fit = docs['fitReport']
        require(len(fitted) == len(packed) == fit['completedBlocks'] == fit['inputBlocks']
                and options == fit['candidatePayloads'], 'Complete owned fit option inventory differs')
        payloads = {}; selected_proofs = []
        for key, row in sorted(special.items()):
            pixels = original_block_contract(row, original, np); proof = row['proof']; kind = proof['sourceKind']
            if kind in FULL_NAMES:
                require(proof['inputSHA256'] == FULL_PINS[FULL_NAMES.index(kind)], 'Wholepage selected source pin differs')
                payload = raw[kind + 'DDS'][row['originalDDSByteOffset']:row['originalDDSByteOffset'] + 16]
            elif kind in TINY_NAMES:
                require(key in tiny_by_coord and proof['diagnosticTopLeft'] == tiny_by_coord[key]['diagnosticTopLeft']
                        and proof['inputSHA256'] == TINY_PINS[TINY_NAMES.index(kind)], 'Tiny block does not match original source/recipe member')
                tx, ty = proof['diagnosticTopLeft']; offset = block_offset(tx, ty, 32, 32)
                payload = raw[kind + 'DDS'][offset:offset + 16]
            elif kind in prior:
                require(key in prior[kind], 'Unlisted prior owned block')
                payload = selected_payload_contract(proof, prior[kind][key]['candidates'][proof['candidateIndex']])
            else:
                require(key in fitted and proof['fitCandidateLineIndex'] == fitted[key]['index']
                        and proof['fitReportSHA256'] == PINS['fitReport'] and proof['fitCandidatesSHA256'] == PINS['fitCandidates'],
                        'Unlisted owned fit source/report member')
                candidate = fitted[key]['candidates'][proof['candidateIndex']]
                expected_config = {'tail-fit-mode4-selector0': (4, 0, 0), 'tail-fit-mode4-selector1': (4, 0, 1), 'tail-fit-mode5': (5, 0, 0)}[kind]
                require((candidate['mode'], candidate['rotation'], candidate['indexSelector']) == expected_config, 'Selected owned codec configuration differs')
                payload = selected_payload_contract(proof, candidate)
            decoded = decode_block(header, payload, Image, np); metric = quality.frame_report(pixels, decoded)
            require(metric['alpha']['max'] <= 64 and not metric['opaquePixelsErased'] and not metric['clearPixelsRaisedAbove64']
                    and all(metric['matte'][name]['max'] <= 128 for name in ('black', 'white')), 'Selected original local hard bounds failed')
            if kind not in FULL_NAMES: payloads[key] = payload
            selected_proofs.append({'sourceTopLeft': list(key), 'nativeBottomLeft': row['nativeBottomLeft'],
                                    'offset': row['originalDDSByteOffset'], 'sourcePixelsSHA256': row['sourcePixelsSHA256'],
                                    'kind': kind, 'payloadSHA256': digest(payload)})
        # Counts are derived from the bound winning grid/report, not a rough
        # summary of how many tiny/prior options existed or were selected.
        counts = Counter(OPTIONS[code] for row in grid['choice'] for code in row)
        require({name: counts[name] for name in OPTIONS} == summary['chosenBlockCounts'], 'Winning selection counts differ')
    return {'grid': grid, 'payloads': payloads, 'proofs': selected_proofs, 'frames': frames,
            'expectedFrames': expected_frames, 'counts': {name: counts[name] for name in OPTIONS}, 'parityCount': parity_count,
            'tinyInputBlocks': len(tiny_by_coord), 'priorInputBlocks': len(prior['owned21-mode5']),
            'fitInputBlocks': len(fitted), 'fitOptions': options}


def full_frame_proof(candidate, raw, validated, quality, Image, np, output):
    pixel_hash = hashlib.sha256()
    tile_parity = 0
    with Image.open(io.BytesIO(candidate)) as native:
        require(native.format == 'DDS' and native.mode == 'RGBA' and native.size == (4096, 4016), 'Full compressed page decoder contract differs')
        native.load()
        for top in range(0, 4016, 128):
            rows = min(128, 4016 - top)
            full = native.crop((0, 4016 - top - rows, 4096, 4016 - top)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            pixel_hash.update(full.tobytes())
            require(np.array_equal(np.asarray(full), decode_crop(candidate, 0, top, 4096, rows, Image, np)), 'Full/tiled actual compressed page decode parity failed')
            tile_parity += 1
    require(pixel_hash.hexdigest() == VIRTUAL_RGBA_SHA, 'Actual compressed payload decode differs from winning virtual pixels')
    colour_failed = []; mask_failed = 0; all_failed = 0; reports = []
    with Image.open(io.BytesIO(raw['sourceColour'])) as original, Image.open(io.BytesIO(raw['sourceMask'])) as mask:
        require(original.mode == mask.mode == 'RGBA' and original.size == mask.size == (4096, 4016), 'Original paired source dimensions differ')
        original.load(); mask.load()
        with (output / 'frame-metrics.jsonl').open('w', encoding='utf-8') as stream:
            for index, (entry, expected) in enumerate(zip(validated['frames'], validated['expectedFrames'])):
                x, y, w, h = (entry[k] for k in ('x', 'y', 'width', 'height')); top = 4016 - y - h
                a = np.asarray(original.crop((x, top, x + w, top + h)), dtype=np.uint8)
                m = np.asarray(mask.crop((x, top, x + w, top + h)), dtype=np.uint8)
                b = decode_crop(candidate, x, top, w, h, Image, np); n = decode_crop(raw['fixedMaskDDS'], x, top, w, h, Image, np)
                report = quality.frame_report(a, b, m, n, palettes=index in (0, len(validated['frames']) // 2, len(validated['frames']) - 1))
                report.update(entry); stream.write(json.dumps(report) + '\n'); reports.append(report)
                require(report == expected, 'Actual full-frame metric replay differs from unchanged winning proof')
                if any(not f.startswith('mask:') for f in report['failures']): colour_failed.append(report)
                mask_failed += int(any(f.startswith('mask:') for f in report['failures'])); all_failed += int(not report['passed'])
                if index % 500 == 0: print('Colour frames ' + str(index) + '/' + str(len(validated['frames'])), flush=True)
    require(not colour_failed and mask_failed == 1555 and all_failed == 1555, 'Unchanged complete colour/fixed-mask proof differs')
    return {'frames': len(reports), 'colourFailedFrames': len(colour_failed), 'fixedMaskFailedFrames': mask_failed,
            'allGateFailedFrames': all_failed, 'colourFrameMetricProof': True, 'combinedPairProof': False,
            'topDownRgbaSHA256': pixel_hash.hexdigest(), 'fullPagePillowDecode': True, 'fullVersusTiledDecodeParityStrips': tile_parity,
            'worstAlpha': {k: max(r['alpha'][k] for r in reports) for k in ('mae', 'p99', 'max')},
            'worstMatte': {name: {k: max(r['matte'][name][k] for r in reports) for k in ('mae', 'p99', 'max')} for name in ('black', 'white')}}


def run(args):
    root = lexical(args.root); recipe_path = lexical(args.recipe); output = lexical(args.out)
    require(root.name == 'bc7-dds-20261012' and root.parent.name == '_work', 'Exact private evidence root required')
    before = {}; raw = {}; paths = {}; docs = {}
    def bind(path, pin=None):
        path = lexical(path); record, data = snapshot(path)
        require(pin is None or record['sha256'] == pin, 'Input pin differs: ' + path.name)
        key = str(path); require(key not in before or before[key] == record, 'Input capture identity differs'); before[key] = record
        return data
    recipe = read_json(bind(recipe_path, args.recipe_sha)); named = recipe_contract(recipe)
    require(recipe['sourceCommit'] == args.source_commit, 'Declared committed source context differs')
    actual = lexical(__file__); record, _ = snapshot(actual)
    require(globals().get('_EXECUTED_SOURCE_RECORD') == record, 'Producer must execute its captured, declared exact bytes')
    sources = source_binding_contract(root, recipe, actual, record)
    for name, (path, source_record, data) in sources.items(): bind(path, source_record['sha256'])
    for role, row in named.items():
        paths[role] = inside(root, row['source']); raw[role] = bind(paths[role], row['sha256'])
        if role not in {'fitCandidates', 'winningFrames', 'frames', 'sourceColour', 'sourceMask', 'tinySource', 'quality',
                        'contextPage1Colour', 'contextPage1Mask'} and not role.endswith('DDS'):
            docs[role] = read_json(raw[role])
    require(len({str(path).casefold() for path in paths.values()}) == len(paths), 'Physical input aliases refused')
    output_contract(root, output, [recipe_path, *(v[0] for v in sources.values()), *paths.values()])
    dependencies, roots = source_tree()
    require(digest(json.dumps(dependencies, sort_keys=True, separators=(',', ':')).encode()) == recipe['dependencyInventorySHA256'],
            'Production decoder dependency tree differs')
    virtual_bindings = {str(Path(key)).casefold(): value for key, value in docs['virtualBindings'].items()}
    for role, dep_root in roots.items():
        for relative, pin in dependencies.items():
            if not relative.startswith(role + '/'): continue
            path = dep_root / relative[len(role) + 1:]
            require(virtual_bindings.get(str(path).casefold(), {}).get('sha256') == pin, 'Decoder dependency differs from winning proof')
            bind(path, pin)
    for name in ('python.exe', 'python313.dll'):
        path = Path(sys.executable).with_name(name); pin = dependencies['python/' + name]
        require(virtual_bindings.get(str(path).casefold(), {}).get('sha256') == pin, 'Python dependency differs from winning proof'); bind(path, pin)
    # All producer, codec, quality, original art, existing payloads, source
    # contexts and complete decoder trees are captured before external code.
    import numpy as np
    from PIL import Image
    require(np.__version__ == '2.5.1' and Image.__version__ == '12.2.0', 'Pinned production decoder versions required')
    quality = load_captured(paths['quality'], raw['quality'], '_colour_frozen_quality')
    codec_path, _, codec_source = sources['block_codec.py']
    codec = load_captured(codec_path, codec_source, '_colour_frozen_codec')
    output.mkdir(parents=True); write_json(output / 'bindings-before.json', before)
    try:
        validated = provenance(raw, docs, paths, quality, codec, Image, np)
        receipt = {'schema': 'troop_dds_colour_repair/1', 'role': 'colour', 'baseKind': recipe['baseKind'], 'source': SOURCE,
                   'sourceSHA256': PINS['sourceColour'], 'sourceCommit': recipe['sourceCommit'], 'recipeSHA256': args.recipe_sha,
                   'producerSHA256': record['sha256'], 'codecSHA256': sources['block_codec.py'][1]['sha256'],
                   'originalCodecSHA256': CODEC_ORIGINAL_SHA, 'originalArtBaselineIndexSHA256': PINS['baselineIndex'],
                   'portableInputsSchema': 'troop_dds_portable_inputs/3', 'namedInputs': named, 'sourceBindings': recipe['sourceBindings'],
                   'dependencyInventory': dependencies, 'dependencyInventorySHA256': recipe['dependencyInventorySHA256'],
                   'selectionPolicy': 'Pinned min-sse grid; original hard-bound eligibility with alpha128 class preference',
                   'virtualReportSHA256': PINS['virtualReport'], 'winningGridSHA256': PINS['winningGrid'], 'winningSpecialSHA256': PINS['winningSpecial'],
                   'expectedTopDownRgbaSHA256': VIRTUAL_RGBA_SHA, 'qualitySHA256': QUALITY_SHA, 'gateSettingsSHA256': GATE_SHA,
                   'inputTinyOriginalBlocks': validated['tinyInputBlocks'], 'inputPriorOwnedOriginalBlocks': validated['priorInputBlocks'],
                   'inputFitOriginalBlocks': validated['fitInputBlocks'], 'inputFitOptions': validated['fitOptions'],
                   'completeOriginalBankFrames': docs['bankManifest']['frames'], 'selectedOriginalFrames': len(validated['frames']),
                   'independentPillowOwnedOptionParityCount': validated['parityCount'], 'chosenBlockCounts': validated['counts'],
                   'validatedSourceProvenance': True, 'validateOnly': args.validate_only, 'encodes': 0, 'sourcePixelChanges': 0, 'gateChanges': 0,
                   'assembledPayloads': 0, 'softwareCompressedPayloadProof': False, 'colourFrameMetricProof': False,
                   'combinedPairProof': False, 'fullCorpusProof': False, 'releaseProof': False, 'installed': False, 'liveAcceptancePending': True,
                   'boundary': 'One reviewed colour page only; original fixed mask remains RED; native GPU/shader/game acceptance pending'}
        write_json(output / 'selected-block-provenance.json', {'role': 'colour', 'blocks': validated['proofs']})
        if not args.validate_only:
            require(args.source_commit != '0' * 40, 'Private fixture commit cannot authorize assembly')
            require('source-' + args.source_commit[:10] in str(actual), 'Assembly requires the declared committed source export')
            fullpages = [raw[name + 'DDS'] for name in FULL_NAMES]
            candidate, counts, changed = assemble_bytes(fullpages, validated['grid'], validated['payloads'])
            verify_assembly(candidate, fullpages, validated['grid'], validated['payloads'], changed)
            require(counts == validated['counts'], 'Assembly selection counts differ')
            target = output / 'page0.dds'; target.write_bytes(candidate)
            require(target.read_bytes() == candidate, 'Written payload differs')
            proof = full_frame_proof(candidate, raw, validated, quality, Image, np, output)
            write_json(output / 'changed-native-offsets.json', {'headerBytes': 148, 'offsets': changed})
            receipt.update({'target': 'page0.dds', 'targetSHA256': digest(candidate), 'headerSHA256': digest(candidate[:148]),
                            'headerUnchanged': True, 'changedNativeBlocks': len(changed), 'unchangedNativeBlocks': 1028096 - len(changed),
                            'everyBlockExactReviewedMember': True, 'assembledPayloads': 1, 'softwareCompressedPayloadProof': True,
                            'colourFrameMetricProof': True, 'frameProof': proof})
        after = same_inputs(before); final_dependencies, _ = source_tree()
        require(final_dependencies == dependencies, 'Production decoder tree changed during execution')
        write_json(output / 'bindings-after.json', after)
        receipt['sourceInputsDependenciesUnchanged'] = True
        receipt['files'] = {p.name: snapshot(p)[0]['sha256'] for p in sorted(output.iterdir()) if p.is_file()}
        write_json(output / 'receipt.json', receipt)
        print(json.dumps({'validated': True, 'validateOnly': args.validate_only, 'receiptSHA256': snapshot(output / 'receipt.json')[0]['sha256']}, indent=2))
        return 0
    except Exception as error:
        write_json(output / 'failure.json', {'passed': False, 'error': type(error).__name__ + ': ' + str(error),
                   'releaseProof': False, 'inputsCapturedBeforeExternalExecution': before})
        raise

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('root', 'recipe', 'out'): parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--recipe-sha', required=True)
    parser.add_argument('--source-commit', required=True)
    parser.add_argument('--validate-only', action='store_true')
    args = parser.parse_args()
    return run(args)

if __name__ == '__main__':
    _record, _bytes = snapshot(Path(__file__))
    _captured = load_captured(lexical(__file__), _bytes, '_colour_captured_producer')
    _captured._EXECUTED_SOURCE_RECORD = _record
    sys.exit(_captured.main())
