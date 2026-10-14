"""Bounded small grasp correction of globally planned V6; no old-frame projection."""
from pathlib import Path
import argparse,os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
os.environ["MKL_NUM_THREADS"]="1"
import json,sys,time,hashlib
import numpy as np
from scipy.optimize import least_squares
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39');parser=argparse.ArgumentParser();parser.add_argument('--action',choices=['sweep','right_diagonal'],required=True);parser.add_argument('--global-version',type=int,choices=[2,3],required=True);args=parser.parse_args();ACTION=args.action
OWN=WORK/('existing_actions/reachable_'+ACTION+'_grip_v1');OWN.mkdir(exist_ok=False)
sys.path.insert(0,str(REPO/'art/lord/varangian_base/remaining_actions_r39/existing_actions'))
from arm_model import ArmModel
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def unit(v):return v/np.linalg.norm(v)
def rotation(r):
 u,s,v=np.linalg.svd(r);return u@v
inventory=WORK/'inventory/INVENTORY.json';reset=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');r28=REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json';baseline=WORK/'calm_walk/native_probe_v2/BASELINE.json';planfile=WORK/('existing_actions/reachable_'+ACTION+'_v'+str(args.global_version)+'/PLAN.json')
I=load(inventory);m=ArmModel(I,load(reset),load(r28));plan=load(planfile);assert plan['current_native_sha256']==I['source_sha256'];grasp=np.array(plan['current_native_grasp']);mount=np.array(plan['current_actual_mace_mount']);spacing=float(plan['rows'][0]['controls'][-1]);b=load(baseline);headlocal=np.r_[b['actual_mace_local_head'],1.];buttlocal=np.r_[b['actual_mace_local_butt'],1.];length=plan['current_mace_pca_length_world_m'];rows=[];previous=np.array(plan['rows'][0]['controls']);started=time.monotonic()
def evaluate(v,row):
 world=np.array(row['arm_world']);ff=m.fk(v[:-1],False);r=world@ff['hand_r']@m.palms['r'];l=world@ff['hand_l']@m.palms['l'];offset=grasp[:3,3].copy();offset[2]*=v[-1]/spacing;lg=r[:3,3]+r[:3,:3]@offset;la=unit(r[:3,:3]@grasp[:3,2]);W=world@ff['hand_r']@mount;axis=unit((W@headlocal)[:3]-(W@buttlocal)[:3]);W[:3,3]+=axis*row['source_axial_slide_world_m'];return r,l,lg,la,W,(W@headlocal)[:3],(W@buttlocal)[:3],axis
for j,source in enumerate(plan['rows']):
 base=np.array(source['controls']);target=np.array(source['mace_head_world']);rt=rotation(np.array(source['weapon_world'])[:3,:3]);step=np.r_[np.full(len(m.start),np.radians(3.)),.015];lo=np.maximum(np.r_[m.lo,.095]+1e-9,base-step);hi=np.minimum(np.r_[m.hi,.4]-1e-9,base+step)
 def residual(v):
  r,l,lg,la,W,h,btt,axis=evaluate(v,source);pro=[float((p[:3,3]-btt)@axis) for p in [r,l]]
  return np.r_[30000*(l[:3,3]-lg),3000*(unit(l[:3,2])-la),1000*(h-target),200*(rotation(W[:3,:3])-rt).reshape(-1),35*(v-base),3*(v-previous),[1000*max(0,.035-q) for q in pro],[1000*max(0,q-length+.09) for q in pro]]
 if j in [0,len(plan['rows'])-1]:v=base.copy();nfev=0
 else:
  result=least_squares(residual,np.clip(base,lo+1e-10,hi-1e-10),bounds=(lo,hi),max_nfev=100,ftol=1e-9,xtol=1e-10,gtol=1e-9);v=result.x;nfev=int(result.nfev)
 r,l,lg,la,W,h,btt,axis=evaluate(v,source);row=dict(source);row.update(controls=v.tolist(),native_grasp_position_mm=float(np.linalg.norm(l[:3,3]-lg)*1000),native_grasp_axis_deg=float(np.degrees(np.arccos(np.clip(unit(l[:3,2])@la,-1,1)))),mace_head_world=h.tolist(),mace_butt_world=btt.tolist(),shaft_axis=axis.tolist(),right_cup_world=r[:3,3].tolist(),left_cup_world=l[:3,3].tolist(),hand_butt_distances_m=[float((p[:3,3]-btt)@axis) for p in [r,l]],weapon_world=W.tolist(),planned_head_change_mm=float(np.linalg.norm(h-target)*1000),maximum_control_correction_deg=float(np.max(abs(v[:-1]-base[:-1]))*180/np.pi),nfev=nfev);rows.append(row);previous=v
 if j%30==0:print('GRASP',source['source_phase'],row['native_grasp_position_mm'],row['native_grasp_axis_deg'],'plannedheadchange',row['planned_head_change_mm'],flush=True)
controls=np.array([r['controls'] for r in rows]);assert np.array_equal(controls[0],np.array(plan['rows'][0]['controls'])) and np.array_equal(controls[-1],np.array(plan['rows'][-1]['controls']))
assert np.all(controls>=np.r_[m.lo,.095]-1e-10) and np.all(controls<=np.r_[m.hi,.4]+1e-10)
result=dict(plan);result.update(status='OFFLINE COMPLETE GLOBAL SOURCE-LED PLAN + SMALL BOUNDED NATIVE-GRASP CORRECTION; actual native geometry/pixels pending',recipe_sha256=sha(__file__),parent_global_plan_sha256=sha(planfile),parent_global_plan=planfile.as_posix(),dependencies={**plan['dependencies'],str(planfile):sha(planfile)},rows=rows,elapsed_refinement_seconds=time.monotonic()-started,maximum_grasp_position_mm=max(r['native_grasp_position_mm'] for r in rows),maximum_grasp_axis_deg=max(r['native_grasp_axis_deg'] for r in rows),maximum_planned_head_change_mm=max(r['planned_head_change_mm'] for r in rows),maximum_control_correction_deg=max(r['maximum_control_correction_deg'] for r in rows),maximum_controller_step_deg=float(np.max(abs(np.diff(controls[:,:-1],axis=0)))*180/np.pi),method='Owned action-specific global bounded source-led head/roll trajectory and source axial slide retained. Each current planned pose receives at most3degree/local-control and15mm spacing correction to preserve actual native grasp. Targets are V6 current planned head/rotation, not old hand targets. Original endpoints remain exactly unchanged. No native/source/scene edits or bound widening.',limitations='No actual helmet/body/equipment/hand surface clearance, native pose/mesh/finger guard, interpolation/cloth/pixels/native timing or author acceptance yet. Numeric FK/source sampling is not a native animation bank.')
assert len(rows)==plan['sample_count'] and all(np.isfinite(r['controls']).all() for r in rows)
p=OWN/'PLAN.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
mace=next(o for o in I['objects'] if o['name']=='Lord_Mace');basis=np.array(mace['matrix_basis']);delta=body_delta=basis[:3,:3]@(headlocal[:3]-buttlocal[:3]);slide_fraction=np.array([r['source_axial_slide_world_m']/length for r in rows]);contract=dict(status='MACE-LOCAL AXIAL LOCATION ONLY, SOURCE-LED; native validation pending',plan_sha256=sha(p),source_mace_object_name=mace['name'],parent=mace['parent'],parent_type=mace['parent_type'],parent_bone=mace['parent_bone'],rotation_mode=mace['rotation_mode'],protected_native_location=mace['location'],protected_rotation_euler=mace['rotation_euler'],protected_rotation_quaternion=mace['rotation_quaternion'],protected_scale=mace['scale'],protected_matrix_parent_inverse=mace['matrix_parent_inverse'],mesh_pca_axis_delta=(headlocal[:3]-buttlocal[:3]).tolist(),native_object_basis_pca_delta=delta.tolist(),formula='mace.location = original_location + source_fraction_delta * (original_matrix_basis_3x3 @ (mesh_local_head - mesh_local_butt)); retain original rotation/scale/parent/inverse. Source fraction is actual source cup-to-head projection divided by actual source shaft length, relative to entry. It scales automatically to current shaft length, never use old absolute reach.',fraction_delta=slide_fraction.tolist(),source_phases=[r['source_phase'] for r in rows],entry_terminal_location_exact=True)
(OWN/'AXIAL_SLIDE_CONTRACT.json').write_text(json.dumps(contract,indent=2)+'\n',encoding='utf-8');print('COMPLETE',p,'grip',result['maximum_grasp_position_mm'],result['maximum_grasp_axis_deg'],'headchange',result['maximum_planned_head_change_mm'],'controlcorrection',result['maximum_control_correction_deg'],'step',result['maximum_controller_step_deg'],flush=True)
