import hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
ROOT=Path('D:/CodexArtReviews/sentinel_planted_recovery_r74');ROOT.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text())
write=lambda p,d:p.write_text(json.dumps(d,indent=2)+'\n')
receipt=read(REPO/'runtime/units/installed.json')
evidence={'failed_source_commit':'a88ea838fb8603c00add5663c1af355f9a8aa07a',
 'failed_preview':'R73; uninstalled','author_words':[
 "idle animation looks sped up like crazy so he's hyperventilating",
 "he doesn't step back in naturally, he sweeps his legs"],
 'installed_version':receipt['version'],'installed_source':receipt['sourceCommit'],
 'protected_r73':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (HERE.parent/'shooting_recovery_r73').glob('*') if p.is_file()},
 'installed':False,'review':'rejected R73 source, R74 in progress'}
write(HERE/'incident.json',evidence)
shutil.copy2(REPO/'runtime/units/installed.json',ROOT/'installed_before.json')
current=read(HERE.parents[1]/'CURRENT_REVIEW.json')
current['shooting_recovery_r73']['state']='author_rejected_idle_speed_and_foot_sweep'
current['shooting_recovery_r73']['source_review']['author_review']='rejected: idle sped up and return legs sweep'
current['planted_recovery_r74']={'state':'in_progress','incident':'review/planted_recovery_r74/incident.json','installed':False,'author_review':'pending'}
write(HERE.parents[1]/'CURRENT_REVIEW.json',current)
board=read(REPO/'PROJECT_WORK_ITEMS.json');p=next(x for x in board['deliverables'] if x['id']=='U-SEN')
p['current_parts']='R73 source preview rejected for sped-up idle and sweeping foot recovery; R74 source correction active, uninstalled. Previous source approvals preserved. Installed Sentinel atlas R70; R72 melee staged only.'
path='art/sentinel/review/planted_recovery_r74/README.md'
if path not in p['sources']:p['sources'].append(path)
next(x for x in p['items'] if x['id']=='U-SEN-10')['evidence']='Author rejected R73 preview: idle hyperventilates and recovery sweeps legs. R74 correcting exact source cadence and planted return step; no new installation.'
write(REPO/'PROJECT_WORK_ITEMS.json',board)
for name,addition in {'WORK_LOG.md':'\n2026-10-07 Sol: claim Sentinel R74 correction after author rejected R73 idle playback/foot sweep. Freeze R73 source/media; preserve installed 0.1.54/R70 and source approvals. Scope source cadence and grounded recovery; no runtime deployment.\n', 'DESIGN.md':'\nSentinel author correction 2026-10-07: idle should not hyperventilate; step back into idle naturally without sweeping the legs. R73 preview rejected, prior approvals remain separate.\n'}.items():
 p=REPO/name;raw=p.read_bytes()
 if addition.strip().encode() not in raw:p.write_bytes(raw+addition.encode())
