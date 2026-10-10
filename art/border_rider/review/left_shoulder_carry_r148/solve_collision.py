"""Bounded, collision-constrained rigid carry. This is fitting, not Bullet physics."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,carry_motion as cm,inspect_fitting as read,geometry_reader as geo,body_frame
IDS=('standing_aim_0','standing_aim_4','moving_aim_0','moving_aim_4')
def directions():
    out=[np.array([0.,0.,1.])]
    for tilt in (10,20,30,40,50):
        t=math.radians(tilt)
        for az in range(0,360,30):
            z=math.radians(az);out.append(np.array([math.sin(t)*math.cos(z),math.sin(t)*math.sin(z),math.cos(t)]))
    return np.array(out)
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());option=json.loads((O/'chosen.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];axes=directions();angles=np.arccos(np.clip(axes@axes.T,-1,1));jump=angles**2*30.;jump[angles>math.radians(18)]=np.inf;records=[];start=time.time()
    for ident in IDS:
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;active=[]
        for f in range(691,812,10):
            read.frame(f)
            for ob in sc.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob not in active:active.append(ob)
        assert active
        poses=[];domains=[];failures=[];tested=0;points=[]
        for f in range(691,812):
            read.frame(f);actual,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,err=body_frame.fit(ref,actual);poses.append({'frame':f,'rotation':rot.tolist(),'translation':off.tolist()});socket=rot@np.array(option['anchor'])+off;points.append(socket);parts=[]
            for ob in active:
                if ob.hide_render or not ob.visible_camera:continue
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            valid=[]
            for j,axis in enumerate(axes):
                bottom=socket-axis*option['below'];p=cm.lance_points(local,axis,bottom);lo=p.min(0);hi=p.max(0);tree=BVHTree.FromPolygons(p,tris,all_triangles=True);bad=False
                for name,plo,phi,bvh in parts:
                    if np.any(hi<plo) or np.any(lo>phi):continue
                    if tree.overlap(bvh):bad=True;break
                    # Surface margin on a dense shaft sample exposes skimming.
                    for q in np.linspace(bottom,socket+axis*.3,25):
                        if np.any(q<plo-.025) or np.any(q>phi+.025):continue
                        near=bvh.find_nearest(Vector(q))
                        if near[0] is not None and near[3]<.025:bad=True;break
                    if bad:break
                tested+=1
                if not bad:valid.append(j)
            if not valid:failures.append({'frame':f,'no_valid_axis_under_deg':50})
            domains.append(valid)
        support,wanted,_=probe.trajectory(poses,option);cost=(np.arccos(np.clip(wanted@axes.T,-1,1))**2);cost[:,axes[:,2]<math.cos(math.radians(30))]+=.04
        if failures:
            record={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'failures':failures,'tested':tested};records.append(record);(O/'collision_motion.json').write_text(json.dumps({'schema':'r148-collision-fitted-carry/1','sources':records},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R148 FIT FAILED',ident,failures[:4],flush=True);continue
        # Whole loop dynamic programming: reject fast jumps instead of selecting
        # independently per frame. Freeze the same opening/closing axis.
        start_axis=min(domains[0],key=lambda j:cost[0,j]);N=len(axes);scores=np.full(N,np.inf);scores[start_axis]=cost[0,start_axis];backs=[]
        for i in range(1,121):
            trial=scores[:,None]+jump;prev=np.argmin(trial,axis=0);scores=trial[prev,np.arange(N)]+cost[i];mask=np.ones(N,bool);mask[domains[i]]=False;scores[mask]=np.inf;backs.append(prev)
        assert np.isfinite(scores[start_axis]),('No continuous loop',ident)
        path=[start_axis]
        for prev in reversed(backs):path.append(int(prev[path[-1]]))
        path=list(reversed(path));chosen=axes[path]
        record={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'frames':list(range(691,812)),'supports':support.tolist(),'axes':chosen.tolist(),'bottoms':(support-chosen*option['below']).tolist(),'tested':tested,'max_tilt_deg':float(np.rad2deg(np.arccos(chosen[:,2])).max()),'max_step_deg':float(np.rad2deg(np.arccos(np.clip(np.sum(chosen[:-1]*chosen[1:],axis=1),-1,1))).max()),'valid_counts':[len(v) for v in domains],'failures':failures,'method':'Native equipped triangle intersections and 25-mm sampled shaft surface margin; 50-degree upright cone; loop-continuous angular path. Not physical simulation.'};records.append(record)
        (O/'collision_motion.json').write_text(json.dumps({'schema':'r148-collision-fitted-carry/1','sources':records},indent=2)+'\n',encoding='utf-8',newline='\n');assert read.sha(src)==row['candidate_sha256'];print('## R148 FIT',ident,'max tilt',record['max_tilt_deg'],'maxstep',record['max_step_deg'],'seconds',round(time.time()-start,1),flush=True)
    assert all(not r['failures'] for r in records)
if __name__=='__main__':main()
