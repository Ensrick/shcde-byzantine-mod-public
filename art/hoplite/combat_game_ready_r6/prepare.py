"""Freeze approved R3 double pokes/R6 overhead; preserve exact contact poses in 32-frame tracks."""
import json,hashlib,sys
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HOP/'actions'));sys.dont_write_bytecode=True
import b1_common as b1
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
old=read(HOP/'attacks_game_ready_r2/inputs.json');cfg=read(HOP/'attacks_game_ready_r2/sprite_config.json');cfg['blocks']={}
poses=HERE/'poses';poses.mkdir(exist_ok=True);inputs={}
for kind in ('low','high','overhand'):
 for pitch in ('up','level','down'):
  source=HOP/'actions'/('overhand_pacing_r6' if kind=='overhand' else 'double_thrust_r3')/f'{kind}_{pitch}.json'
  doc=read(source);action=next(iter(doc['actions'].values()));end=29 if kind=='overhand' else 45
  times=[i if i<=13 else 13+(i-13)*16/18 for i in range(32)] if kind=='overhand' else [i*9/6 if i<=6 else 9+(i-6)*21/15 if i<=21 else 30+(i-21)*15/10 for i in range(32)]
  rows={'rotation_quaternion':{},'location':{}}
  for prop,sequences in rows.items():
   for bone,seq in action[prop].items():
    result=[]
    for t in times:
     x=t*4;i=min(int(x),len(seq)-2);j=i+1;u=x-i
     v=Quaternion(seq[i]).normalized().slerp(Quaternion(seq[j]).normalized(),u).normalized() if prop=='rotation_quaternion' else Vector(seq[i]).lerp(Vector(seq[j]),u)
     result.append(list(v))
    result[-1]=result[0][:];sequences[bone]=result
  name=f'Hoplite_Combat_{kind}_{pitch}_R6';block=f'attack_{kind}_{pitch}';out=poses/f'{kind}_{pitch}.json'
  write(out,{'schema':'hoplite_b1_state/1','fps':40,'rig':b1.RIG,'base':'Byzantine_Spearman_UniformScale_CANDIDATE.blend','meta':{'checks':{'grip_height_m':1.155},'source':source.relative_to(ROOT).as_posix(),'source_sha256':sha(source),'source_ticks':times,'contact_phases':[13] if kind=='overhand' else [6,21],'author_approved_timing':True},'actions':{name:{'frames':list(range(32)),**rows}}})
  cfg['blocks'][block]={'source':f'../combat_game_ready_r6/poses/{kind}_{pitch}.json','action':name}
  inputs[source.relative_to(ROOT).as_posix()]=sha(source);inputs[out.relative_to(ROOT).as_posix()]=sha(out)
cfg['blocks']['ladder_private']=read(HOP/'game_ready_r1/sprite_config.json')['blocks']['ladder_private']
cfg['notes']=[n for n in cfg['notes'] if 'Approved three R2' not in n]+['Approved R3 double pokes and R6 overhead; separate combat track; preserve building attack art.']
for name in old['inputs']:
 p=ROOT/name
 if p.suffix=='.py' or 'gear/_source/metal/' in name or name.endswith('helmet_metal.json'):inputs[name]=sha(p)
for p in (HERE/'render.py',HERE/'prepare.py',HERE/'run.py',HOP/'game_ready_r1/render.py'):inputs[p.relative_to(ROOT).as_posix()]=sha(p)
write(HERE/'sprite_config.json',cfg)
write(HERE/'inputs.json',{'schema':'hoplite_combat_frozen/6','author':'Great, this works; get it in-game ready so I can verify I like it','approved_source_commits':['9c51df6','5107489'],'patterns':old['patterns'],'beards':old['beards'],'inputs':inputs,'phases':32,'variants':['low','high','overhand'],'pitch_order':['up','level','down'],'motion_updates':[45,29,45,29],'cycle_updates':148,'recovery_ms':400,'native_damage_amount_unchanged':True,'native_cycle_extension_updates':16,'building_art_unchanged':True})
print('Frozen approved combat: 32256 frames, separate combat track, 148-update cycle',flush=True)
