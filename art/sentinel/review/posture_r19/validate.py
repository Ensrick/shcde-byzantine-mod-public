"""Independent evaluated arm/torso checks, including capped-volume ray tests."""
import importlib.util,json,math,sys,collections
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri,barycentric_transform
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r19_correct',HERE/'correct.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

def closed_volume(co,tr):
    counts=collections.Counter(tuple(sorted((t[i],t[(i+1)%3]))) for t in tr for i in range(3))
    edges=[e for e,n in counts.items() if n==1];neighbors=collections.defaultdict(list)
    for a,b in edges:neighbors[a].append(b);neighbors[b].append(a)
    loops=[];todo=set(edges)
    while todo:
        a,b=next(iter(todo));loop=[a];prev=a;cur=b;todo.remove(tuple(sorted((a,b))))
        while cur!=a:
            loop.append(cur);nxt=[x for x in neighbors[cur] if tuple(sorted((cur,x))) in todo]
            if len(nxt)!=1:break
            nxt=nxt[0];todo.remove(tuple(sorted((cur,nxt))));prev,cur=cur,nxt
        if cur!=a:return None,{'closed':False,'reason':'branching/open boundary','boundary_edges':len(edges)}
        loops.append(loop)
    points=[v.copy() for v in co];faces=list(tr)
    for loop in loops:
        center=sum((co[i] for i in loop),Vector())/len(loop);index=len(points);points.append(center)
        faces.extend((loop[i],loop[(i+1)%len(loop)],index) for i in range(len(loop)))
    final=collections.Counter(tuple(sorted((t[i],t[(i+1)%3]))) for t in faces for i in range(3))
    closed=all(n==2 for n in final.values())
    return (BVHTree.FromPolygons(points,faces,all_triangles=True) if closed else None),{
        'closed':closed,'actual_triangles':len(tr),'boundary_edges':len(edges),
        'derived_boundary_caps':len(loops),'cap_triangles':len(faces)-len(tr),
        'limit':'Caps close anatomical apertures only for interior detection; crossing checks use uncapped real surfaces.'}

def inside(tree,p):
    votes=0
    for d in (Vector((1,.371,.219)).normalized(),Vector((.217,1,.463)).normalized(),Vector((.419,.193,1)).normalized()):
        count=0;pos=p.copy()
        for _ in range(60):
            hit=tree.ray_cast(pos,d,5)
            if hit[0] is None:break
            pos=hit[0]+d*.00001;count+=1
        else:raise AssertionError('ray traversal did not finish')
        votes+=count%2
    return votes>=2

def seam_permissions(sen):
    # Nested skin / short-shirt / shoulder armor share a sewn junction. Keep
    # these narrow, object-pair-specific underlaps separate from chest clearance.
    sen.apply(sen.pose0);result={'_rest':{},'_radii':{},'_shoulders':{}}
    for side in 'lr':
        result[side]={};sh=sen.pose0.head('upperarm_'+side)
        result['_shoulders'][side]=sh.copy();result['_radii'][side]={}
        for n in c.ARM_OBJECTS:
            co,tr,w=c.evaluated(sen,n)
            result['_rest'][n]=co
            distance=[(v-sh).length for v in co]
            rules={}
            if n=='Male_Peasant_Body':
                rules={'Byzantine_Quilted_Cuirass':.185,'Hoplite_Shoulder_Cover_'+side.upper():.170}
            elif n=='Male_Peasant_Arms':
                # Source probes identify the skin under this same-arm cover
                # through 169 mm (96.5-100% upperarm weights). It is a nested
                # clothing junction, separate from the stricter chest test.
                rules={'Hoplite_Shoulder_Cover_'+side.upper():.175,'Byzantine_Quilted_Cuirass':.150}
            result[side][n]={core:{i for i,d in enumerate(distance) if d<radius} for core,radius in rules.items()}
            result['_radii'][side][n]=rules
    return result

def sewn_contact(a,b,rest,shoulder,radius):
    """Map real intersection points to the original sewn shoulder region.

    A triangle's far corner is not the location where it crosses the cover.
    Coplanar or uncertain intersections remain failures.
    """
    hits=[]
    for edges,face in ((a,b),(b,a)):
        for i in range(3):
            start,end=edges[i],edges[(i+1)%3];delta=end-start
            if delta.length_squared<1e-15:continue
            hit=intersect_ray_tri(*face,delta,start,True)
            if hit is not None:
                t=(hit-start).dot(delta)/delta.length_squared
                if -.00001<=t<=1.00001:hits.append(hit)
    if not hits:return False
    mapped=[barycentric_transform(p,*a,*rest) for p in hits]
    return all((p-shoulder).length<radius for p in mapped)

def check(sen,sel,permissions=None,sides=('l','r')):
    core=c.core_trees(sen);result={};volumes={}
    for n in ('CC0_Head_Only','Look2_Helmet','Look2_Helmet_Skirt'):
        co,tr,w=c.evaluated(sen,n);assert co and tr
        core[n]=(BVHTree.FromPolygons(co,tr,all_triangles=True),co,tr)
    for n,(tree,co,tr) in core.items():
        if n in ('Male_Peasant_Body','Byzantine_Quilted_Cuirass','CC0_Head_Only'):
            volumes[n]=closed_volume(co,tr)
    for side in sides:
        points=[];triangles=[];labels=[];used=set();allowed_tris={};allowed_points={};source=[]
        for n in c.ARM_OBJECTS:
            co,tr,w=c.evaluated(sen,n);reg=sel[n]['sides'][side]
            offset=len(points);points.extend(co)
            source.extend(permissions['_rest'][n] if permissions else co)
            triangles.extend(tuple(offset+i for i in tr[t]) for t in reg['triangles'])
            labels.extend([n]*len(reg['triangles']))
            used.update(offset+i for i in reg['ids'])
            if permissions:
                start=len(triangles)-len(reg['triangles'])
                for core_name,ids in permissions[side][n].items():
                    allowed_tris.setdefault(core_name,set()).update(start+j for j,t in enumerate(reg['triangles']) if all(i in ids for i in tr[t]))
                    allowed_points.setdefault(core_name,set()).update(offset+i for i in ids)
        assert len(triangles)>100 and len(used)>100
        arm=BVHTree.FromPolygons(points,triangles,all_triangles=True)
        raw={n:arm.overlap(tree) for n,(tree,_,_) in core.items()}
        exact_seams={n:0 for n in raw};pairs={}
        for n,p in raw.items():
            count=0
            for a,b in p:
                if a in allowed_tris.get(n,set()):continue
                radius=permissions['_radii'][side][labels[a]].get(n) if permissions else None
                if radius and sewn_contact([points[i] for i in triangles[a]],
                        [core[n][1][i] for i in core[n][2][b]],
                        [source[i] for i in triangles[a]],permissions['_shoulders'][side],radius):
                    exact_seams[n]+=1
                else:count+=1
            pairs[n]=count
        interior={}
        for n,(tree,receipt) in volumes.items():
            assert tree is not None,(n,receipt)
            interior[n]=sum(inside(tree,points[i]) for i in used-allowed_points.get(n,set()) if core[n][0].find_nearest(points[i],.25)[0] is not None)
        result[side]={'selected_vertices':len(used),'selected_triangles':len(triangles),'surface_pairs':pairs,'contained_points':interior,
            'raw_surface_pairs':{n:len(p) for n,p in raw.items()},'allowed_sewn_underlap_pairs':{n:len(raw[n])-pairs[n] for n in pairs},
            'intersection_location_seam_pairs':exact_seams}
    return result,{n:r for n,(t,r) in volumes.items()}

def joint_report(sen,pose):
    chest=sen.chest_rot(pose).inverted();result={}
    for side in 'lr':
        sh=pose.head('upperarm_'+side);el=pose.head('lowerarm_'+side);wr=pose.head('hand_'+side)
        hand=pose.m['hand_'+side]
        joints=[n for n in pose.children['hand_'+side] if any(k in n for k in ('index','middle','ring','pinky'))]
        assert len(joints)>=3,joints
        mcp=sum((pose.head(n) for n in joints),Vector())/len(joints)
        pure=pose.clone();upper='upperarm_'+side;lower='lowerarm_'+side
        pure.set(upper,pure.m[pure.parent[upper]]@pure.rel[upper])
        pure.set(lower,pure.m[upper]@pure.rel[lower])
        c.br.hinge_limb(pure,upper,lower,wr,(el-sh).normalized(),sen.signs[upper])
        relative=pure.m[lower].to_quaternion().inverted()@pose.m[lower].to_quaternion()
        swing,twist=relative.to_swing_twist('Y')
        natural=pose.m[lower]@pose.rel['hand_'+side]@sen.grip[side]['straight'].to_matrix().to_4x4()
        wrist=natural.to_quaternion().inverted()@hand.to_quaternion()
        if wrist.w<0:wrist=-wrist
        longitudinal=natural.to_3x3().inverted()@pose.axis(lower,1)
        axial=2*math.atan2(Vector((wrist.x,wrist.y,wrist.z)).dot(longitudinal),wrist.w)
        normal=(el-sh).cross(wr-el).normalized()
        result[side]={'upper_direction_chest':list(chest@(el-sh).normalized()),
            'forearm_direction_chest':list(chest@(wr-el).normalized()),
            'elbow_flexion_deg':math.degrees((el-sh).angle(wr-el)),
            'wrist_profile_swing_deg':c.br.wrist_bend(pose,side,sen.grip[side]['straight']),
            'forearm_to_mcp_deg':math.degrees((wr-el).angle(mcp-wr)),
            'forearm_axial_roll_deg':math.degrees(twist),
            'forearm_reference_swing_deg':math.degrees(swing.angle),
            'wrist_physical_twist_deg':math.degrees(axial),
            'wrist_full_rotation_deg':math.degrees(wrist.angle),
            'upper_hinge_plane_error_deg':math.degrees(math.acos(min(1,abs(pose.axis(upper,0).dot(normal))))),
            'upper_rotation_from_neutral_deg':math.degrees(pose.m['upperarm_'+side].to_quaternion().rotation_difference(
                sen.chest_rot(pose).to_quaternion()@sen.pose0.m['upperarm_'+side].to_quaternion()).angle),
            'forearm_local_rotation':list((pose.rel['lowerarm_'+side].to_quaternion().inverted()@
                (pose.m['upperarm_'+side].inverted()@pose.m['lowerarm_'+side]).to_quaternion()).normalized()),
            'hand_frame_chest':c.shot.plain(chest@hand.to_3x3())}
    return result

def interpolated(sen,a,b,t):
    basis={n:c.bs.blend(m,b['pose'].basis()[n],t) for n,m in a['pose'].basis().items()}
    pose=c.br.Pose(sen.rig).fk(basis)
    bow=pose.m['hand_l']@sen.bow_in_hand(json.loads((HERE/'frames.json').read_text())['grip']['roll'])
    fist=(pose.m['hand_r']@sen.sock_r).translation
    spec={**a['spec'],'arrow':'string' if a['arrow'] is not None and b['arrow'] is not None else 'hidden'}
    f={**a,'pose':pose,'spec':spec,'bow':bow,'nock':fist,'arrow':None}
    if spec['arrow']!='hidden':f.update(sen.props(pose,spec,bow,fist,{},0))
    return f

def audit():
    sen=c.setup();sel=c.regions(sen);permissions=seam_permissions(sen);fs=c.frames(sen);rows=[]
    report={'source_sha256':c.shot.sha(c.r18.CANDIDATE),'frames_sha256':c.shot.sha(HERE/'frames.json'),
        'review_helpers_sha256':{p.name:c.shot.sha(p) for p in HERE.glob('*.py')},
        'seam_radius_m':c.SEAM,'selection_counts':{n:{s:{'vertices':len(v['ids']),'triangles':len(v['triangles']),
            'proximal_seam_vertices':len(v['proximal_seam_ids'])} for s,v in e['sides'].items()} for n,e in sel.items()},
        'scope':'17 unique level phases plus three smooth-transition probes on every adjacent transition, including recovery to retrieval. Actual evaluated modifier-stack triangles and capped-volume three-ray majority containment. Native game-cadence carrier uses held constant keys; transition probes are additional planning checks.',
        'author_review':'pending','other_actions':'not audited by this correction'}
    for f in fs:
        sen.show(f);arms,volume=check(sen,sel,permissions)
        row={'label':f'{f["block"]}_{f["phase"]}','arms':arms,'joints':joint_report(sen,f['pose'])}
        rows.append(row);print('## evaluated',row['label'],arms,flush=True)
    for a,b in zip(fs,fs[1:]+fs[:1]):
        for t in (.25,.5,.75):
            f=interpolated(sen,a,b,t);sen.show(f);arms,volume=check(sen,sel,permissions)
            row={'label':f'{a["block"]}_{a["phase"]}-to-{b["block"]}_{b["phase"]}@{t}','arms':arms,'joints':joint_report(sen,f['pose'])}
            rows.append(row);print('## evaluated',row['label'],arms,flush=True)
    report['samples']=rows;report['volume_topology_last_sample']=volume
    report['sewn_underlap_rules_m']=permissions['_radii']
    report['sewn_underlap_precision']='Actual crossing points barycentrically mapped to original shoulder region; distant triangle corners are not exempted. No head/helmet/elbow/forearm/hand allowances.'
    report['finger_local_max_error']=max(abs(f['pose'].basis()[n][i][j]-m[i][j]) for f in fs for n,m in sen.digits.items() for i in range(4) for j in range(4))
    assert report['finger_local_max_error']<2e-5
    report['joint_ranges']={side:{key:[min(row['joints'][side][key] for row in rows),max(row['joints'][side][key] for row in rows)]
        for key in ('elbow_flexion_deg','wrist_profile_swing_deg','forearm_to_mcp_deg','forearm_axial_roll_deg','forearm_reference_swing_deg','wrist_physical_twist_deg','wrist_full_rotation_deg','upper_hinge_plane_error_deg')} for side in 'lr'}
    report['adjacent_rotations_deg']=[{'from':f'{a["block"]}_{a["phase"]}','to':f'{b["block"]}_{b["phase"]}',
            'bones':{n:math.degrees(min(q:=a['pose'].basis()[n].to_quaternion().rotation_difference(b['pose'].basis()[n].to_quaternion()).angle,2*math.pi-q))
            for n in ('upperarm_l','lowerarm_l','hand_l','upperarm_r','lowerarm_r','hand_r','pelvis','spine_03','Head')}} for a,b in zip(fs,fs[1:]+fs[:1])]
    report['total_surface_pairs']=sum(sum(v['surface_pairs'].values()) for row in rows for v in row['arms'].values())
    report['total_contained_points']=sum(sum(v['contained_points'].values()) for row in rows for v in row['arms'].values())
    # Independent negative controls: rejected actual motion and an arm deliberately sunk into core.
    old=c.r18.poses(sen)[3];sen.show(old);rejected,_=check(sen,sel,permissions)
    bad=fs[3]['pose'].clone();bad.set('upperarm_r',Matrix.Translation(bad.head('spine_03')-bad.head('upperarm_r'))@bad.m['upperarm_r'])
    sen.apply(bad);fixture,_=check(sen,sel,permissions)
    report['negative_controls']={'rejected_R18_draw4':rejected,'deliberate_intrusion':fixture}
    assert all(sum(sum(a['surface_pairs'].values())+sum(a['contained_points'].values()) for a in r.values())>0 for r in (rejected,fixture))
    report['contacts_pass']=report['total_surface_pairs']==0 and report['total_contained_points']==0
    report['posture_profile_limits']={'elbow_flexion_deg':[10,145],'wrist_profile_swing_max_deg':20,'wrist_physical_twist_max_deg':10,
        'forearm_to_mcp_max_deg':25,'forearm_axial_roll_abs_max_deg':{'l':90,'r':75},'upper_hinge_plane_error_max_deg':10,
        'scope':'Local correction profile, not universal anatomy limits or certification of other actions.'}
    report['posture_profile_pass']=all(10<j['elbow_flexion_deg']<145 and j['wrist_profile_swing_deg']<20
        and abs(j['wrist_physical_twist_deg'])<10 and j['forearm_to_mcp_deg']<25
        and abs(j['forearm_axial_roll_deg'])<(90 if side=='l' else 75) and j['upper_hinge_plane_error_deg']<10
        for row in rows for side,j in row['joints'].items())
    badwrist=fs[7]['pose'].clone();badwrist.rotate('hand_l',c.Quaternion(badwrist.axis('lowerarm_l',1),math.pi))
    report['negative_controls']['wrist_half_turn']=joint_report(sen,badwrist)
    assert abs(report['negative_controls']['wrist_half_turn']['l']['wrist_physical_twist_deg'])>150
    c.json_write('audit.json',report)
    print('## AUDIT',len(rows),'samples','pairs',report['total_surface_pairs'],'contained',report['total_contained_points'],flush=True)

if __name__=='__main__':audit()
