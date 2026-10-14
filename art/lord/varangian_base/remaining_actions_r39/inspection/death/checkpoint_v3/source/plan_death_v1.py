"""Complete accepted-source death plan on unchanged sealed current arm FK.

Pure numerical preparation, not a native action or clearance/visual acceptance.
All325 source poses; distinct hand release, exact original dropped world path.
"""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1'
import numpy as np,json,sys,time,ctypes,hashlib
from pathlib import Path
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
REPO=Path('${REPO_FWD}');OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'art/lord/varangian_base/remaining_actions_r39/existing_actions'))
from arm_model import ArmModel,fit
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death')
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
INV=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json');RESET=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');R28=REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'
SAMPLES=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz')
GEOMETRY=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json')
PALMS=WORK/'SOURCE_RELATIVE_GUIDES_V1.npz';DIRECTIONS=WORK/'SOURCE_LIMB_DIRECTION_GUIDES_V1.npz'
out=WORK/'complete_plan_v1';out.mkdir(exist_ok=False)
model=ArmModel(load(INV),load(RESET),load(R28));z=np.load(SAMPLES,allow_pickle=False);pg=np.load(PALMS,allow_pickle=False);dg=np.load(DIRECTIONS,allow_pickle=False)
assert len(z['phases'])==325 and np.array_equal(z['phases'],pg['source_phases']) and np.array_equal(z['phases'],dg['source_phases'])
geometry=load(GEOMETRY);mace_mount=np.linalg.inv(model.cups(model.start,model.armworld)['r'])@np.array(geometry['mace_world'])
relative=pg['original_closed_grasp_relative'];direction_targets=dg['world_upper_forearm_and_roll_direction_guides'];palm_targets=pg['guide_palms']
normalized=lambda a:a[:3,:3]/np.linalg.norm(a[:3,:3],axis=0)
unit=lambda v:v/np.linalg.norm(v)
angle=lambda a,b:float(np.degrees(np.arccos(np.clip((np.trace(normalized(a).T@normalized(b))-1)/2,-1,1))))
def smooth(start,end,t):
    u=float(np.clip((t-start)/(end-start),0,1));return u*u*(3-2*u)
def quaternion(r):
    t=float(np.trace(r))
    if t>0:
        k=np.sqrt(t+1)*2;return np.array([k/4,(r[2,1]-r[1,2])/k,(r[0,2]-r[2,0])/k,(r[1,0]-r[0,1])/k])
    j=int(np.argmax(np.diag(r)))
    if j==0:
        k=np.sqrt(1+r[0,0]-r[1,1]-r[2,2])*2;return np.array([(r[2,1]-r[1,2])/k,k/4,(r[0,1]+r[1,0])/k,(r[0,2]+r[2,0])/k])
    if j==1:
        k=np.sqrt(1+r[1,1]-r[0,0]-r[2,2])*2;return np.array([(r[0,2]-r[2,0])/k,(r[0,1]+r[1,0])/k,k/4,(r[1,2]+r[2,1])/k])
    k=np.sqrt(1+r[2,2]-r[0,0]-r[1,1])*2;return np.array([(r[1,0]-r[0,1])/k,(r[0,2]+r[2,0])/k,(r[1,2]+r[2,1])/k,k/4])
def qmatrix(q):
    w,x,y,z=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def blend(a,b,u):
    sa=np.linalg.norm(a[:3,:3],axis=0);sb=np.linalg.norm(b[:3,:3],axis=0);ra=a[:3,:3]/sa;rb=b[:3,:3]/sb
    assert np.max(abs(ra.T@ra-np.eye(3)))<2e-5 and np.max(abs(rb.T@rb-np.eye(3)))<2e-5
    qa=quaternion(ra);qb=quaternion(rb);qa/=np.linalg.norm(qa);qb/=np.linalg.norm(qb);dot=float(qa@qb)
    if dot<0:qb=-qb;dot=-dot
    if dot>.9995:q=qa*(1-u)+qb*u;q/=np.linalg.norm(q)
    else:
        th=np.arccos(np.clip(dot,-1,1));q=(qa*np.sin((1-u)*th)+qb*np.sin(u*th))/np.sin(th)
    result=np.eye(4);result[:3,:3]=qmatrix(q)*(sa*(1-u)+sb*u);result[:3,3]=a[:3,3]*(1-u)+b[:3,3]*u;return result
rows=[];control_rows=[];mace_rows=[];previous=model.start.copy();started=time.monotonic();last_direction=None;frozen=None
with (out/'PHASES.jsonl').open('x',encoding='utf-8') as record:
    for i,t in enumerate(z['phases']):
        assert time.monotonic()-started<300,'Finite offline325-pose plan bound'
        world=z['chest'][i]@model.attachment;seed=previous.copy();targets=palm_targets[i];dirs=direction_targets[i]
        left_blend=smooth(21,24,t);left_palm_weight=1-smooth(24,42,t);right_palm_weight=1-smooth(24,36,t)
        def residual(theta):
            f=model.fk(theta,False);cups={s:world@f['hand_'+s]@model.palms[s] for s in ('l','r')};r,l=cups['r'],cups['l'];parts=[]
            if t<=21:
                expected=r@relative
                parts.extend([50000*(l[:3,3]-expected[:3,3]),5000*(normalized(l)-normalized(expected)).ravel(),600*(r[:3,3]-targets[1,:3,3]),300*(normalized(r)-normalized(targets[1])).ravel()])
            else:
                expected=r@relative;left_goal=targets[0].copy();left_goal[:3,3]=expected[:3,3]*(1-left_blend)+targets[0,:3,3]*left_blend
                for j,s in enumerate(('l','r')):
                    pw=left_palm_weight if s=='l' else right_palm_weight;cup=cups[s];goal=left_goal if s=='l' else targets[1]
                    if pw>0:parts.extend([3000*pw*(cup[:3,3]-goal[:3,3]),300*pw*(normalized(cup)-normalized(goal)).ravel()])
                    if pw<1:
                        upper=world@f['upperarm_'+s];lower=world@f['lowerarm_'+s];hand=world@f['hand_'+s]
                        actual=np.stack([unit(lower[:3,3]-upper[:3,3]),unit(hand[:3,3]-lower[:3,3]),unit(lower[:3,0])])
                        parts.extend([300*(1-pw)*(actual[:2]-dirs[j,:2]).ravel(),60*(1-pw)*(actual[2]-dirs[j,2])])
            return np.r_[*parts,.1*(theta-seed)]
        if t>=132 and frozen is not None:theta=frozen.copy();cost=float(residual(theta)@residual(theta));reused=True
        else:
            theta,cost=fit(residual,seed,model.lo,model.hi,iterations=100);reused=False
            if t==132:frozen=theta.copy()
        assert np.all(theta>=model.lo) and np.all(theta<=model.hi) and np.all(np.isfinite(theta))
        cups=model.cups(theta,world);held=cups['r']@mace_mount
        if t<=24:weapon=held.copy();weapon_state='HELD_RIGHT'
        elif t<30:weapon=blend(held,z['mace'][i],float((t-24)/6));weapon_state='RELEASE_TRANSITION'
        else:weapon=z['mace'][i].copy();weapon_state='ORIGINAL_SOURCE_WORLD_DROP'
        expected=cups['r']@relative;closure=float(np.linalg.norm(cups['l'][:3,3]-expected[:3,3])*1000);closure_angle=angle(cups['l'],expected)
        if t<=21:assert closure<.05 and closure_angle<.05,('Beforeleftrelease realrelativegrasp closure failed',float(t),closure,closure_angle)
        f=model.fk(theta,False);direction_errors={}
        for j,s in enumerate(('l','r')):
            upper=world@f['upperarm_'+s];lower=world@f['lowerarm_'+s];hand=world@f['hand_'+s];actual=np.stack([unit(lower[:3,3]-upper[:3,3]),unit(hand[:3,3]-lower[:3,3]),unit(lower[:3,0])]);direction_errors[s]=np.degrees(np.arccos(np.clip(np.einsum('ij,ij->i',actual,dirs[j]),-1,1))).tolist()
        row=dict(source_phase=float(t),weighted_cost=cost,left_grasp_state='REQUIRED_HELD' if t<=21 else ('NOT_REQUIRED_RELEASE_TRANSITION' if t<24 else 'NOT_REQUIRED_RELEASED'),right_grasp_state='REQUIRED_HELD' if t<=24 else ('NOT_REQUIRED_RELEASE_TRANSITION' if t<30 else 'NOT_REQUIRED_RELEASED'),weapon_state=weapon_state,paired_relative_position_mm=closure,paired_relative_rotation_deg=closure_angle,full_palm_guide_error={s:dict(position_mm=float(np.linalg.norm(cups[s][:3,3]-targets[j,:3,3])*1000),rotation_deg=angle(cups[s],targets[j])) for j,s in enumerate(('l','r'))},upper_forearm_roll_direction_errors_deg=direction_errors,maximum_half_source_phase_control_step_deg=float(np.degrees(np.max(abs(theta-previous)))),held_final_arm_controls_reused=reused)
        rows.append(row);control_rows.append(theta);mace_rows.append(weapon);previous=theta
        record.write(json.dumps(row,allow_nan=False)+'\n');record.flush()
        if t%15==0:print('DEATH_COMPLETE_PLAN_PHASE',float(t),'elapsed_s',time.monotonic()-started,flush=True)
np.savez_compressed(out/'PLAN.npz',source_phases=z['phases'],controls=np.array(control_rows),desired_mace_world=np.array(mace_rows),original_mace_mount_in_right_cup=mace_mount,original_relative_grasp=relative)
result=dict(status='Complete325-pose current-arm numerical plan and original released world-mace path; native/clearance/visual acceptance pending',source_sha256='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9',current_original_source_sha256='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04',source_npz_sha256=sha(SAMPLES),recipe_sha256=sha(__file__),plan_npz=str(out/'PLAN.npz'),plan_npz_sha256=sha(out/'PLAN.npz'),phase_receipt=str(out/'PHASES.jsonl'),phase_receipt_sha256=sha(out/'PHASES.jsonl'),elapsed_s=time.monotonic()-started,actual_source_phase_count=len(rows),all_source_phase_interval=[0,162],fps=30,controls=model.controls,original_native_lo=model.lo.tolist(),original_native_hi=model.hi.tolist(),original_limits_fists_neutral_wrists_not_changed=True,
            full_accepted_body_policy='Same83mainrestparents/world; copy complete accepted main-body basis including source hips/shoulders/feet. Arms are a source-guided occupied-loadout adaptation, never exact old wrist fidelity.',
            split_release=dict(left_start_source_frame=21,left_complete_source_frame=24,left_reason='Sourceactual cup separation begins21 with3.89mm and exceeds5mm at22; old wrist-end release adapted by wholecurrentchain palm retreat, originalfists/neutralwrists retained',right_held_through_source_frame=24,weapon_original_world_blend_source_interval=[24,30],weapon_original_world_path_exact_from=30,physics19_not_used_as_visual_release_timestamp=True),
            source_segment_direction_policy='Both entire arm chains follow complete accepted upper/lower-arm directions and forearmroll; original neutral wrist maintained. Left old wrist-end gesture adapts to whole-chain retreat21..24; palm guidance yields to source limb directions24..42 left and24..36 right. Boundsneverloosened; old wristroll residual openlyrecorded.',
            max_held_paired_position_mm=max(r['paired_relative_position_mm'] for r in rows if r['source_phase']<=21),max_held_paired_rotation_deg=max(r['paired_relative_rotation_deg'] for r in rows if r['source_phase']<=21),maximum_half_source_phase_control_step_deg=max(r['maximum_half_source_phase_control_step_deg'] for r in rows),max_released_upper_forearm_direction_deg=max(e for r in rows if r['source_phase']>=42 for es in r['upper_forearm_roll_direction_errors_deg'].values() for e in es[:2]),max_released_forearm_roll_direction_deg=max(es[2] for r in rows if r['source_phase']>=42 for es in r['upper_forearm_roll_direction_errors_deg'].values()),
            final_source132_control_path_reused_to162=True,original_mace_world_exact_from30=bool(np.array_equal(np.array(mace_rows)[60:],z['mace'][60:])),limitations='NumericalFK fit only, every325source phase. Before-release actual haft enclosure is not proven by cup closure. Full current equipped geometry, floor/armor/helmet/cape/source wholebody/native controls/actualmaceparent and between-key contact must be checked before keys and after native save. No Blender, model/finger/rest/limit edits, nativeactor, source overwrite, cloth, retiming or production video. Original5.4s source preview differs from future2.1s28-phase native timing.')
(out/'PLAN.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('DEATH_COMPLETE_PLAN_DONE',json.dumps({k:result[k] for k in ('actual_source_phase_count','elapsed_s','max_held_paired_position_mm','max_held_paired_rotation_deg','maximum_half_source_phase_control_step_deg','max_released_upper_forearm_direction_deg','max_released_forearm_roll_direction_deg','original_mace_world_exact_from30','plan_npz_sha256')}),flush=True)
