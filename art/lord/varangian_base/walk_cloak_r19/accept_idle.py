"""Record retracted objection and scoped current-cloak visual approval."""
import json,hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');art=repo/'art/lord/varangian_base/idle_cloak_r18'
d=json.loads((art/'PROPOSED_REVIEW.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(Path(d['candidate']))==d['candidate_sha256']
media={}
for n,h in d['preview_files'].items():
 if n.endswith(('.png','.mp4','.gif')):
  assert sha(Path('C:/Users/danjo/Downloads/Lord_Idle_R18')/n)==h;media[n]=h
receipt=dict(status='3D-APPROVED - scoped cloak visual review',date='2026-10-10',author_quote='No actually, looking at an older image, this looks fine',next_instruction="Get started on whatever's next.",prior_objection='Is cloak is still messed up',prior_objection_withdrawn=True,candidate=d['candidate'],candidate_sha256=d['candidate_sha256'],scope='Author withdraws cloak objection and permits moving to next animation. Retains this current idle cloak. Does not approve all-action cloth, remaining measured seams/self contacts, sprite export or game installation.',preview_hashes=media,source_commit='73c8ecd1ef',installed=False)
(art/'APPROVED_REVIEW.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('Current cloak visual approval recorded; broader Lord items stay open.')
