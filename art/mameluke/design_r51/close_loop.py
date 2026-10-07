"""R51 step 4: explicit seam closure of the native gallop bake; raw data is never overwritten.

canter_current_r53/close_armor.py unchanged except paths: subtract the measured end-to-start drift with a half-cosine
weight (zero end slope), refusing any armour seam over the same 60 mm limit. Plain Python (numpy):
    py -3 art/mameluke/design_r51/close_loop.py
"""
from pathlib import Path
import numpy as np, json, hashlib, sys
H = Path(__file__).resolve().parent
W = Path('D:/CodexArt/shcde-mameluke-design/design_r51')
SUFFIX = ('_' + sys.argv[1]) if len(sys.argv) > 1 else ''      # py -3 close_loop.py nolegs  -> *_nolegs files
# accept_mm=N (R51d only): the author accepted the ~67 mm hind seam on 2026-10-06 ("I don't see a significant issue").
# The armour limit is raised to N mm for that run and recorded in loop_closure<SUFFIX>.json; default stays 60 mm.
ACCEPT = dict(a.split('=', 1) for a in sys.argv[2:]).get('accept_mm')
# raw_pieces=R7 (R51f): leave those pieces UNCLOSED. Closing the 73 mm hind drift with the half-cosine pushed the curtain
# into the legs (272 leg crossings, phases 19-30); the raw window has 0. The author accepted the visible hind seam.
RAW_PIECES = dict(a.split('=', 1) for a in sys.argv[2:]).get('raw_pieces', '').split('+')
raw = np.load(W / f'native_physics_raw{SUFFIX}.npz'); out = {}; report = {}
phase = np.arange(33) / 32; weight = (.5 - .5 * np.cos(np.pi * phase))[:, None, None]
for name in raw.files:
    q = raw[name]; drift = q[-1] - q[0]
    if name.split('_')[1] in RAW_PIECES:
        out[name] = q; report[name] = {'unclosed': True, 'raw_seam_mm': float(np.linalg.norm(drift, axis=1).max() * 1000),
                                       'reason': 'closure pushed the curtain into the legs; author accepted the visible seam'}
        continue
    limit = (float(ACCEPT) / 1000 if ACCEPT else .06) if 'Quarter_Armor' in name else .002
    maximum = float(np.linalg.norm(drift, axis=1).max())
    assert maximum < limit, ('Native output not stable enough to close', name, maximum, limit)
    closed = q - weight * drift[None, :, :]
    assert np.max(np.abs(closed[-1] - closed[0])) < 1e-9
    out[name] = closed
    report[name] = {'maximum_correction_mm': maximum * 1000,
                    'maximum_added_frame_step_mm': float(np.linalg.norm(np.diff(weight * drift[None, :, :], axis=0), axis=2).max() * 1000),
                    'position_seam_mm': 0., 'source': f'native gallop armour (Mameluke R51{SUFFIX})', 'post_bake_collision_pushout': False}
np.savez_compressed(W / f'native_physics_loop{SUFFIX}.npz', **out)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
(H / f'loop_closure{SUFFIX}.json').write_text(json.dumps({
    'native_sha256': sha(W / f'native_physics_raw{SUFFIX}.npz'), 'loop_sha256': sha(W / f'native_physics_loop{SUFFIX}.npz'),
    'method': 'Subtract measured end-to-start drift with half-cosine weighting (zero endpoint slope); collision and visual review required afterward. No collision pushout, noise, or replacement motion.',
    'armour_limit_mm': float(ACCEPT) if ACCEPT else 60., 'limit_note': 'author accepted ~67 mm hind seam 2026-10-06: "I don\'t see a significant issue"' if ACCEPT else 'R53 limit',
    'surfaces': report}, indent=2))
print(json.dumps(report, indent=2))
