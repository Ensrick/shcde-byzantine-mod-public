"""Update only this session's Sentinel delivery rows; preserve other owners."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
path=REPO/'PROJECT_WORK_ITEMS.json';d=json.loads(path.read_text(encoding='utf-8'))
p=next(x for x in d['deliverables'] if x['id']=='U-SEN')
e='art/sentinel/review/shooting_recovery_r73/INCIDENT.md'
if e not in p['sources']:p['sources'].append(e)
p['current_parts']='Installed 0.1.53/R70 melee reviewed by author: looks okay but a little slow. Approved R71/R72 faster horizontal remains staged, not installed. Firing recovery and front-only idle failed live review; R73 correction active.'
p['remaining']='Correct firing recovery and eight-facing idle, obtain full source-preview verdict, export/install committed correction and obtain exact-version live acceptance; shared dig/fill and other required child acceptance remain.'
for i in p['items']:
    if i['id']=='U-SEN-02':i['evidence']='Author on actual 0.1.53/R70: melee looks okay in game but a little slow. Approved Varangian R4 overhead already present. R71/R72 accelerated horizontal approved/staged with 404 checks; not installed or live accepted.'
    if i['id']=='U-SEN-05':
        i['status']='open';i['evidence']='0.1.53/R70 installed; author reports firing snap to neutral and front-only idle. R73 incident audits actual R66 export and installed routing. Previous complete-bank tests did not cover directional idles or complete firing recovery.'
    if i['id']=='U-SEN-09' and 'U-SEN-10' not in i['depends_on']:i['depends_on'].append('U-SEN-10')
if not any(i['id']=='U-SEN-10' for i in p['items']):
    p['items'].append(dict(id='U-SEN-10',title='Shooting stance recovery and directional idle',status='open',required=True,
        evidence='Author live rejection 2026-10-07; '+e,
        acceptance='Complete smooth entry, native-timed level/up/down arrow release, step-back and relaxed idle in the correct facing; seven shields/eight directions, lifecycle fallbacks and exact-version author in-game acceptance.'))
write(path,d)
path=REPO/'art/sentinel/CURRENT_REVIEW.json';d=json.loads(path.read_text(encoding='utf-8'))
d['shooting_recovery_r73']={'state':'active_failed_live_review_correction','incident':e,'installed_version':'0.1.53','installed_sentinel':'R70','staged_r72_installed':False,'author_requests':['Smooth step into and out of shooting stance after each shot','Idle retains all eight directions'],'author_melee_result':'Looks okay in game but a little slow','live_acceptance':'pending corrected installation'}
d['current_candidate_note']='R73 firing recovery/eight-facing idle correction active; R71/R72 approved horizontal remains staged, actual installation 0.1.53/R70. Preserve previous source approvals.'
write(path,d)
with (REPO/'WORK_LOG.md').open('ab') as f:f.write(b'\n\n2026-10-07 Sol: claim Sentinel R73 firing recovery/eight-facing idle incident. Preserved actual 0.1.53/R70 receipt, DLL, manifest and existing log; author melee okay but slow, firing/idle FAILED live review. R72 is staged only. Scope: approved R27/R31 shot timing/relaxed joins and Sentinel-only cosmetic routing; preserve other owners and all gameplay/audio.\n')
with (REPO/'DESIGN.md').open('ab') as f:f.write(b'\n\nSentinel correction, author 2026-10-07: smooth step into/out of the shooting stance after each shot preferred; retain direction in all eight idle facings. Current installed melee looks okay but a little slow. Preserve approved Varangian overhead and accelerated horizontal; shooting/idle failed live acceptance remains open.\n')
