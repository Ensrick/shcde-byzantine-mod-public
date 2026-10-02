"""Validate local outputs and preserve approval scopes in the unit tracker."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
UNIT=HERE.parents[1]
REPO=HERE.parents[3]

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

audit=json.loads((HERE/'audit.json').read_text())
assert audit['source_preservation'] and len(audit['phases'])==17
approved_path=UNIT/'shield_patterns_r15/APPROVED_PATTERNS.json'
approval_sha=sha(approved_path)
approved=json.loads(approved_path.read_text())
assert len(approved['patterns'])==7
for p in approved['patterns']:
    assert p['status']=='approved current shield pattern'
    assert sha(UNIT/p['candidate'])==p['candidate_sha256']
old=json.loads((HERE/'inputs.json').read_text())
for p,digest in old.items():
    if p.endswith('/shot_r16/review.py'):continue
    assert sha(REPO/p)==digest, f'Original solve input changed: {p}'
for p,digest in audit['inputs_sha256'].items():assert sha(REPO/p)==digest

enc=json.loads((HERE/'encoding.json').read_text())
media={}
for view in ('close','game'):
    gif=HERE/f'sentinel_shoot_{view}_r16.gif'
    mp4=HERE/f'sentinel_shoot_{view}_r16.mp4'
    im=Image.open(gif); duration=0
    for i in range(im.n_frames):im.seek(i);duration+=im.info['duration']
    assert duration==enc[view]['gif_duration_ms'] and gif.stat().st_size<5_000_000
    assert mp4.stat().st_size>1000 and enc[view]['frames']==129
    media[view]={'gif_sha256':sha(gif),'gif_frames':im.n_frames,'gif_ms':duration,
                 'gif_bytes':gif.stat().st_size,'mp4_sha256':sha(mp4),'mp4_bytes':mp4.stat().st_size,
                 'mp4_fps':40,'mp4_frames':129,'mp4_seconds':3.225}

# Inspectable filmstrip of every actual close-view phase, including small
# release changes that disappear in an abbreviated key-pose sheet.
frames=json.loads((HERE/'frames.json').read_text())['frames']
sheet=Image.new('RGB',(6*180,3*245),(48,51,58))
draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
for i,f in enumerate(frames):
    image=Image.open(HERE/'out'/f'close_{f["block"]}_{f["phase"]:02}.png').convert('RGBA')
    bg=Image.new('RGBA',image.size,(48,51,58,255));bg.alpha_composite(image)
    x=(i%6)*180;y=(i//6)*245
    sheet.paste(bg.convert('RGB').resize((180,220),Image.Resampling.LANCZOS),(x,y))
    draw.text((x+7,y+221),f'{f["block"]} {f["phase"]}',font=font,fill='white')
sheet.save(HERE/'out/all_phases.png')

manifest={'date':'2026-10-02','status':'level_shooting_draft_pending_author_review',
          'baseline':json.loads((HERE/'contract.json').read_text())['baseline'],
          'source_sha256':json.loads((HERE/'contract.json').read_text())['baseline_sha256'],
          'frames_sha256':sha(HERE/'frames.json'),'audit_sha256':sha(HERE/'audit.json'),
          'approved_shield_registry_sha256':approval_sha,'all_seven_pattern_approvals_retained':True,
          'media':media,'unique_level_phases':17,'evaluated_nonempty_meshes':len(audit['evaluated_meshes']),
          'bow_samples':33,'known_issue':audit['known_issue'],'contact_metric_limit':audit['contact_metric_limit'],
          'review_inputs_sha256':audit['inputs_sha256'],'saved_actions_changed':[],
          'local_review_files_sha256':{p.name:sha(p) for p in sorted(HERE.iterdir()) if p.is_file() and p.suffix in ('.py','.md','.json') and p.name not in ('manifest.json','media_check.json')},
          'next_reviews':['level author verdict and string fitting','up aim/release on current body','down aim/release on current body'],
          'sprites_exported':False,'installed':False,'live_game_tested':False}
(HERE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
tracker_path=UNIT/'CURRENT_REVIEW.json'
tracker=json.loads(tracker_path.read_text())
tracker.update(request='Preview Sentinel taking an arrow and shooting; research shooting animation requirements',
               active_review='review/shot_r16',status=manifest['status'],
               animation_preview='review/shot_r16/sentinel_shoot_close_r16.gif',
               animation_game_preview='review/shot_r16/sentinel_shoot_game_r16.gif',
               shooting_requirements='review/shot_r16/SHOOTING_REQUIREMENTS.md',
               shooting_timing='129 update frames at 40 fps from the local Archer tables; 3.225-second level MP4. No new live-game timing confirmation.',
               current_candidate_note='Unchanged accepted R15 diamond scene used for R16 level-shot draft; all seven shield patterns remain accepted; no permanent default selected.')
tracker['motion_reviews']=[r for r in tracker.get('motion_reviews',[]) if r.get('review')!='review/shot_r16']
tracker['motion_reviews'].append({'action':'level_shooting','review':'review/shot_r16','status':'draft_pending_author_review',
                                'unique_phases':17,'known_issue':manifest['known_issue'],
                                'up_down':'old checkpoint exists; current-look review pending'})
tracker_path.write_text(json.dumps(tracker,indent=2)+'\n')
assert sha(approved_path)==approval_sha
print(json.dumps({'media':media,'shield_approvals':7,'source_preserved':True,'status':manifest['status']},indent=2))
