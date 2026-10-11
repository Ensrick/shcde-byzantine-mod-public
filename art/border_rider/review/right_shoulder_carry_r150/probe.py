"""Right anatomical surface and complete-motion auditions from protected R147."""
import sys,json,math,time,os
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
from fit_motion import sample

def collisions(points,tris,parts):
    lo=points.min(0);hi=points.max(0);tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
    for name,a,b,t in parts:
        if np.any(hi<a) or np.any(lo>b):continue
        pairs=tree.overlap(t)
        if pairs:return name,len(pairs)
    return None

def surfaces():
    ob=bpy.data.objects['BR_R89_Loop_Fitted_Cloth'];p,t=geo.world(ob);target=np.array([-.245,-.065,2.015]);choices=[]
    for ids in t:
        tri=p[ids];c=tri.mean(0);n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);length=np.linalg.norm(n)
        if length<1e-9:continue
        n/=length
        if -.33<c[0]<-.12 and 1.93<c[2]<2.095 and n[1]>.45 and abs(n[2])<.5:
            choices.append((float(np.linalg.norm(c-target)),{'object':ob.name,'indices':ids.tolist(),'reference_point':c.tolist(),'reference_normal':n.tolist(),'offset_m':.03}))
    chosen=[]
    for score,item in sorted(choices,key=lambda x:x[0]):
        if all(np.linalg.norm(np.array(item['reference_point'])-np.array(a['reference_point']))>.035 for a in chosen):chosen.append(item)
        if len(chosen)==8:break
    assert chosen;return chosen,len(choices)

def orient(rot,option):
    # Torso yaw follows the existing approved full-body turn. Smooth, modest
    # extra diagonal lean as it turns, with no previous failed compensation.
    yaw=math.atan2(rot[1,0],rot[0,0]);amount=math.sin(min(abs(yaw),math.pi)/2)**2
    tilt=math.radians(option['tilt']+option.get('turn_lean',0)*amount);az=math.radians(option['azimuth'])
    return rot@np.array([math.sin(tilt)*math.cos(az),math.sin(tilt)*math.sin(az),math.cos(tilt)])

def main():
    out=O/'audition_a.json';assert not out.exists();bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tri=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];records=[];choices=None;start=time.time()
    for ident in ('standing_aim_0','standing_aim_4','moving_aim_4'):
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691)
        if choices is None:choices,count=surfaces();(O/'surface_selection.json').write_text(json.dumps({'actual_right':True,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'nonzero_qualifying_faces':count,'contacts':choices},indent=2)+'\n',encoding='utf-8')
        options=[]
        for i,contact in enumerate(choices):
            for tilt in (10,15,20,25):
                for az in (-35,-15,5,25):
                    for below in (1.75,1.85):
                        options.append({'contact':contact,'tilt':tilt,'azimuth':az,'below':below,'turn_lean':20,'failures':[]})
        for f in (691,711,731,751,771,791,811):
            read.frame(f);q,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,q);assert res<1e-5;parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            for o in options:
                if o['failures']:continue
                surface,n=sample(o['contact']);mount=surface+n*o['contact']['offset_m'];axis=orient(rot,o);bottom=mount-axis*o['below'];pts=cm.lance_points(local,axis,bottom)
                bad=collisions(pts,tri,parts)
                if pts[:,2].max()>3.03 or pts[:,2].min()<.12:bad=('height',0)
                if f==691 and (mount[0]>=0 or bottom[0]>=mount[0] or bottom[1]<surface[1]-.20):bad=('wrong right flank',0)
                if bad:o['failures'].append({'frame':f,'object':bad[0],'pairs':bad[1]})
            print('## R150 RIGHT PROBE',ident,f,'remaining',sum(not o['failures'] for o in options),'seconds',round(time.time()-start,1),flush=True)
        records.append({'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'options':options,'coarse_pass':any(not o['failures'] for o in options)})
        out.write_text(json.dumps({'schema':'r150-right-surface-audition/1','records':records,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
    print('## R150 RIGHT AUDITION COMPLETE',flush=True)
if __name__=='__main__':main()
