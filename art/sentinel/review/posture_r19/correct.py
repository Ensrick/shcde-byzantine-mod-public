"""Sentinel level-shot posture correction. Immutable geometry; full-arm solves."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
OUT=HERE/'out';OUT.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('r19_inspect',HERE/'inspect.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
r18=base.r18;shot=r18.shot;bs=shot.bs;br=bs.br
import look2_shot as look
ARM_OBJECTS=('Male_Peasant_Arms','Male_Peasant_Body','Byzantine_Padded_Sleeve_L','Byzantine_Padded_Sleeve_R')
CORE=('Male_Peasant_Body','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R')
SEAM=.085 # proximal sewn shoulder region, calibrated and reported from neutral evaluated mesh

def setup():
    r18.r17.HERE=HERE
    sen=r18.setup(True)
    # Current rig has a baked shield wrist in its left rest chain. The shared
    # B3 mirrored-right quaternion is not a straight-wrist reference for it.
    p=sen.pose0;wr=p.head('hand_l');el=p.head('lowerarm_l')
    mcp=sum((p.head(n+'_01_l') for n in ('index','middle','ring','pinky')),Vector())/4
    world=(mcp-wr).rotation_difference((wr-el).normalized())
    rest=p.m['hand_l'].to_quaternion()
    calibrated=rest.inverted()@world@rest
    sen.grip['l']['straight']=calibrated
    return sen

def json_write(name,data):
    (HERE/name).write_text(json.dumps(shot.plain(data),indent=2)+'\n')

def evaluated(sen,name):
    obj=bpy.data.objects[name];ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    me.calc_loop_triangles();M=sen.rig.matrix_world.inverted()@ev.matrix_world
    co=[M@v.co for v in me.vertices]
    groups={g.index:g.name for g in obj.vertex_groups}
    deform={b.name for b in sen.rig.data.bones if b.use_deform}
    weights=[]
    for v in me.vertices:
        row={groups[g.group]:g.weight for g in v.groups if g.weight>1e-6 and groups[g.group] in deform}
        total=sum(row.values());weights.append({n:w/total for n,w in row.items()} if total else {})
    tr=[tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return co,tr,weights

def regions(sen):
    sen.apply(sen.pose0);result={}
    for name in ARM_OBJECTS:
        co,tr,w=evaluated(sen,name);entry={'sides':{},'evaluated_vertices':len(co),'evaluated_triangles':len(tr)}
        for side in 'lr':
            chain=set(sen.pose0.subtree('upperarm_'+side))
            ids={i for i,row in enumerate(w) if sum(v for n,v in row.items() if n in chain)>.5}
            seam={i for i in ids if (co[i]-sen.pose0.head('upperarm_'+side)).length<SEAM}
            kept=ids-seam
            faces=[i for i,t in enumerate(tr) if all(v in kept for v in t)]
            entry['sides'][side]={'ids':sorted(kept),'triangles':faces,'proximal_seam_ids':sorted(seam)}
        result[name]=entry
    assert all(sum(len(e['sides'][s]['triangles']) for e in result.values())>100 for s in 'lr')
    return result

def core_trees(sen):
    result={}
    for name in CORE:
        co,tr,w=evaluated(sen,name)
        if name!='Byzantine_Quilted_Cuirass':
            chains=set(sen.pose0.subtree('upperarm_l')+sen.pose0.subtree('upperarm_r'))
            if name=='Male_Peasant_Body':chains.update(('clavicle_l','clavicle_r'))
            ids={i for i,row in enumerate(w) if sum(v for n,v in row.items() if n in chains)<.15}
            tr=[t for t in tr if all(i in ids for i in t)]
        if not tr and name.startswith('Hoplite_Shoulder'):continue
        assert len(tr)>0,name
        result[name]=(BVHTree.FromPolygons(co,tr,all_triangles=True),co,tr)
    return result

def contacts(sen,selection):
    cores=core_trees(sen);result={}
    for side in 'lr':
        points=[];tris=[];names=[]
        for name in ARM_OBJECTS:
            co,tr,w=evaluated(sen,name);reg=selection[name]['sides'][side]
            offset=len(points);points.extend(co)
            tris.extend(tuple(offset+i for i in tr[t]) for t in reg['triangles'])
            names.extend([name]*len(reg['triangles']))
        tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
        used=set(i for t in tris for i in t)
        by={};inside={}
        for name,(core,co,ct) in cores.items():
            pairs=tree.overlap(core)
            # Crossings use full triangles; containment uses three independent rays.
            contained=[]
            if name=='Male_Peasant_Body':
                # Neutral chest volume is an open skin subset. Signed nearest
                # penetration supplements crossings; do not claim a watertight ray test.
                for i in used:
                    hit=core.find_nearest(points[i],.15)
                    if hit[0] and (points[i]-hit[0]).dot(hit[1])<-.002 and hit[3]>.002:
                        contained.append(i)
            else:
                for i in used:
                    hit=core.find_nearest(points[i],.10)
                    if hit[0] and (points[i]-hit[0]).dot(hit[1])<-.002 and hit[3]>.002:
                        contained.append(i)
            by[name]={'triangle_pairs':len(pairs),'by_arm_surface':{n:sum(names[a]==n for a,b in pairs) for n in ARM_OBJECTS},
                      'signed_interior_points':len(contained)}
        result[side]=by
    return result

def fast_points(sen,pose,side):
    sk=look.skin(sen.rig,pose,side)
    keep=np.linalg.norm(sk['rest']-np.array(sen.pose0.head('upperarm_'+side)),axis=1)>SEAM
    return sk,keep

def hull_planes(trees):
    # Conservative search envelope only. Final proof uses evaluated triangles.
    co=trees['Byzantine_Quilted_Cuirass'][1]
    bm=bmesh.new();verts=[bm.verts.new(v) for v in co]
    bmesh.ops.convex_hull(bm,input=verts,use_existing_faces=False);bm.normal_update()
    center=sum(co,Vector())/len(co);planes=[]
    for face in bm.faces:
        n=face.normal.copy();p=face.verts[0].co
        if (p-center).dot(n)<0:n=-n
        planes.append([*n,n.dot(p)])
    bm.free();return np.array(planes)

def fast_cost(sk,keep,pose,planes):
    T=np.array([np.array(pose.m[b]) for b in sk['bones']])@sk['rest_inv']
    pts=np.einsum('vb,bij,vj->vi',sk['w'],T,np.c_[sk['rest'],np.ones(len(sk['rest']))])[:,:3][keep]
    distance=(pts@planes[:,:3].T-planes[:,3]).max(axis=1)
    return float(np.maximum(0,.012-distance).sum()*20000)

def natural_arm(sen,body,side,point,swivel,roll):
    wrist=point.copy();pc=None
    sock=sen.sock_r if side=='r' else sen.sock_l
    for _ in range(30):
        pc=body.clone()
        # Body can contain an earlier arm solve. Reusing its lower-arm roll
        # would accumulate twist when aim() turns the inherited frame.
        for n in ('upperarm_'+side,'lowerarm_'+side,'hand_'+side):
            pc.set(n,pc.m[pc.parent[n]]@pc.rel[n])
        r=sen.arm(pc,side,Matrix.Translation(wrist)@sen.pose0.m['hand_'+side].to_3x3().to_4x4(),swivel)
        pc.rotate('lowerarm_'+side,Quaternion(pc.axis('lowerarm_'+side,1),math.radians(roll)))
        hand=pc.m['lowerarm_'+side]@pc.rel['hand_'+side]@sen.grip[side]['straight'].to_matrix().to_4x4()
        pc.set('hand_'+side,hand)
        error=point-(hand@sock).translation
        wrist+=error*.6
        if error.length<.0001:break
    r['wrist_deg']=br.wrist_bend(pc,side,sen.grip[side]['straight'])
    r['socket_error_mm']=((pc.m['hand_'+side]@sock).translation-point).length*1000
    return pc,r

def full_bow(sen,pose,prm,cant):
    axes=bs.bow_axes(bs.TARGET,cant);inv=sen.bow_in_hand(prm['roll']).inverted()
    a=sen.anchor(pose)+sen.chest_front(pose)*.065+Vector((0,0,.050))
    v=a-axes.col[2]*bs.ARROW_PASS+axes@inv.translation-pose.head('upperarm_l')
    b=v.dot(bs.TARGET);reach=.475
    length=-b+math.sqrt(max(0,b*b-(v.length_squared-reach*reach)))
    return Matrix.Translation(a+bs.TARGET*length-axes.col[2]*bs.ARROW_PASS)@axes.to_4x4(),length

def pose_cost(sen,pc,side,sk,keep,planes,ob,previous):
    cost=fast_cost(sk,keep,pc,planes)
    # Only points near the actual head need its independent surface cost.
    fist=(pc.m['hand_'+side]@(sen.sock_r if side=='r' else sen.sock_l)).translation
    if side=='r' or (fist-pc.head('Head')).length<.35:
        cost+=look.skin_cost(sk,look.posed_skin(sk,pc),ob)*.2
    if side in previous:
        old=previous[side]
        cost+=(pc.head('lowerarm_'+side)-old['elbow']).length*100
        angle=pc.m['upperarm_'+side].to_quaternion().rotation_difference(old['q']).angle
        cost+=min(angle,2*math.pi-angle)*20
    return cost

def actual_head_gear(sen,pose,side,selection):
    sen.apply(pose);co=[];tr=[]
    for n in ARM_OBJECTS:
        p,t=look._mesh(bpy.data.objects[n],sen.rig.matrix_world.inverted())
        offset=len(co);co.extend(p.tolist())
        tr.extend(tuple(offset+int(i) for i in t[j]) for j in selection[n]['sides'][side]['triangles'])
    arm=BVHTree.FromPolygons(co,tr,all_triangles=True);counts={}
    for n in ('CC0_Head_Only','Look2_Helmet','Look2_Helmet_Skirt'):
        p,t=look._mesh(bpy.data.objects[n],sen.rig.matrix_world.inverted())
        counts[n]=len(arm.overlap(BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)))
    return counts

def frames(sen):
    data=json.loads((HERE/'frames.json').read_text())
    return [{**f,'pose':br.Pose(sen.rig).fk({n:Matrix(m) for n,m in f['basis'].items()}),
        'bow':Matrix(f['bow']),'arrow':Matrix(f['arrow']) if f['arrow'] else None,'nock':Vector(f['nock'])} for f in data['frames']]

def solve():
    sen=setup();selection=regions(sen);json_write('regions.json',selection)
    original=r18.poses(sen)
    # Entire core stays upright with a modest, consistent head turn to target.
    phases=[];poses=[];reps=[]
    for b,p,s,_ in bs.shot_phases('level'):
        s={**s,'hips':-84,'chest':-88,'lean':0,'head':-18,'down':min(s['down'],8),'drop':.018,'shift':0}
        pose,rep=sen.body_pose(s,0);phases.append((b,p,s,0));poses.append(pose);reps.append(rep)
    prm=json.loads((shot.HERE/'frames.json').read_text())['grip']
    # Front-of-body loading and a bow held away from the coat; full draw retains
    # the original jaw anchor and measured bow-hand socket.
    prm={**prm,'full_cant':20}
    full_pose=poses[7];sen.apply(full_pose);planes=hull_planes(core_trees(sen))
    sk,keep=fast_points(sen,full_pose,'l');roll_best=None
    for roll in range(0,360,15):
        test_prm={**prm,'roll':roll}
        for cant in (0,20,40):
            bow,length=full_bow(sen,full_pose,test_prm,cant)
            hand=bow@sen.bow_in_hand(roll).inverted()
            for sw in range(-180,180,15):
                pc=full_pose.clone();r=sen.arm(pc,'l',hand,sw)
                if r['short_mm']>1 or r['wrist_deg']>25:continue
                cost=fast_cost(sk,keep,pc,planes)+r['wrist_deg']*2
                if roll_best is None or cost<roll_best[0]:roll_best=(cost,roll,cant,pc)
    assert roll_best is not None,'No anatomical bow holding orientation'
    prm['roll']=roll_best[1]
    reference_full_basis=roll_best[3].basis()
    print('## calibrated left holding roll',roll_best[:3],flush=True)
    bowls=[];points=[];arm_reports=[];previous={};loaded_bow=None;loaded_nock=None;loaded_lbasis=None
    for index,((block,phase,s,_),pose) in enumerate(zip(phases,poses)):
        front=sen.chest_front(pose)
        mode=s['left'][0]
        inv=sen.bow_in_hand(prm['roll']).inverted()
        low_w=pose.head('upperarm_l')+front*.20+Vector((0,0,-.34))
        nock_w=pose.head('upperarm_l')+front*.39+sen.chest_rot(pose)@Vector((-.035,0,0))+Vector((0,0,-.08))
        sen.apply(pose);trees=core_trees(sen);planes=hull_planes(trees);ob=look.obstacles_now(sen.rig)
        sk,keep=fast_points(sen,pose,'l');best=None
        if mode=='draw' and loaded_lbasis is not None:
            e=min(1,s['right'][1]);loaded=br.Pose(sen.rig).fk(loaded_lbasis);endpoint=roll_best[3]
            u=loaded.axis('upperarm_l',1).lerp(endpoint.axis('upperarm_l',1),e).normalized()
            v=loaded.axis('lowerarm_l',1).lerp(endpoint.axis('lowerarm_l',1),e).normalized()
            pc=pose.clone();target=pc.head('upperarm_l')+u*pc.length['upperarm_l']+v*pc.length['lowerarm_l']
            short,bend=br.hinge_limb(pc,'upperarm_l','lowerarm_l',target,u,sen.signs['upperarm_l'])
            hand=pc.m['lowerarm_l']@pc.rel['hand_l']@bs.blend(loaded_lbasis['hand_l'],reference_full_basis['hand_l'],e)
            pc.set('hand_l',hand);bow=pc.m['hand_l']@sen.bow_in_hand(prm['roll'])
            r={'short_mm':short*1000,'elbow_deg':bend,
                'wrist_deg':br.wrist_bend(pc,'l',sen.grip['l']['straight'])}
            best=(pose_cost(sen,pc,'l',sk,keep,planes,ob,previous),pc,r,'native_joint_blend',bow,0,('coupled_draw',e))
        if mode in ('low','low_back'):
            low_p=pose.head('upperarm_l')+front*.43+sen.chest_rot(pose)@Vector((.08,0,0))+Vector((0,0,-.28))
            nock_p=pose.head('spine_03')+front*.33+sen.chest_rot(pose)@Vector((.10,0,0))+Vector((0,0,.015))
            target=low_p if mode in ('low','low_back') else low_p.lerp(nock_p,s['left'][1]) if mode=='rise' else nock_p
            for roll in range(-90,91,15):
                for sw in range(-180,180,15):
                    pc,r=natural_arm(sen,pose,'l',target,sw,roll)
                    if r['short_mm']>1 or r['socket_error_mm']>1:continue
                    bow=pc.m['hand_l']@sen.bow_in_hand(prm['roll'])
                    direction=sen.facing(0,65 if mode in ('low','low_back') else 30)
                    if mode in ('rise','nock'):
                        if bow.to_3x3().col[1].dot(bs.TARGET)<.5:continue
                        rp=bow@Vector((0,-bs.BRACE,bs.ARROW_PASS))
                        if (rp-pose.head('upperarm_r')).length>.49:continue
                    cost=pose_cost(sen,pc,'l',sk,keep,planes,ob,previous)
                    cost+=bow.to_3x3().col[1].angle(direction)*25+bow.to_3x3().col[2].angle(Vector((0,0,1)))*8
                    if best is None or cost<best[0]:best=(cost,pc,r,sw,bow,0,('natural',roll))
        for yaw,droop,cant in ([(y,d,c) for y in (-90,-60,-30,0,30,60) for d in (0,15,30,45) for c in (0,20,40)] if mode in ('rise','nock') else [(0,30,c) for c in (0,20,40,60)]):
            if mode in ('low','low_back'):continue
            if mode=='draw' and loaded_lbasis is not None:continue
            low_axes=bs.bow_axes(sen.facing(yaw,droop),cant)
            low=Matrix.Translation(low_w-low_axes@inv.translation)@low_axes.to_4x4()
            n_axes=bs.bow_axes(sen.facing(yaw,droop),cant)
            nock=Matrix.Translation(nock_w-n_axes@inv.translation)@n_axes.to_4x4()
            if loaded_bow is not None:nock=loaded_bow.copy()
            full,length=full_bow(sen,pose,prm,cant)
            if mode=='low':bow=low
            elif mode=='rise':bow=bs.blend(low,nock,s['left'][1])
            elif mode=='nock':bow=nock
            elif mode=='draw':bow=bs.blend(nock,full,min(1,s['right'][1]))
            elif mode=='low_back':bow=bs.blend(full,low,.90)
            else:bow=full
            if mode=='loose':bow=Matrix.Translation(Vector((0,0,-.015)))@bow
            if mode=='follow':bow=Matrix.Translation(Vector((0,0,-.035)))@bow
            hand=bow@inv
            if mode in ('rise','nock'):
                if bow.to_3x3().col[2].dot(Vector((0,0,1)))<.60:continue
                rp=bow@Vector((0,-bs.BRACE-(.06 if mode=='rise' else 0),.10 if mode=='rise' else bs.ARROW_PASS))
                if (rp-pose.head('upperarm_r')).length>.49:continue
                delta=np.array(rp)@planes[:,:3].T-planes[:,3]
                if delta.max()<.06:continue
            for swivel in range(-180,180,15):
                pc=pose.clone();r=sen.arm(pc,'l',hand,swivel)
                if r['short_mm']>1 or r['wrist_deg']>35:continue
                cost=pose_cost(sen,pc,'l',sk,keep,planes,ob,previous)+r['wrist_deg']*2
                if best is None or cost<best[0]:best=(cost,pc,r,swivel,bow,length,(yaw,droop,cant))
        assert best is not None,(block,phase,'left')
        cost,pc,r,swivel,bow,length,bow_angles=best
        for n in ('upperarm_l','lowerarm_l','hand_l'):pose.set(n,pc.m[n])
        report={'l':{**r,'cost':cost,'swivel':swivel,'bow_angles':bow_angles}}
        previous['l']={'elbow':pose.head('lowerarm_l'),'q':pose.m['upperarm_l'].to_quaternion()}
        point,z=sen.right_point(pose,s,0,bow,prm)
        if s['right'][0]=='string':
            e=s['right'][1]
            anchor=sen.anchor(pose)+front*.065+Vector((0,0,.050))
            if loaded_nock is None:point=bow@Vector((0,-bs.BRACE,bs.ARROW_PASS))
            else:
                t=min(1,e)
                clearance=.085*math.sin(math.pi*(t-.55)/.45) if t>.55 else 0
                point=loaded_nock.lerp(anchor,t)+front*clearance
        if s['right'][0] in ('release','follow'):point+=front*.065+Vector((0,0,.050))
        if s['right'][0] in ('quiver','arrow_up','down'):
            # R17 nocks are the actual retrieval point, not old oversized-case height.
            q=sen.quiver_frame(pose);qz=q.to_3x3().col[2].normalized()
            top=q@Vector((0,0,.21+.07))
            point=top+(qz*.18+front*.05 if s['right'][0]=='arrow_up' else Vector())
        sk,keep=fast_points(sen,pose,'r');best=None;ranked=[]
        for roll in (-60,-30,0,30,60):
            for swivel in range(-180,180,15):
                pc,r=natural_arm(sen,pose,'r',point,swivel,roll)
                if r['short_mm']>1 or r['elbow_deg']>145 or r['socket_error_mm']>1:continue
                cost=pose_cost(sen,pc,'r',sk,keep,planes,ob,previous)+abs(roll)*.10
                if 'r' in previous:cost+=abs(roll-previous['r'].get('roll',roll))*8
                t=min(1,max(0,s['right'][-1])) if s['right'][0]=='string' else (1 if s['right'][0] in ('release','follow') else 0)
                guide=pose.head('upperarm_r')+front*.23+sen.chest_rot(pose)@Vector((-.13*t,0,0))+Vector((0,0,-.08+.12*t))
                cost+=(pc.head('lowerarm_r')-guide).length*80
                ranked.append((cost,pc,r,swivel,roll))
        # Independently rank the shortlisted candidates on Blender's evaluated
        # skin and actual arm-dependent helmet drape, not the search skin proxy.
        for cost,pc,r,swivel,roll in sorted(ranked,key=lambda x:x[0]):
            if best is not None and cost>=best[0]:continue
            counts=actual_head_gear(sen,pc,'r',selection)
            score=cost+sum(counts.values())*1000
            if best is None or score<best[0]:best=(score,pc,{**r,'actual_head_gear_pairs':counts},swivel,roll)
        assert best is not None,(block,phase,'right')
        cost,pc,r,swivel,roll=best
        for n in ('upperarm_r','lowerarm_r','hand_r'):pose.set(n,pc.m[n])
        previous['r']={'elbow':pose.head('lowerarm_r'),'q':pose.m['upperarm_r'].to_quaternion(),'roll':roll}
        report['r']={**r,'cost':cost,'swivel':swivel,'forearm_roll':roll}
        if mode=='nock':
            loaded_bow=bow.copy();loaded_nock=(pose.m['hand_r']@sen.sock_r).translation.copy();loaded_lbasis=pose.basis()
        bowls.append(bow);points.append(point);arm_reports.append(report)
        print('## corrected',block,phase,report,flush=True)
    full=next(i for i,(b,p,_,_) in enumerate(phases) if (b,p)==('draw',8))
    sen.arrow_pass,rest=sen.arrow_rest(poses[full],bowls[full])
    result=[]
    for (b,p,s,_),pose,bow,point,rep,bodyrep in zip(phases,poses,bowls,points,arm_reports,reps):
        f={'block':b,'phase':p,'spec':s,'basis':pose.basis(),'rep':{**rep,**bodyrep}}
        f.update(sen.props(pose,s,bow,point,prm,0));result.append(f)
    result[-1]['basis']=result[0]['basis']
    result[-1]['rep']=result[0]['rep']
    for k in ('bow','arrow','nock'):result[-1][k]=result[0][k]
    json_write('frames.json',{'source_sha256':shot.sha(r18.CANDIDATE),'grip':prm,'frames':result,'arrow_rest':rest})
    # These are internal diagnostics, not an author approval preview.
    shot.OUT=OUT
    for f in frames(sen):
        if (f['block'],f['phase']) not in {('draw',1),('draw',4),('draw',6),('draw',8),('release',8)}:continue
        front=sen.H.to_3x3()@sen.chest_front(f['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
        for label,delta in [('front',0),('side',90),('threequarter',45)]:shot.render(sen,f,'candidate_'+label,zero+delta)

def audit_keys():
    sen=setup();selection=regions(sen);rows=[]
    for f in frames(sen):
        sen.show(f);c=contacts(sen,selection);rows.append({'block':f['block'],'phase':f['phase'],'arms':c})
        print('## contacts',f['block'],f['phase'],c,flush=True)
    json_write('key_contacts.json',rows)

def diagnostic():
    from mathutils.kdtree import KDTree
    sen=setup();sel=regions(sen);old=r18.poses(sen)
    rows=[]
    for f in [{'phase':'neutral','pose':sen.pose0,'bow':old[0]['bow'],'nock':old[0]['nock'],'arrow':None},old[0],old[3],old[5],old[7]]:
        sen.show(f)
        row={'phase':f['phase'],'contacts':contacts(sen,sel),'points':{}}
        for side in 'lr':
            sk,keep=fast_points(sen,f['pose'],side);pts=look.posed_skin(sk,f['pose'])
            actual=[]
            for n in ARM_OBJECTS:
                co,tr,w=evaluated(sen,n);actual.extend(co)
            tree=KDTree(len(actual))
            for i,v in enumerate(actual):tree.insert(v,i)
            tree.balance()
            row['points'][side]={'nearest_actual_max_m':max(tree.find(Vector(p))[2] for p in pts),
                'bounds':[[float(x) for x in pts.min(axis=0)],[float(x) for x in pts.max(axis=0)]]}
        rows.append(row);print('## diagnostic',row,flush=True)
    json_write('diagnostic.json',rows)

def inventory():
    sen=setup();sel=regions(sen);report={}
    for n in CORE+ARM_OBJECTS:
        co,tr,w=evaluated(sen,n)
        counts={}
        for row in w:
            if row:
                top=max(row,key=row.get);counts[top]=counts.get(top,0)+1
        report[n]={'top_weight_counts':counts,'vertices':len(co),'triangles':len(tr)}
    json_write('surface_roles.json',report)
    print('## surface roles',report,flush=True)

if __name__=='__main__':
    {'solve':solve,'audit':audit_keys,'diagnostic':diagnostic,'inventory':inventory}[sys.argv[sys.argv.index('--')+1]]()
