"""Offline source-guided coupled-arm feasibility; no animation or Blender edit."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from arm_model import ArmModel
ROOT=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
I=load(WORK/'inventory/INVENTORY.json');R=load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');A=load(ROOT/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json');model=ArmModel(I,R,A)
carry=model.cups(model.start,model.armworld);carry_local={s:np.linalg.inv(model.chestworld)@carry[s] for s in ('l','r')};carry_spacing=float(np.linalg.norm(carry['r'][:3,3]-carry['l'][:3,3]))
def turn(a,b):
 a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=float(a@b)
 assert c>-.99,'Opposing grasp-axis correction is not allowed'
 k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
 return np.eye(3)+k+k@k/(1+c)
results=[]
for name in sys.argv[1:] or ['overhead','sweep','right_diagonal']:
 meta=load(WORK/'existing_actions/samples_v2'/(name+'.json'));assert sha(meta['samples_file'])==meta['samples_sha256'];d=np.load(meta['samples_file'])
 first_inv=np.linalg.inv(d['chest'][0]);first_old=first_inv@d['palms'][0,1];first_axis=first_old[:3,2]/np.linalg.norm(first_old[:3,2]);cur_axis=carry_local['r'][:3,2]/np.linalg.norm(carry_local['r'][:3,2]);axis_correction=turn(first_axis,cur_axis)
 first_spacing=float(np.linalg.norm(d['palms'][0,1,:3,3]-d['palms'][0,0,:3,3]));rows=[];previous=None
 indices=sorted(set([0,len(d['phases'])-1]+[int(round(t*(len(d['phases'])-1))) for t in [1/6,2/6,3/6,4/6,5/6]]))
 for i in indices:
  chest=d['chest'][i];chestinv=np.linalg.inv(chest);oldlocal=chestinv@d['palms'][i,1];targetlocal=carry_local['r'][:3,3]+(oldlocal[:3,3]-first_old[:3,3]);target=(chest@np.r_[targetlocal,1])[:3]
  axlocal=axis_correction@(oldlocal[:3,2]/np.linalg.norm(oldlocal[:3,2]));axis=chest[:3,:3]@axlocal;space=carry_spacing*float(np.linalg.norm(d['palms'][i,1,:3,3]-d['palms'][i,0,:3,3]))/first_spacing;space=float(np.clip(space,.095,.40))
  world=chest@model.attachment;v,cost,e=model.solve_coupled(world,target,axis,space,previous,220);previous=v
  rows.append(dict(source_phase=float(d['phases'][i]),controls=v.tolist(),cost=cost,errors=e,right_target=target.tolist(),shaft_target=axis.tolist()));print(name,float(d['phases'][i]),e,flush=True)
 results.append(dict(action=name,source_sha256=meta['sha256'],samples_sha256=meta['samples_sha256'],rows=rows))
out=WORK/'existing_actions/COUPLED_COARSE_V1.json';out.write_text(json.dumps(dict(status='OFFLINE coarsely sampled source-guided coupled-arm feasibility; native/complete action pending',recipe_sha256=sha(__file__),model_recipe_sha256=sha(Path(__file__).parent/'arm_model.py'),current_inventory_sha256=sha(WORK/'inventory/INVENTORY.json'),current_source_sha256=I['source_sha256'],calibration_mm=model.palm_calibration_mm,carry_spacing_m=carry_spacing,actions=results,
 target_adaptation='Source full-body chest motion unchanged. Right palm source trajectory expressed relative to chest, entry translated to accepted current carry palm. Source shaft entry direction rotated to current carry direction by one fixed shortest rotation. Left grasp follows actual current right-palm shaft with proportional source-derived spacing, positive. Reference path is a soft penalty; original R26/R28 control limits remain exact.',
 limits='Seven poses per action only, pure numerical guide. No native guard, surface/contact/grip pixels, continuity/recovery between samples, cloak, saved bank or author acceptance. No mesh/finger/wrist/constraint changes.'),indent=2)+'\n',encoding='utf-8');print('## COUPLED_DIAGNOSTIC',str(out),flush=True)
