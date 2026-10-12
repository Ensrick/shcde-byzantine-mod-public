"""Bounded standing-first queue: current appearances, 8 facings, two workers."""
import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
p = argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--workers',type=int,default=1)
a = p.parse_args(); base=a.out; out=base/'standing/source';out.mkdir(parents=True,exist_ok=True)
for f in ('hoplite_config.json','hoplite_inputs.json'):
    shutil.copy2(base/f,out/f)
plan=json.loads((base/'plan.json').read_bytes());plan['output']=str(out)
(out/'plan.json').write_text(json.dumps(plan,indent=1)+'\n')
frozen=json.loads((base/'hoplite_inputs.json').read_bytes())
patterns=[k for k in frozen['patterns'] if k!='plain']
units=[]
def reuse(src,dst):
    if not (src/'frames.json').exists():return False
    man=json.loads((src/'frames.json').read_bytes())
    first=min(f['phase'] for f in man['frames']);frames=[f for f in man['frames'] if f['phase']==first and not f.get('alt',False)]
    if len(frames)!=8:return False
    dst.mkdir(parents=True,exist_ok=True)
    for f in frames:
        for key in ('image','raw_mask','shadow'):shutil.copy2(src/f[key],dst/f[key])
        with np.load(src/f['shadow']) as z:topology=str(z['topology'])
        shutil.copy2(src/topology,dst/topology)
    man['frames']=frames;man['standing_reuse_source']=str(src)
    (dst/'frames.json').write_text(json.dumps(man,indent=1)+'\n');return True
hop=[]
for bank in ('gold','white'):
    for pattern in patterns:
        if bank=='white' and pattern not in ('chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star'):continue
        for beard in ('clean','black'):
            dest=out/'Hoplite'/bank/'render'/pattern/beard/'raw'
            groups=['alert_private','rest_private']
            for group in groups:reuse(base/'Hoplite'/bank/'render'/pattern/beard/'raw'/group,dest/group)
            if all((dest/g/'frames.json').exists() for g in groups):continue
            keys=[f'{g}_p01_f{f}' for g in groups for f in range(8)]
            hop.append((f'{bank}_{pattern}_{beard}', ['--standing-unit','Hoplite','--plan',str(out/'plan.json'),'--bank',bank,'--pattern',pattern,'--beard',beard,'--kind','body','--blocks',*groups,'--keys',*keys,'--samples','64','--resume'],None))
units.append(('Hoplite',hop))
sent=[]
sp=json.loads((ROOT/'art/sentinel/review/team_palette_r64/APPROVED_PATTERNS.json').read_bytes())['patterns']
for bank in ('gold','white'):
    for pat in sp:
        if bank=='white' and pat['key'] not in ('chi_rho','tetragrammatic_cross','four_discs_cross','scalloped_star'):continue
        for block in ('alert','relaxed'):
            dest=out/'Sentinel'/bank/('pattern_'+str(pat['number']))
            if (dest/'raw'/block/'frames.json').exists():continue
            dest.mkdir(parents=True,exist_ok=True)
            sent.append((f'{bank}_{pat["number"]}_{block}',['--standing-unit','Sentinel','--route','r77','--bank',bank,'--audit',str(dest/(block+'_colors.json')),'--out',str(dest),'--pattern',str(pat['number']),'--block',block],None))
units.append(('Sentinel',sent))
vg=[]
for shape in ('kite','triangular'):
    orig='vanguard-game-r135' if shape=='kite' else 'vanguard-game-r138-triangle-fixed'
    for bank in ('gold','white'):
        all_patterns=json.loads(Path(f'C:/CodexArtWork/{orig}/plan.json').read_bytes())['patterns']
        for group in ('alert_javelin','rest_javelin','alert_sword','rest_sword'):
            dest=out/'Vanguard'/bank/shape
            for pattern in all_patterns:
                key=pattern['key']
                if bank=='white' and key not in ('chi_rho_gold','cross_bs_gold','four_discs_gold','chevrons_gold','diagonal_gold'):continue
                if (dest/'raw'/key/group/'frames.json').exists():continue
                vg.append((f'{shape}_{bank}_{group}_{key}',['--standing-unit','Vanguard','--shape',shape,'--bank',bank,'--output',str(dest),'--plan',f'C:/CodexArtWork/{orig}/plan.json','--group',group,'--patterns',key,'--smoke'],None))
units.append(('Vanguard',vg))
icon=[]
for bank in ('gold','white'):
    dest=out/'IconBearer'/bank
    if reuse(base/'IconBearer'/bank/'base/raw/idle',dest/'raw/idle'):continue
    icon.append((bank,['--standing-unit','IconBearer','--bank',bank,'--out',str(dest),'--unit','icon_bearer_final','--blocks','idle','--keys',*[f'idle_p01_f{f}' for f in range(8)],'--samples','8','--resume'],{'ICON_BEARER_SCENE':'idle'}))
units.append(('IconBearer',icon))
def worker(unit,jobs):
    for label,args,env in jobs:
        log=out/(unit+'_'+label+'.log')
        print('START',unit,label,flush=True)
        with log.open('wb') as f:
            r=subprocess.run(['C:/Program Files/Blender Foundation/Blender 4.4/blender.exe','-b','-t','2','--factory-startup','--python-exit-code','1','--python',str(HERE/'render_standing.py'),'--',*args],cwd=ROOT,env={**os.environ,**(env or {})},stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        assert r.returncode==0,(unit,label,str(log),r.returncode)
        print('COMPLETE',unit,label,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
    futures=[pool.submit(worker,*unit) for unit in units]
    for future in futures:future.result()
print('STANDING SOURCE COMPLETE',flush=True)
