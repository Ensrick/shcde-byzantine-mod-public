"""Side-effect-free R39 bank contracts and bounded PNG/provenance helpers."""
from pathlib import Path
import hashlib
import json
import math
import os
import struct
import uuid
import zlib

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
ROOT = Path('__R39_BIND_WORK_ROOT_FWD__/signature_memory')
BLENDER = Path('__R39_BIND_BLENDER_ROOT_FWD__/blender.exe')
LOCAL = Path(os.environ['LOCALAPPDATA'])
FF = LOCAL / 'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe'
PROBE = LOCAL / 'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe'
EXPECTED_BINARIES = {str(BLENDER): 'fd21f4b9f9e7ae317d5bb7f27eada83aab3952cb27e245d0e3f8ab810eb277b5',
                     str(FF): '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3',
                     str(PROBE): 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'}
CONFIG = REPO / 'art/hoplite/sprites/sprite_config.json'
SETUP_SOURCE = REPO / 'art/hoplite/sprites/render_sprites.py'
CONFIG_SHA = 'dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
SETUP_SHA = '51d45f16ba195982ccfbd5607c2f599cbe12cf5da06223c4889a4169ab1c96a8'
SIZE = (480, 576)
MAX_BYTES = 5_000_000
DEFAULT_VIEWS = {'front_quarter': [3, -4, .1], 'rear_quarter': [-3, 4, .1], 'right_side': [-4, 0, .1]}


def require(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_new(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, indent=2)
        handle.write('\n')
        handle.flush()
        os.fsync(handle.fileno())


def progress(path, value):
    require(Path(path).name == 'PROGRESS.json', 'Only progress is mutable')
    pending = Path(path).with_name('PROGRESS.' + uuid.uuid4().hex + '.pending')
    write_new(pending, value)
    os.replace(pending, path)


def bank_path(name):
    require(name and name.replace('_', '').replace('-', '').isalnum(), 'Unsafe bank name')
    path = ROOT / name
    require(path.resolve().parent == ROOT.resolve() and not path.is_symlink(), 'Outside owned media root')
    return path


def validate_spec(spec):
    require(spec['schema'] == 'lord_r39_eevee_motion_spec/1', 'Unknown spec schema')
    require(isinstance(spec['id'], str) and spec['id'] and spec['id'].replace('_', '').replace('-', '').isalnum(), 'Unsafe media filename component')
    require(spec['purpose'] in ('complete_source_action', 'native_step_order', 'diagnostic_source_donor'), 'Unknown purpose')
    require(spec['fps'] == 30 and tuple(spec['dimensions']) == SIZE and spec['samples'] == 32 and spec['render_engine'] == 'BLENDER_EEVEE_NEXT' and spec['raytracing'] is False, 'Wrong motion capture settings')
    require(spec['scene']['path'].lower().endswith('.blend'), 'Source must be a saved native scene')
    require(math.isfinite(spec['source_scene_fps']) and 1 <= spec['source_scene_fps'] <= 120, 'Source clock missing/nonfinite')
    require(spec['frames'] and len(spec['frames']) <= 1800, 'Missing or unbounded complete frame plan')
    require(all(math.isfinite(float(row['scene_frame'])) for row in spec['frames']), 'Nonfinite phase')
    require(all(abs(row['elapsed_seconds'] - index / spec['fps']) < 1e-9 for index, row in enumerate(spec['frames'])), 'Output time samples missing/inconsistent')
    if spec['purpose'] == 'native_step_order':
        require(all(isinstance(row.get('native_phase'), int) and row['native_phase'] >= 1 for row in spec['frames']), 'Native phase order unspecified')
    elif spec['purpose'] == 'complete_source_action':
        start, end = spec['source_action_range']
        step = spec['source_scene_fps'] / spec['fps']
        require(math.isfinite(start) and math.isfinite(end) and end > start, 'Missing original complete source interval')
        expected_count = math.ceil((end - start) / step - 1e-9)
        advancing = [row for row in spec['frames'] if not row.get('is_final_hold')]
        holds = [row for row in spec['frames'] if row.get('is_final_hold')]
        require(len(advancing) == expected_count and spec['frames'] == advancing + holds, 'Full advancing action followed by declared final holds is required')
        require(all(abs(row['scene_frame'] - (start + index * step)) < 1e-7 for index, row in enumerate(advancing)),
                'Original source-time progression changed; freeze/speed/reverse not a complete source action')
        require(all(abs(row['scene_frame'] - end) < 1e-7 for row in holds), 'Final holds do not show actual complete endpoint')
        require(isinstance(spec['looping'], bool) and (spec['looping'] or holds), 'Nonloop action requires actual endpoint hold')
    require(abs(spec['duration_seconds'] - len(spec['frames']) / spec['fps']) < 1e-9, 'Frame/time contract mismatch')
    require(set(spec['views']) == set(DEFAULT_VIEWS), 'Need front-quarter, rear-quarter and side complete views')
    require(all(len(v) == 3 and all(math.isfinite(float(x)) for x in v) for v in spec['views'].values()), 'Bad view directions')
    require(len(spec['target']) == 3 and all(math.isfinite(float(x)) for x in spec['target']), 'Bad camera target')
    require(1.5 <= spec['ortho_scale'] <= 4 and len(spec['limitations']) > 0, 'Framing or coverage limit missing')
    require(spec['actor_authorities'] and spec['timing_authorities'], 'Missing actor/timing authority')
    require(spec['cape_status'] in ('new_action_native_replay', 'body_only_diagnostic', 'original_donor_no_cape'), 'Cape status must be explicit')
    if spec['cape_status'] == 'new_action_native_replay':
        require(spec['cape_object'] and spec['cape_authorities'], 'Actual cape object/raw authority missing')
    else:
        require(spec['purpose'] == 'diagnostic_source_donor' or 'cape absent' in ' '.join(spec['limitations']).lower(), 'Body-only must be disclosed')
    require(spec['native_saves'] == spec['native_solves'] == 0, 'Media cannot save or solve')
    return spec


def input_hashes(spec):
    result = {spec['scene']['path']: spec['scene']['sha256']}
    for role in ('actor_authorities', 'timing_authorities', 'cape_authorities', 'check_authorities'):
        for path, digest in spec.get(role, {}).items():
            require(path not in result or result[path] == digest, 'Conflicting input authority')
            result[path] = digest
    return result


def verify_bank(name):
    bank = bank_path(name)
    freeze = read(bank / 'FREEZE.json')
    require(sha(bank / 'SPEC.json') == freeze['spec_sha256'], 'Spec changed')
    spec = validate_spec(read(bank / 'SPEC.json'))
    for path, digest in freeze['recipes'].items():
        require(sha(path) == digest, 'Frozen media recipe changed: ' + path)
    for path, digest in input_hashes(spec).items():
        require(sha(path) == digest, 'Frozen actor/cape/timing input changed: ' + path)
    for path, digest in freeze['binaries'].items():
        require(sha(path) == digest, 'Pinned executable changed: ' + path)
    return bank, spec, freeze


def unique_phases(spec):
    return list(dict.fromkeys(float(row['scene_frame']) for row in spec['frames']))


def png_info(path):
    data = Path(path).read_bytes()
    require(data[:8] == b'\x89PNG\r\n\x1a\n', 'Invalid PNG')
    pos, dims, metadata, ended = 8, None, {}, False
    while pos < len(data):
        require(pos + 12 <= len(data), 'Truncated PNG chunk')
        length = struct.unpack('>I', data[pos:pos + 4])[0]
        kind, payload = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + length]
        crc = data[pos + 8 + length:pos + 12 + length]
        require(len(payload) == length and len(crc) == 4, 'Truncated PNG payload')
        require(zlib.crc32(kind + payload) & 0xffffffff == struct.unpack('>I', crc)[0], 'PNG CRC mismatch')
        if kind == b'IHDR':
            dims = struct.unpack('>II', payload[:8])
        elif kind == b'tEXt':
            key, value = payload.split(b'\0', 1)
            metadata[key.decode('latin1')] = value.decode('latin1')
        elif kind == b'zTXt':
            key, value = payload.split(b'\0', 1)
            require(value[0] == 0, 'Unexpected PNG compression')
            metadata[key.decode('latin1')] = zlib.decompress(value[1:]).decode('latin1')
        elif kind == b'iTXt':
            key, value = payload.split(b'\0', 1)
            compressed, method = value[:2]
            _, _, value = value[2:].split(b'\0', 2)
            require(method == 0, 'Unexpected PNG text compression')
            metadata[key.decode('latin1')] = (zlib.decompress(value) if compressed else value).decode('utf-8')
        pos += length + 12
        if kind == b'IEND':
            ended = True
            break
    require(ended and pos == len(data) and dims, 'PNG missing end/trailing bytes')
    return dims, metadata


def validate_png(path, spec, view, phase):
    dimensions, metadata = png_info(path)
    require(dimensions == SIZE and Path(path).stat().st_size < MAX_BYTES, 'PNG size invalid')
    require(Path(metadata['File']).resolve() == Path(spec['scene']['path']).resolve(), 'Wrong saved-source PNG stamp')
    require(int(metadata['Frame']) == math.floor(phase), 'Wrong integer PNG phase stamp')
    require(metadata['Camera'] == 'R39 ' + view, 'Wrong camera stamp')
    require(metadata['Note'] == engine_note(spec), 'Wrong EEVEE engine/sample/source stamp')
    return {'sha256': sha(path), 'dimensions': list(dimensions), 'metadata': metadata,
            'exact_scene_frame_receipted_separately': phase}


def engine_note(spec):
    return 'R39 MOTION REVIEW ONLY BLENDER_EEVEE_NEXT samples=32 raytracing=off source='+spec['scene']['sha256']
