"""Fresh native preservation, complete equipped contacts, and fixed view loops."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r33_alert_review',HERE/'r38.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
pk=a.pk;m=a.m;c=a.c;v=a.v

def quiver_contacts(sen,sel):
    co,tr,_=v.c.evaluated(sen,sen.quiver.name);assert co and tr
    quiver=BVHTree.FromPolygons(co,tr,all_triangles=True);result={}
    for side in 'lr':
        points=[];faces=[]
        for name in v.c.ARM_OBJECTS:
            co,tr,_=v.c.evaluated(sen,name);offset=len(points);points.extend(co)
            faces.extend(tuple(offset+i for i in tr[j]) for j in sel[name]['sides'][side]['triangles'])
        assert len(faces)>100
        result[side]=len(BVHTree.FromPolygons(points,faces,all_triangles=True).overlap(quiver))
    return result

def audit():
    sen=a.setup(True);sen.rig.animation_data.action=bpy.data.actions[a.ACTION]
    selected=v.c.regions(sen);allowed=v.seam_permissions(sen);soles={};records=[]
    first=a.native(sen,0);first_basis=first['pose'].basis();sen.apply(first['pose']);first_feet={side:first['pose'].head('foot_'+side) for side in 'lr'}
    for obj in sen.body:
        if obj.type!='MESH' or not obj.vertex_groups:continue
        co,_,weights=v.c.evaluated(sen,obj.name)
        for side in 'lr':
            ids=[i for i,w in enumerate(weights) if sum(q for n,q in w.items() if n in ('foot_'+side,'ball_'+side))>.85]
            if ids:soles[(obj.name,side)]=[i for i in ids if co[i].z<min(co[j].z for j in ids)+.012]
    assert all(sum(len(ids) for (_,s),ids in soles.items() if s==side)>10 for side in 'lr')
    for j in range(241):
        t=j/30;f=a.native(sen,t);sen.tt.rotation_euler.z=0;mechanical=m.old.show(sen,f)
        contacts,volumes=v.check(sen,selected,allowed)
        pairs=sum(sum(r['surface_pairs'].values()) for r in contacts.values());inside=sum(sum(r['contained_points'].values()) for r in contacts.values())
        grip=sen.H@f['bow'].translation
        props={name:sum(c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
        quiver=quiver_contacts(sen,selected)
        solemin={s:1. for s in 'lr'}
        for (name,s),ids in soles.items():
            co,_,_=v.c.evaluated(sen,name);solemin[s]=min(solemin[s],min((sen.H@co[i]).z for i in ids))
        basis=f['pose'].basis();finger=max(max(abs(basis[n][i][k]-first_basis[n][i][k]) for i in range(4) for k in range(4)) for n in sen.digits)
        low=min((sen.bow.matrix_world@vert.co).z for vert in sen.bow.data.vertices)
        palm=a.palm(f['pose']);inward=sen.chest_rot(f['pose'])@a.Vector((1,0,0));palm_inward=palm.dot(inward.normalized());palm_up=(sen.H.to_3x3()@palm).normalized().z
        records.append({'time_s':t,'left_wrist_deg':c.br.wrist_bend(f['pose'],'l',sen.grip['l']['straight']),'left_signed_elbow_deg':a.left_signed(f['pose']),'left_elbow_drop_m':(sen.H@f['pose'].head('upperarm_l')).z-(sen.H@f['pose'].head('lowerarm_l')).z,'ankle_width_m':abs(f['pose'].head('foot_l').x-f['pose'].head('foot_r').x),'stagger_m':abs(f['pose'].head('foot_l').y-f['pose'].head('foot_r').y),'knee_deg':{side:a.knee(f['pose'],side) for side in 'lr'},'foot_drift_m':max((f['pose'].head('foot_'+side)-first_feet[side]).length for side in 'lr'),'arm_pairs':pairs,'contained':inside,'contact_regions':contacts,'quiver_arm_pairs':quiver,'prop_pairs':props,'bow_lowest_m':low,'sole_min_m':solemin,'finger_local_error':finger,'bow_mechanics':mechanical,'joint_report':v.joint_report(sen,f['pose']),'right_signed_elbow_deg':a.signed_bend(f['pose']),'palm_inward_dot':palm_inward,'palm_world_up_dot':palm_up})
        if pairs or inside or sum(props.values()) or sum(quiver.values()):print('## R38 CONTACT',t,pairs,inside,props,quiver,flush=True)
        elif j%20==0:print('## R38 contacts',j+1,'/ 241',flush=True)
    last=a.native(sen,8)
    loop=max(abs(first['pose'].m[n][i][k]-last['pose'].m[n][i][k]) for n in first['pose'].m for i in range(4) for k in range(4))
    passed=all(r['left_wrist_deg']<30.001 and 15<r['left_signed_elbow_deg']<100 and r['arm_pairs']==0 and r['contained']==0 and sum(r['prop_pairs'].values())==0 and sum(r['quiver_arm_pairs'].values())==0 and r['bow_lowest_m']>0 and 20<r['right_signed_elbow_deg']<45 and r['palm_inward_dot']>.9 and r['palm_world_up_dot']<.15 and r['ankle_width_m']>.35 and .08<r['stagger_m']<.18 and all(5<v<25 for v in r['knee_deg'].values()) and r['foot_drift_m']<2e-5 and min(r['sole_min_m'].values())>=0 for r in records)
    a.write('audit.json',{'candidate_sha256':c.shot.sha(a.CANDIDATE),'samples':len(records),'fps':30,'records':records,'contacts_pass':passed,'loop_matrix_error':loop,'sole_vertices':{str(k):len(val) for k,val in soles.items()},'volumes':volumes,'limitations':'Actual dressed mesh surfaces and capped-volume containment at every native 30Hz frame across the entire eight-second loop; both arms against quiver separately; bow/string contacts exclude 12cm grip region. Nonempty actual boot sole selections, ankle width/stagger, knee flexion and foot drift; original local fingers. Not continuous collision, clinical anatomy, balance, cloth simulation, all straps or game timing.'})
    print('## R38 contact summary',passed,loop,flush=True)

def fresh():
    receipt=json.loads((HERE/'preservation.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(a.CANDIDATE))
    assert pk.protected_snapshot()==receipt['baseline'] and pk.p.materials()==receipt['materials'] and pk.old.mounts()==receipt['mounts']
    assert {act.name:pk.old.action_hash(act) for act in bpy.data.actions if act.name!=a.ACTION}==receipt['original_actions']
    rig=bpy.data.objects[c.br.RIG];rig.animation_data.action=bpy.data.actions[a.ACTION]
    maximum=0.;steps=[];first=None;previous=None;last=None;fixed_error=0.;base=None
    fixed=[n for n in rig.pose.bones.keys() if n not in ('spine_01','spine_02','spine_03','neck_01','Head')]
    for j,basis in enumerate(json.loads((HERE/'intended.json').read_text())['basis']):
        bpy.context.scene.frame_set(j+1);bpy.context.view_layer.update();wanted=c.br.Pose(rig).fk({n:Matrix(mat) for n,mat in basis.items()})
        maximum=max(maximum,max(abs(rig.pose.bones[n].matrix[i][k]-mat[i][k]) for n,mat in wanted.m.items() for i in range(4) for k in range(4)))
        current={n:rig.pose.bones[n].matrix.copy() for n in wanted.m}
        local={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        if first is None:first=current;base=local
        # World-matrix decomposition can switch q/-q at 180 degrees. They
        # describe the same rotation; measure the shortest rotation angle.
        if previous is not None:
            angles=[math.degrees(previous[n].to_quaternion().rotation_difference(mat.to_quaternion()).angle) for n,mat in current.items()]
            steps.append(max(min(angle,360-angle) for angle in angles))
        fixed_error=max(fixed_error,max(abs(local[n][i][k]-base[n][i][k]) for n in fixed for i in range(4) for k in range(4)))
        previous=current;last=current
    assert maximum<2e-5 and fixed_error<2e-5
    h=c.shot.sha(a.CANDIDATE)
    a.write('saved_scene_audit.json',{'candidate_sha256':h,'fresh_reopen':True,'protected_geometry_materials_weights_uvs_rest_mounts_and_old_actions_preserved':True,'source_action_count':len(receipt['original_actions']),'native_matrix_max_error':maximum,'samples':241})
    a.write('continuity.json',{'candidate_sha256':h,'samples':241,'fps':30,'largest_native_step_deg':max(steps),'loop_endpoint_matrix_error':max(abs(first[n][i][k]-last[n][i][k]) for n in first for i in range(4) for k in range(4)),'protected_local_channels_error':fixed_error,'limitations':'All saved native frames, original non-torso/head local channels fixed within this new action. Upright alert entry intentionally differs from ready-to-attack entry. Linear quaternion-component interpolation; not physical inertia or clinical ROM.'})

def clips():
    sen=a.setup(True);sen.rig.animation_data.action=bpy.data.actions[a.ACTION]
    first=a.native(sen,0);front=sen.H.to_3x3()@sen.chest_front(first['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x));root=m.prior.prior.source;root.OUT=a.OUT
    for j in range(0,241,2):
        f=a.native(sen,j/30)
        for label,angle in [('front',zero),('left',zero+90),('right',zero-90),('rear',zero+180),('close',45)]:root.render(sen,f,label,angle)
        root.render(sen,f,'game',45,True)
        if j%20==0:print('## R38 rendered',j,'/ 240',flush=True)
    inputs=c.shot.inputs()
    for path in [a.SOURCE,a.CANDIDATE,HERE/'r38.py',HERE/'review.py',HERE.parent/'alert_r33/alert.py',HERE.parent/'alert_arm_r34/r34.py',HERE.parent/'alert_elbow_r35/r35.py',HERE.parent/'alert_stance_r36/r36.py',HERE.parent/'alert_low_bow_r37/r37.py',a.prev.SOURCE,HERE.parent/'alert_stance_r36/alert_base.json',HERE/'scan_reference.json',HERE/'alert_base.json',HERE.parent/'idle_r32/donor.json',HERE.parent/'recurve_unwind_r29/bow.py',a.ROOT/'art/shared_humanoid/assets/UAL2_Standard.glb']:
        inputs[path.relative_to(a.ROOT).as_posix() if path.is_relative_to(a.ROOT) else path.as_posix()]=c.shot.sha(path)
    a.write('review_inputs.json',{'candidate_sha256':c.shot.sha(a.CANDIDATE),'source_inputs':inputs,'fps':15,'duration_s':8,'views':['front','left','right','rear','quarter','game'],'author_review':'pending','installed':False})

def coarse():
    sen=a.setup();selected=v.c.regions(sen);allowed=v.seam_permissions(sen);rows=[]
    for j in range(13):
        f=a.sample(sen,j*8/12);m.old.show(sen,f);hits,contacts=a.totals(sen,selected,allowed)
        quiver={s:a.quiver_contacts(sen,selected,s) for s in 'lr'}
        rows.append({'time_s':f['time_s'],'body_hits':hits,'arm_quiver_pairs':quiver});print('## R38 coarse',rows[-1],flush=True)
    a.write('coarse_recipe_audit.json',{'base_sha256':c.shot.sha(HERE/'alert_base.json'),'records':rows,'pass':all(r['body_hits']==0 and not sum(r['arm_quiver_pairs'].values()) for r in rows),'scope':'Pre-bake recipe probes only, not final native clearance evidence.'})

def scope():
    bpy.ops.wm.open_mainfile(filepath=str(a.CANDIDATE));rig=bpy.data.objects[c.br.RIG]
    maxima={'protected_local_matrix_error':0.,'protected_world_matrix_error':0.,'finger_local_error':0.,'right_chain_local_error':0.,'hand_orientation_error_deg':0.,'bow_orientation_error_deg':0.}
    allowed={'upperarm_l','lowerarm_l','hand_l'};excluded=set(c.br.Pose(rig).subtree('upperarm_l'));drop=[];side=[];source_left=[];candidate_left=[]
    mount=Matrix(json.loads((HERE.parent/'alert_stance_r36/alert_base.json').read_text())['bow_mount'])
    for j in range(241):
        states=[]
        for action in ('Sentinel_Alert_Idle_R37','Sentinel_Alert_Idle_R36',a.ACTION):
            rig.animation_data.action=bpy.data.actions[action];bpy.context.scene.frame_set(j+1);bpy.context.view_layer.update()
            states.append(({b.name:b.matrix_basis.copy() for b in rig.pose.bones},{b.name:b.matrix.copy() for b in rig.pose.bones}))
        (loc0,world0),(ref_loc,ref),(loc1,world1)=states
        for worlds,values in ((ref,source_left),(world1,candidate_left)):
            measured=c.br.Pose(rig);measured.m=worlds;values.append(a.left_signed(measured))
        for n in loc0:
            diff=max(abs(loc0[n][i][k]-loc1[n][i][k]) for i in range(4) for k in range(4))
            if n not in allowed:maxima['protected_local_matrix_error']=max(maxima['protected_local_matrix_error'],diff)
            if any(key in n for key in ('thumb','index','middle','ring','pinky')):maxima['finger_local_error']=max(maxima['finger_local_error'],diff)
            if n in ('upperarm_r','lowerarm_r','hand_r'):maxima['right_chain_local_error']=max(maxima['right_chain_local_error'],diff)
            if n not in excluded:maxima['protected_world_matrix_error']=max(maxima['protected_world_matrix_error'],max(abs(world0[n][i][k]-world1[n][i][k]) for i in range(4) for k in range(4)))
        for key,left,right in (('hand_orientation_error_deg',ref['hand_l'],world1['hand_l']),('bow_orientation_error_deg',ref['hand_l']@mount,world1['hand_l']@mount)):
            angle=math.degrees(left.to_quaternion().rotation_difference(right.to_quaternion()).angle);maxima[key]=max(maxima[key],min(angle,360-angle))
        drop.append((ref['hand_l'].translation-world1['hand_l'].translation).z)
        side.append(world1['hand_l'].translation.y-ref['hand_l'].translation.y)
    assert all(value<2e-5 for key,value in maxima.items() if 'error_deg' not in key),maxima
    assert maxima['hand_orientation_error_deg']<.01 and maxima['bow_orientation_error_deg']<.01,maxima
    assert min(drop)>.07 and min(side)>.10 and all(x*y>0 for x,y in zip(source_left,candidate_left))
    maxima.update(hand_lower_min_m=min(drop),hand_lower_max_m=max(drop),hand_back_toward_side_min_m=min(side),source_left_signed_min_deg=min(source_left),source_left_signed_max_deg=max(source_left),candidate_left_signed_min_deg=min(candidate_left),candidate_left_signed_max_deg=max(candidate_left))
    a.write('scope_audit.json',{'candidate_sha256':c.shot.sha(a.CANDIDATE),'source_sha256':c.shot.sha(a.SOURCE),'orientation_reference_sha256':c.shot.sha(a.prev.SOURCE),'samples':241,'values':maxima,'pass':True,'limitations':'All 241 native frames: R37 source protects every channel outside left upper/lower arm and hand; original fingers and accepted right chain unchanged. R36 independently protects actual hand and fixed-mount bow rotation, not local wrist channels. Hand lowered and brought back toward hip; natural hinge sign retained. Numerical checks require visual full-chain QA.'})

if __name__=='__main__':{'fresh':fresh,'audit':audit,'clips':clips,'coarse':coarse,'scope':scope}[sys.argv[sys.argv.index('--')+1]]()
