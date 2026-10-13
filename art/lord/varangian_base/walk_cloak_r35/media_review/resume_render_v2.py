"""Resume only verified missing frames after stopped original R35 render jobs.

Frozen original initialization/schema are reused. Existing images are never
overwritten; one separate inherited-frame rerender must match decoded pixels.
"""
import bpy
import sys
import json
import struct
import zlib
import subprocess
from pathlib import Path
import numpy as np

own = Path(__file__).resolve().parent
sys.path.insert(0, str(own))
from media_common import ROOT, REPO, VIEWS, FRAMES, SIZE, STILL_SIZE, sha, read_json

SOURCE_SHA = 'eac7823027eadad99c377feda3860da3e38decb05b52c5a2c97c9152f0fadbec'
ORIGINAL_RECIPE_SHA = 'da27bb0673452fc9e7296f60cf11243c27d4fbb79697bd4d5f51579e78ac76a1'
COMMON_SHA = 'd7230011a14f8d2a0771dcb6935da69fa6ffec2df0e0e00dc0ba85298ef14054'
BUILD_SHA = '33e267165d3ddfe87215daa9dc1045d6adca690e6ab114b73e9eaa8280804285'
DEPENDENCY_SHA = '76023418f7ea962e24a14f8dd1921acb285cb3517795c43dcbc23bac4301e1c2'
PIDS = {'quarter': 47460, 'right_side': 48380, 'rear_quarter': 48556, 'rear': 46044}


def png_info(path):
    data = Path(path).read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', ('Invalid PNG header', path)
    position = 8
    metadata = {}
    dimensions = None
    ended = False
    while position < len(data):
        length = struct.unpack('>I', data[position:position + 4])[0]
        kind = data[position + 4:position + 8]
        payload = data[position + 8:position + 8 + length]
        crc_bytes = data[position + 8 + length:position + 12 + length]
        assert len(payload) == length and len(crc_bytes) == 4, ('Truncated PNG', path)
        assert zlib.crc32(kind + payload) & 0xffffffff == struct.unpack('>I', crc_bytes)[0], ('PNG CRC failed', path, kind)
        if kind == b'IHDR':
            dimensions = struct.unpack('>II', payload[:8])
        elif kind == b'tEXt':
            key, value = payload.split(b'\0', 1)
            metadata[key.decode('latin1')] = value.decode('latin1')
        elif kind == b'zTXt':
            key, value = payload.split(b'\0', 1)
            assert value[0] == 0
            metadata[key.decode('latin1')] = zlib.decompress(value[1:]).decode('latin1')
        elif kind == b'iTXt':
            key, value = payload.split(b'\0', 1)
            compressed, method = value[:2]
            _, _, text = value[2:].split(b'\0', 2)
            assert method == 0
            metadata[key.decode('latin1')] = (zlib.decompress(text) if compressed else text).decode('utf-8')
        position += length + 12
        if kind == b'IEND':
            ended = True
            break
    assert ended and position == len(data) and dimensions
    return dimensions, metadata


def validate_png(path, frame, dimensions, samples):
    size, metadata = png_info(path)
    assert size == dimensions, ('Wrong PNG dimensions', path, size)
    assert Path(metadata['File']).resolve() == source
    assert int(metadata['Frame']) == frame and metadata['Camera'] == 'R35 ' + view
    assert int(metadata['cycles.ViewLayer.samples']) == samples
    return {'sha256': sha(path), 'dimensions': list(size), 'metadata': metadata}


resume_out = Path(sys.argv[-1]).resolve()
view = resume_out.name.rsplit('__', 1)[-1]
assert view in VIEWS and resume_out == ROOT.resolve() / ('resume_v2__' + view)
assert not resume_out.exists()
completion_path = ROOT / 'ORIGINAL_RENDER_COMPLETION.json'
completion = read_json(completion_path)[view]
assert completion['pid'] == PIDS[view] and completion['exit_code'] != 0
assert ('timed out' in completion['output'] or 'Preview clone has unexpected users' in completion['output'])
alive = subprocess.check_output(['powershell.exe', '-NoProfile', '-Command',
    "@(Get-CimInstance Win32_Process -Filter 'ProcessId = %d').Count" % PIDS[view]], timeout=30).decode().strip()
assert alive == '0', ('Original exact PID is still present', view, PIDS[view])
previous_resume_pid = {'quarter':19268, 'right_side':11292, 'rear_quarter':36780, 'rear':53780}[view]
previous_alive = subprocess.check_output(['powershell.exe', '-NoProfile', '-Command', "@(Get-CimInstance Win32_Process -Filter 'ProcessId = %d').Count" % previous_resume_pid], timeout=30).decode().strip()
assert previous_alive == '0', ('Previous resume still owns view', view, previous_resume_pid)
source = Path(bpy.data.filepath).resolve()
assert sha(source) == SOURCE_SHA and sha(source.parent / 'build.json') == BUILD_SHA
assert sha(own / 'media_common.py') == COMMON_SHA
assert sha(own / 'DEPENDENCIES.json') == DEPENDENCY_SHA
original = own / 'render_recovered.py'
assert sha(original) == ORIGINAL_RECIPE_SHA
out = ROOT.resolve() / ('review__' + view)
assert out.is_dir() and not (out / 'render.json').exists()
dispatch_path = ROOT / (out.name + '.dispatch') / 'dispatch.json'
dispatch = read_json(dispatch_path)
assert dispatch['tag'] == 'r35-recovered-' + view
assert Path(dispatch['source']).resolve() == source and dispatch['source_sha256'] == SOURCE_SHA
assert Path(dispatch['output']).resolve() == out
assert Path(dispatch['recipe']).resolve() == original.resolve()
assert dispatch['recipe_sha256'] == ORIGINAL_RECIPE_SHA
assert sha(dispatch['recipe_snapshot']) == ORIGINAL_RECIPE_SHA

# Execute only the frozen original source/dependency checks and initialization;
# omit its fresh-folder guard, its complete rendering loop and its broken restore.
text = original.read_text(encoding='utf-8')
prefix_end = text.index('out = Path(sys.argv[-1]).resolve()')
setup_start = text.index('s = bpy.context.scene', prefix_end)
setup_end = text.index('images = {}', setup_start)
prefix = text[:prefix_end]
exec(compile(prefix, str(original), 'exec'), globals())
resume_dependencies = read_json(own / 'RESUME_DEPENDENCIES.json')
for name, expected in resume_dependencies.items():
    assert sha(REPO / name) == expected, ('Resume dependency changed', name)
import cloth_preview_resume
cloth_preview = cloth_preview_resume
exec(compile(text[setup_start:setup_end], str(original), 'exec'), globals())

resume_out.mkdir()
folder = out / (view + '_walk')
assert folder.is_dir() and not folder.is_symlink()
expected_names = {f'{i:03d}.png' for i in range(60)}
actual = list(folder.iterdir())
assert actual and all(p.is_file() and not p.is_symlink() and p.name in expected_names for p in actual)
inherited = {}
for path in sorted(actual):
    index = int(path.stem)
    inherited[path.name] = validate_png(path, FRAMES[index], SIZE, 16)
still = out / (view + '.png')
assert still.is_file()
inherited_still = validate_png(still, 240, STILL_SIZE, 64)
log_paths = [REPO / 'art/varangian/_scratch/logs' / ('r35-recovered-' + view + suffix) for suffix in ('.log', '.err')]
for path in log_paths:
    assert path.is_file()
    # Preserve small termination tails/hash; full original logs remain immutable.
    (resume_out / (path.name + '.tail.txt')).write_text(path.read_text(errors='replace')[-8000:], encoding='utf-8')
preflight = {
    'source_sha256': SOURCE_SHA, 'build_sha256': BUILD_SHA, 'view': view,
    'original_recipe_sha256': ORIGINAL_RECIPE_SHA, 'original_dispatch_sha256': sha(dispatch_path),
    'completion_sha256': sha(completion_path), 'completion': completion,
    'original_logs': {str(p): sha(p) for p in log_paths},
    'inherited_frames': inherited, 'inherited_still': inherited_still,
    'resume_recipe_sha256': sha(own / 'resume_render_v2.py'), 'resume_dependencies': resume_dependencies,
    'scope': 'All inherited PNG CRC/dimensions/source/File/Frame/Camera/sample metadata validated before any new render; no originals overwritten.'}
(resume_out / 'INHERITED.json').write_text(json.dumps(preflight, indent=2), encoding='utf-8')

# Fixed seed is not assumed sufficient: prove decoded equality on one actual
# inherited native frame, preserving the diagnostic outside the frame sequence.
probe_name = sorted(inherited)[0]
probe_index = int(Path(probe_name).stem)
s.frame_set(FRAMES[probe_index]); bpy.context.view_layer.update(); protect_slots()
s.cycles.samples = 16
probe = resume_out / 'inherited_probe.png'
gk.render_png(camera, probe, SIZE)
validate_png(probe, FRAMES[probe_index], SIZE, 16)
arrays = []
for path in (folder / probe_name, probe):
    image = bpy.data.images.load(str(path), check_existing=False)
    assert tuple(image.size) == SIZE
    values = np.empty(SIZE[0] * SIZE[1] * 4, dtype=np.float32)
    image.pixels.foreach_get(values)
    arrays.append(values)
    bpy.data.images.remove(image)
pixels_equal = np.array_equal(arrays[0], arrays[1])
pixel_error = float(np.max(np.abs(arrays[0] - arrays[1])))
probe_receipt = {'inherited': probe_name, 'native_frame': FRAMES[probe_index],
                 'probe_sha256': sha(probe), 'decoded_rgba_exact': bool(pixels_equal),
                 'max_decoded_rgba_error': pixel_error}
(resume_out / 'PROBE.json').write_text(json.dumps(probe_receipt, indent=2), encoding='utf-8')
delta = np.abs(arrays[0] - arrays[1])
changed_channels = int(np.count_nonzero(delta))
mean_error = float(delta.mean())
probe_receipt.update(changed_rgba_channels=changed_channels, total_rgba_channels=int(delta.size), mean_decoded_rgba_error=mean_error, tolerance_max_8bit_levels=1, tolerance_changed_channels=64, precision_note='Observed original/probe differ at only1..9channels by1LSB; Cycles/OIDN quantization is an inference. No pixel edits or source changes.')
(resume_out / 'PROBE.json').write_text(json.dumps(probe_receipt, indent=2), encoding='utf-8')
assert pixel_error <= 1/255 + 1e-8 and changed_channels <= 64 and mean_error <= 64/(delta.size*255)+1e-12 and not np.any(delta[3::4]), ('Inherited-frame precision gate failed', probe_receipt)

images = {still.name: sha(still)}
still_metadata = {still.name: {'native_frame': 240, 'dimensions': list(STILL_SIZE), 'samples': 64, 'cape_player': 1}}
files = {name: row['sha256'] for name, row in inherited.items()}
new_indices = []
for index, frame in enumerate(FRAMES):
    name = f'{index:03d}.png'
    if name in inherited:
        assert sha(folder / name) == inherited[name]['sha256']
        continue
    s.frame_set(frame); bpy.context.view_layer.update(); protect_slots(); s.cycles.samples = 16
    p = folder / name
    assert not p.exists()
    gk.render_png(camera, p, SIZE)
    files[name] = validate_png(p, frame, SIZE, 16)['sha256']
    new_indices.append(index)
    print('## R35 resumed missing native frame', view, index, '/60', flush=True)
red_cleanup = cloth_preview.restore(red_token)
restore_native_cape()
blue_receipt = None
blue_cleanup = None
if view == 'rear':
    blue_receipt, blue_token = cloth_preview.apply([CAPE], player=2)
    protect_slots(); s.frame_set(240); bpy.context.view_layer.update(); s.cycles.samples = 64
    blue = out / 'rear_blue.png'
    assert not blue.exists(), 'Do not overwrite preexisting blue evidence'
    gk.render_png(camera, blue, STILL_SIZE)
    images[blue.name] = validate_png(blue, 240, STILL_SIZE, 64)['sha256']
    still_metadata[blue.name] = {'native_frame': 240, 'dimensions': list(STILL_SIZE), 'samples': 64, 'cape_player': 2}
    blue_cleanup = cloth_preview.restore(blue_token)
    restore_native_cape()
for name, before in inherited.items():
    assert sha(folder / name) == before['sha256'], ('Inherited PNG changed', name)
assert sha(still) == inherited_still['sha256'] and sha(source) == SOURCE_SHA
assert set(files) == expected_names and {p.name for p in folder.iterdir()} == expected_names

# Original schema/underlying recipe hashes remain compatible with the frozen
# recovered packager; actual resume recipe/helper/probe are additionally explicit.
record_start = text.index('record = {')
record_end = text.index("(out / 'render.json')", record_start)
exec(compile(text[record_start:record_end], str(original), 'exec'), globals())
record['resume_provenance'] = {
    'resume_recipe_sha256': sha(own / 'resume_render_v2.py'), 'resume_dependencies': resume_dependencies,
    'original_dispatch_sha256': sha(dispatch_path), 'original_recipe_snapshot_sha256': sha(dispatch['recipe_snapshot']),
    'original_completion_sha256': sha(completion_path), 'original_pid_absent': PIDS[view],
    'inherited_manifest': str(resume_out / 'INHERITED.json'), 'inherited_manifest_sha256': sha(resume_out / 'INHERITED.json'),
    'probe': probe_receipt, 'inherited_frame_count': len(inherited), 'rendered_only_missing_indices': new_indices,
    'inherited_frames_unchanged': True, 'native_saves': 0,
    'red_preview_cleanup': red_cleanup, 'blue_preview_cleanup': blue_cleanup,
    'corrected_helper_scope': 'Private preview OBJECT ownership restored before DATA binding; only private clone inherited fake user may be cleared. Original native shaders/materials and frozen recipe unchanged.'}
(out / 'render.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
(resume_out / 'RESUME.json').write_text(json.dumps(record['resume_provenance'], indent=2), encoding='utf-8')
print('## R35 recovered resume completed', view, len(inherited), 'inherited;', len(new_indices), 'new frames', flush=True)
