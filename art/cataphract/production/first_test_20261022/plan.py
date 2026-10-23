"""Frozen native action selection and source-time sampling for the first test."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent;R=H.parents[3];P=H.parent/'r115'
def plan():
    inp=json.loads((P/'inputs.json').read_text(encoding='utf8'));source={x['action']:x for x in inp['actions']}
    for key,receipt in [('medium_lance',P/'clasp_seating/candidate_receipt.json'),('downward_lance',P/'downward_current/candidate_receipt.json')]:
        v=json.loads(receipt.read_text(encoding='utf8'));source[key]=dict(source[key],scene=v['scene'],sha256=v['scene_sha256'],current_fit=True)
    rows=[]
    for action,original,lance in [('mace_walk','walk',False),('lance_walk','lance_walk',True),('mace_canter','canter',False),('lance_canter','canter',True),
        ('mace_rest','rest',False),('lance_rest','rest',True),('mace_rare_rest','rare_rest',False),('lance_rare_rest','rare_rest',True),
        ('medium_lance','medium_lance',True),('downward_lance','downward_lance',True),('mace_melee','mace_melee',False),
        ('mace_cheer','mace_cheer',False),('lance_cheer','lance_cheer',True),('mace_death','mace_death',False),('mace_arrow_death','mace_arrow_death',False),
        ('lance_death','lance_death',True),('lance_arrow_death','lance_arrow_death',True)]:
        v=dict(source[original],action=action,original_action=original,lance=lance)
        gait='walk' in action or 'canter' in action;death='death' in action
        end=128 if gait else 144 if 'rest' in action else 180 if 'cheer' in action else 194 if death else 72 if action=='mace_melee' else 100
        v.update(start=1 if death else 0,end=end,step=1 if gait else 2,fps=40 if gait else 20,loop=gait or 'rest' in action)
        v['frames']=list(range(v['start'],end,v['step']));v['phases']=len(v['frames'])
        v['duration']=(v['phases']-1 if death else v['phases'])/v['fps'];rows.append(v)
    return rows
if __name__=='__main__':
    for x in plan():print(x['action'],x['phases'],x['duration'])
