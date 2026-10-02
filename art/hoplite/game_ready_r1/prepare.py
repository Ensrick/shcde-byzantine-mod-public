"""Freeze accepted inputs and carrier/private-track coverage for final export."""
from pathlib import Path
import json,hashlib,subprocess
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;REPO=HOP.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode('utf-8'))
registry=read(HOP/'shield_icon_candidate/patterns.json')
patterns={p['id']:{'scene':(HOP/'shield_icon_candidate'/p['scene']).resolve().relative_to(REPO).as_posix(),'sha256':sha(HOP/'shield_icon_candidate'/p['scene'])} for p in registry['patterns']}
blocks={
 'walk':('medieval_guard_candidate/round3/walk.json','Hoplite_B3_Walk_Phases',None),
 'walk_x':('medieval_guard_candidate/round3/walk.json','Hoplite_B3_Walk_X',None),
 'idle':('actions/b3/alert.json','Hoplite_B3_Alert_Phases',None),
 'sit':('medieval_guard_candidate/round3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases','props'),
 'celebrate':('actions/b3/celebrate.json','Hoplite_B3_Celebrate_Phases',None),
 'dig':('actions/b4_dig/dig.json','Hoplite_B4_Dig_Phases','dig'),
 'melee_level':('actions/b3/melee.json','Hoplite_B3_Melee_Level_Phases',None),
 'melee_up':('actions/b3/melee_up.json','Hoplite_B3_Melee_Up_Phases',None),
 'melee_down':('actions/b3/melee_down.json','Hoplite_B3_Melee_Down_Phases',None),
 'death_back':('actions/b3/death_back.json','Hoplite_B3_Death_Back_Phases','props'),
 'death_back_arrow':('actions/b4_arrow/death_back_arrow.json','Hoplite_B3_Death_BackArrow_Phases','props'),
 'death_forward':('actions/b3/death_forward.json','Hoplite_B3_Death_Forward_Phases','props'),
 'alert_private':('actions/b4/alert.json','Hoplite_B4_Alert_Phases',None),
 'rest_private':('medieval_guard_candidate/round3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases','props'),
 'dig_private':('actions/b4_dig/dig.json','Hoplite_B4_Dig_Phases','dig'),
 'run_private':('medieval_guard_candidate/round3/run.json','Hoplite_Run_Phases',None),
 'ladder_private':('actions/ladder_candidate/round2/climb.json','Hoplite_Ladder_Climb_Phases','ladder'),
}
cfg=read(HOP/'shield_icon_candidate/star_pattern_round2/sprite_config.candidate.json')
cfg['render']['device']='OPTIX';cfg['render']['samples']=64
cfg['blocks']={}
inputs={}
for k,(src,action,extra) in blocks.items():
    p=HOP/src;d=read(p);assert action in d['actions'],(src,list(d['actions']))
    cfg['blocks'][k]={'source':p.relative_to(HOP/'actions').as_posix() if p.is_relative_to(HOP/'actions') else '../'+src,'action':action}
    if extra:cfg['blocks'][k]['extras']=extra
    inputs[p.relative_to(REPO).as_posix()]=sha(p)
cfg['notes']=cfg.get('notes',[])+['FINAL appearance/motion export authorized by author on 2026-10-01; stable per-global-ID beard/shield variety; exact accepted source scenes.']
write(HERE/'sprite_config.json',cfg)
for p in list((HOP/'actions/b4_melee').glob('*.json'))+list((HOP/'gear').glob('*.py'))+list((HOP/'sprites').glob('*.py'))+list((HOP/'actions').glob('*.py'))+list((HOP/'gear/_source/metal/Metal009_1K-PNG').glob('*.png'))+[REPO/'runtime/preview/tools/render_hoplite_b3.py',HOP/'shield_icon_candidate/round2/decal.py',HOP/'shield_icon_candidate/patterns_round1/decal.py',HOP/'gear/helmet_metal.json']:
    inputs[p.relative_to(REPO).as_posix()]=sha(p)
write(HERE/'inputs.json',{'schema':'hoplite_final_inputs/1','accepted_commit':'203a22526f458e43fa5cc825cef1d6041187b266','approval_commit':'89affac','melee_recipe':'B3 poses with B4 at phase 4 only, preserving the approved installed composition; full B4 export audit trial superseded.','author':'excellent, I think that\'s all the patterned variants and that covers every animation, the next step is to get it all game-ready','patterns':patterns,'beards':['clean','black'],'inputs':inputs,'tracks':{'body_pikeman':1270,'body_pikeman_alert':240,'body_pikeman_rest':256,'body_pikeman_dig':120,'body_pikeman_run':128,'body_pikeman_ladder':96},'status':'Inputs frozen for export; game-fit validation remains a later in-game check.'})
print('Frozen',len(patterns),'shield choices x 2 beard choices, accepted main and five private tracks.',flush=True)
