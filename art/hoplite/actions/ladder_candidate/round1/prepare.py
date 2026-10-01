"""Derive the existing climb without changing any body or finger channels."""
import json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;HOPLITE=HERE.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((HERE/'edit_contract.json').read_text(encoding='utf-8'))
assert sha(c['base'])==c['base_sha256'] and sha(c['motion'])==c['motion_sha256']
src=json.loads(Path(c['motion']).read_text(encoding='utf-8'));idle=json.loads((HOPLITE/'actions/b3/idle.json').read_text(encoding='utf-8'))
action={'schema':'hoplite_ladder_review/1','state':'ladder','base':idle['base'],'grip_file':idle['grip_file'],'meta':{'checks':{'game_px_per_m':57.37},'source_motion_sha256':sha(c['motion']),'ladder':src['meta']['ladder'],'preview_cycle_ms':2400,'finger_policy':'Current saved Hoplite fingers preserved; no shared source finger reapplication','shield_back_fwd_m':-.33,'shield_centre_z_m':1.52,'spear_hidden':True},'actions':{'Hoplite_Ladder_Climb_Phases':src['actions']['Shared_Ladder_Climb']}}
(HERE/'climb.json').write_bytes(json.dumps(action,indent=2).encode('utf-8'))
manifest={'base':c['base'],'base_sha256':c['base_sha256'],'motion':c['motion'],'motion_sha256':c['motion_sha256'],'action':'Hoplite_Ladder_Climb_Phases','action_sha256':sha(HERE/'climb.json'),'status':'Existing climb refreshed on approved look; climb appearance/contact review pending; no runtime/atlas/install'}
(HERE/'manifest.json').write_bytes(json.dumps(manifest,indent=2).encode('utf-8'))
