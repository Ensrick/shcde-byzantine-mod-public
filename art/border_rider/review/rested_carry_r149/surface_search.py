"""Find actual exposed left-upper-back faces and pole tangencies."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion as cm
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];row=next(r for r in bank['actions'] if r['id']=='standing_aim_4');bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));read.frame(751);clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,clasp);parts=[];garments=[];candidates=[]
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
            p,t=geo.world(ob)
            if not len(t):continue
            tree=BVHTree.FromPolygons(p,t,all_triangles=True);parts.append((ob.name,p.min(0),p.max(0),tree))
            if not ('Cloth' in ob.name or 'Mantle' in ob.name or 'Warrior_Part_Upper' in ob.name):continue
            garments.append((ob.name,tree));lp=(p-off)@rot
            for ids in t:
                tri=p[ids];center=tri.mean(0);lc=lp[ids].mean(0);n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);length=np.linalg.norm(n)
                if length<1e-9:continue
                n/=length;ln=n@rot
                if .02<lc[0]<.30 and -.23<lc[1]<.06 and 1.96<lc[2]<2.14 and ln[1]>.35 and abs(n[2])<.65:
                    score=np.linalg.norm(lc-np.array([.17,-.15,2.06]))
                    candidates.append((score,ob.name,[int(v) for v in ids],center,n,lc))
    chosen=[]
    for rowc in sorted(candidates,key=lambda c:c[0]):
        score,name,ids,center,n,lc=rowc
        if any(np.linalg.norm(center-c[3])<.022 for c in chosen):continue
        exposed=True
        for gn,gt in garments:
            h=gt.ray_cast(Vector(center+n*.6),Vector(-n),.599)
            if h[0] is not None and np.linalg.norm(np.array(h[0])-center)>.012:exposed=False;break
        if not exposed:continue
        chosen.append(rowc)
        if len(chosen)==24:break
    records=[];print('## R149 SEARCH',len(candidates),'faces,',len(chosen),'exposed contacts',flush=True)
    for score,name,ids,surface,n,lc in chosen:
        mount=surface+n*.023;up=np.array([0.,0.,1.]);vertical=up-n*(up@n);vertical/=np.linalg.norm(vertical);side=np.cross(n,vertical);valid=[];failures={}
        for angle in range(-80,81,5):
            a=math.radians(angle);axis=vertical*math.cos(a)+side*math.sin(a);bottom=mount-axis*1.6;pts=cm.lance_points(local,axis,bottom)
            if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
            bad=probe.collision(pts,tris,parts)
            if bad:failures[bad[0]]=failures.get(bad[0],0)+1;continue
            valid.append({'angle':angle,'axis':axis.tolist(),'bottom':bottom.tolist(),'top_z':float(pts[:,2].max()),'tilt_world_deg':math.degrees(math.acos(axis[2]))})
        records.append({'score':float(score),'object':name,'indices':ids,'local_surface':lc.tolist(),'surface':surface.tolist(),'normal':n.tolist(),'mount':mount.tolist(),'valid':valid,'failures':failures});(O/'surface_search.json').write_text(json.dumps({'id':'standing_aim_4','frame':751,'matching_faces':len(candidates),'exposed_contacts':len(chosen),'records':records},indent=2)+'\n',encoding='utf-8',newline='\n')
        if valid:print('## R149 FOUND',name,ids,'local',lc.round(3).tolist(),'clear',len(valid),flush=True)
    print('## R149 SEARCH DONE',sum(len(r['valid']) for r in records),'clear directions',flush=True)
if __name__=='__main__':main()
