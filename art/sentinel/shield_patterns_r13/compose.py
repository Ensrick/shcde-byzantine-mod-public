"""Matched actual-scene proof sheets, seven-option registry and approvals."""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'shield_patterns_r12';UNIT=HERE.parent
FOLDER=HERE/'diamond_ring'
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
    if all(p.exists() for p in paths):sheet(paths,['Before: 24 diamonds','Now: 12 fuller diamonds'],HERE/'out'/f'{color}_comparison.png')
paths=[FOLDER/'out/red_close.png',FOLDER/'out/blue_close.png']
if all(p.exists() for p in paths):sheet(paths,['12 diamonds: red','12 diamonds: blue'],HERE/'out/red_blue_close.png')
audit_path=FOLDER/'audit.json'
if not audit_path.exists():raise SystemExit('Preview sheets saved; waiting on saved-scene audit before registry update.')
audit=json.loads(audit_path.read_text());assert all(audit['checks'].values())
m=json.loads((FOLDER/'manifest.json').read_text());assert sha(FOLDER/'Sentinel_diamond_ring_R13.blend')==m['candidate_sha256']
registry=json.loads((OLD/'manifest.json').read_text())
accepted=[]
for p in registry['patterns']:
    if p['number'] in [3,4,5]:
        accepted.append({k:p[k] for k in ['number','key','candidate','candidate_sha256']})
        p['status']='approved R12 pattern'
    if p['number']==7:
        p.update(candidate='shield_patterns_r13/diamond_ring/Sentinel_diamond_ring_R13.blend',candidate_sha256=m['candidate_sha256'],
                 render_input_sha256=m['candidate_sha256'],audit_sha256=sha(audit_path),status='pending fuller 12-diamond review',
                 previews={q.name:sha(q) for q in sorted((FOLDER/'out').glob('*.png'))})
        assert len(p['previews'])==10
approval={'date':'2026-10-02','author_words':'All look great except he diamonds','approved_patterns':accepted,
          'diamond_verdict':'Change count to about half; keep pattern and make diamonds bigger/fuller. R12 superseded; R13 pending.'}
(OLD/'approval.json').write_text(json.dumps(approval,indent=2))
registry.update(scope='Six current non-diamond layouts approved; revised 12-diamond ring pending. Seven possible art options, runtime unchanged.',
                author_words='All look great except he diamonds',retained_approved_numbers=[1,2,3,4,5,6],revised_numbers=[7],added_numbers=[],
                source_sha256=json.loads((HERE/'layout.json').read_text())['source_sha256'],
                recipe_sha256={n:sha(HERE/n) for n in ['prepare.py','pattern_common.py','review.py','native.py','build.py','audit.py']})
(HERE/'manifest.json').write_text(json.dumps(registry,indent=2))
tracker=json.loads((UNIT/'CURRENT_REVIEW.json').read_text())
tracker.update(current_candidate='shield_patterns_r13/diamond_ring/Sentinel_diamond_ring_R13.blend',current_candidate_note='Only diamond ring revised; all other current shield designs accepted',
               current_candidates=[p['candidate'] for p in registry['patterns']],request='Half as many diamonds, same ring pattern, larger/fuller shapes',
               preview='shield_patterns_r13/out/red_comparison.png',blue_preview='shield_patterns_r13/out/red_blue_close.png',
               side_preview='shield_patterns_r13/diamond_ring/out/red_side.png',whole_figure='shield_patterns_r13/diamond_ring/out/red_full.png',
               before_after='shield_patterns_r13/out/red_comparison.png',status='six_current_patterns_accepted_12_diamond_revision_pending',
               last_author_verdict={'candidate':'shield_patterns_r12/manifest.json','scope':'All R12 revised designs except diamond ring','words':'All look great except he diamonds'},
               shield_author_feedback={'candidate':'shield_patterns_r12/diamond_ring/Sentinel_diamond_ring_R12.blend','words':'about half that number of diamonds, keep the pattern the same and make them bigger/fuller','status':'24-diamond layout superseded; 12 fuller diamonds pending review'},
               shield_fit='Accepted R10 geometry/gear and R11/R12 non-diamond patterns unchanged. R13 changes only diamond paint count/proportions; static saved geometry/UV/rig/pose and red/blue proofs checked. Diamond ring awaiting review.')
tracker['pattern_selection'].update(current_approved_numbers=[1,2,3,4,5,6],pending_current_numbers=[7],approved_version='R11 1/2/6 and R12 3/4/5',registry='shield_patterns_r13/manifest.json')
(UNIT/'CURRENT_REVIEW.json').write_text(json.dumps(tracker,indent=2))
