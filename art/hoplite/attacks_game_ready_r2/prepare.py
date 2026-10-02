"""Freeze approved R2 motion and generate a 32-pose attack track, strike at pose 9."""
import bpy,json,hashlib,sys,math
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HOP/'actions'));sys.dont_write_bytecode=True
import b1_common as b1
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
old=read(HOP/'game_ready_r1/inputs.json');cfg=read(HOP/'game_ready_r1/sprite_config.json');cfg['blocks']={}
poses_dir=HERE/'poses';poses_dir.mkdir(exist_ok=True);inputs={}
for kind in ('low','high','overhand'):
 for pitch in ('up','level','down'):
  source=HOP/'actions/single_thrust_r2'/f'{kind}_{pitch}.json';doc=read(source);a=next(iter(doc['actions'].values()))
  extension=doc['meta']['events_ticks']['extension'];end=doc['meta']['events_ticks']['loop']
  times=[extension*i/9 if i<=9 else extension+(end-extension)*(i-9)/22 for i in range(32)]
  rows={'rotation_quaternion':{},'location':{}}
  for prop,sequences in rows.items():
   for bone,seq in a[prop].items():
    output=[]
    for t in times:
     i=int(t);j=min(i+1,end);u=t-i
     v=Quaternion(seq[i]).normalized().slerp(Quaternion(seq[j]).normalized(),u).normalized() if prop=='rotation_quaternion' else Vector(seq[i]).lerp(Vector(seq[j]),u)
     output.append(list(v))
    output[-1]=output[0][:];sequences[bone]=output
  name=f'Hoplite_Attack_{kind}_{pitch}_R2';block=f'attack_{kind}_{pitch}'
  out=poses_dir/f'{kind}_{pitch}.json'
  write(out,{'schema':'hoplite_b1_state/1','fps':40,'rig':b1.RIG,'base':'Byzantine_Spearman_UniformScale_CANDIDATE.blend','meta':{'checks':{'grip_height_m':1.155},'source':source.relative_to(ROOT).as_posix(),'source_sha256':sha(source),'source_ticks':times,'strike_phase':9,'author_approved':True},'actions':{name:{'frames':list(range(32)),**rows}}})
  cfg['blocks'][block]={'source':f'../attacks_game_ready_r2/poses/{kind}_{pitch}.json','action':name}
  inputs[source.relative_to(ROOT).as_posix()]=sha(source);inputs[out.relative_to(ROOT).as_posix()]=sha(out)
cfg['blocks']['ladder_private']=read(HOP/'game_ready_r1/sprite_config.json')['blocks']['ladder_private']
cfg['notes']+=['Approved three R2 stabs; private 32-pose tracks, source full extension at phase 9; native clocks/damage unchanged.']
for name in old['inputs']:
 p=ROOT/name
 if p.suffix=='.py' or 'gear/_source/metal/' in name or name.endswith('helmet_metal.json'):inputs[name]=sha(p)
for p in (HOP/'game_ready_r1/render.py',HERE/'render.py',HERE/'prepare.py',HERE/'run.py'):inputs[p.relative_to(ROOT).as_posix()]=sha(p)
write(HERE/'sprite_config.json',cfg)
write(HERE/'inputs.json',{'schema':'hoplite_attacks_frozen/2','author':'Ok, we will call that good; smooth and fast in-game to fit the attack window','approved_source_commit':'65ebf3992ea128fa093a17e0dd9080e157048a6b','patterns':old['patterns'],'beards':old['beards'],'inputs':inputs,'phases':32,'variants':['low','high','overhand'],'pitch_order':['up','level','down'],'strike_phase':9,'native_windows_updates':[21,45,21,45],'native_hit_update':9,'native_damage_unchanged':True})
print('Frozen approved attacks, 2304 frames per appearance / 32256 total',flush=True)
