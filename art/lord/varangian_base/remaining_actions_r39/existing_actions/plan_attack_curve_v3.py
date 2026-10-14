"""Owned derivative of V6 whole-trajectory planning for sweep/diagonal only.

Uses original full body as sampled world reference, actual current native grasp,
actual mace mount/PCA geometry, source-derived axial slide, cubic control curve.
"""
from pathlib import Path
import argparse,os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
os.environ["MKL_NUM_THREADS"]="1"
import hashlib,json,sys,time
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import BSpline
from scipy.sparse import lil_matrix
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39');parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['sweep','right_diagonal'],required=True);args=parser.parse_args();ACTION=args.action
OWN=WORK/('existing_actions/reachable_'+ACTION+'_v3');OWN.mkdir(exist_ok=False)
sys.path.insert(0,str(REPO/'art/lord/varangian_base/remaining_actions_r39/existing_actions'))
from arm_model import ArmModel
from attack_batch import AttackBatch
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def unit(v):return v/np.linalg.norm(v)
def rotation(r):
 u,s,v=np.linalg.svd(r);out=u@v;assert np.linalg.det(out)>0;return out
def turn(a,b):
 a,b=unit(a),unit(b);v=np.cross(a,b);c=float(a@b);assert c>-.99
 k=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
 return np.eye(3)+k+k@k/(1+c)
inventory=WORK/'inventory/INVENTORY.json';reset=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');r28=REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json';baseline=WORK/'calm_walk/native_probe_v2/BASELINE.json'
I=load(inventory);m=ArmModel(I,load(reset),load(r28));carry=m.cups(m.start,m.armworld);grasp=np.linalg.inv(carry['r'])@carry['l'];spacing=float(np.linalg.norm(carry['r'][:3,3]-carry['l'][:3,3]));initial=np.r_[m.start,spacing]
meta=load(WORK/('existing_actions/samples_v2/'+ACTION+'.json'));assert sha(meta['samples_file'])==meta['samples_sha256'];d=np.load(meta['samples_file']);N=len(d['phases'])
b=load(baseline);headlocal=np.r_[b['actual_mace_local_head'],1.];buttlocal=np.r_[b['actual_mace_local_butt'],1.]
M0=np.array(next(o for o in I['objects'] if o['name']=='Lord_Mace')['matrix_world']);H0=m.armworld@m.fk(m.start)['hand_r'];mount=np.linalg.inv(H0)@M0
head0=(M0@headlocal)[:3];butt0=(M0@buttlocal)[:3];native_length=float(np.linalg.norm(head0-butt0));shaft0=unit(head0-butt0)
oldhead=(d['mace']@headlocal)[:,:3];oldbutt=(d['mace']@buttlocal)[:,:3];oldlength=np.linalg.norm(oldhead-oldbutt,axis=1);oldaxis=(oldhead-oldbutt)/oldlength[:,None]
fraction=np.einsum('ni,ni->n',oldhead-d['palms'][:,1,:3,3],oldaxis)/oldlength;slide=(fraction-fraction[0])*native_length
endpoint_native_noise=slide[[0,-1]].copy();assert max(abs(endpoint_native_noise))<1e-6;slide[[0,-1]]=0.
oldlocal=(np.linalg.inv(d['chest'])@np.column_stack([oldhead,np.ones(N)])[:,:,None])[:,:3,0];firstold=oldlocal[0];nativehead=(np.linalg.inv(m.chestworld)@np.r_[head0,1])[:3]
old0axis=unit(np.linalg.inv(d['chest'][0])[:3,:3]@oldaxis[0]);nativeaxis=unit(np.linalg.inv(m.chestworld)[:3,:3]@shaft0);C=turn(old0axis,nativeaxis)
goals=[];rotgoals=[];worlds=[];spacegoals=[];firstspace=float(np.linalg.norm(d['palms'][0,1,:3,3]-d['palms'][0,0,:3,3]));Rentry=rotation(np.linalg.inv(m.chestworld)[:3,:3]@M0[:3,:3]);Rold0=rotation(np.linalg.inv(d['chest'][0])[:3,:3]@d['mace'][0,:3,:3]);rollfix=np.linalg.inv(C@Rold0)@Rentry
for j in range(N):
 ch=d['chest'][j];goals.append((ch@np.r_[nativehead+C@(oldlocal[j]-firstold),1])[:3]);rotgoals.append(rotation(ch[:3,:3]@C@rotation(np.linalg.inv(ch)[:3,:3]@d['mace'][j,:3,:3])@rollfix));worlds.append(ch@m.attachment);spacegoals.append(float(np.clip(spacing*np.linalg.norm(d['palms'][j,1,:3,3]-d['palms'][j,0,:3,3])/firstspace,.095,.40)))
goals=np.array(goals);rotgoals=np.array(rotgoals);spacegoals=np.array(spacegoals);worlds=np.array(worlds)
# Positive cubic basis -> native component bounds hold between all coefficients.
ncoef=13;degree=3;knots=np.r_[np.zeros(4),np.arange(1,ncoef-degree)/(ncoef-degree),np.ones(4)];B=BSpline.design_matrix(np.linspace(0,1,N),knots,degree).toarray();assert B.min()>=0 and np.max(abs(B.sum(axis=1)-1))<1e-12
free=np.arange(2,ncoef-2);P=len(initial);lo=np.r_[m.lo,.095]+1e-7;hi=np.r_[m.hi,.40]-1e-7
seed_path=WORK/'existing_actions/COUPLED_COARSE_V1.json';oldguide=load(seed_path);seed=next(a for a in oldguide['actions'] if a['action']==ACTION);seed_times=np.array([r['source_phase'] for r in seed['rows']]);seed_controls=np.array([r['controls'] for r in seed['rows']]);reference=np.column_stack([np.interp(d['phases'],seed_times,seed_controls[:,i]) for i in range(P)]);fixed=np.tile(initial,(ncoef,1));rhs=reference-(B[:,:2]@fixed[:2]+B[:,-2:]@fixed[-2:]);coef=np.linalg.lstsq(B[:,free],rhs,rcond=None)[0];coef=np.clip(coef,lo+1e-5,hi-1e-5)
(OWN/'TARGETS.json').write_text(json.dumps(dict(status='COMPLETE source-led targets only; coarse seed is rejected diagnostic evidence',action=ACTION,current_source_sha256=I['source_sha256'],original_source_sha256=meta['sha256'],samples_sha256=meta['samples_sha256'],seed_path=str(seed_path),seed_sha256=sha(seed_path),source_body_unchanged=True,native_limits_unchanged=True,current_native_grasp=grasp.tolist(),current_mace_mount=mount.tolist(),native_mace_length_m=native_length,entry_axis_rotation=C.tolist(),source_slide_fraction_range=[float(min(fraction-fraction[0])),float(max(fraction-fraction[0]))],rows=[dict(source_phase=float(d['phases'][j]),head_target=goals[j].tolist(),roll_target=rotgoals[j].tolist(),arm_world=worlds[j].tolist(),spacing_target=float(spacegoals[j]),axial_slide_m=float(slide[j])) for j in range(N)]),indent=2)+'\n',encoding='utf-8')
row_size=37;extra_size=(ncoef-2)*P;sparsity=lil_matrix((N*row_size+extra_size,len(free)*P),dtype=np.int8)
for j in range(N):
 for k,ci in enumerate(free):
  if B[j,ci]>1e-12:sparsity[j*row_size:(j+1)*row_size,k*P:(k+1)*P]=1
for j in range(ncoef-2):
 for k,ci in enumerate(free):
  if j<=ci<=j+2:sparsity[N*row_size+j*P:N*row_size+(j+1)*P,k*P:(k+1)*P]=1
sparsity=sparsity.tocsr();calls=0;started=time.monotonic();best_cost=float('inf');best_coefficients=None
def evaluate(controls,j):
 ff=m.fk(controls[:-1],False);r=worlds[j]@ff['hand_r']@m.palms['r'];l=worlds[j]@ff['hand_l']@m.palms['l'];offset=grasp[:3,3].copy();offset[2]*=controls[-1]/spacing;lg=r[:3,3]+r[:3,:3]@offset;la=unit(r[:3,:3]@grasp[:3,2]);W=worlds[j]@ff['hand_r']@mount;toolaxis=unit((W@headlocal)[:3]-(W@buttlocal)[:3]);W[:3,3]+=toolaxis*slide[j];head=(W@headlocal)[:3];butt=(W@buttlocal)[:3]
 return ff,r,l,lg,la,W,head,butt,toolaxis
def residual_scalar(x):
 global calls,best_cost,best_coefficients
 c=fixed.copy();c[free]=x.reshape(len(free),P);controls=B@c;out=[]
 for j,v in enumerate(controls):
  ff,r,l,lg,la,W,head,butt,toolaxis=evaluate(v,j);hand_proj=[float((cup[:3,3]-butt)@toolaxis) for cup in [r,l]];elbows=[(worlds[j]@ff['lowerarm_'+s])[:3,3] for s in ['r','l']]
  # Actual source-derived head path is a guide, not an exact old hand target.
  # Shaft-axis/roll guides remain soft; torso/hips/feet are untouched source.
  rows=np.r_[6000*(l[:3,3]-lg),600*(unit(l[:3,2])-la),260*(head-goals[j]),35*(rotation(W[:3,:3])-rotgoals[j]).reshape(-1),40*(v[-1]-spacegoals[j]),
   [1500*max(0,.035-q) for q in hand_proj],[1500*max(0,q-native_length+.09) for q in hand_proj],
   200*max(0,.045-butt[2]),5*(v-initial)]
  # Thirteen gentle native-pose priors; weight5 source-head drive priority include spacing; source-head drive
  # dominates permitted motion, while avoiding an unobserved arm roll branch.
  assert len(rows)==row_size,len(rows);out.extend(rows)
 out.extend((3*np.diff(c,n=2,axis=0)).reshape(-1));calls+=1
 cost=float(np.dot(out,out))
 if np.isfinite(cost) and cost<best_cost:best_cost=cost;best_coefficients=c.copy()
 if calls%150==0:
  snapshot=dict(status='UNQUALIFIED numeric iterate only; not a native action or accepted curve',function_calls=calls,elapsed_seconds=time.monotonic()-started,cost=best_cost,coefficient_controls=best_coefficients.tolist(),sample_count=N,source_action_sha256=meta['sha256'],limits_unchanged=True)
  temporary=OWN/'ITERATE.tmp';temporary.write_text(json.dumps(snapshot,indent=2)+'\n',encoding='utf-8');temporary.replace(OWN/'ITERATE.json')
  print('GLOBAL',calls,'seconds',round(time.monotonic()-started,1),'cost',round(cost,3),flush=True)
 return np.array(out)
batch_evaluator=AttackBatch(m,worlds,grasp,spacing,mount,headlocal,buttlocal,slide)
def residual(x):
 global calls,best_cost,best_coefficients
 c=fixed.copy();c[free]=x.reshape(len(free),P);controls=B@c
 out=np.r_[batch_evaluator.residual_rows(controls,goals,rotgoals,spacegoals,native_length,initial).reshape(-1),(3*np.diff(c,n=2,axis=0)).reshape(-1)]
 calls+=1;cost=float(out@out)
 if np.isfinite(cost) and cost<best_cost:best_cost=cost;best_coefficients=c.copy()
 if calls%150==0:
  snapshot=dict(status='UNQUALIFIED numeric iterate only; not a native action or accepted curve',function_calls=calls,elapsed_seconds=time.monotonic()-started,cost=best_cost,coefficient_controls=best_coefficients.tolist(),sample_count=N,source_action_sha256=meta['sha256'],limits_unchanged=True)
  temporary=OWN/'ITERATE.tmp';temporary.write_text(json.dumps(snapshot,indent=2)+'\n',encoding='utf-8');temporary.replace(OWN/'ITERATE.json')
  print('GLOBAL_BATCH',calls,'seconds',round(time.monotonic()-started,1),'cost',round(cost,3),flush=True)
 return out
probe=coef.reshape(-1);scalar_probe=residual_scalar(probe);batch_probe=residual(probe);residual_error=float(np.max(abs(scalar_probe-batch_probe)))
assert residual_error<1e-9,('Complete action scalar/batch residual differs',residual_error)
(OWN/'RESIDUAL_READBACK.json').write_text(json.dumps(dict(status='PASS initial complete action scalar/batch residual law only',sample_count=N,channels_per_phase=37,max_component_error=residual_error,scalar_authority_sha256=sha(Path(__import__('arm_model').__file__)),batch_FK_sha256=sha(Path(__import__('batched_fk').__file__)),batch_residual_sha256=sha(Path(__import__('attack_batch').__file__))),indent=2)+'\n',encoding='utf-8')
initial_cost=float(batch_probe@batch_probe);print('BEGIN global cost',initial_cost,'coefficients',ncoef,'free',len(free)*P,flush=True)
result=least_squares(residual,coef.reshape(-1),bounds=(np.tile(lo,len(free)),np.tile(hi,len(free))),jac_sparsity=sparsity,tr_options={'maxiter':60},max_nfev=45,ftol=1e-6,xtol=1e-7,gtol=1e-6,verbose=0)
c=fixed.copy();c[free]=result.x.reshape(len(free),P);controls=B@c;rows=[]
for j,v in enumerate(controls):
 ff,r,l,lg,la,W,head,butt,axis=evaluate(v,j);rows.append(dict(source_phase=float(d['phases'][j]),controls=v.tolist(),native_grasp_position_mm=float(np.linalg.norm(l[:3,3]-lg)*1000),native_grasp_axis_deg=float(np.degrees(np.arccos(np.clip(unit(l[:3,2])@la,-1,1)))),head_reference_mm=float(np.linalg.norm(head-goals[j])*1000),mace_head_world=head.tolist(),mace_butt_world=butt.tolist(),shaft_axis=axis.tolist(),source_led_head_target=goals[j].tolist(),source_axial_slide_world_m=float(slide[j]),right_cup_world=r[:3,3].tolist(),left_cup_world=l[:3,3].tolist(),hand_butt_distances_m=[float((p[:3,3]-butt)@axis) for p in [r,l]],weapon_world=W.tolist(),arm_world=worlds[j].tolist()))
(OWN/'RAW_OPTIMIZER.json').write_text(json.dumps(dict(status='RAW unqualified numeric result; acceptance gates/pixels pending',recipe_sha256=sha(__file__),coefficient_controls=c.tolist(),controls=controls.tolist(),rows=rows,cost=float(result.fun@result.fun),nfev=int(result.nfev)),indent=2)+'\n',encoding='utf-8')
assert np.array_equal(controls[0],initial) and np.array_equal(controls[-1],initial),'Entry/terminal controls not exact'
assert np.all(controls>=np.r_[m.lo,.095]-1e-10) and np.all(controls<=np.r_[m.hi,.40]+1e-10),'Cubic ORIGINAL native bounds failed'
receipt=dict(status='OFFLINE COMPLETE SOURCE-LED '+ACTION+' CURVE; exact full-grasp refinement/actual geometry/native/pixels pending',recipe_sha256=sha(__file__),dependencies={str(p):sha(p) for p in [inventory,reset,r28,baseline,seed_path,Path(__import__('arm_model').__file__),Path(__import__('batched_fk').__file__),Path(__import__('attack_batch').__file__),Path(meta['samples_file'])]},action=ACTION, derivative_v3_changes='Exact batched37-channel law verified before solve; original scalar FK used for every final output pose; same45 outer/60 inner bounds and checkpoints', derivative_v2_changes='45 outer evaluations,60 inner LSMR iterations, periodic best complete-curve coefficient checkpoints; native bounds/targets/weights unchanged', inherited_v6_recipe_sha256='4bcfa474e01db9f692d0a2e191469b0f04b8dbb4d5a320950590ad10ab0f808a', seed_scope='Rejected seven-pose diagnostic controls interpolated only to initialize this whole-curve solve; neither its targets nor motion are accepted', current_native_sha256=I['source_sha256'],source_action_sha256=meta['sha256'],source_body_samples_sha256=meta['samples_sha256'],native_bounds_unchanged=True,original_fists_and_neutral_wrists=True,current_actual_mace_mount=mount.tolist(),current_native_grasp=grasp.tolist(),current_mace_pca_length_world_m=native_length,source_mace_pca_length_world_m_range=[float(min(oldlength)),float(max(oldlength))],source_slide_fraction_range=[float(min(fraction-fraction[0])),float(max(fraction-fraction[0]))],slide_endpoint_float_noise_m=endpoint_native_noise.tolist(),entry_terminal_controls_exact=True,source_body_unchanged=True,knots=knots.tolist(),coefficient_controls=c.tolist(),free_coefficients=free.tolist(),sample_count=N,initial_cost=initial_cost,final_cost=float(result.fun@result.fun),nfev=int(result.nfev),function_calls=calls,elapsed_seconds=time.monotonic()-started,rows=rows,limitations='No source edits, key bank, Blender/native guard, actual helmet/head/armor/hand surface contacts, cloth, native sparse timing, pixel or author proof. Original body is an exact sampled authority, not a completed native bank. Old fixed-mount guides remain rejected. Approximate source-head path is intentional; quality depends on complete actual-geometry/native review, not this least-squares cost.')
path=OWN/'PLAN.json';path.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8');print('COMPLETE',path,'cost',receipt['final_cost'],'gripmax',[max(r[k] for r in rows) for k in ['native_grasp_position_mm','native_grasp_axis_deg']],'headerr',max(r['head_reference_mm'] for r in rows),'controlstepdeg',float(np.max(abs(np.diff(controls[:,:-1],axis=0)))*180/np.pi),flush=True)
