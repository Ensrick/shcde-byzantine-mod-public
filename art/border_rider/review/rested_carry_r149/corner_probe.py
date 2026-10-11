"""Actual exposed lateral left shoulder, not the centre-back cloth fold."""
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
    for reference in ((.32,-.16,2.08),(.34,-.20,2.12),(.30,-.16,2.04)):
        seed=rot@np.array(reference)+off;hits=[]
        for name,tree in garments:
            h=tree.ray_cast(Vector(seed+back*.65),Vector(-back),1.3)
            if h[0] is not None:hits.append((float((np.array(h[0])-seed)@back),name,np.array(h[0]),np.array(h[1])))
        if not hits:records.append({'reference':reference,'missing_contact':True});continue
        distance,name,surface,normal=max(hits,key=lambda h:h[0]);normal=normal if normal@back>0 else -normal;mount=surface+normal*.023;valid=[];failures={}
        for tilt,az in itertools.product(range(0,76,5),range(-180,180,10)):
            if tilt==0 and az!=-180:continue
            a=math.radians(tilt);b=math.radians(az);laxis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);axis=rot@laxis;bottom=mount-axis*1.60;pts=cm.lance_points(local,axis,bottom)
            if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
            bad=probe.collision(pts,tris,parts)
            if bad:failures[bad[0]]=failures.get(bad[0],0)+1;continue
            valid.append({'tilt':tilt,'azimuth':az,'local_axis':laxis.tolist(),'world_axis':axis.tolist(),'bottom':bottom.tolist(),'top_z':float(pts[:,2].max())})
        records.append({'reference':reference,'object':name,'surface':surface.tolist(),'normal':normal.tolist(),'mount':mount.tolist(),'projection_m':distance,'valid':valid,'failures':failures});(O/'corner_audition.json').write_text(json.dumps({'id':'standing_aim_4','frame':751,'records':records},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 CORNER',reference,'surface',surface.round(3).tolist(),'clear',len(valid),flush=True)
    (O/'corner_audition.json').write_text(json.dumps({'id':'standing_aim_4','frame':751,'records':records},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
