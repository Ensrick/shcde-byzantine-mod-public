"""Idle-specific damped plume rings; retain original surface/UV/material/root."""
from pathlib import Path
import bpy,sys,json,math,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
mode=sys.argv[-1];inputs=np.load(W/f'{mode}_input_A.npz');T=inputs['plume'];rec=read(W/f'{mode}_protected.json')['source']
p=R/rec['scene'];assert sha(p)==rec['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
ob=bpy.data.objects['R97_Cataphract_Helmet'];local=np.array([list(v.co) for v in ob.data.vertices]);ob.data.calc_loop_triangles();triangles=[list(t.vertices) for t in ob.data.loop_triangles]
tree=BVHTree.FromPolygons(local.tolist(),triangles,all_triangles=True)
rings=[list(range(i*10,i*10+10)) for i in range(5)];rest=T[0];centers=np.array([rest[r].mean(0) for r in rings]);lengths=np.linalg.norm(np.diff(centers,axis=0),axis=1)
radii=np.array([np.linalg.norm(rest[r]-centers[i],axis=1).mean() for i,r in enumerate(rings)])
assert T.shape==(145,52,3) and np.all(lengths>.005)
poses=[]
for q in T:
    ca,cb=rest.mean(0),q.mean(0);U,_,V=np.linalg.svd((rest-ca).T@(q-cb));D=np.diag([1,1,np.sign(np.linalg.det(V.T@U.T))]);rot=V.T@D@U.T;translation=cb-rot@ca
    assert np.max(np.abs(rest@rot.T+translation-q))<3e-6
    poses.append((Matrix(rot.tolist()).to_quaternion(),Vector(translation.tolist())))
def pose(t):
    f=t%144;a=int(f);b=a+1;u=f-a
    quat=poses[a][0].slerp(poses[b][0],u);tr=poses[a][1].lerp(poses[b][1],u)
    headA=Matrix(inputs['helmets'][a]);headB=Matrix(inputs['helmets'][b]);head=headA.to_quaternion().slerp(headB.to_quaternion(),u).to_matrix().to_4x4();head.translation=headA.translation.lerp(headB.translation,u)
    return quat,tr,head
rest_dirs=[Vector(d).normalized() for d in np.diff(centers,axis=0)];bend=np.linspace(.12,.035,4);sub=12;dt=1/40/sub
x=[Vector(c) for c in centers];xp=[q.copy() for q in x];out=[];contacts=0
for frame in range(144*8+1):
    if frame:
        for step in range(sub):
            tf=frame-1+(step+1)/sub;quat,tr,helmet=pose(tf);w=Vector((0,.5,0));xp[0]=x[0].copy();x[0]=quat@Vector(centers[0])+tr
            velocity=[(x[i]-xp[i])/dt for i in range(5)]
            for i in range(1,5):
                v=velocity[i]-(velocity[i]-velocity[i-1])*.035
                acceleration=Vector((0,0,-9.81))+3.0*(w-v)
                xp[i]=x[i].copy();x[i]=x[i]+v*dt+acceleration*dt*dt
            parent=quat.copy()
            for i in range(4):
                target=x[i]+(parent@rest_dirs[i])*lengths[i]
                x[i+1]=x[i+1]+(target-x[i+1])*bend[i]
                current=(x[i+1]-x[i]).normalized();parent=(parent@rest_dirs[i]).rotation_difference(current)@parent
            for _ in range(5):
                for i in range(4):
                    d=x[i+1]-x[i];x[i+1]=x[i]+d*(lengths[i]/max(d.length,1e-9))
            inv=helmet.inverted()
            for i in range(1,5):
                point=inv@x[i];p,n,_,distance=tree.find_nearest(point);need=radii[i]+.003
                if (point-p).dot(n)<0 or distance<need:
                    prior=x[i].copy();x[i]=helmet@(p+n*need)
                    normal=helmet.to_3x3()@n;v=(prior-xp[i])/dt
                    if v.dot(normal)<0:v-=normal*v.dot(normal)
                    xp[i]=x[i]-v*dt;contacts+=1
    if frame>=144*7:out.append([q.copy() for q in x])
result=np.zeros_like(T)
for f,nodes in enumerate(out):
    quat,tr,_=pose(f)
    for i,r in enumerate(rings):
        a=max(0,i-1);b=min(4,i+1)
        wanted=(nodes[b]-nodes[a]).normalized();original=(quat@Vector(centers[b]-centers[a])).normalized()
        rotation=original.rotation_difference(wanted)@quat if i else quat
        result[f,r]=(rest[r]-centers[i])@np.array(rotation.to_matrix()).T+np.array(nodes[i])
        if i==4:result[f,51]=rotation@Vector(rest[51]-centers[i])+nodes[i]
    result[f,50]=quat@Vector(rest[50])+tr
roots=rings[0]+[50];root_error=float(np.max(np.abs(result[:,roots]-T[:,roots])));seam=float(np.linalg.norm(result[-1]-result[0],axis=1).max())
assert root_error<3e-6 and seam<.004,(root_error,seam)
report={'root_error_m':root_error,'raw_seam_m':seam,'collision_substeps':contacts,'constant_relative_air_mps':[0,.5,0],'noise':0,'period_seconds':3.6,'solver':'Five damped length-preserving plume rings with actual helmet surface collision; original ring surfaces mounted rigidly, root exact. Idle-specific continuation of the approved R54 mechanism, not Blender tube Cloth.','tip_motion_m':float(np.linalg.norm(np.ptp(result[:,51],axis=0))),'relative_tip_motion_m':float(np.linalg.norm(np.ptp(result[:,51]-T[:,51],axis=0))),'source_shape_and_materials_unchanged':True}
np.savez_compressed(W/f'{mode}_plume_A.npz',raw=result,source=T)
(H/f'{mode}_plume_receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('## R109 idle plume generated',mode,seam,root_error,flush=True)
