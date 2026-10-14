"""Current R40 actor, original greeting mechanism, frozen smooth six-control path.

Exclusive root-owned headless job only. Historical writers and predicates remain
unchanged on disk; exact substitutions below bind fresh source authority.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import bpy
from mathutils import Matrix,Quaternion,Vector
OWN=Path(__file__).resolve().parent;REPO=OWN.parents[5];LEGACY=OWN.parents[1]/'greeting'
sys.path[:0]=[str(OWN),str(LEGACY)]
import source_bridge_v3 as bridge
from temporal_plan_numpy import load_compatible_plan
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
SPEC=None;FREEZE=None;PLAN_REPORT=None

def plan_controls(model,palm,donor,reference,rotation,left_base,left_axis,elbow_base):
    global PLAN_REPORT
    targets=[];axes=[];elbows=[];rotation_q=Matrix(rotation).to_quaternion()
    for index,observation in enumerate(donor):
        recovery=min(1.,max(0.,(282-index)/28));recovery=recovery*recovery*(3-2*recovery)
        targets.append(left_base[:3,3]+.8*recovery*(rotation@(observation['wrist']-reference['wrist'])))
        elbows.append(elbow_base+.8*recovery*(rotation@(observation['elbow']-reference['elbow'])))
        delta=rotation_q@observation['forearm']@reference['forearm'].inverted()@rotation_q.inverted()
        axis=np.asarray(Quaternion().slerp(delta,.8*recovery)@Vector(left_axis));axis/=np.linalg.norm(axis);axes.append(axis)
    bundle=SPEC['bundle'];values,PLAN_REPORT=load_compatible_plan(bundle['path'],bundle['sha256'],model,palm['l'],np.asarray(targets),np.asarray(axes),np.asarray(elbows))
    (Path(SPEC['out'])/'NUMERIC_PLAN_READBACK.json').write_text(json.dumps(PLAN_REPORT,indent=2)+'\n')
    return values

def assignments():
    result={}
    for rig in sorted((o for o in bpy.data.objects if o.type=='ARMATURE'),key=lambda o:o.name):
        data=rig.animation_data;action=data.action if data else None;slot=data.action_slot if action else None
        result[rig.name]=None if action is None else {'name':action.name,'slot':None if slot is None else slot.identifier}
    assert len(result)==4
    return result

def finish_actor(context):
    gk=context['gk'];signature=context['signature'];source_guard=context['source_guard'];check_clavicles=context['check_clavicles']
    out=Path(SPEC['out']);body=context['body'];arms=context['arms'];scene=bpy.context.scene
    assert not context['temporal_failures'] and not context['source_fidelity_failures'] and not context['half_quality'],'Greeting quality remains RED'
    capture=json.loads((out/'geometry/CAPTURE.json').read_text());assert capture['frames']==565 and capture['range']==[0,282] and capture['step']==.5 and capture['durable_actual_rows']==565
    critical_paths=sorted((out/'critical_checks').glob('phase_*.json'))
    assert [p.name for p in critical_paths]==['phase_'+str(i).zfill(3)+'.json' for i in range(565)]
    for i,p in enumerate(critical_paths):
        row=json.loads(p.read_text());assert row['frame']==i/2 and not row['violations'] and row['original_palm_threshold']==.90
    (out/'POINT_EXTRACTION_READBACK.json').write_text(json.dumps(dict(context['critical'].intersection_points.diagnostics,
        scope='Original normal outputs unchanged. Exact positive-segment fallback only after original1point; all physical grip gates unchanged.'),indent=2)+'\n')
    for suffix in ('json','npz'):
        assert {p.name for p in (out/'fit_checkpoints').glob('phase_*.'+suffix)}=={'phase_'+str(i).zfill(3)+'.'+suffix for i in range(283)}
    bridge.endpoints(gk,body,arms);scene.frame_set(0);bpy.context.view_layer.update()
    before_save=signature();active=assignments()
    assert active[body.name]['name']=='Lord_R41_Greeting_Body' and active[arms.name]['name']=='Lord_R41_Greeting_Arms'
    assert active[body.name]['slot'] and active[arms.name]['slot']
    assert set(before_save['actions'])==set(context['before']['actions'])|{'Lord_R41_Greeting_Body','Lord_R41_Greeting_Arms'}
    assert set(before_save['meshes'])==set(context['before']['meshes'])
    assert before_save['meshes']==context['before']['meshes'] and before_save['materials']==context['before']['materials']
    # Names and plain arrays survive reopening; no stale RNA is retained below.
    body_name,arms_name,raw_name=body.name,arms.name,context['rawarms'].name
    reset=context['reset'];profile=context['profile'];original_seals=context['original_seals'];seal=context['seals']
    candidate=Path(SPEC['candidate_scene']);candidate.parent.mkdir(parents=True,exist_ok=False)
    assert not candidate.exists()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True,relative_remap=False)
    candidate_sha=sha(candidate)
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    body=bpy.data.objects[body_name];arms=bpy.data.objects[arms_name];raw=bpy.data.objects[raw_name]
    after_save=signature();assert after_save==before_save,'Saved greeting signature differs'
    assert assignments()==active and (scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base)==(0,282,60,1.)
    assert all(seal(bpy.data.objects[name])==value for name,value in original_seals.items())
    source_guard(arms,raw,reset);check_clavicles(arms,profile);bridge.endpoints(gk,body,arms)
    readback={'status':'PASS actual saved reopening','candidate_sha256':candidate_sha,'complete_static_action_signature_exact':True,
        'active_actions':active,'clock':[0,282,60,1.],'current_paired_endpoints_exact':True,
        'original_constraints_fists_neutral_wrists_native_limits_preserved':True,
        'limits':'565 hard keyed observations precede save; exact saved action/static signatures and endpoint geometry are checked after reopening. No second565 capture is claimed.'}
    (out/'SAVED_READBACK.json').write_text(json.dumps(readback,indent=2)+'\n')
    assert sha(candidate)==candidate_sha and sha(SPEC['source'])==SPEC['source_sha256']
    for p,h in SPEC['sha256'].items():assert sha(p)==h,p
    required=[FREEZE,out/'geometry/CAPTURE.json',out/'ORIGINAL_STATIC_SIGNATURE.json',out/'KEYED_STATIC_SIGNATURE.json',out/'CURRENT_SOURCE_PROOF.json',
        out/'PAIRED_ENDPOINT_PROOF.json',out/'SAVED_READBACK.json',out/'source_provenance/SOURCE_PROVENANCE.json',out/'source_provenance/SOURCE_PROVENANCE.npz',
        out/'NUMERIC_PLAN_READBACK.json',out/'POINT_EXTRACTION_READBACK.json',Path(SPEC['bundle']['path']),Path(SPEC['material_proof']['path'])]+critical_paths
    authorities={str(p.resolve()):sha(p) for p in required}
    for bank in ('files','critical_files'):
        for name,row in capture[bank].items():
            p=out/'geometry'/name;assert sha(p)==row['sha256'];authorities[str(p.resolve())]=row['sha256']
    source_motion={'author':'Quaternius','library':'UAL1 Standard','clip':'Idle_Talking_Loop','license':'CC0','donor_sha256':SPEC['donor_sha256'],
        'donor_range':[0,88],'donor_fps':30,'review_range':[0,282],'review_fps':60,'body_spine_head_amplitude':.7,'left_gesture_amplitude':.8,
        'recovery_last_frames':28,'adaptation':'Original complete donor-led body path; bounded coupled31-coefficient six-control temporal fit within5mm original palm targets. Current carry endpoints exact.',
        'native_tables':'Original48poses/five playback orders remain separate and require rendered/native timing review; this is4.7s review motion.'}
    report={'schema':'lord_r41_greeting_actor/1','status':'COMPLETE_CURRENT_GREETING_CAPELESS_SAVED; CLOTH_MEDIA_AUTHOR_PENDING',
        'native_freeze':{'path':str(FREEZE.resolve()),'sha256':sha(FREEZE)},'source':{'path':SPEC['source'],'sha256':SPEC['source_sha256']},
        'candidate':{'path':str(candidate),'sha256':candidate_sha},'clock':{'frame_start':0,'frame_end':282,'fps':60,'fps_base':1},
        'action':{'action_id':'greeting_r41','actor_scene':str(candidate),'actor_sha256':candidate_sha,'frame_start':0,'frame_end':282,'fps':60,'loop':False,'source_motion_provenance':source_motion},
        'active_actions':active,'authorities':authorities,
        'preservation':dict.fromkeys(('original_meshes_uv_weights','original_materials','original_action_data','rig_rest_constraints_bindings','original_fists','neutral_wrists_and_native_limits','approved_paired_carry_endpoints'),True),
        'checks':{'actual_keyed_half_samples':565,'range':[0,282],'step':.5,'source_fidelity_failures':0,'dense_temporal_failures':0,'keyed_temporal_failures':0,'critical_violations':0,'saved_reopen':True},
        'limitations':'Capeless sampled greeting only. Cloak solve, complete multiview visual review, author approval and native/game timing remain open. Actual sampled critical surface gates are not continuous/coplanar/closed-volume clearance proof.'}
    (out/'ACTOR.json').write_text(json.dumps(report,indent=2)+'\n');print('R41 current greeting saved and reopened',candidate,candidate_sha,flush=True)

def adapted_source():
    text=(LEGACY/'build_actor_v8.py').read_text();lines=text.splitlines()
    for prefix,new in {'OWN=Path(__file__).resolve().parent':'OWN=Path(_actor_own)','REPO=Path(':'REPO=Path(_repository)',
        'SOURCE=Path(':'SOURCE=Path(_spec["source"])','SOURCE_SHA=':'SOURCE_SHA=_spec["source_sha256"]','OUT=Path(sys.argv[':'OUT=Path(_spec["out"])'}.items():
        found=[i for i,line in enumerate(lines) if line.startswith(prefix)];assert len(found)==1;lines[found[0]]=new
    text='\n'.join(lines)+'\n'
    def replace(old,new,count=1):
        nonlocal text
        assert text.count(old)==count,old;text=text.replace(old,new)
    replace("OWN/'ACTOR_V8_FREEZE.json'","Path(_freeze_path)",3)
    for name in ('DONOR_REVIEW.json','NATIVE_TIMING.json'):replace("OWN/'"+name+"'","Path(_legacy)/'"+name+"'")
    replace('sys.path[:0]=[str(OWN),','sys.path[:0]=[str(OWN),str(_legacy),')
    replace('scene=bpy.context.scene;scene.frame_set(240)','scene=bpy.context.scene;scene.frame_set(0)')
    replace('    from greeting_critical_v8 import GreetingCritical\n','')
    replace('    original_contact_source=original_source_metadata(gk)','    original_contact_source=original_source_metadata(gk)\n    from greeting_critical_v8 import GreetingCritical')
    replace("    rest_action=bpy.data.actions['Varangian_Danish_Alert_Idle_R1'];ac.play(body,rest_action)\n    scene.frame_set(0);bpy.context.view_layer.update();put(body,digits);base=pose(body)",'    base=source_body;put(body,base)')
    replace('    for track in body.animation_data.nla_tracks:track.mute=True',"    req(all(t.mute for t in body.animation_data.nla_tracks),'Current source body NLA unexpectedly active')")
    anchor='    keys_body={};keys_arms={};rows=[];previous=model.initial.copy();previous_quats={};temporal_failures=[];diagnostic_poses=[];source_fidelity_failures=[]'
    replace(anchor,'    proposed=_plan(model,palm,donor_samples,reference,rotation,left_base,left_axis,elbow_base)\n'+anchor)
    replace('        if index in (0,282):value=model.initial.copy();cost=float(residual(value)@residual(value))\n        else:value,cost=fit(residual,previous,model.lo,model.hi)',
            '        value=proposed[index].copy();cost=float(residual(value)@residual(value))')
    replace("'Lord_R39_UNACCEPTED_Greeting_Body'","'Lord_R41_Greeting_Body'")
    replace("'Lord_R39_UNACCEPTED_Greeting_Arms'","'Lord_R41_Greeting_Arms'")
    replace("    capture_report=capture(OUT/'geometry'", "    req(not temporal_failures and not source_fidelity_failures,'Dense greeting quality refused before expensive keyed capture')\n    capture_report=capture(OUT/'geometry'")
    begin=text.index("    scene_path=Path('D:/CodexArtBackups/");end=text.index("\nif __name__=='__main__':",begin)
    text=text[:begin]+'    _finish_actor(dict(globals(),**locals()))\n'+text[end:]
    return text

def main():
    global SPEC,FREEZE
    FREEZE=Path(sys.argv[-1]);entry=sha(FREEZE);SPEC=json.loads(FREEZE.read_text())
    for p,h in SPEC['sha256'].items():assert sha(p)==h,p
    assert sha(bpy.data.filepath)==SPEC['source_sha256'];bridge.configure(SPEC)
    text=adapted_source()
    exec(compile(text,str(OWN/'build_actor_v3.py'),'exec'),dict(__file__=str(OWN/'build_actor_v3.py'),__name__='__main__',
        _spec=SPEC,_actor_own=str(OWN),_repository=str(REPO),_legacy=str(LEGACY),_freeze_path=str(FREEZE),_plan=plan_controls,_finish_actor=finish_actor))
    assert sha(FREEZE)==entry
if __name__=='__main__':main()
