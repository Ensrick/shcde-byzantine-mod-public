"""Small diagnostic of rear-shot diagonal freedom; never modifies source poses."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import carry_motion as cm,inspect_fitting as read,geometry_reader as geo,body_frame
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(r for r in bank['actions'] if r['id']=='standing_aim_4');src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));ref=np.load(P/'_work/body_reference.npz')['points'];raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];out=[];axes=[(0,np.array([0.,0.,1.]))]
    for tilt in range(10,81,10):
        for az in range(0,360,15):
            a=math.radians(tilt);b=math.radians(az);axes.append((tilt,np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)])))
    for f in (691,735,751):
        read.frame(f);p,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,p);parts=[]
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        for anchor in ((.32,.13,2.11),(.28,.035,2.11),(.24,.16,2.2),(.32,.20,2.2),(.32,.20,2.11),(.36,.26,2.12),(.27,.2,2.0)):
            support=rot@np.array(anchor)+off;valid=[]
            for tilt,axis in axes:
                p=cm.lance_points(local,axis,support-axis*.78);tree=BVHTree.FromPolygons(p,tris,all_triangles=True);bad=False
                for name,lo,hi,bvh in parts:
                    if np.any(p.max(0)<lo) or np.any(p.min(0)>hi):continue
                    if tree.overlap(bvh):bad=True;break
                if not bad:valid.append({'tilt':tilt,'axis':axis.tolist()})
            out.append({'frame':f,'anchor':anchor,'support':support.tolist(),'valid':valid});print('## R148 DIAGONAL',f,anchor,'clear',len(valid),'minimum tilt',min((r['tilt'] for r in valid),default=None),flush=True)
    (O/'diagonal_diagnostics.json').write_text(json.dumps({'source':row['candidate'],'source_sha256':row['candidate_sha256'],'records':out},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
