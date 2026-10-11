"""Supported pivot with limited sliding, never an off-body clearance bracket.

The failed tangent-only trials followed a small cloth face's normal too closely.
This audition allows the intact shaft to pivot in its short loop and slide by
20cm; all tested directions still undergo actual native triangle checks.
"""
import sys,json,math,time,os
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent; R=O.parents[3]
sys.path[:0]=[str(O),str(R/'art/border_rider/review/shoulder_sling_r146'),str(R/'art/border_rider/review/stowed_lance_r144')]
import fit_motion as fm,probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm

def solve(layers):
    if not all(l['valid'] for l in layers):return None
    cycles=[]
    axes=[np.array([v['axis'] for v in l['valid']]) for l in layers]
    below=[np.array([v['below'] for v in l['valid']]) for l in layers]
    changes=[]
    for i in range(1,len(layers)):
        delta=np.arccos(np.clip(axes[i]@axes[i-1].T,-1,1));slide=np.abs(below[i][:,None]-below[i-1][None,:]);cost=delta**2*20+slide**2*10
        cost[(delta>math.radians(25))|(slide>.201)]=np.inf;changes.append(cost)
    for start,v in enumerate(layers[0]['valid']):
        cost=np.full(len(axes[0]),np.inf);cost[start]=0;parents=[]
        for i in range(1,len(layers)):
            penalty=changes[i-1]+cost[None,:];p=np.argmin(penalty,axis=1);cost=(1-axes[i][:,2])*.1+penalty[np.arange(len(p)),p];parents.append(p)
        for end,w in enumerate(layers[-1]['valid']):
            if (w['angle'],w['normal_lean_deg'],w['below'])!=(v['angle'],v['normal_lean_deg'],v['below']) or not np.isfinite(cost[end]):continue
            path=[];j=end
            for i in reversed(range(len(layers))):
                path.append(layers[i]['valid'][j]);j=int(parents[i-1][j]) if i else 0
            cycles.append((float(cost[end]),list(reversed(path))))
    return min(cycles,key=lambda a:a[0])[1] if cycles else None

def main():
    label=os.environ.get('R149_PIVOT_LABEL','e'); dest=O/('pivot_fitting_'+label+'.json');assert not dest.exists(),'Preserve earlier result'
    contact=json.loads((O/'selected_contact_b.json').read_bytes());contact['offset_m']=.035
    P=R/'art/border_rider/review/shoulder_sling_r146';raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles']
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());records=[];began=time.time()
    for ident in ('standing_aim_4',):
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));layers=[]
        for f in range(691,812,5):
            read.frame(f);surface,n=fm.sample(contact);mount=surface+n*.035;parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            valid=[]
            for angle in range(-80,81,10):
                base=fm.tangent(n,angle)
                for lean in range(-30,31,10):
                    d=math.radians(lean);axis=base*math.cos(d)+n*math.sin(d)
                    for below in (1.4,1.6,1.8):
                        bottom=mount-axis*below;pts=cm.lance_points(local,axis,bottom)
                        if pts[:,2].max()>3.27 or pts[:,2].min()<.14 or probe.collision(pts,tris,parts):continue
                        valid.append({'angle':angle,'normal_lean_deg':lean,'below':below,'axis':axis.tolist(),'bottom':bottom.tolist()})
            layers.append({'frame':f,'valid':valid});print('## R149 PIVOT',ident,f,'valid',len(valid),'seconds',round(time.time()-began,1),flush=True)
        path=solve(layers);record={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'contact':contact,'layers':layers,'path':path,'coarse_pass':path is not None};records.append(record)
        dest.write_text(json.dumps({'records':records,'max_five_frame_axis_step_deg':25,'max_five_frame_slide_m':.201,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 PIVOT RESULT',ident,'path',path is not None,flush=True)
if __name__=='__main__':main()
