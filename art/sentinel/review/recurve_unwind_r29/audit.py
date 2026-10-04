"""Actual equipped checks over saved-native integer and half-frame samples."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r29_package_audit',HERE/'package.py');pk=importlib.util.module_from_spec(sp);sp.loader.exec_module(pk);m=pk.m;c=m.c
v=m.old.geom.v
def main(quick=False):
    start_hash=c.shot.sha(m.CANDIDATE) if not quick else None
    if not quick:c.a.r18.CANDIDATE=m.CANDIDATE
    sen=m.setup();path=m.Path(sen)
    if not quick:sen.rig.animation_data.action=bpy.data.actions[m.ACTION]
    selected=v.c.regions(sen);allowed=v.seam_permissions(sen);records=[];soles={}
    arrow_data=c.bs.sg.model_data()['arrow'];radius=arrow_data['shaft_diameter_m']/2
    raw=[c.bs.SOL_ARROW@vert.co for vert in sen.arrow.data.vertices]
    wood={i for i,mat in enumerate(sen.arrow.data.materials) if mat.name=='recurve_bow_arrow_wood'}
    assert len(wood)==1,'Uncalibrated shaft material'
    shaft_ids=sorted({i for poly in sen.arrow.data.polygons if poly.material_index in wood for i in poly.vertices})
    assert len(shaft_ids)>=8 and max(raw[i].z for i in shaft_ids)-min(raw[i].z for i in shaft_ids)>.2,('shaft selection',shaft_ids)
    sen.apply(path.rows[0]['pose'])
    for obj in sen.body:
        if obj.type!='MESH' or not obj.vertex_groups:continue
        co,_,weights=m.old.fit.c.evaluated(sen,obj.name)
        for side in 'lr':
            ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_'+side,'ball_'+side))>.85]
            if ids:soles[(obj.name,side)]=[i for i in ids if co[i].z<min(co[j].z for j in ids)+.012]
    assert all(sum(len(ids) for (_,s),ids in soles.items() if s==side)>10 for side in 'lr')
    sample_times=sorted(set(path.times+[(a+b)/2 for a,b in zip(path.times,path.times[1:])])) if quick else [j/(m.FPS*2) for j in range(round(path.duration*m.FPS)*2+1)]
    for t in sample_times:
        f=path.sample(t) if quick else pk.native(sen,t)
        mechanical=m.old.show(sen,f);contact,_=v.check(sen,selected,allowed)
        pairs=sum(sum(x['surface_pairs'].values()) for x in contact.values());inside=sum(sum(x['contained_points'].values()) for x in contact.values())
        pose=f['pose'];grip=f['bow'].translation;right=(pose.m['hand_r']@sen.sock_r).translation
        props={name:sum(c.bs.crossings_away(obj,[o],[sen.H@grip,sen.H@right],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
        solemin={s:1. for s in 'lr'}
        for (name,s),ids in soles.items():
            co,_,_=m.old.fit.c.evaluated(sen,name);solemin[s]=min(solemin[s],min((sen.H@co[i]).z for i in ids))
        connection=max((pose.head(n)-(pose.m[pose.parent[n]]@pose.rel[n]).translation).length for n in ('spine_01','spine_02','spine_03','calf_l','calf_r','foot_l','foot_r','lowerarm_l','lowerarm_r','hand_l','hand_r'))
        arrow_metrics=None;arrow_crossings=0
        if f['arrow'] is not None:
            aim=f['arrow'].to_3x3().col[2].normalized();goal=f['bow']@sen.arrow_pass
            origin=f['arrow'].translation;hand=(pose.m['hand_r']@sen.sock_r).translation
            distance=lambda point:((point-origin)-aim*(point-origin).dot(aim)).length
            matrix=f['arrow'].to_3x3();orth=matrix.transposed()@matrix
            arrow_metrics={'palm_to_shaft_axis_m':distance(hand),'bow_pass_to_shaft_axis_m':distance(goal),
                           'palm_to_nock_m':(hand-origin).length,'aim_error_deg':math.degrees(aim.angle((goal-hand).normalized())),
                           'rigid_orthonormal_max_error':max(abs(orth[i][j]-(1 if i==j else 0)) for i in range(3) for j in range(3)),
                           'shaft_radius_max_m':max(distance(f['arrow']@raw[i]) for i in shaft_ids),
                           'shaft_selected_count':len(shaft_ids)}
            if f['source_phase']>=6.75:
                arrow_crossings=sum(c.bs.crossings_away(sen.arrow,[o],[sen.H@grip,sen.H@right],.12) for o in sen.body+sen.review_shield+[sen.quiver,sen.bow])
        records.append({'time_s':t,'source_phase':f['source_phase'],'arrow_alignment':arrow_metrics,'arrow_crossings':arrow_crossings,'arm_crossings':pairs,'contained':inside,'props_crossings':props,'sole_min_m':solemin,'connection_max_m':connection,
                        'feet':{s:list(pose.head('foot_'+s)) for s in 'lr'},'bow_mechanics':mechanical,'bow_quaternion':list(f['bow'].to_quaternion()),'bow_grip':list(grip),'nock':list(f['nock']),
                        'bone_quaternions':{n:list(pose.m[n].to_quaternion()) for n in ('pelvis','upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r')},'joints':v.joint_report(sen,pose)})
        if pairs or inside or sum(props.values()) or arrow_crossings:print('## R29 CONTACT',round(t,5),f['source_phase'],pairs,inside,props,'arrow',arrow_crossings,flush=True)
        elif len(records)%20==0:print('## R29 checked',len(records),'/',len(sample_times),flush=True)
    angular={n:[] for n in ['bow']+list(records[0]['bone_quaternions'])}
    for a,b in zip(records,records[1:]):
        dt=b['time_s']-a['time_s']
        for n in angular:
            qa=a['bow_quaternion'] if n=='bow' else a['bone_quaternions'][n];qb=b['bow_quaternion'] if n=='bow' else b['bone_quaternions'][n]
            angular[n].append(math.degrees(m.old.fit.angle(c.br.Quaternion(qa) if hasattr(c.br,'Quaternion') else __import__('mathutils').Quaternion(qa),__import__('mathutils').Quaternion(qb)))/dt)
    planted={s:max((Vector(r['feet'][s])-Vector(path.sample(path.times[5])['pose'].head('foot_'+s))).length for r in records if path.times[5]<=r['time_s']<=path.times[25]) for s in 'lr'}
    if not quick:assert c.shot.sha(m.CANDIDATE)==start_hash,'Candidate changed during audit'
    placement=[r['arrow_alignment'] for r in records if 6.75<=r['source_phase']<=21 and r['arrow_alignment']]
    assert placement,'No arrow-placement samples'
    report={'candidate_sha256':start_hash,'source_sha256':c.shot.sha(c.SOURCE),'sample_count':len(records),'sample_fps':120 if not quick else None,'duration_s':path.duration,'samples':records,
            'contacts_pass':all(r['arm_crossings']==0 and r['contained']==0 and sum(r['props_crossings'].values())==0 and r['arrow_crossings']==0 for r in records),
            'arm_crossings_total':sum(r['arm_crossings'] for r in records),'contained_total':sum(r['contained'] for r in records),'prop_crossings_total':sum(sum(r['props_crossings'].values()) for r in records),
            'arrow_crossings_total':sum(r['arrow_crossings'] for r in records),
            'sole_min_all_m':min(min(r['sole_min_m'].values()) for r in records),'connection_max_m':max(r['connection_max_m'] for r in records),'planted_ankle_max_drift_m':planted,
            'loaded_reverse_turn_max_rad':max(q['negative_turn_radians'] for r in records for q in r['bow_mechanics'].values() if q['opening_fraction']>.99),'string_length_max_error_m':max(abs(q['string_length_error_m']) for r in records for q in r['bow_mechanics'].values()),'limb_centreline_max_error_m':max(q['centreline_length_error_m'] for r in records for q in r['bow_mechanics'].values()),
            'max_angular_speed_deg_s':{n:max(vals) for n,vals in angular.items()},'max_halfstep_rotation_deg':{n:max(vals)/120 for n,vals in angular.items()} if not quick else {},
            'arrow_placement':{'samples':len(placement),'shaft_selected_count':len(shaft_ids),'palm_axis_max_m':max(r['palm_to_shaft_axis_m'] for r in placement),'bow_pass_axis_max_m':max(r['bow_pass_to_shaft_axis_m'] for r in placement),'aim_max_deg':max(r['aim_error_deg'] for r in placement),'rigid_error_max':max(r['rigid_orthonormal_max_error'] for r in placement)},
            'limitations':'Sampled evaluated equipped skin/contact/sole geometry with existing seam permissions and 12cm grip/nock exclusions; measured rigid arrow shaft and palm/bow-pass axes, not finger pressure or all arrow collisions. Half-frame temporal sampling, not swept continuous collision, force, material stiffness, balance, cloth strain or other shooting heights. Pending author visual review.'}
    m.write('quick_audit.json' if quick else 'audit.json',report)
    print('## R29 AUDIT',json.dumps({k:x for k,x in report.items() if k not in ('samples',)}),flush=True)
def clips():
    c.a.r18.CANDIDATE=m.CANDIDATE;sen=m.setup();sen.rig.animation_data.action=bpy.data.actions[m.ACTION];path=m.Path(sen)
    front=sen.H.to_3x3()@sen.chest_front(path.rows[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    # Every second native frame: actual 30fps full action, no held phase table.
    for j in sorted(set(list(range(0,round(path.duration*m.FPS)+1,2))+[round(path.duration*m.FPS)])):
        f=pk.native(sen,j/m.FPS)
        for name,angle in [('close',45),('front',zero),('left',zero+90),('right',zero-90),('rear',zero+180)]:m.render(sen,f,name,angle)
        m.render(sen,f,'game',45,True)
        if j%20==0:print('## R29 rendered frame',j,flush=True)
    m.write('review_inputs.json',{'candidate_sha256':c.shot.sha(m.CANDIDATE),'fps':30,'duration_s':path.duration,'views':['quarter','front','left','right','rear','production_atlas'],'phases':['ready','preparation','drive','contact','follow_through','recovery'],'source_inputs':c.shot.inputs(),'author_review':'pending','installed':False})
def proof():
    sen=m.setup();path=m.Path(sen);front=sen.H.to_3x3()@sen.chest_front(path.rows[20]['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for phase in (21,28,28.5,29,29.5,30):
        i=int(phase)-1;u=phase-int(phase);t=path.times[i]+u*(path.times[i+1]-path.times[i]);f=path.sample(t)
        for label,angle in [('proof_front',zero),('proof_left',zero+90),('proof_close',45)]:m.render(sen,f,label,angle)
        sen.tt.rotation_euler.z=0;bpy.context.view_layer.update()
        grip=sen.H@f['bow'].translation;right=sen.H@(f['pose'].m['hand_r']@sen.sock_r).translation
        for name,obj in [('bow',sen.bow),('string',sen.string)]:
            print('## PROOF',phase,name,{o.name:c.bs.crossings_away(obj,[o],[grip,right],.12) for o in sen.body+sen.review_shield+[sen.quiver]},flush=True)
def diagnose():
    c.a.r18.CANDIDATE=m.CANDIDATE;sen=m.setup();sen.rig.animation_data.action=bpy.data.actions[m.ACTION]
    selected=v.c.regions(sen);allowed=v.seam_permissions(sen)
    for t in (.408333333333,.416666666667,.483333333333,.491666666667):
        f=pk.native(sen,t);sen.apply(f['pose']);contact,_=v.check(sen,selected,allowed)
        print('## DIAGNOSE',t,contact,flush=True)
        for side in 'lr':
            p=f['pose'];axis=(p.head('hand_'+side)-p.head('upperarm_'+side)).normalized();hand=p.m['hand_'+side].copy()
            for degrees in (1,-1,2,-2,3,-3,4,-4,6,-6):
                trial=p.clone();trial.rotate('upperarm_'+side,__import__('mathutils').Quaternion(axis,math.radians(degrees)));trial.set('hand_'+side,Matrix.Translation(trial.head('hand_'+side))@hand.to_3x3().to_4x4());sen.apply(trial)
                cc,_=v.check(sen,selected,allowed);hits=sum(sum(r['surface_pairs'].values())+sum(r['contained_points'].values()) for r in cc.values())
                if hits==0:print('## CLEAR SWIVEL',t,side,degrees,flush=True);break
if __name__=='__main__':{'quick':lambda:main(True),'full':main,'clips':clips,'proof':proof,'diagnose':diagnose}[sys.argv[sys.argv.index('--')+1]]()
