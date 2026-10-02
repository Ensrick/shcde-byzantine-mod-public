"""Freeze two approved deaths and the existing seven shield / two beard appearances."""
from pathlib import Path
import json,hashlib
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
old=read(HOP/'game_ready_r1/inputs.json')
cfg=read(HOP/'game_ready_r1/sprite_config.json')
cfg['blocks']={}
sources={'death_back_arrow':('death_physics_r2/death_back_arrow_phases.json','Hoplite_Bullet_back_arrow_Phases_R2'),
         'death_forward':('death_physics_r4/death_forward_phases.json','Hoplite_Bullet_forward_Phases_R4')}
inputs={}
for block,(src,action) in sources.items():
 p=HOP/'actions'/src;d=read(p);assert action in d['actions'] and d['meta']['blood']
 assert len(d['actions'][action]['frames'])==24
 cfg['blocks'][block]={'source':src,'action':action,'extras':'props'}
 inputs[p.relative_to(ROOT).as_posix()]=sha(p)
# The original appearance recipe writes the ladder extras flag even on death-only runs.
cfg['blocks']['ladder_private']=read(HOP/'game_ready_r1/sprite_config.json')['blocks']['ladder_private']
cfg['notes']+=['Author approved R4 melee and R2 ranged; blood pools in held corpse phase; only death frames exported.']
for name in old['inputs']:
 p=ROOT/name
 if p.suffix=='.py' or 'gear/_source/metal/' in name or name.endswith('helmet_metal.json'):inputs[name]=sha(p)
inputs['art/hoplite/game_ready_r1/render.py']=sha(HOP/'game_ready_r1/render.py')
write(HERE/'sprite_config.json',cfg)
write(HERE/'inputs.json',dict(schema='hoplite_deaths_frozen/1',author='That will do, let\'s use that; blood pooling for both, then set in-game',
 patterns=old['patterns'],beards=old['beards'],inputs=inputs,
 approvals={'ranged':'R2 approved 2026-10-02','melee':'R4 approved 2026-10-02; source commit 271e450'},
 blood='Ground-aligned irregular dark-red pool beneath final spine_02; final phase only; no team mask or shadow',
 routing={'794-985':'R2 arrow','986-1177':'R4 melee','602-793':'R4 melee reused for other non-arrow native deaths'}))
print('Frozen two approved deaths, fourteen appearances',flush=True)
