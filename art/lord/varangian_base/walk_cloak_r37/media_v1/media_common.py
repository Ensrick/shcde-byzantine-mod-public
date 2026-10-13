"""R37 media contract and read-only validation; no Blender/UI/encoding work."""
from pathlib import Path
import hashlib
import json
import os
import struct
import sys
import uuid
import zlib

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
ROOT = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37')
BANK_ROOT = Path('D:/CodexArtWork/Lord_Cloak_Weight_R37')
# This host's USERPROFILE is redirected; LOCALAPPDATA identifies the requested
# Windows account directory without checking in a personal absolute path.
OUT = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local'))).parents[1] / 'Downloads/Lord_Cloak_Weight_R37'
CANDIDATE = ROOT / 'damped_v1/Lord_R37_Cloaked_Walk.blend'
NATIVE_VERTICES, NATIVE_QUADS, NATIVE_PHASES = 4380, 4248, 121
NATIVE_PINS = [0, 2, 34, 36, 38, 40, 70, 72]
CONNECTIVITY_HELPER = REPO / 'art/lord/varangian_base/walk_cloak_r36/attachment_review/fixed_triangle_connectivity.py'
CONNECTIVITY_SHA256 = '77c0c89c413988d79b8a52bed7859137fdbf5ee425408a9ececfeacc122627eb'
ACTOR_SHA256 = '5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
CAPE = 'Lord_R37_Native_Cape_Replay'
VIEWS = {'quarter': (3, -4, .1), 'right_side': (-4, 0, .1),
         'rear_quarter': (-3, 4, .1), 'rear': (0, 4, .1)}
FRAMES = tuple(range(240, 360, 2))
FRAME_COUNT = len(FRAMES)
SIZE, STILL_SIZE, FPS = (480, 576), (640, 720), 30
SECONDS = FRAME_COUNT / FPS
MAX_BYTES = 5_000_000
LOCAL = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local')))
BLENDER = Path(os.environ.get('PROGRAMFILES', 'C:/Program Files')) / 'Blender Foundation/Blender 4.4/blender.exe'
FF = LOCAL / 'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe'
PROBE = LOCAL / 'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe'
BLENDER_SHA256 = 'fd21f4b9f9e7ae317d5bb7f27eada83aab3952cb27e245d0e3f8ab810eb277b5'
FF_SHA256 = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
PROBE_SHA256 = 'ae5db42a4b7d7fa719a325082e447adb5df674a69935117eb9dff2292a1f23ec'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def json_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def write_new_json(path, value):
    """Exclusive immutable record creation; never overwrite earlier evidence."""
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, indent=2)
        handle.flush()
        os.fsync(handle.fileno())


def checkpoint(path, value):
    """Only the explicitly mutable progress receipt is atomically replaced."""
    path = Path(path)
    require(path.name in ('checkpoint.json', 'package_progress.json'), 'Not a progress receipt')
    pending = path.with_name(path.name + '.' + uuid.uuid4().hex + '.pending')
    write_new_json(pending, value)
    os.replace(pending, path)


def owned_root(root):
    root = Path(root).resolve()
    require(root == BANK_ROOT.resolve() and not root.is_symlink(), 'Only the explicitly owned fixed media D: bank root is writable')
    return root


def bank_path(root, bank):
    require(bank.startswith('media_') and bank.replace('_', '').isalnum(), 'Unsafe media bank name')
    return owned_root(root) / bank


def owned_out(out):
    out = Path(out).resolve()
    require(out == OUT.resolve() and not out.is_symlink(), 'Only the declared R37 Downloads destination is owned')
    return out


def frame_names():
    return tuple(f'{index:03d}.png' for index in range(FRAME_COUNT))


def recipe_hashes():
    return {name: sha(OWN / name) for name in
            ('media_common.py', 'cloth_preview.py', 'render.py', 'video_io.py', 'package_video.py', 'compose_overview.py', 'DEPENDENCIES.json', 'pixel_guard.py')}


def check_dependencies():
    dependencies = read_json(OWN / 'DEPENDENCIES.json')
    for name, digest in dependencies['repo_files'].items():
        require(sha(REPO / name) == digest, 'Render dependency changed: ' + name)
    return dependencies


def check_executables(blender=False):
    rows = ((BLENDER, BLENDER_SHA256),) if blender else ((FF, FF_SHA256), (PROBE, PROBE_SHA256))
    for path, digest in rows:
        require(sha(path) == digest, 'Executable changed: ' + str(path))


def check_package_runtime():
    import sys
    import numpy
    import PIL
    dependencies = read_json(OWN / 'DEPENDENCIES.json')['package_runtime']
    require(sha(sys.executable) == dependencies['python_sha256'], 'Python binary changed')
    for name, module in (('numpy', numpy), ('PIL', PIL)):
        row = dependencies[name]
        require(module.__version__ == row['version'] and sha(module.__file__) == row['init_sha256'],
                'Package runtime changed: ' + name)
    return dependencies


def candidate_inputs(candidate):
    """Pin the actual saved candidate, protected source and exact native raw slice."""
    import numpy as np
    candidate = Path(candidate).resolve()
    require(candidate.is_relative_to(ROOT.resolve()) and candidate.name == CANDIDATE.name,
            'Candidate must be the named R37 native replay under the declared external R37 root')
    require(not candidate.is_symlink(), 'Candidate cannot be a symlink')
    build_path = candidate.parent / 'build.json'
    build = read_json(build_path)
    require(build['fixed_triangulation'] == 'TRIANGULATE FIXED beforeCLOTH andmatchingbeforeSolidify', 'Build lacks actual fixed native triangulation authority')
    require(Path(build['candidate']).resolve() == candidate, 'Build names another candidate')
    require(sha(candidate) == build['candidate_sha256'], 'Candidate changed after native solve')
    actor = Path(build['source']).resolve()
    require(build['source_sha256'] == ACTOR_SHA256 and sha(actor) == ACTOR_SHA256, 'Protected R34 source changed')
    require(build['review_frames'] == [240, 360] and build['fps'] == 60 and build['replay_object'] == CAPE,
            'Wrong replay object, phase range or native FPS')
    require(build['synthetic_closure'] is False, 'Synthetic closure is outside this review contract')
    raw_path = candidate.parent / 'native_samples.npz'
    require(sha(raw_path) == build['native_samples_sha256'], 'Native raw samples changed')
    setup_path = candidate.parent / 'setup.json'
    setup = read_json(setup_path)
    require(sha(setup_path) == build['setup_sha256'], 'Fixed native setup differs from build digest')
    require(setup['source_sha256'] == ACTOR_SHA256 and setup['input_sha256'] == build['input_sha256'],
            'Fixed native profile does not match build/source input')
    require(setup['pins'] == NATIVE_PINS and setup['physical_grid'] == [60, 73]
            and setup['maximum_native_steps'] == 961, 'Fixed native physical grid/binding/bound changed')
    triangulate = setup['triangulate_modifier']['writable_properties']
    require(triangulate['quad_method'] == 'FIXED' and triangulate['ngon_method'] == 'CLIP'
            and triangulate['min_vertices'] == 4 and triangulate['show_render'] and triangulate['show_viewport'],
            'Native profile does not use the fixed fabric split')
    actor_phases_path = candidate.parent / 'source_actor_phases.json'
    actor_phases = read_json(actor_phases_path)
    require(actor_phases['source_sha256'] == ACTOR_SHA256 and actor_phases['frames'] == list(range(240, 361))
            and actor_phases['hashes'] == build['source_full121_phase_hashes'], 'Native original actor phase authority differs')
    require(type(build['native_steps']) is int and NATIVE_PHASES <= build['native_steps'] <= 961,
            'Wrong actual fixed native sample count (961 samples maximum)')
    start, end = build['native_review_frames']
    require(0 <= start < end < build['native_steps'] and end - start == 120, 'Wrong native raw review slice')
    with np.load(raw_path, allow_pickle=False) as raw:
        positions, review = raw['positions'], raw['review_positions']
        require(positions.shape == (build['native_steps'], NATIVE_VERTICES, 3) and review.shape == (NATIVE_PHASES, NATIVE_VERTICES, 3),
                'Wrong native raw sample dimensions')
        require(np.isfinite(positions).all() and np.array_equal(review, positions[start:end + 1]),
                'Replay is not the exact finite native raw slice')
        require(np.array_equal(raw['frames'], np.arange(build['native_steps'])), 'Native frame numbering differs')
        require(raw['faces'].shape == (NATIVE_QUADS, 4) and raw['pins'].tolist() == NATIVE_PINS,
                'Unexpected R37 cloth topology or binding')
        require(raw['faces'].dtype.kind in 'iu' and int(raw['faces'].min()) >= 0
                and int(raw['faces'].max()) < NATIVE_VERTICES, 'Invalid fixed native face indices')
        require(sha(CONNECTIVITY_HELPER) == CONNECTIVITY_SHA256, 'Frozen fixed connectivity checker changed')
        sys.path.insert(0, str(CONNECTIVITY_HELPER.parent))
        import fixed_triangle_connectivity as fc
        connection = fc.require_fixed_connectivity(raw['triangles'], raw['faces'], 'Stored actual native fabric')
        canonical = fc.canonical_oriented_triangles(raw['triangles'])
        byte_digest = hashlib.sha256(canonical.tobytes()).hexdigest()
        require(byte_digest == build['fixed_native_triangles_sha256'], 'Stored native fixed triangle digest differs from build')
        require(raw['triangle_connectivity_sha256'].shape == (build['native_steps'],)
                and np.all(raw['triangle_connectivity_sha256'] == byte_digest)
                and np.array_equal(raw['triangle_frames'], np.arange(build['native_steps'])),
                'Not every actual native sample records the same fixed triangle connectivity')
        seam = float(np.linalg.norm(review[0] - review[-1], axis=1).max())
        require(abs(seam - build['review_wrap_gap_m']) < 1e-9, 'Native seam receipt differs from raw samples')
    return {'source': str(candidate), 'source_sha256': sha(candidate), 'actor_source': str(actor),
            'actor_source_sha256': ACTOR_SHA256, 'build_receipt': str(build_path), 'build_sha256': sha(build_path),
            'native_samples': str(raw_path), 'native_samples_sha256': sha(raw_path),
            'native_review_frames': [start, end], 'native_steps': build['native_steps'],
            'native_wrap_gap_m': seam, 'synthetic_closure': False,
            'native_setup_receipt': str(setup_path), 'native_setup_sha256': sha(setup_path), 'native_profile': setup,
            'native_actor_phase_receipt': str(actor_phases_path), 'native_actor_phase_sha256': sha(actor_phases_path),
            'native_vertices': NATIVE_VERTICES, 'native_quads': NATIVE_QUADS, 'native_phases': NATIVE_PHASES,
            'fixed_native_triangles_sha256': byte_digest,
            'fixed_oriented_connectivity_sha256': connection['triangle_connectivity_sha256'],
            'fixed_native_triangle_count': connection['triangles'],
            'fixed_connectivity_checker_sha256': CONNECTIVITY_SHA256}


def verify_inputs(inputs):
    for path_key, hash_key in (('source', 'source_sha256'), ('actor_source', 'actor_source_sha256'),
                              ('build_receipt', 'build_sha256'), ('native_samples', 'native_samples_sha256'),
                              ('native_setup_receipt', 'native_setup_sha256')):
        require(sha(inputs[path_key]) == inputs[hash_key], 'Frozen input changed: ' + path_key)
    require(sha(inputs['native_actor_phase_receipt']) == inputs['native_actor_phase_sha256'], 'Frozen original actor phase authority changed')


def png_info(path):
    """Check every PNG chunk CRC and read Blender provenance without Pillow."""
    data = Path(path).read_bytes()
    require(data[:8] == b'\x89PNG\r\n\x1a\n', 'Invalid PNG header: ' + str(path))
    position, metadata, dimensions, ended = 8, {}, None, False
    while position < len(data):
        require(position + 12 <= len(data), 'Truncated PNG chunk')
        length = struct.unpack('>I', data[position:position + 4])[0]
        kind = data[position + 4:position + 8]
        payload = data[position + 8:position + 8 + length]
        crc = data[position + 8 + length:position + 12 + length]
        require(len(payload) == length and len(crc) == 4, 'Truncated PNG payload')
        require(zlib.crc32(kind + payload) & 0xffffffff == struct.unpack('>I', crc)[0], 'PNG CRC failed')
        if kind == b'IHDR':
            dimensions = struct.unpack('>II', payload[:8])
        elif kind == b'tEXt':
            key, value = payload.split(b'\0', 1)
            metadata[key.decode('latin1')] = value.decode('latin1')
        elif kind == b'zTXt':
            key, value = payload.split(b'\0', 1)
            require(value[0] == 0, 'Unknown PNG compression')
            metadata[key.decode('latin1')] = zlib.decompress(value[1:]).decode('latin1')
        elif kind == b'iTXt':
            key, value = payload.split(b'\0', 1)
            compressed, method = value[:2]
            _, _, value = value[2:].split(b'\0', 2)
            require(method == 0, 'Unknown PNG text compression')
            metadata[key.decode('latin1')] = (zlib.decompress(value) if compressed else value).decode('utf-8')
        position += length + 12
        if kind == b'IEND':
            ended = True
            break
    require(ended and position == len(data) and dimensions is not None, 'PNG has missing end/trailing data')
    return dimensions, metadata


def validate_png(path, source, view, frame, dimensions, samples):
    size, metadata = png_info(path)
    require(size == dimensions, 'Wrong PNG dimensions')
    require(Path(metadata['File']).resolve() == Path(source).resolve(), 'PNG names another candidate')
    require(int(metadata['Frame']) == frame and metadata['Camera'] == 'R37 ' + view, 'PNG phase/camera changed')
    require(int(metadata['cycles.ViewLayer.samples']) == samples, 'PNG Cycles sample count changed')
    require(Path(path).stat().st_size < MAX_BYTES, 'Image exceeds 5 MB review limit')
    return {'sha256': sha(path), 'dimensions': list(size), 'metadata': metadata}


def validate_manifest(record, view):
    from pixel_guard import POLICY
    require(view in VIEWS and record['view'] == view, 'Wrong view')
    require(record['frame_numbers'] == list(FRAMES) and record['dimensions'] == list(SIZE), 'Wrong/incomplete frame bank')
    require(record['playback_fps'] == FPS and record['duration_seconds'] == SECONDS, 'Wrong playback timing')
    require(record['actor_source_sha256'] == ACTOR_SHA256 and record['cape_object'] == CAPE and record['native_saves'] == 0,
            'Wrong native authority or cape object')
    require(set(record['frames']) == set(frame_names()), 'Missing/unexpected frame')
    require(record['recipes'] == recipe_hashes(), 'Media recipes changed')
    require(record['dependencies'] == check_dependencies(), 'Media dependency pins differ')
    require(record['blender_sha256'] == BLENDER_SHA256, 'Wrong Blender binary')
    require(record['cycles_samples'] in (8, 16) and record['still_cycles_samples'] in (8, 16), 'Wrong render samples')
    require(record['native_vertices'] == NATIVE_VERTICES and record['native_quads'] == NATIVE_QUADS
            and record['native_phases'] == NATIVE_PHASES, 'Wrong fixed native authority')
    require(record['native_profile'] == read_json(record['native_setup_receipt']), 'Fixed native profile changed')
    require(record['fixed_connectivity_checker_sha256'] == CONNECTIVITY_SHA256
            and record['fixed_native_triangle_count'] == NATIVE_QUADS * 2, 'Wrong fixed native triangle authority')
    replay = record['replay_check']
    require(replay['fixed_triangle_integer_phases_checked'] == 121 and replay['fixed_triangle_half_phases_checked'] == 120
            and replay['fixed_oriented_connectivity_sha256'] == record['fixed_oriented_connectivity_sha256'],
            'Missing exact fixed connectivity replay/half-phase authority')
    require(record['pixel_guard_policy'] == POLICY, 'Native pixel refusal policy changed')
    verify_inputs(record)
