"""Continuous half-frame path where a single smooth bump is insufficient."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
from fit_motion import sample
from refine_d import axis as bump_axis

def axis(row,f):
    for segment in row.get('dense_segments',[]):
        p=segment['path']
        if p[0]['frame']<=f<=p[-1]['frame']:
            q=(f-p[0]['frame'])*2;i=min(len(p)-2,int(q));t=q-i;a=(1-t)*np.array(p[i]['local_axis'])+t*np.array(p[i+1]['local_axis']);a/=np.linalg.norm(a);return a,row['path'][0]['below']
    return bump_axis(row['path'],f,row['corrections'])

def main():
    out=O/'refined_f.json';assert not out.exists();data=json.loads((O/'refined_e.json').read_bytes());audit=json.loads((O/'saved_audit_c.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tri=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];results=[];began=time.time()
    for row in data['records']:
        if row['coarse_pass']:results.append(row);continue
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bad=next(r for r in audit['records'] if r['id']==row['id']);frames=sorted(set(p['frame'] for p in bad['failures']));groups=[]
        for f in frames:
            if groups and f-groups[-1][-1]<=3:groups[-1].append(f)
            else:groups.append([f])
        row['dense_segments']=[];row['dense_diagnostics']=[];row['coarse_pass']=False
        for group in groups[len(row['corrections']):]:
            lo=max(691,group[0]-5);hi=min(810,group[-1]+6);poses=[]
            for j in range(int((hi-lo)*2)+1):
                f=lo+j/2;read.frame(f);cur,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,cur);surface,n=sample(row['contact']);mount=surface+n*row['contact']['offset_m'];base,below=axis(row,f);tilt=math.degrees(math.acos(np.clip(base[2],-1,1)));az=math.degrees(math.atan2(base[1],base[0]));parts=[]
                for ob in bpy.context.scene.objects:
                    if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                        p,t=geo.world(ob)
                        if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
                candidates=[(0,0)] if j in (0,int((hi-lo)*2)) else [(a,b) for a in (-15,-10,-6,-3,0,3,6,10,15) for b in (-20,-15,-10,-6,-3,0,3,6,10,15,20)]
                valid=[]
                for da,db in candidates:
                    a=math.radians(tilt+da);b=math.radians(az+db);local_axis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);world=rot@local_axis;pts=cm.lance_points(local,world,mount-world*below)
                    if pts[:,2].max()>3.03 or pts[:,2].min()<.12:continue
                    if probe.collisions(pts,tri,parts):continue
                    valid.append({'local_axis':local_axis.tolist(),'tilt_delta':da,'azimuth_delta':db})
                poses.append({'frame':f,'valid':valid});assert valid,('No real native-pose fit',f)
            arrays=[np.array([p['local_axis'] for p in t['valid']]) for t in poses];score=np.array([0.]);back=[]
            for j in range(1,len(poses)):
                angle=np.degrees(np.arccos(np.clip(arrays[j-1]@arrays[j].T,-1,1)));cost=angle**2;cost[angle>3.5]=np.inf;choices=score[:,None]+cost;prev=np.argmin(choices,axis=0);score=choices[prev,np.arange(len(arrays[j]))]+np.array([p['tilt_delta']**2*.015+p['azimuth_delta']**2*.006 for p in poses[j]['valid']]);back.append(prev)
            assert np.isfinite(score[0]),('No continuous bounded route',lo,hi);indexes=[0]
            for prev in back[::-1]:indexes.append(int(prev[indexes[-1]]))
            indexes.reverse();path=[{**p['valid'][i],'frame':p['frame']} for p,i in zip(poses,indexes)];row['dense_segments'].append({'path':path,'half_frame_angular_bound_deg':3.5});row['dense_diagnostics'].append({'poses':poses,'chosen_cost':float(score[0])});print('## R150 DENSE REFINE',row['id'],lo,hi,'poses',len(poses),'max correction',max(abs(p['tilt_delta']) for p in path),max(abs(p['azimuth_delta']) for p in path),'seconds',round(time.time()-began,1),flush=True)
        row['coarse_pass']=True;results.append(row);out.write_text(json.dumps({'schema':'r150-continuous-right-refinement/1','records':results,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
    out.write_text(json.dumps({'schema':'r150-continuous-right-refinement/1','records':results,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
