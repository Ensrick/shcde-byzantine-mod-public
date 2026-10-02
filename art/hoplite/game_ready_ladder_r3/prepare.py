"""Freeze the approved climb export without changing the original release."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=HERE.parent/'game_ready_r1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
frozen=json.loads((OLD/'inputs.json').read_text())
review=json.loads((HERE.parent/'review/ladder_lean_r3_2026-10-02/review.json').read_text())
frozen['inputs']['art/hoplite/actions/ladder_candidate/round2/climb.json']=review['source_action_sha256']
for rel,expected in frozen['inputs'].items():
    p=ROOT/rel;raw=p.read_bytes()
    lf=raw.replace(b'\r\n',b'\n')
    assert expected in {sha(p),hashlib.sha256(lf).hexdigest(),hashlib.sha256(lf.replace(b'\n',b'\r\n')).hexdigest()},rel
    frozen['inputs'][rel]=sha(p)
for rel in ('art/hoplite/game_ready_r1/render.py','art/hoplite/game_ready_ladder_r3/render.py',
            'art/hoplite/actions/ladder_candidate/round3/render_review.py'):
    frozen['inputs'][rel]=sha(ROOT/rel)
frozen.update(author='That looks right, get it in-game',accepted_review_commit='7ce88fd',
    tracks={'body_pikeman_ladder':96},status='Approved R3 climb frozen for art-only export')
(HERE/'inputs.json').write_text(json.dumps(frozen,indent=2)+'\n')
cfg=json.loads((OLD/'sprite_config.json').read_text())
cfg['blocks']={'ladder_private':cfg['blocks']['ladder_private']}
cfg['notes'].append('Approved R3: rigid 30-degree lean and restored source rise; private ladder only.')
(HERE/'sprite_config.json').write_text(json.dumps(cfg,indent=2)+'\n')
# Original source translations, used to derive the phase's fraction of a rung.
motion=json.loads((ROOT/'art/hoplite/actions/ladder_candidate/round2/climb.json').read_text())
print('Motion keys:',list(motion))
print('Frozen seven source scenes, both beard choices, approved motion and renderer helpers.')
