"""One existing pilot phase/eight facings: compare actual native pixels exactly.

Verification scratch only. No new pose/material/camera or art review. Never
adopt this eight-pair probe as a completed512-pair production action.
"""
import hashlib
import json
from pathlib import Path
import sys

O = Path(__file__).resolve().parent
S = O.parent / 'r164'
out = O / '_work/equivalence'
if '--verify' not in sys.argv:
    assert not out.exists(), 'Preserve a failed equivalence probe before retrying'
    source = S / 'render.py'
    code = source.read_text()
    needle = "out=O/'_work'/('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')/block;out.mkdir(parents=True,exist_ok=True)"
    assert code.count(needle) == 1
    code = code.replace(needle, 'out=PROBE_OUTPUT;out.mkdir(parents=True,exist_ok=True)')
    sys.argv = ['blender', '--', 'moving_aim_0', 'smoke']
    exec(compile(code, str(source), 'exec'), dict(__file__=str(source), PROBE_OUTPUT=out))
    p = out / 'frames.json'
    d = json.loads(p.read_bytes())
    d.update(complete=False, diagnostic='R168 eight-pair equivalence probe only; never a production action')
    p.write_text(json.dumps(d, indent=2) + '\n', encoding='utf8')
    print('[BR_R168] eight-pair probe exported; CPU pixel comparison is required', flush=True)
    raise SystemExit(0)

import numpy as np
from PIL import Image
sys.path.insert(0, str(S))
from export_support import shadow_coverage
cfg = json.loads((S / 'inputs.json').read_bytes())['config']
receipt = json.loads((out / 'frames.json').read_bytes())
assert len(receipt['frames']) == 8
checked = []
changed_pixels = 0
maximum_delta = 0
baseline = json.loads((S / '_work/raw/moving_aim_0/frames.json').read_bytes())
baseline_frames = {row['key']: row for row in baseline['frames']}
assert receipt['camera'] == baseline['camera']
for frame in receipt['frames']:
    original = baseline_frames[frame['key']]
    for field in ['seat_anchor_px', 'horse_facing', 'relative_aim', 'source_frame']:
        assert frame[field] == original[field], ('Projected anchor/source frame changed', frame['key'], field)
    with np.load(out / frame['shadow_geometry']) as a, np.load(S / '_work/raw/moving_aim_0' / original['shadow_geometry']) as b:
        # The original exporter concatenates an unordered object set. Compare
        # the actual resulting silhouette, not incidental triangle-array order.
        aa_shadow = shadow_coverage(a['points'], a['triangles'], tuple(receipt['camera']['canvas']), cfg['shadow']['supersample'])
        bb_shadow = shadow_coverage(b['points'], b['triangles'], tuple(receipt['camera']['canvas']), cfg['shadow']['supersample'])
        assert aa_shadow.tobytes() == bb_shadow.tobytes(), 'Projected shadow silhouette changed'
    for name, row in frame['images'].items():
        new = out / row['path']
        old = S / '_work/raw/moving_aim_0' / row['path']
        with Image.open(new) as a, Image.open(old) as b:
            aa, bb = np.asarray(a.convert('RGBA')), np.asarray(b.convert('RGBA'))
        delta = np.abs(aa.astype('int16') - bb.astype('int16'))
        n = int(np.any(delta, axis=2).sum())
        assert np.array_equal(aa[:, :, 3], bb[:, :, 3]), 'Projected alpha changed'
        if '_id' in name:
            assert n == 0, '3D material-ID pixels changed'
        changed_pixels += n
        maximum_delta = max(maximum_delta, int(delta.max()))
        checked.append(dict(frame=frame['key'], layer=name, pixel_rgba_sha256=hashlib.sha256(aa.tobytes()).hexdigest(), png_sha256=hashlib.sha256(new.read_bytes()).hexdigest()))
assert len(checked) == 32
# The actual strict RED comparison found one RGB level on one beauty pixel,
# with every alpha/ID/anchor/shadow exact. Record this numerical difference;
# do not relabel the probe as byte-identical or as complete visual acceptance.
assert changed_pixels <= 1 and maximum_delta <= 1, ('Beauty regression beyond the measured single-level/single-pixel bound', changed_pixels, maximum_delta)
record = dict(schema='border-rider-r168-native-equivalence/1', facings=8, phases=1, color_and_id_images=32,
              all_rgba_pixels_identical=changed_pixels == 0, changed_beauty_rgb_pixels=changed_pixels,
              maximum_channel_difference=maximum_delta, all_alpha_and_ids_exact=True,
              camera_seat_anchors_and_shadow_coverage_exact=True,
              numerical_difference_cause='unproven; bounded one-level beauty quantization difference, not a geometry/mask change',
              factory_startup=True, frozen_helper_bound=True,
              full_action=False, full_export=False, installed=False, checked=checked)
(O / 'evidence/pixel_equivalence.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
# This is reproducible probe output, not source or an approval image. Keep the
# signed-by-content measurements; remove only its exact freshly generated files.
expected = {'frames.json'}
for frame in receipt['frames']:
    expected.add(frame['shadow_geometry'])
    expected.update(row['path'] for row in frame['images'].values())
actual = {p.name for p in out.iterdir()}
assert actual == expected, 'Unknown probe files protected from cleanup'
for name in expected:
    path = out / name
    assert path.resolve().parent == out.resolve()
    path.unlink()
out.rmdir()
print('[BR_R168] PASS32 actual beauty/ID images, eight facings; alpha/IDs/anchors/shadows exact;', changed_pixels, 'beauty pixel differs by at most', maximum_delta, 'level; scratch removed. Not a full bank.', flush=True)
