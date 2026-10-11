"""Supported pole directions along the measured garment tangent plane."""
import sys,json,math,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion as cm
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];row=next(r for r in bank['actions'] if r['id']=='standing_aim_4');bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));read.frame(751);clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,clasp);back=rot@np.array([0.,1.,0.]);parts=[];garments=[]
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
            p,t=geo.world(ob)
            if len(t):
                tree=BVHTree.FromPolygons(p,t,all_triangles=True);parts.append((ob.name,p.min(0),p.max(0),tree))
                if 'Cloth' in ob.name or 'Mantle' in ob.name or 'Warrior_Part_Upper' in ob.name:garments.append((ob.name,tree))
    records=[]
    for x,z in itertools.product((.16,.20,.24),(2.00,2.05,2.10)):
        reference=np.array([x,-.10,z]);seed=rot@reference+off;hits=[]
        for name,tree in garments:
            h=tree.ray_cast(Vector(seed+back*.65),Vector(-back),1.3)
            if h[0] is not None:hits.append((float((np.array(h[0])-seed)@back),name,np.array(h[0]),np.array(h[1])))
        if not hits:records.append({'reference':reference.tolist(),'missing_contact':True});continue
        distance,name,surface,n=max(hits,key=lambda h:h[0]);n=n if n@back>0 else -n;mount=surface+n*.023;up=np.array([0.,0.,1.]);vertical=up-n*(up@n);vertical/=np.linalg.norm(vertical);side=np.cross(n,vertical);valid=[];failures={}
        for angle in range(-75,76,5):
            a=math.radians(angle);axis=vertical*math.cos(a)+side*math.sin(a);bottom=mount-axis*1.6;pts=cm.lance_points(local,axis,bottom)
            if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
            bad=probe.collision(pts,tris,parts)
            if bad:failures[bad[0]]=failures.get(bad[0],0)+1;continue
            valid.append({'angle':angle,'axis':axis.tolist(),'bottom':bottom.tolist(),'top_z':float(pts[:,2].max()),'tilt_world_deg':math.degrees(math.acos(axis[2]))})
        records.append({'reference':reference.tolist(),'object':name,'surface':surface.tolist(),'normal':n.tolist(),'mount':mount.tolist(),'projection_m':distance,'valid':valid,'failures':failures});(O/'tangent_audition.json').write_text(json.dumps({'id':'standing_aim_4','frame':751,'records':records},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 TANGENT',x,z,'clear',len(valid),flush=True)
    (O/'tangent_audition.json').write_text(json.dumps({'id':'standing_aim_4','frame':751,'records':records},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
