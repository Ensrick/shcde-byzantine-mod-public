"""R38 media contract and read-only validation; no Blender/UI/encoding work."""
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
ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38')
BANK_ROOT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold_walk_media')
NATIVE_BINDING = BANK_ROOT / 'NATIVE_INPUTS.json'
# This host's USERPROFILE is redirected; LOCALAPPDATA identifies the requested
# Windows account directory without checking in a personal absolute path.
OUT = BANK_ROOT / 'review'
CANDIDATE = ROOT / 'pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend'
BASELINE_SETUP = ROOT / 'pattern_mass4_v1/setup.json'
BASELINE_SETUP_SHA256 = '37afc0a1a095ee8d71b0a800b9a7b358182f12bb162816bf14aea82387d5f7a9'
NATIVE_VERTICES, NATIVE_FACES, NATIVE_TRIANGLES, NATIVE_PHASES = 1413, 2629, 2629, 121
NATIVE_PINS = [5, 6, 23, 24, 25, 26, 42, 43]
CONNECTIVITY_HELPER = OWN / 'fixed_triangle_connectivity.py'
CONNECTIVITY_SHA256 = '880aa30b71d97adaf13070c57335c308035f5f084f50e4daee25e99619ba2330'
ACTOR_SHA256 = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
NATIVE_FREEZE = OWN.parent / 'FOLD002_V1_FREEZE.json'
NATIVE_FREEZE_SHA256 = '9cf3841209426dc788ffff1bc6950eaeb748ca01177b74d2f2758b6891a2bd43'
CAPE = 'Lord_R38_Native_Cape_Replay'
VIEWS = {'right_side': (-4, 0, .1), 'rear_quarter': (-3, 4, .1)}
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
    require(out == OUT.resolve() and not out.is_symlink(), 'Only the declared R38 D: review destination is owned')
    return out


def frame_names():
    return tuple(f'{index:03d}.png' for index in range(FRAME_COUNT))


def recipe_hashes():
    return {name: sha(OWN / name) for name in
            ('media_common.py', 'cloth_preview.py', 'render.py', 'DEPENDENCIES.json', 'pixel_guard.py', 'fixed_triangle_connectivity.py', 'bind_candidate.py', 'package_video.py', 'video_io.py')}


def check_dependencies():
    dependencies = read_json(OWN / 'DEPENDENCIES.json')
    for name, digest in dependencies['repo_files'].items():
        require(sha(REPO / name) == digest, 'Render dependency changed: ' + name)
    if (OWN/'FREEZE.json').exists():
        require(read_json(OWN/'FREEZE.json')['production_recipes']==recipe_hashes(),'Final media recipes changed after freeze')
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


def require_frozen_inputs(inputs):
    """The completed native is bound separately after recipe freeze, before any pixels."""
    require((OWN/'FREEZE.json').exists(), 'Diagnostic recipe must be frozen first')
    require(read_json(OWN/'FREEZE.json')['production_recipes']==recipe_hashes(), 'Frozen diagnostic modules changed')
    require(NATIVE_BINDING.exists() and not NATIVE_BINDING.is_symlink(), 'Completed native input binding must precede pixels')
    binding=read_json(NATIVE_BINDING)
    require(binding['recipe_freeze_sha256']==sha(OWN/'FREEZE.json') and binding['production_recipes']==recipe_hashes(), 'Native binding names another recipe')
    frozen=binding['native_inputs']
    required=('source','source_sha256','actor_source','actor_source_sha256','build_receipt','build_sha256',
              'native_samples','native_samples_sha256','native_setup_receipt','native_setup_sha256',
              'native_actor_phase_receipt','native_actor_phase_sha256','pattern_input','pattern_input_sha256',
              'input_gate','input_gate_sha256','native_dispatch_freeze','native_dispatch_freeze_sha256')
    require(all(key in inputs for key in required), 'Missing actual native binding identity')
    for key in set(inputs).intersection(frozen):
        if key in ('native_wrap_gap_m','native_all_sample_pin_error_m'):
            require(abs(inputs[key]-frozen[key])<1e-12, 'Actual native scalar differs from bound samples: '+key)
        else:
            require(inputs[key]==frozen[key], 'Completed fold002 native input drift: '+key)


def candidate_inputs(candidate, require_binding=True):
    """Bind the actual triangular tailored garment and corrected source, never a grid assumption."""
    import numpy as np
    candidate=Path(candidate).resolve()
    require(candidate==CANDIDATE.resolve() and not candidate.is_symlink(),'Wrong selected tailored candidate')
    require(sha(NATIVE_FREEZE)==NATIVE_FREEZE_SHA256,'Selected native dispatch freeze changed')
    native_freeze=read_json(NATIVE_FREEZE)
    for path,digest in native_freeze['dependencies'].items():require(sha(path)==digest,'Native dependency drift: '+path)
    require(native_freeze['changed_parameter']=={'parent':'mass4_v1','bending_damping_old':.02,'bending_damping_new':.002}, 'Wrong declared fold-only change')
    sys.path.insert(0,str(OWN.parent));import mass_recipe_guard
    baseline_dependencies=mass_recipe_guard.dependencies(OWN.parent)
    require(all(native_freeze['dependencies'].get(path)==digest for path,digest in baseline_dependencies.items()), 'Baseline protection proof guards omitted')
    fold_recipe=(OWN.parent/'build_pattern_fold_trial.py').read_text()
    require(fold_recipe.count('cs.bending_damping=.002;')==1, 'Fold-only recipe replacement missing or duplicated')
    require(fold_recipe.replace('cs.bending_damping=.002;','cs.bending_damping=.02;')==(OWN.parent/'build_pattern_mass_trial.py').read_text(), 'Undeclared native recipe change beyond angular damping')
    input_path=Path(native_freeze['input'])
    gate_path=Path(native_freeze['input_gate']);gate=read_json(gate_path)
    require(sha(input_path)==native_freeze['input_sha256'] and sha(gate_path)==native_freeze['input_gate_sha256'], 'Selected pattern/gate changed')
    require(gate['status']=='PASS' and gate['total_crossing_pairs']==0 and len(gate['targets'])==34
            and gate['source_sha256']==ACTOR_SHA256 and gate['input_sha256']==sha(input_path),'Input gate/source mismatch')
    build_path=candidate.parent/'build.json';build=read_json(build_path)
    require(Path(build['candidate']).resolve()==candidate and sha(candidate)==build['candidate_sha256'],'Saved candidate/build mismatch')
    actor=Path(build['source'])
    require(actor.resolve()==Path(native_freeze['source']).resolve() and build['source_sha256']==ACTOR_SHA256
            and sha(actor)==ACTOR_SHA256,'Corrected arm source changed')
    require(build['freeze_sha256']==NATIVE_FREEZE_SHA256 and build['input_sha256']==sha(input_path)
            and build['recipe_sha256']==sha(OWN.parent/'build_pattern_fold_trial.py'),'Native freeze/recipe/input mismatch')
    require(build['synthetic_closure'] is False,'Synthetic closing phase forbidden')
    setup_path=candidate.parent/'setup.json';setup=read_json(setup_path)
    require(setup['source_sha256']==ACTOR_SHA256 and setup['input_sha256']==sha(input_path)
            and setup['freeze_sha256']==NATIVE_FREEZE_SHA256 and setup['vertices']==NATIVE_VERTICES
            and setup['pins']==NATIVE_PINS and setup['warmup']==120 and setup['final_step']==600,'Wrong native pattern profile')
    require(native_freeze['mass_scale']==4.0 and setup['mass_scale']==4.0, 'Wrong inherited solver mass4 profile')
    require(setup['mass_units_note']=='Solver parameter only; not a calibrated wool mass.', 'Mass calibration must not be implied')
    require(sha(BASELINE_SETUP)==BASELINE_SETUP_SHA256, 'Frozen mass4 baseline setup changed')
    baseline=read_json(BASELINE_SETUP)
    require(set(setup)==set(baseline)|{'mass_scale','mass_units_note'}, 'Undeclared setup fields in fold-only trial')
    for key in baseline:
        if key=='freeze_sha256':
            continue
        if key=='profile':
            require(set(setup[key])==set(baseline[key]), 'Solver profile fields changed')
            for parameter,value in baseline[key].items():
                expected=float(np.float32(.002)) if parameter=='bending_damping' else value
                require(abs(setup[key][parameter]-expected)<1e-12, 'Fold-only solver profile differs: '+parameter)
        else:
            require(setup[key]==baseline[key], 'Nonmass native setup differs: '+key)
    actor_path=candidate.parent/'source_actor_phases.json';actor_receipt=read_json(actor_path)
    require(sha(actor_path)==build['actor_source_sha256'] and actor_receipt['source_sha256']==ACTOR_SHA256
            and actor_receipt['frames']==list(range(240,361)) and len(actor_receipt['hashes'])==121
            and all(len(value)==64 for value in actor_receipt['hashes']),'Missing original actor phase authority')
    raw_path=candidate.parent/'native_samples.npz'
    require(sha(raw_path)==build['native_samples_sha256'],'Actual raw sample hash differs')
    require(type(build['native_steps']) is int and 481<=build['native_steps']<=601,'Unexpected actual native sample count')
    start,end=build['selected']
    require(120<=start<end<build['native_steps'] and end-start==120 and (start-120)%120==0,'Wrong complete recorded cycle')
    require(sha(CONNECTIVITY_HELPER)==CONNECTIVITY_SHA256,'Generic actual connectivity checker changed')
    sys.path.insert(0,str(OWN));import fixed_triangle_connectivity as fc
    with np.load(raw_path,allow_pickle=False) as raw,np.load(input_path,allow_pickle=False) as fitted:
        positions,review=raw['positions'],raw['review_positions']
        require(positions.shape==(build['native_steps'],NATIVE_VERTICES,3)
                and review.shape==(121,NATIVE_VERTICES,3) and np.isfinite(positions).all()
                and np.array_equal(review,positions[start:end+1]),'Not actual finite selected native samples')
        require(np.array_equal(raw['frames'],np.arange(build['native_steps'])),'Raw clock differs')
        require(raw['faces'].shape==(NATIVE_FACES,3) and np.array_equal(raw['faces'],fitted['faces'])
                and raw['pins'].tolist()==NATIVE_PINS,'Tailored triangles/bindings differ')
        require(fitted['positions'].shape==(NATIVE_VERTICES,3) and fitted['uv'].shape==(NATIVE_FACES*3,2)
                and np.isfinite(fitted['uv']).all(),'Wrong fitted garment/UV dimensions')
        connection=fc.require_fixed_connectivity(raw['triangles'],raw['faces'],'Actual saved tailored fabric')
        byte_digest=connection['triangle_connectivity_sha256']
        require(byte_digest==build['exact_fixed_triangle_sha256']
                and raw['triangle_connectivity_sha256'].shape==(build['native_steps'],)
                and np.all(raw['triangle_connectivity_sha256']==byte_digest),'Actual native triangle proofs incomplete')
        clock=np.where(raw['frames']<=120,0,(raw['frames']-120)%120)
        require(np.array_equal(raw['binding_phase'],clock),'Actual binding clock differs')
        pin_error=float(np.linalg.norm(positions[:,NATIVE_PINS]-fitted['targets'][clock],axis=2).max())
        require(pin_error<.0001,'Actual native pins depart from original sewn targets')
        seam=float(np.linalg.norm(review[0]-review[-1],axis=1).max())
        require(abs(seam-build['loop_max_m'])<1e-9,'Actual open-loop gap differs from receipt')
    result={'source':str(candidate),'source_sha256':sha(candidate),'actor_source':str(actor),'actor_source_sha256':ACTOR_SHA256,
            'build_receipt':str(build_path),'build_sha256':sha(build_path),'native_samples':str(raw_path),'native_samples_sha256':sha(raw_path),
            'native_review_frames':[start,end],'native_steps':build['native_steps'],'native_wrap_gap_m':seam,'synthetic_closure':False,
            'native_setup_receipt':str(setup_path),'native_setup_sha256':sha(setup_path),'native_profile':setup,
            'native_actor_phase_receipt':str(actor_path),'native_actor_phase_sha256':sha(actor_path),
            'native_vertices':NATIVE_VERTICES,'native_faces':NATIVE_FACES,'native_phases':NATIVE_PHASES,
            'fixed_native_triangles_sha256':byte_digest,'fixed_oriented_connectivity_sha256':byte_digest,
            'fixed_native_triangle_count':connection['triangles'],'fixed_connectivity_checker_sha256':CONNECTIVITY_SHA256,
            'pattern_input':str(input_path),'pattern_input_sha256':sha(input_path),'input_gate':str(gate_path),'input_gate_sha256':sha(gate_path),
            'native_dispatch_freeze':str(NATIVE_FREEZE),'native_dispatch_freeze_sha256':NATIVE_FREEZE_SHA256,
            'native_all_sample_pin_error_m':pin_error,'solver_mass_scale':4.0,
            'fold_damping_only_setup_verified':True,'bending_damping':float(np.float32(.002)),'baseline_setup':str(BASELINE_SETUP),'baseline_setup_sha256':BASELINE_SETUP_SHA256}
    if require_binding:require_frozen_inputs(result)
    return result


def verify_inputs(inputs):
    require_frozen_inputs(inputs)
    for path_key, hash_key in (('source', 'source_sha256'), ('actor_source', 'actor_source_sha256'),
                              ('build_receipt', 'build_sha256'), ('native_samples', 'native_samples_sha256'),
                              ('native_setup_receipt', 'native_setup_sha256')):
        require(sha(inputs[path_key]) == inputs[hash_key], 'Frozen input changed: ' + path_key)
    require(sha(inputs['native_actor_phase_receipt']) == inputs['native_actor_phase_sha256'], 'Frozen original actor phase authority changed')
    for path,digest in read_json(NATIVE_FREEZE)['dependencies'].items():require(sha(path)==digest,'Native dependency drift after binding: '+path)
    for key in ('pattern_input','input_gate','native_dispatch_freeze','baseline_setup'):
        if key in inputs:require(sha(inputs[key])==inputs[key+'_sha256'],'Selected patterned input drift: '+key)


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
    require(int(metadata['Frame']) == frame and metadata['Camera'] == 'R38 ' + view, 'PNG phase/camera changed')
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
    require(record['native_vertices'] == NATIVE_VERTICES and record['native_faces'] == NATIVE_FACES
            and record['native_phases'] == NATIVE_PHASES, 'Wrong fixed native authority')
    require(record['native_profile'] == read_json(record['native_setup_receipt']), 'Fixed native profile changed')
    require(record['fixed_connectivity_checker_sha256'] == CONNECTIVITY_SHA256
            and record['fixed_native_triangle_count'] == NATIVE_TRIANGLES, 'Wrong fixed native triangle authority')
    replay = record['replay_check']
    require(replay['fixed_triangle_integer_phases_checked'] == 121 and replay['fixed_triangle_half_phases_checked'] == 120
            and replay['fixed_oriented_connectivity_sha256'] == record['fixed_oriented_connectivity_sha256'],
            'Missing exact fixed connectivity replay/half-phase authority')
    require(record['pixel_guard_policy'] == POLICY, 'Native pixel refusal policy changed')
    verify_inputs(record)
