"""Find a continuous right-support trajectory, no actor or finger edits."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
from fit_motion import sample

def contacts():
    target=np.array([-.26,-.065,2.00]);choices=[]
    for name in ('BR_R89_Loop_Fitted_Cloth','BR_R89_Display_Warrior_Part_Upper'):
        ob=bpy.data.objects[name];p,t=geo.world(ob)
        for ids in t:
            a=p[ids];c=a.mean(0);n=np.cross(a[1]-a[0],a[2]-a[0]);length=np.linalg.norm(n)
            if length<1e-9:continue
            n/=length
            if -.34<c[0]<-.12 and -.14<c[1]<.015 and 1.94<c[2]<2.09 and n[1]>.55 and abs(n[2])<.45:
                score=float(np.linalg.norm(c-target)+abs(n[2])*.12)
                choices.append((score,{'object':name,'indices':ids.tolist(),'reference_point':c.tolist(),'reference_normal':n.tolist(),'offset_m':.038}))
    chosen=[]
    for score,item in sorted(choices,key=lambda x:x[0]):
        if all(np.linalg.norm(np.array(item['reference_point'])-np.array(a['reference_point']))>.024 for a in chosen):chosen.append(item)
        if len(chosen)==10:break
    assert chosen;return chosen,len(choices)

def main():
    out=O/'motion_search_c.json';assert not out.exists();bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];results=[];began=time.time()
    vectors=[]
    for tilt in range(5,81,5):
        for az in range(-180,180,10):
            a=math.radians(tilt);b=math.radians(az);vectors.append((tilt,az,np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)])))
    for ident in ('standing_aim_0','standing_aim_4'):
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);picked=[json.loads((O/"motion_search_b.json").read_bytes())["records"][0]["contacts"][8]["contact"]];count=1;cases=[{'contact':c,'poses':[]} for c in picked]
        for f in range(691,812,5):
            read.frame(f);actual,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,actual);assert res<1e-5;parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            for case in cases:
                if case['poses'] and not case['poses'][-1]['valid']:continue
                c=case['contact'];surface,n=sample(c);mount=surface+n*c['offset_m'];valid=[]
                for tilt,az,a in vectors:
                    if f in (691,811) and tilt>25:continue
                    axis=rot@a
                    # Tangency against actual garment helps reduce unnecessary
                    # candidates, but all accepted candidates still use real mesh.
                    if abs(axis@n)>.35:continue
                    for below in (1.85,):
                        bottom=mount-axis*below;pts=cm.lance_points(local,axis,bottom)
                        if pts[:,2].max()>3.03 or pts[:,2].min()<.12:continue
                        if f in (691,811) and (bottom[0]>=mount[0] or bottom[1]<surface[1]-.20):continue
                        bad=probe.collisions(pts,tris,parts)
                        if not bad:valid.append({'tilt':tilt,'azimuth':az,'below':below,'local_axis':a.tolist(),'world_axis':axis.tolist()})
                case['poses'].append({'frame':f,'mount':mount.tolist(),'valid':valid})
            print('## R150 SEARCH',ident,f,'counts',[len(c['poses'][-1]['valid']) for c in cases],'seconds',round(time.time()-began,1),flush=True)
            data={'schema':'r150-right-motion-search/1','records':results+[{'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'qualifying_faces':count,'contacts':cases}],'author_review':'pending','installed':False};out.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
        results.append(data['records'][-1])
    print('## R150 SEARCH COMPLETE',flush=True)
if __name__=='__main__':main()
