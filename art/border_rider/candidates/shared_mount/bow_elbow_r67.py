"""Scoped elbow-surface clearance correction over R66; original hands protected."""
import sys,json,math
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import draw_arm_r66 as old
c=old.c;base=old.base;OUT=HERE.parents[1]/'review/bow_elbow_r67'

def selections():
    obj=base.warrior._STATE['source'];weights={s:np.zeros(len(obj.data.vertices)) for s in ('l','r','all')};groups={g.index:g.name for g in obj.vertex_groups}
    for v in obj.data.vertices:
        for g in v.groups:
            n=groups[g.group]
            if n.startswith(('upperarm_','lowerarm_','hand_','index_','middle_','ring_','pinky_','thumb_')):
                weights['all'][v.index]+=g.weight
                if n.endswith('_l'):weights['l'][v.index]+=g.weight
                if n.endswith('_r'):weights['r'][v.index]+=g.weight
    assert min(np.count_nonzero(weights[s]>.55) for s in ('l','r'))>100
    return weights

def contacts(s,p):
    obj=base.warrior._STATE['display'];me=obj.data;co,tr=base.hc.ac.world_mesh(obj);me.calc_loop_triangles()
    assert np.array_equal(tr,np.array([list(t.vertices) for t in me.loop_triangles]))
    co=np.array(co);tr=np.array(tr);w=s['arm_weights'];centers=co[tr].mean(axis=1)
    roles=np.array([me.materials[me.polygons[t.polygon_index].material_index].name.split('.')[0] for t in me.loop_triangles])
    body=(np.max(w['all'][tr],axis=1)<.1)&(roles=='BR_R29_Padded_Torso_Team')
    assert body.sum()>100;body_tree=BVHTree.FromPolygons(co.tolist(),tr[body].tolist(),all_triangles=True);out={}
    # The garment has an open, concave neck rim. The nearest triangle's
    # normal is not a reliable inside/outside test at that rim. A closed
    # convex envelope supplements actual triangle crossings conservatively.
    bm=bmesh.new()
    for idx in np.unique(tr[body]):bm.verts.new(co[idx])
    bmesh.ops.convex_hull(bm,input=list(bm.verts),use_existing_faces=False);bm.normal_update()
    center=sum((v.co for v in bm.verts),Vector())/len(bm.verts)
    planes=[]
    for face in bm.faces:
        normal=face.normal.copy();point=face.calc_center_median()
        if normal.dot(point-center)<0:normal.negate()
        planes.append((normal,point))
    assert len(planes)>20
    for side in 'lr':
        el=p.head('lowerarm_'+side);sh=p.head('upperarm_'+side)
        arm=np.min(w[side][tr],axis=1)>.55
        elbow=arm&(np.max(np.linalg.norm(co[tr]-np.array(el),axis=2),axis=1)<.11)&(np.linalg.norm(centers-np.array(sh),axis=1)>.13)
        assert elbow.sum()>20
        tree=BVHTree.FromPolygons(co.tolist(),tr[elbow].tolist(),all_triangles=True)
        nearest,normal,idx,dist=body_tree.find_nearest(el)
        nearest_signed=dist if (el-nearest).dot(normal)>=0 else -dist
        separation=max(n.dot(el-point) for n,point in planes)
        signed=dist if separation>0 else -dist
        out[side]=dict(elbow_triangles=int(elbow.sum()),torso_triangles=int(body.sum()),elbow_torso_pairs=len(tree.overlap(body_tree)),
            elbow_center_signed_distance_m=signed,nearest_face_signed_distance_m=nearest_signed,
            torso_hull_planes=len(planes),elbow_hull_plane_separation_m=separation,
            elbow_capsule_clearance_m=separation-.05)
    bm.free()
    return out

def setup():
    s=old.setup();s['arm_weights']=selections()
    p0=base.br.Pose(s['stage'].sc.rig).fk({});s['left_cal']=c.fit.audit.calibration(p0,'l')
    return s

def influence(phase):
    if phase<=9:return 1
    if phase<16:return 1-old.smooth((phase-9)/7)
    if phase<=28:return 0
    return old.smooth((phase-28)/4)

def corridor(phase):
    keys={1:(.55,-.85),4:(.50,-1),6:(.65,-.60),8:(.65,.6),10:(.65,.6),12:(.55,.6),16:(0,.6),24:(0,.6),28:(.30,-.25),31:(.55,-.85),32:(.55,-.85)}
    if phase==32:return keys[32]
    a,b=next((a,b) for a,b in zip(keys,list(keys)[1:]) if a<=phase<=b)
    w=old.smooth((phase-a)/(b-a))
    return tuple(keys[a][j]*(1-w)+keys[b][j]*w for j in (0,1))

def correct(s,f,strength=None,rearward=None):
    p=f['pose'].clone();amount=influence(f['p'])*(.30 if strength is None else strength)
    right_amount,right_guide=corridor(f['p']) if strength is None else (influence(f['p'])*strength,.6 if rearward is None else rearward)
    outside=c.outer_direction(p);up=Vector((0,0,1));forward=outside.cross(up).normalized()
    # Fix the early draw/retrieval elbow, without moving the hand/quiver target.
    # Stable anatomical guide replaces the inward checkpoint's bend plane.
    if amount or right_amount:
        for side in 'lr':
            original=p.clone();el=original.head('lowerarm_'+side);sh=original.head('upperarm_'+side)
            current=el-sh;out=outside*(1 if side=='l' else -1)
            guide=out*.8+forward*right_guide-up*.10
            if side=='l':
                pole=current+out*(.055*amount)+forward*(.030*amount)
                p=c.fit.fit_arm(original,original.m['hand_l'],pole,s['left_cal']);c.roll_outward(s,p)
            else:
                pole=current*(1-right_amount)+guide*.23*right_amount
                p=old.fit_target(s,original,original.m['hand_r'],pole)
                # Keep the palm target, but relax a forced wrist fold instead of
                # preserving an independently fixed world fist orientation.
                # Refit the entire chain after the rigid fist rotation.
                palm=p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation
                for _ in range(3):
                    fore=(p.head('hand_r')-p.head('lowerarm_r')).normalized();axis=old.physical(p);bend=axis.angle(fore)
                    if bend<=math.radians(28):break
                    turn=Quaternion().slerp(axis.rotation_difference(fore),1-math.radians(27)/bend)
                    rotation=turn.to_matrix()@p.m['hand_r'].to_3x3()
                    target=Matrix.Translation(palm-rotation@s['stage'].sc.grip['r']['socket'].translation)@rotation.to_4x4()
                    p=old.fit_target(s,p,target,p.head('lowerarm_r')-p.head('upperarm_r'))
    return {**f,'pose':p}

def apply(s,i,rows,strength=None):
    f,r=old.apply(s,i,rows);before=f['pose'];f=correct(s,f,strength);p=f['pose']
    c.fit.apply_frame(s,f);r=s['flex'].apply(f);bpy.context.view_layer.update()
    r['elbow_contacts']=contacts(s,p);r['shield_contacts']=c.old.contacts(s)
    r['right_arm_audit']=c.fit.audit.measure(p,s['cal'],'r')
    r['bow_hand_matrix_error']=float(np.abs(np.array(p.m['hand_l'])-np.array(before.m['hand_l'])).max())
    r['draw_palm_error_m']=((p.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation)-(before.m['hand_r']@s['stage'].sc.grip['r']['socket'].translation)).length
    r['bow_matrix_error']=0
    r['correction_influence']=dict(left=influence(i+1)*(.30 if strength is None else strength),right=corridor(i+1)[0] if strength is None else influence(i+1)*strength)
    r['protected_pose_matrix_error']=max(float(np.abs(np.array(p.m[n])-np.array(before.m[n])).max()) for n in p.order if n not in p.subtree('upperarm_l')+p.subtree('upperarm_r'))
    r['elbow_shift_m']={side:list(p.head('lowerarm_'+side)-before.head('lowerarm_'+side)) for side in 'lr'}
    r['physical_wrist_bend_deg']={
        'l':math.degrees(c.fit.physical_hand(p).col[1].angle((p.head('hand_l')-p.head('lowerarm_l')).normalized())),
        'r':math.degrees(old.physical(p).angle((p.head('hand_r')-p.head('lowerarm_r')).normalized()))}
    assert r['bow_hand_matrix_error']<3e-6 and r['draw_palm_error_m']<3e-6 and r['protected_pose_matrix_error']<3e-6
    return f,r

def diagnose():
    s=setup();rows=json.loads((c.OUT/'fit_probe.json').read_text());out=[]
    for i in range(32):
        f,r=old.apply(s,i,rows);a=contacts(s,f['pose']);out.append(dict(phase=i+1,arms=a))
        print('## R67 elbow',i+1,a,flush=True)
    (OUT/'elbow_baseline.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':diagnose()
