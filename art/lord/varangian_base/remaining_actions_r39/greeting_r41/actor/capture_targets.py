"""Current source authority and complete donor targets; no actor save or fit."""
from pathlib import Path
import hashlib,json,sys,time
import numpy as np
import bpy
from mathutils import Quaternion,Matrix,Vector
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5];LEGACY=OWN.parents[1]/'greeting'
sys.path[:0]=[str(OWN),str(LEGACY)]
import source_bridge as bridge
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def finish(model,palm,donor,reference,rotation,left_base,left_axis,elbow_base,before,signature):
    spec=bridge.SPEC;out=Path(spec['out']);banks={};rq=Matrix(rotation).to_quaternion()
    for amplitude in (.8,.6,.4):
        rows=[]
        for i,observation in enumerate(donor):
            recovery=min(1.,max(0.,(282-i)/28));recovery=recovery*recovery*(3-2*recovery)
            goal=left_base[:3,3]+amplitude*recovery*(rotation@(observation['wrist']-reference['wrist']))
            elbow=elbow_base+amplitude*recovery*(rotation@(observation['elbow']-reference['elbow']))
            delta=rq@observation['forearm']@reference['forearm'].inverted()@rq.inverted()
            axis=np.asarray(Quaternion().slerp(delta,amplitude*recovery)@Vector(left_axis));axis/=np.linalg.norm(axis)
            rows.append(dict(frame=i,palm_goal=goal.tolist(),axis_goal=axis.tolist(),elbow_goal=elbow.tolist()))
        banks[str(amplitude)]=rows
    payload={'schema':'lord_r41_fresh_greeting_targets/1','source_sha256':spec['source_sha256'],'frame_range':[0,282],'fps':60,
        'donor_sha256':spec['donor_sha256'],'original_donor_range':[0,88],'source_duration_seconds':88/30,'review_duration_seconds':282/60,
        'model':{'params':model.params,'lo':model.lo.tolist(),'hi':model.hi.tolist(),'initial':model.initial.tolist(),
            'rest':{k:v.tolist() for k,v in model.rest.items()},'local':{k:v.tolist() for k,v in model.local.items()},'static':{k:v.tolist() for k,v in model.static.items()},'parents':model.parents,
            'native_initial_fk_max_error':model.calibration_error,'palm':{k:v.tolist() for k,v in palm.items()},
            'rotation_eulers':{name:list(model.rig.pose.bones[name].rotation_euler) for name in sorted({name for name,index in model.params})}},
        'banks':banks,'torso_head_amplitude':.7,'endpoint_recovery_last_frames':28,
        'source_pose_reference':{k:{'rotation':{n:list(q) for n,q in row['rot'].items()},'wrist':row['wrist'].tolist(),'elbow':row['elbow'].tolist(),'forearm':list(row['forearm'])} for k,row in [('first',donor[0]),('last',donor[-1])]},
        'scope':'Complete actual current source model and donor-led target banks only. Alternative amplitudes are proposals, not fitted/animated/approved motion.'}
    p=out/'FRESH_TARGETS.json';p.write_text(json.dumps(payload,indent=2)+'\n')
    after=signature()
    for category in ('meshes','materials','actions'):
        assert {name:after[category].get(name) for name in before[category]}==before[category],('Protected original changed during capture',category)
    assert set(after['meshes'])==set(before['meshes']) and set(after['materials'])==set(before['materials']) and set(after['actions'])==set(before['actions'])
    assert sha(spec['source'])==spec['source_sha256']
    for path,h in spec['sha256'].items():assert sha(path)==h,path
    report={'schema':'lord_r41_source_targets_capture/1','status':'COMPLETE_SOURCE_AND_283_TARGETS_ONLY','source':spec['source'],'source_sha256':spec['source_sha256'],
        'targets':str(p),'targets_sha256':sha(p),'source_proof_sha256':sha(out/'CURRENT_SOURCE_PROOF.json'),
        'provenance':str(out/'source_provenance/SOURCE_PROVENANCE.json'),'provenance_sha256':sha(out/'source_provenance/SOURCE_PROVENANCE.json'),
        'complete_target_frames':283,'amplitudes':[.8,.6,.4],'native_initial_fk_max_error':model.calibration_error,
        'original_model_materials_actions_data_exact':True,'native_saves':0,'native_solves':0,'new_action_curves':0,'rendered':False,
        'limits':'Original active action selection is temporarily detached in disposable memory. No actor, keyed checks, cape, preview or quality approval.'}
    (out/'CAPTURE_TARGETS.json').write_text(json.dumps(report,indent=2)+'\n');print('R41 source and actual target capture complete',flush=True)

def main():
    fp=Path(sys.argv[-1]);spec=json.loads(fp.read_text());entry=sha(fp)
    for path,h in spec['sha256'].items():assert sha(path)==h,path
    assert sha(bpy.data.filepath)==spec['source_sha256'];bridge.configure(spec)
    text=(LEGACY/'build_actor_v8.py').read_text()
    line_edits={'OWN=Path(__file__).resolve().parent':'OWN=Path(_actor_own)',
        'REPO=Path(':'REPO=Path(_repository)','SOURCE=Path(':'SOURCE=Path(_spec["source"])',
        'SOURCE_SHA=':'SOURCE_SHA=_spec["source_sha256"]','OUT=Path(sys.argv[':'OUT=Path(_spec["out"])'}
    lines=text.splitlines()
    for prefix,new in line_edits.items():
        ids=[i for i,line in enumerate(lines) if line.startswith(prefix)];assert len(ids)==1;lines[ids[0]]=new
    text='\n'.join(lines)+'\n'
    assert text.count("OWN/'ACTOR_V8_FREEZE.json'")==3
    text=text.replace("OWN/'ACTOR_V8_FREEZE.json'","Path(_freeze_path)")
    assert text.count("OWN/'DONOR_REVIEW.json'")==1;text=text.replace("OWN/'DONOR_REVIEW.json'","Path(_legacy)/'DONOR_REVIEW.json'")
    assert text.count('sys.path[:0]=[str(OWN),')==1;text=text.replace('sys.path[:0]=[str(OWN),','sys.path[:0]=[str(OWN),str(_legacy),')
    assert text.count('scene=bpy.context.scene;scene.frame_set(240)')==1;text=text.replace('scene=bpy.context.scene;scene.frame_set(240)','scene=bpy.context.scene;scene.frame_set(0)')
    old="    rest_action=bpy.data.actions['Varangian_Danish_Alert_Idle_R1'];ac.play(body,rest_action)\n    scene.frame_set(0);bpy.context.view_layer.update();put(body,digits);base=pose(body)"
    assert text.count(old)==1;text=text.replace(old,'    base=source_body;put(body,base)')
    old='    for track in body.animation_data.nla_tracks:track.mute=True';assert text.count(old)==1;text=text.replace(old,"    req(all(t.mute for t in body.animation_data.nla_tracks),'Current source body NLA unexpectedly active')")
    anchor='    keys_body={};keys_arms={};rows=[];previous=model.initial.copy();previous_quats={};temporal_failures=[];diagnostic_poses=[];source_fidelity_failures=[]'
    assert text.count(anchor)==1;text=text.replace(anchor,'    _finish(model,palm,donor_samples,reference,rotation,left_base,left_axis,elbow_base,before,signature)\n    return\n'+anchor)
    exec(compile(text,str(LEGACY/'build_actor_v8.py'),'exec'),dict(__file__=str(LEGACY/'build_actor_v8.py'),__name__='__main__',_spec=spec,_actor_own=str(OWN),_repository=str(REPO),_legacy=str(LEGACY),_freeze_path=str(fp),_finish=finish))
    assert sha(fp)==entry
if __name__=='__main__':main()
