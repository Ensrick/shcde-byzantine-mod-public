"""Smooth the collision audition, then check the fitted complete action again."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import carry_motion as cm,inspect_fitting as read,geometry_reader as geo
def normalize(a):return a/np.linalg.norm(a,axis=-1,keepdims=True)
def blur(a,sigma):
    radius=math.ceil(sigma*3);w=np.exp(-np.arange(-radius,radius+1)**2/(2*sigma*sigma));w/=w.sum();out=sum(v*np.roll(a,k,axis=0) for k,v in zip(range(-radius,radius+1),w));return normalize(out)
def main():
    bank=json.loads((O/'collision_motion.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];option=json.loads((O/'chosen.json').read_bytes());records=[]
    for row in bank['sources']:
        assert not row['failures'];src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;active=[]
        for f in range(691,812,10):
            read.frame(f)
            for ob in sc.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob not in active:active.append(ob)
        original=np.array(row['axes']);support=np.array(row['supports']);trial=blur(original[:-1],5);trial=np.vstack((trial,trial[0]));safe=[];changed=[];min_margin=100.
        for i,f in enumerate(range(691,812)):
            read.frame(f);parts=[]
            for ob in active:
                if ob.hide_render or not ob.visible_camera:continue
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            def clear(axis):
                bottom=support[i]-axis*option['below'];p=cm.lance_points(local,axis,bottom);lo=p.min(0);hi=p.max(0);tree=BVHTree.FromPolygons(p,tris,all_triangles=True)
                for name,plo,phi,bvh in parts:
                    if np.any(hi<plo) or np.any(lo>phi):continue
                    if tree.overlap(bvh):return False
                    for q in np.linspace(bottom,support[i]+axis*.4,32):
                        if np.any(q<plo-.019) or np.any(q>phi+.019):continue
                        near=bvh.find_nearest(Vector(q))
                        if near[0] is not None and near[3]<.019:return False
                return True
            chosen=None;blend=1.
            for blend in (1.,.9,.8,.7,.6,.5,.4,.3,.2,.1,0.):
                axis=normalize(trial[i]*blend+original[i]*(1-blend))
                if clear(axis):chosen=axis;break
            assert chosen is not None,(row['id'],f,'No retained safe direction');safe.append(chosen.tolist())
            if blend<1:changed.append({'frame':f,'smoothed_blend':blend})
        safe=np.array(safe);assert np.linalg.norm(safe[0]-safe[-1])<.000001
        out=dict(row);out['axes']=safe.tolist();out['bottoms']=(support-safe*option['below']).tolist();out['smoothing']={'method':'Periodic Gaussian 5-source-frame orientation smoothing; revalidate with 19-mm centerline margin, reduce blend only on blocked phases.','collision_limited_phases':changed,'max_step_deg':float(np.rad2deg(np.arccos(np.clip(np.sum(safe[:-1]*safe[1:],axis=1),-1,1))).max())};records.append(out);(O/'smooth_motion.json').write_text(json.dumps({'schema':'r148-smooth-collision-carry/1','sources':records},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R148 SMOOTH',row['id'],'blocked phases',len(changed),'maxstep',out['smoothing']['max_step_deg'],flush=True)
        assert read.sha(src)==row['source_sha256']
if __name__=='__main__':main()
