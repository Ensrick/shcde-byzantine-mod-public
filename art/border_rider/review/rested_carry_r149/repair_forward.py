"""Dense complete action correction of the retained, failed forward fit.

Use actual mesh motion at every frame. Do not weaken the contact, height,
rigidity, protected-actor or intersection gates after the half-frame failure.
"""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/shoulder_sling_r146'),str(R/'art/border_rider/review/stowed_lance_r144')]
import fit_motion as fm,fit_pivot,probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm
def main():
    dest=O/'dense_forward_fitting_f.json';assert not dest.exists()
    old=json.loads((O/'motion_fitting_b.json').read_bytes())['records'][0];contact=old['contact'];raw=np.load(R/'art/border_rider/review/shoulder_sling_r146/_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];src=R/old['source'];assert read.sha(src)==old['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));layers=[];began=time.time()
    for f in range(691,812):
        read.frame(f);surface,n=fm.sample(contact);mount=surface+n*.035;parts=[]
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        valid=[]
        for angle in range(-60,61,5):
            base=fm.tangent(n,angle)
            for lean in (-10,-5,0,5,10):
                d=math.radians(lean);axis=base*math.cos(d)+n*math.sin(d);bottom=mount-axis*1.6;pts=cm.lance_points(local,axis,bottom)
                if pts[:,2].max()>3.27 or pts[:,2].min()<.14 or probe.collision(pts,tris,parts):continue
                valid.append({'angle':angle,'normal_lean_deg':lean,'below':1.6,'axis':axis.tolist(),'bottom':bottom.tolist()})
        layers.append({'frame':f,'valid':valid})
        if (f-691)%10==0:print('## R149 DENSE',f,'valid',len(valid),'seconds',round(time.time()-began,1),flush=True)
    # Same periodic DP but its 25-degree/5-frame angular limit is scaled to
    # these one-frame samples. The caller cannot turn a failed check into pass.
    path=solve(layers);record={k:old[k] for k in ('id','source','source_sha256','contact')};record.update(layers=layers,path=path,coarse_pass=path is not None,sample_step_frames=1)
    dest.write_text(json.dumps({'records':[record],'max_per_frame_axis_step_deg':5,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 DENSE RESULT',path is not None,flush=True)
def solve(layers):
    if not all(l['valid'] for l in layers):return None
    axes=[np.array([v['axis'] for v in l['valid']]) for l in layers];changes=[]
    for i in range(1,len(layers)):
        delta=np.arccos(np.clip(axes[i]@axes[i-1].T,-1,1));cost=delta**2*20;cost[delta>math.radians(5)]=np.inf;changes.append(cost)
    cycles=[]
    for start,v in enumerate(layers[0]['valid']):
        cost=np.full(len(axes[0]),np.inf);cost[start]=0;parents=[]
        for i in range(1,len(layers)):
            penalty=changes[i-1]+cost[None,:];p=np.argmin(penalty,axis=1);cost=(1-axes[i][:,2])*.015+penalty[np.arange(len(p)),p];parents.append(p)
        for end,w in enumerate(layers[-1]['valid']):
            if (w['angle'],w['normal_lean_deg'])!=(v['angle'],v['normal_lean_deg']) or not np.isfinite(cost[end]):continue
            path=[];j=end
            for i in reversed(range(len(layers))):path.append(layers[i]['valid'][j]);j=int(parents[i-1][j]) if i else 0
            cycles.append((float(cost[end]),list(reversed(path))))
    return min(cycles,key=lambda a:a[0])[1] if cycles else None
if __name__=='__main__':main()
