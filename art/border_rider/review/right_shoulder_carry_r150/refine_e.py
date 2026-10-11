"""Smooth bounded local clearance corrections on the RIGHT shoulder path."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
from fit_motion import sample

def base(path,f):
    q=(f-691)/5;i=min(23,int(q));t=q-i;a=np.array(path[i]['local_axis']);b=np.array(path[i+1]['local_axis']);v=(1-t)*a+t*b;v/=np.linalg.norm(v);return v,(1-t)*path[i]['below']+t*path[i+1]['below']

def weight(f,w):
    a,b,c,d=w
    u=min(max((f-a)/(b-a),0),max((d-f)/(d-c),0),1);return u*u*(3-2*u)

def axis(path,f,corrections):
    v,below=base(path,f);tilt=math.degrees(math.acos(np.clip(v[2],-1,1)));az=math.degrees(math.atan2(v[1],v[0]))
    for fix in corrections:
        w=weight(f,fix['window']);tilt+=fix['tilt_delta']*w;az+=fix['azimuth_delta']*w
    a=math.radians(tilt);b=math.radians(az);return np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]),below

def main():
    dest=O/'refined_e.json';assert not dest.exists();data=json.loads((O/'chosen_c.json').read_bytes());audit=json.loads((O/'saved_audit_c.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];records=[];began=time.time()
    for row in data['records']:
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));bad=next(r for r in audit['records'] if r['id']==row['id']);frames=sorted(set(p['frame'] for p in bad['failures']));groups=[]
        for f in frames:
            if groups and f-groups[-1][-1]<=3:groups[-1].append(f)
            else:groups.append([f])
        fixes=[];evidence=[]
        for group in groups:
            lo,hi=group[0],group[-1];window=[max(691,lo-5),lo-1,min(811,hi+1),min(811,hi+6)];assert window[0]<window[1]<window[2]<window[3]
            candidates=[{'window':window,'tilt_delta':a,'azimuth_delta':b,'failures':[]} for a in (-20,-15,-10,-8,-6,-4,-2,-1,0,1,2,4,6,8,10,15,20) for b in (-20,-15,-10,-6,-4,-2,0,2,4,6,10,15,20)]
            cached=[]
            for j in range(int((window[3]-window[0])*2)+1):
                f=window[0]+j/2;read.frame(f);surface,n=sample(row['contact']);mount=surface+n*row['contact']['offset_m'];cur,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,cur);parts=[]
                for ob in bpy.context.scene.objects:
                    if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                        p,t=geo.world(ob)
                        if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
                for candidate in candidates:
                    if candidate['failures']:continue
                    phase=691+bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys.eval_time/10;a,below=axis(row['path'],phase,fixes+[candidate]);direction=rot@a;bottom=mount-direction*below;points=cm.lance_points(local,direction,bottom);failure=probe.collisions(points,tris,parts)
                    if points[:,2].max()>3.03 or points[:,2].min()<.12:failure=('height',0)
                    if failure:candidate['failures'].append({'frame':f,'object':failure[0],'pairs':failure[1]})
            clear=[c for c in candidates if not c['failures']];chosen=min(clear,key=lambda c:c['tilt_delta']**2+c['azimuth_delta']**2*.35) if clear else None;evidence.append({'failed_frames':group,'window':window,'candidates':candidates,'chosen':chosen});print('## R150 REFINE',row['id'],group,'selected',chosen,'seconds',round(time.time()-began,1),flush=True)
            if chosen:fixes.append(chosen)
            else:break
        result={**row,'corrections':fixes,'coarse_pass':len(fixes)==len(groups),'refinement_evidence':evidence};records.append(result);dest.write_text(json.dumps({'schema':'r150-right-supported-refinement/1','records':records,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
    assert all(r['coarse_pass'] for r in records),'Retain failed windows; no promotion'
if __name__=='__main__':main()
