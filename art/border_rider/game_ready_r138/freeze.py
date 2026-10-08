"""Freeze exact equipped inputs, scopes and real action clocks; no game writes."""
import json,hashlib,subprocess
from pathlib import Path
O=Path(__file__).resolve().parent; R=O.parents[2]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
base=R/'art/border_rider/review/equipment_idle_r136'
specs=[('spear_relaxed','upright_rest_r137','relaxed',64,True),('spear_attentive','equipment_idle_r136','spear_attentive',64,True),('spear_lift','upright_rest_r137','lift',77,False)]
specs += [(n,'equipment_idle_r136',n,count,loop) for n,count,loop in [('riding',32,True),('bow_riding',32,True),('medium',40,True),('high',40,True),('low',40,True),('relaxed',64,True),('selected',64,True),('cheer',48,False),('death',64,False),('arrow_death',64,False)]]
specs += [(f'{kind}_aim_{i}','equipment_idle_r136','standing_shot' if kind=='standing' and i==0 else f'{kind}_aim_{i}',32,True) for kind in ('standing','moving') for i in range(8)]
actions=[]
for ordinal,(name,folder,receipt_name,count,loop) in enumerate(specs):
    p=R/'art/border_rider/review'/folder/(receipt_name+'_receipt.json'); rec=json.loads(p.read_bytes())
    assert sha(R/rec['candidate'])==rec['candidate_sha256'],name
    start,end=rec['frame_range']; fps=rec['fps']
    # The source's real complete clock remains authoritative, not a vanilla
    # slot count or the review movie's sampled display rate.
    phases=[start+(end-start)*i/(count if loop else count-1) for i in range(count)]
    approvals=[]
    if name=='spear_relaxed' or name=='spear_lift':approvals=['art/border_rider/review/upright_rest_r137/approval.json']
    elif name=='spear_attentive':approvals=['art/border_rider/review/equipment_idle_r136/attentive_approval.json']
    elif name in ('medium','high','low'):approvals=['art/border_rider/review/head_target_r130/approval.json']
    elif name=='riding':approvals=['art/border_rider/review/lance_riding_r133/approval.json']
    actions.append(dict(id=name,candidate=rec['candidate'],candidate_sha256=rec['candidate_sha256'],receipt=p.relative_to(R).as_posix(),receipt_sha256=sha(p),source_frame_range=[start,end],source_fps=fps,duration_seconds=(end-start)/fps,loop=loop,samples=count,source_phases=phases,custom_slot_base=65536+ordinal*1024,facings=list(range(8)),relative_aim=int(name[-1]) if '_aim_' in name else None,source_approvals={a:sha(R/a) for a in approvals},scope='Export exact current equipped copy; protected source motion/gear retained. Existing motion approvals remain scoped; this is not runtime or full variant acceptance.'))
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_bytes())
cfg['canvas'].update(width=384,height=384,pivot_px=[192,128])
cfg['render'].update(samples=64,device='OPTIX',threads=2)
out=dict(schema='border_rider_equipped_export/1',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),actions=actions,config=cfg,config_source='art/hoplite/sprites/sprite_config.json',config_source_sha256=sha(R/'art/hoplite/sprites/sprite_config.json'),state='FROZEN INPUTS; native routing, final variant coverage and in-game QA pending',installed=False)
assert not (O/'inputs.json').exists(),'Do not overwrite a frozen export revision'
(O/'inputs.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print('FROZEN',len(actions),'actions;',sum(a['samples']*8 for a in actions),'complete facing/phase samples; original scene hashes verified')
