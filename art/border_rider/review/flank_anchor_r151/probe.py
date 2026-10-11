"""Audit a raised horse-frame lower end, not a free shoulder pivot."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import inspect_fitting as read,geometry_reader as geo,body_frame,fit_motion,carry_motion

def smooth(x):
    x=np.clip(x,0.,1.);return x*x*(3.-2.*x)

def collisions(points,tris,parts):
    tree=BVHTree.FromPolygons(points,tris,all_triangles=True);lo=points.min(0);hi=points.max(0);hits=[]
    for name,a,b,other in parts:
        if np.any(hi<a) or np.any(lo>b):continue
        q=tree.overlap(other)
        if q:hits.append((name,len(q)))
    return hits

def measured(row,ref,tref,f):
    read.frame(f);current,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,current);tp,_=geo.world(bpy.data.objects['BR_R89_Display_BR_Tack']);tr,to,te=body_frame.fit(tref,tp)
    p,n=fit_motion.sample(row['contact_region']);mount=p+n*.038;yaw=float(np.degrees(np.arctan2(rot[1,0],rot[0,0])))
    return rot,off,tr,to,mount,yaw

def main():
    bank=json.loads((O/'anatomy.json').read_bytes());local=np.load(P/'_work/canonical_lance.npz');ref=np.load(P/'_work/body_reference.npz')['points'];results=[];began=time.time()
    anchors=[[-x,y,z] for x in (.42,.48,.54,.60) for y in (.05,.2,.35) for z in (.45,.6,.75)]
    for row in bank['records']:
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));tref=np.load(O/('_work/'+row['id']+'_tack.npz'))['points'];_,_,_,_,rest,_=measured(row,ref,tref,691)
        trial=[{'anchor':a,'hits':[],'poses':[]} for a in anchors]
        for f in range(691,812,5):
            rot,off,tr,to,mount,yaw=measured(row,ref,tref,f);parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            # Right turn = negative yaw in this calibrated -Y-forward assembly.
            weight=float(smooth((-yaw-5)/35));target=rest*(1-weight)+mount*weight
            for q in trial:
                bottom=tr@np.array(q['anchor'])+to;axis=target-bottom;axis/=np.linalg.norm(axis);p=carry_motion.lance_points(local['points'],axis,bottom);hit=collisions(p,local['triangles'],parts)
                if hit:q['hits'].append({'frame':f,'objects':hit})
                q['poses'].append({'frame':f,'bottom':bottom.tolist(),'target':target.tolist(),'axis':axis.tolist(),'yaw':yaw,'right_turn_weight':weight,'max_z':float(p[:,2].max())})
            if (f-691)%30==0:print('## R151 PROBE',row['id'],f,'seconds',round(time.time()-began,1),flush=True)
        ranked=sorted(trial,key=lambda q:(len(q['hits']),abs(q['anchor'][0]+.48)+abs(q['anchor'][1]-.2)+abs(q['anchor'][2]-.6)))
        results.append({**row,'ranked':ranked});(O/'anchor_probe.json').write_text(json.dumps({'records':results},indent=2)+'\n',encoding='utf-8')
        print('## R151 RANK',row['id'],[(q['anchor'],len(q['hits']),q['hits'][:2]) for q in ranked[:4]],flush=True)
if __name__=='__main__':main()
