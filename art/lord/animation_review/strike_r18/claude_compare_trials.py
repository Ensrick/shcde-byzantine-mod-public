"""Compare R21 cloth trials: sampled display crossings and loop gap (Claude, 2026-10-05).

Run with system Python (numpy): py -3 claude_compare_trials.py 9 10 11 12
Loop gap = cape vertex distance between review start (motion 0) and end
(motion 160); the attack plays in a loop, so a large gap pops in game.
"""
import json,sys
import numpy as np
from pathlib import Path
ROOT=Path('D:/CodexArtBackups/lord-attack-r21')
for t in sys.argv[1:]:
    d=Path(t) if ('/' in t or chr(92) in t) else ROOT/f'cloth_trial_{t}'  # number (R21) or a trial folder path
    if not (d/'cloth_report.json').exists():print(t,'no report');continue
    r=json.loads((d/'cloth_report.json').read_text());w=r['warmup_frames'];e=r['frame_end']
    raw=np.load(d/'cloth_raw.npz')['positions'];gap=np.linalg.norm(raw[e-1]-raw[w-1],axis=1)
    rows=[c for c in r['checks'] if c['frame']>=w]
    tot={}
    for c in rows:
        for k,v in c['actual_display_crossings'].items():
            if v:tot[k]=tot.get(k,0)+v
    bad=[c['frame'] for c in rows if any(c['actual_display_crossings'].values())]
    print(f"trial {t}: {r['solver'][-90:]}\n  sampled frames with crossings {len(bad)}/{len(rows)} {bad}\n  totals {tot}\n  loop gap mean {gap.mean()*100:.1f} cm, p95 {np.percentile(gap,95)*100:.1f} cm, max {gap.max()*100:.1f} cm")
