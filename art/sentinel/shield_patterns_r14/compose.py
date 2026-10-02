"""Actual-scene comparison and updated review registry for diamond revision."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'shield_patterns_r13';UNIT=HERE.parent;FOLDER=HERE/'diamond_ring'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
def sheet(paths,labels,out):
    canvas=Image.new('RGB',(360*len(paths),410),(29,32,38));draw=ImageDraw.Draw(canvas)
    for i,(p,label) in enumerate(zip(paths,labels)):
        src=Image.open(p).convert('RGBA');src.thumbnail((350,360),Image.Resampling.LANCZOS)
        canvas.paste(src,(i*360+(360-src.width)//2,40),src)
        draw.text((i*360+14,10),label,font=font,fill=(241,242,244))
    canvas.save(out)
(HERE/'out').mkdir(exist_ok=True)
for color in ['red','blue']:
    paths=[OLD/'diamond_ring/out'/f'{color}_close.png',FOLDER/'out'/f'{color}_close.png']
    if all(p.exists() for p in paths):sheet(paths,['Before','Longer, larger, farther inward'],HERE/'out'/f'{color}_comparison.png')
paths=[FOLDER/'out/red_close.png',FOLDER/'out/blue_close.png']
if all(p.exists() for p in paths):sheet(paths,['Red team','Blue team'],HERE/'out/red_blue_close.png')
ap=FOLDER/'audit.json'
if not ap.exists():raise SystemExit('Sheets saved; registry awaits scene audit.')
assert all(json.loads(ap.read_text())['checks'].values())
m=json.loads((FOLDER/'manifest.json').read_text());assert sha(FOLDER/'Sentinel_diamond_ring_R14.blend')==m['candidate_sha256']
registry=json.loads((OLD/'manifest.json').read_text())
for p in registry['patterns']:
    if p['number']==7:
        p.update(candidate='shield_patterns_r14/diamond_ring/Sentinel_diamond_ring_R14.blend',candidate_sha256=m['candidate_sha256'],
                 render_input_sha256=m['candidate_sha256'],audit_sha256=sha(ap),status='pending longer/larger inward diamond review',
                 previews={q.name:sha(q) for q in sorted((FOLDER/'out').glob('*.png'))})
        assert len(p['previews'])==10
registry.update(scope='Six non-diamond patterns remain approved; larger elongated inward diamond ring pending. No runtime changes.',
                latest_diamond_feedback='The diamonds are too small, too close to the rim, and too fshort',
                source_sha256=json.loads((HERE/'layout.json').read_text())['source_sha256'],
                recipe_sha256={n:sha(HERE/n) for n in ['prepare.py','pattern_common.py','review.py','native.py','build.py','audit.py']})
(HERE/'manifest.json').write_text(json.dumps(registry,indent=2))
rejection={'date':'2026-10-02','candidate':'shield_patterns_r13/diamond_ring/Sentinel_diamond_ring_R13.blend',
           'candidate_sha256':json.loads((OLD/'diamond_ring/manifest.json').read_text())['candidate_sha256'],
           'scope':'Diamond paint count/layout/proportions','words':'The diamonds are too small, too close to the rim, and too fshort',
           'status':'Rejected appearance; replaced by R14 pending visual review. Geometry preservation passes did not establish appearance approval.'}
(OLD/'author_verdict.json').write_text(json.dumps(rejection,indent=2))
tracker=json.loads((UNIT/'CURRENT_REVIEW.json').read_text())
tracker.update(current_candidate='shield_patterns_r14/diamond_ring/Sentinel_diamond_ring_R14.blend',
               current_candidates=[p['candidate'] for p in registry['patterns']],request='Make diamonds substantially larger and longer; move ring inward from rim',
               preview='shield_patterns_r14/out/red_comparison.png',blue_preview='shield_patterns_r14/out/red_blue_close.png',
               side_preview='shield_patterns_r14/diamond_ring/out/red_side.png',whole_figure='shield_patterns_r14/diamond_ring/out/red_full.png',
               before_after='shield_patterns_r14/out/red_comparison.png',status='six_patterns_approved_larger_inward_diamond_revision_pending',
               shield_author_feedback=rejection,
               shield_fit='Accepted R10 geometry/gear and six approved non-diamond patterns unchanged. Only diamond paint layout revised; 178 faces. R14 twelve larger/longer rhombuses moved inward, static red/blue and saved-scene preservation checked; appearance pending review.')
tracker['pattern_selection']['registry']='shield_patterns_r14/manifest.json'
tracker['rejected_diamond_layout']=rejection
(UNIT/'CURRENT_REVIEW.json').write_text(json.dumps(tracker,indent=2))
