"""One-way shield follower: fitted body cannot receive shield forces.

Conservative sampled mesh/floor constraints select bounded leather-strap play.
This is an artist approximation, not a second dynamical rigid-body solve.
"""
import bpy,json,math,itertools,sys,numpy as np
from mathutils import Matrix,Vector,Euler
from mathutils.bvhtree import BVHTree
from strap_target import local_anchor

def fit(sc,rig,shield,turn,anchor,ac,OUT):
    keys={};prev=None;last_angles=(0.,0.,0.);fitting=[]
    sc.frame_set(0);bpy.context.view_layer.update()
    e=shield.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();mesh.calc_loop_triangles()
    vertices=np.array([v.co for v in mesh.vertices]);triangles=[tuple(t.vertices) for t in mesh.loop_triangles];e.to_mesh_clear()
    _,vec=np.linalg.eigh(np.cov(vertices.T));normal=Vector(vec[:,0]);oldarm=Matrix(anchor['original_forearm_matrix']);oldboard=Matrix(anchor['original_shield_matrix']);scale=oldboard.to_scale();scaled=vertices*np.array(scale)
    shield.animation_data_clear();shield.parent=turn;shield.parent_type='OBJECT';shield.parent_bone='';shield.matrix_parent_inverse=Matrix.Identity(4);shield.rotation_mode='QUATERNION'
    body_names=['Varangian_Armour_Torso','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif','Varangian_Armour_BG']
    leg_masks={}
    for name in ('Varangian_Armour_BG','Varangian_Armour_Torso'):
        o=bpy.data.objects[name];groups={g.index for g in o.vertex_groups if g.name.startswith(('thigh_','calf_','foot_','ball_'))}
        leg_masks[name]=[p.index for p in o.data.vertices if sum(w.weight for w in p.groups if w.group in groups)>.5];assert leg_masks[name]
    limit=anchor['angular_limit_deg'];grids=list(itertools.product(range(-limit,limit+1,15),repeat=3))
    for i in ([27,45,88,90,120,264] if 'test' in sys.argv else ([88] if 'debug' in sys.argv else range(325))):
        t=i/2;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
        arm=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix;target=arm@local_anchor(anchor,t);qfollow=arm.to_quaternion()@oldarm.to_quaternion().inverted()@oldboard.to_quaternion()
        surfaces=[]
        for name in body_names:
            o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
            co=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',co);world=np.array(e.matrix_world);v=co.reshape(-1,3)@world[:3,:3].T+world[:3,3]
            tr=np.empty(len(m.loop_triangles)*3,dtype=np.int32);m.loop_triangles.foreach_get('vertices',tr);tris=tr.reshape(-1,3)
            if name=='Varangian_Armour_BG':
                tris=tris[np.isin(tris,leg_masks[name]).any(axis=1)]
            e.to_mesh_clear();surfaces.append({'name':name,'lo':v.min(axis=0),'hi':v.max(axis=0),'vertices':v,'triangles':tris,'tree':None})
        def candidate(angles):
            q=qfollow@Euler(tuple(math.radians(a) for a in angles),'XYZ').to_quaternion()
            m=Matrix.LocRotScale(Vector(),q,scale);m.translation=target-m@Vector(anchor['shield_anchor_local']);a=scaled@np.array(q.to_matrix()).T+np.array(m.translation)
            lo=a.min(axis=0);hi=a.max(axis=0)
            if lo[2]<.002:return None
            tilt=math.acos(min(1,abs((q@normal).z)));delta=sum(math.radians(x-y)**2 for x,y in zip(angles,last_angles))
            gravity_weight=max(0,min(1,(t-1)/15))
            settle=max(0,min(1,(t-48)/24))
            cost=.9*gravity_weight*tilt**2+2*a[:,2].mean()+1.2*delta+10*settle*max(0,float(lo[2])-.02)
            return cost,m,a,lo,hi,angles,tilt
        def valid(c):
            if c is None:return False
            _,m,a,lo,hi,_,_=c;tree=None
            for body in surfaces:
                if np.any(hi<body['lo']) or np.any(body['hi']<lo):continue
                if tree is None:tree=BVHTree.FromPolygons(a.tolist(),triangles,all_triangles=True)
                if body['tree'] is None:body['tree']=BVHTree.FromPolygons(body['vertices'].tolist(),body['triangles'].tolist(),all_triangles=True)
                if tree.overlap(body['tree']):return False
            return True
        if t<=1:
            best=candidate((0,0,0));assert valid(best),('Original guard shield contact',t)
        elif t>132:
            best=candidate(last_angles);assert valid(best)
        else:
            neighbors=[tuple(max(-limit,min(limit,a+s)) for a,s in zip(last_angles,shifts)) for shifts in itertools.product((-6,0,6),repeat=3)]
            proposals=[c for c in (candidate(a) for a in [last_angles]+neighbors+grids) if c is not None];proposals.sort(key=lambda c:c[0]);best=next((c for c in proposals if valid(c)),None)
            if best is None:
                receipt={'frame':t,'anchor_world':list(target),'floor_valid_candidates':len(proposals),'candidate_count':len(grids)+1,'best_floor_valid_angles':[list(c[5]) for c in proposals[:10]],'prior_fits':fitting,'failure':'No bounded passive shield fit: actual floor/body constraints reject all candidates.'}
                collisions=[]
                for c in proposals[:3]:
                    tree=BVHTree.FromPolygons(c[2].tolist(),triangles,all_triangles=True);row={'angles':c[5],'bounds':[c[3].tolist(),c[4].tolist()],'contacts':{}}
                    for b in surfaces:
                        if np.any(c[4]<b['lo']) or np.any(b['hi']<c[3]):continue
                        if b['tree'] is None:b['tree']=BVHTree.FromPolygons(b['vertices'].tolist(),b['triangles'].tolist(),all_triangles=True)
                        pairs=tree.overlap(b['tree']);row['contacts'][b['name']]=len(pairs)
                        if b['name']=='Varangian_Armour_Torso' and pairs:
                            from collections import Counter
                            obj=bpy.data.objects[b['name']];verts={int(v) for _,j in pairs for v in b['triangles'][j]};counts=Counter()
                            for j in verts:
                                g=max(obj.data.vertices[j].groups,key=lambda g:g.weight,default=None)
                                if g:counts[obj.vertex_groups[g.group].name]+=1
                            row['torso_contact_dominant_groups']=dict(counts);row['torso_contact_centroid']=b['vertices'][list(verts)].mean(axis=0).tolist()
                    collisions.append(row)
                receipt['collision_diagnosis']=collisions
                (OUT/'failed_passive_fit.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
                print('PASSIVE_FIT_REJECT',receipt['frame'],receipt['anchor_world'],receipt['floor_valid_candidates'],receipt['best_floor_valid_angles'],flush=True)
                assert best is not None,('No bounded passive shield fit',t)
            for step in (5,2,1):
                options=[best]+[candidate(tuple(max(-limit,min(limit,a+s)) for a,s in zip(best[5],shifts))) for shifts in itertools.product((-step,0,step),repeat=3)]
                options=[c for c in options if c is not None];options.sort(key=lambda c:c[0]);best=next(c for c in options if valid(c))
        _,m,a,lo,hi,last_angles,tilt=best
        local=turn.matrix_world.inverted()@m;l,q,s=local.decompose();q.make_compatible(prev or q);prev=q.copy()
        for path,vals in [('location',l),('rotation_quaternion',q),('scale',s)]:
            for j,v in enumerate(vals):keys.setdefault((path,j),[]).extend([float(t),float(v)])
        fitting.append({'frame':t,'strap_local_angles_deg':list(last_angles),'shield_plane_angle_from_floor_deg':math.degrees(tilt),'shield_min_z':float(lo[2]),'shared_anchor_error_m':(target-m@Vector(anchor['shield_anchor_local'])).length})
        if t%15==0:print('PASSIVE_SHIELD',t,last_angles,math.degrees(tilt),float(lo[2]),flush=True)
    ac.write_keys('Varangian Sword Disease R4 one-way passive shield',shield,keys)
    (OUT/('probe_shield_anchor_fit.json' if 'test' in sys.argv else 'shield_anchor_fit.json')).write_text(json.dumps(fitting,indent=2),encoding='utf-8')
    return fitting
