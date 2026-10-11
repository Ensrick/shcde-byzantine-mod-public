"""Read-only shield review of the live Hoplite atlases; no game writes."""
import csv
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).absolute().parents[4]
OUT = Path('C:/CodexArtReviews/hoplite_shields_r51')
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
PLUGIN = GAME / 'BepInEx/plugins/ByzantinePreview'
SNAP = OUT / 'snapshot'
SNAP.mkdir(exist_ok=True)
INPUT = json.loads((ROOT/'art/hoplite/game_ready_r50/inputs.json').read_bytes())
RECEIPT = json.loads((ROOT/'art/hoplite/game_ready_r50/install_receipt.json').read_bytes())
PATTERNS = list(INPUT['patterns'])
LABELS = ['Chi-Rho', 'Flower + border', 'Crescent + star', 'Cross + four Bs', 'Cross + four discs', 'Scalloped star']
TEAMS = {'red': (0.8, .109, .219), 'blue': (.058, .572, .831), 'yellow': (1., .823, .137)}

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()

evidence = {'schema': 'hoplite_shield_review_r51/1', 'date': '2026-10-11',
    'author_report': "The shields are not right. Let's review the shields again",
    'status': 'FAILED author shield review; specific correction not yet identified',
    'collected_at_host_clock': datetime.now().astimezone().isoformat(),
    'game_writes': False, 'source_art_changes': False, 'author_acceptance': 'reopened',
    'r50_source_commit': RECEIPT['source_commit'], 'installed_files': {}, 'snapshot_files': {}}

# Preserve the session log before any future launch overwrites it.
log = GAME/'BepInEx/LogOutput.log'
if log.exists():
    before = sha(log)
    shutil.copy2(log, SNAP/'LogOutput.log')
    evidence['log'] = {'before': before, 'snapshot': sha(SNAP/'LogOutput.log'),
        'after': sha(log), 'session_boundary': 'existing log; no game launched'}
else:
    evidence['log'] = {'missing': True}
for name in ('ByzantinePreview.dll', 'info.json', 'units/Hoplite/appearances.txt', 'units/Hoplite/assets.sha256'):
    p = PLUGIN/name
    dest = SNAP/name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(p, dest)
    evidence['snapshot_files'][name] = sha(dest)

# Read all owned R50 hashes; no copying of the entire sprite package.
for name, expected in RECEIPT['files'].items():
    p = PLUGIN/name
    actual = sha(p) if p.is_file() else None
    evidence['installed_files'][name] = {'sha256': actual, 'matches_r50': actual == expected}
evidence['r50_matches'] = all(v['matches_r50'] for v in evidence['installed_files'].values())
print('Installed R50 comparison:', evidence['r50_matches'], len(evidence['installed_files']), 'files', flush=True)

def font(n):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', n)

def text(draw, xy, s, n=18):
    draw.text(xy, s, font=font(n), fill=(238,239,241))

def sprite(pattern, slot, track='body_pikeman', team='red'):
    folder = PLUGIN/f'units/Hoplite/variants/{pattern}_clean/{track}'
    rows = list(csv.DictReader((folder/'frames.tsv').open(encoding='utf-8'), delimiter='\t'))
    r = next(r for r in rows if int(r['slot']) == slot and int(r['alt']) == 0)
    result = []
    for name in ('frames.tsv', 'manifest.json', f"page{r['page']}.png", f"page{r['page']}_m.png"):
        rel = (folder/name).relative_to(PLUGIN)
        dest = SNAP/rel
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder/name, dest)
            evidence['snapshot_files'][rel.as_posix()] = sha(dest)
    x,y,w,h = (int(r[k]) for k in ('x','y','w','h'))
    with Image.open(SNAP/(folder.relative_to(PLUGIN))/f"page{r['page']}.png") as im:
        top = im.height-y-h
        color = np.array(im.convert('RGBA').crop((x,top,x+w,top+h)))
    with Image.open(SNAP/(folder.relative_to(PLUGIN))/f"page{r['page']}_m.png") as m:
        mask = np.array(m.convert('RGBA').crop((x,top,x+w,top+h)))
    amt = mask[:,:,0:1]/255
    color[:,:,:3] = np.rint(color[:,:,:3]*(1-amt+amt*np.array(TEAMS[team]))).astype(np.uint8)
    scale = 64/float(r['ppu'])
    im = Image.fromarray(color).resize((round(w*scale),round(h*scale)),Image.Resampling.NEAREST)
    return im

# Current installed idle is front-only, native facing 3 (carrier.py), slot 192.
sheet = Image.new('RGB',(6*248,720),(44,47,52))
d=ImageDraw.Draw(sheet)
text(d,(16,8),'INSTALLED shields | front idle | native 1x and enlarged 2x',24)
text(d,(16,44),'Red, blue, yellow use the existing vanilla-player review palette.',16)
for row,team in enumerate(TEAMS):
    for col,(p,label) in enumerate(zip(PATTERNS,LABELS)):
        im=sprite(p,192,team=team)
        # Keep torso, shield, legs; omit only the spear tip from this close view.
        crop=im.crop((0, max(0, im.height-100), im.width, im.height-12))
        zoom=crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST)
        x=col*248;y=80+row*210
        text(d,(x+8,y),f'{col+1}. {label} / {team}',16)
        sheet.paste(zoom,(x+72,y+22),zoom)
        sheet.paste(crop,(x+8,y+52),crop)
sheet.save(OUT/'installed_six_shields_teams.png')

# Eight installed alert facings; recorded raw slot choice, no assumed idle facings.
angles=Image.new('RGB',(8*205,6*230+65),(44,47,52));d=ImageDraw.Draw(angles)
text(d,(16,8),'INSTALLED shields | eight alert facings | enlarged 2x | red team',24)
for row,(p,label) in enumerate(zip(PATTERNS,LABELS)):
    for facing in range(8):
        im=sprite(p,facing,track='body_pikeman_alert')
        im=im.crop((0,max(0,im.height-95),im.width,im.height-8))
        im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST)
        x=facing*205;y=65+row*230
        text(d,(x+6,y),f'{row+1}. {label}',16)
        text(d,(x+6,y+22),f'Facing {facing}',14)
        angles.paste(im,(x+50,y+44),im)
angles.save(OUT/'installed_all_facings.png')

# Existing Cycles close-ups of the frozen shield sources, explicitly source review.
# These are not screenshots from the installed game; no new render or art change.
close=Image.new('RGB',(3*360,2*500+65),(44,47,52));d=ImageDraw.Draw(close)
text(d,(15,8),'SOURCE shield designs | existing Cycles close-ups | red team',24)
text(d,(15,40),'Same frozen shield scenes used for R50; installed pixels shown separately.',16)
evidence['source_scene_hashes']={}
evidence['source_preview_hashes']={}
for i,(p,label) in enumerate(zip(PATTERNS,LABELS)):
    scene=ROOT/INPUT['patterns'][p]['scene']
    actual=sha(scene)
    evidence['source_scene_hashes'][p]={'sha256':actual,'matches_r50_input':actual==INPUT['patterns'][p]['sha256']}
    folder='shield_smooth_r5_2026-10-04' if p in ('flower_border','crescent_star') else 'shield_gold_r6_2026-10-04'
    preview=ROOT/f'art/hoplite/review/{folder}/{p}_red.png'
    evidence['source_preview_hashes'][p]=sha(preview)
    with Image.open(preview) as im:
        im=im.crop((122,50,520,760)).resize((250,446),Image.Resampling.LANCZOS)
    x=(i%3)*360;y=65+(i//3)*500
    text(d,(x+14,y+8),f'{i+1}. {label}',23)
    close.paste(im,(x+55,y+43))
close.save(OUT/'source_six_shields_close.png')

evidence['review_coverage']={'installed': 'six clean-beard designs, front idle slot 192 on red/blue/yellow; alert slots 0..7 on red',
    'source': 'existing red-team Cycles close-ups of all six frozen shield scenes',
    'limits': 'Not a game screenshot or live spawn-selection observation. Whole animations not reviewed in this shield-only pass.'}
evidence['media']={p.name:sha(p) for p in OUT.glob('*.png')}
(OUT/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
print('Review complete:', OUT, flush=True)
