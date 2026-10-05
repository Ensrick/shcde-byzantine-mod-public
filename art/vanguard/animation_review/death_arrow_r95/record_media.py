"""Record actual complete phase-sheet inspection after reviewing all nine sheets."""
import json,hashlib
from pathlib import Path
from datetime import datetime,timezone
from PIL import Image
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());out=Path(m['raw_render_root'])/'review';records=[]
for view in ('front_quarter','side','rear_quarter'):
 r=json.loads((HERE/f'{view}_receipt.json').read_text());assert r['sha256']==m['sha256'] and r['indices']==list(range(24))
 p=out/f'vanguard_arrow_death_{view}_r95.gif';gif=Image.open(p);assert gif.n_frames==24;dur=[]
 for i in range(24):gif.seek(i);dur.append(gif.info['duration'])
 assert sum(dur)==3030
 sheets=[str(out/f'qa_{view}_{i}.jpg') for i in range(1,4)];assert all(Path(x).is_file() for x in sheets)
 records.append(dict(view=view,gif=str(p),gif_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),frames=24,durations_ms=dur,inspected_phase_sheets=sheets,inspection='Every phase in all three sheets visually inspected; GIF decoded pixels/durations verified by compose.py. Not a claim of tool playback.'))
d=dict(sha256=m['sha256'],status='complete_phase_sequence_review',recorded_utc=datetime.now(timezone.utc).isoformat(),views=records,observations=['Current armor and helmet retained; no hand geometry/finger changes','Backward body fall settles supine with limbs clear in displayed views','Equipment separates during onset; guides suppress prolonged rocking and hold flat after impact','Smaller arrow remains chest-mounted and dark blood appears in the late settling poses'],scope='Three-camera full 24-phase production-material review. Author verdict, eight-facing native export and game review remain pending.')
(HERE/'media_review.json').write_text(json.dumps(d,indent=2)+'\n');print('Complete R95 media inspection recorded for',m['sha256'])
