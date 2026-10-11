"""Audition lower pole against the exposed garment, not a buried cloth triangle."""
import sys,json,math,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,torso_contact as contact,inspect_fitting as read,geometry_reader as geo,body_frame,carry_motion as cm
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];records=[]
    for ident in ('standing_aim_0','standing_aim_4'):
        row=next(r for r in bank['actions'] if r['id']==ident);bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']))
        for f in (691,751):
            read.frame(f);clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,clasp);mount,attachment=contact.exposed(rot,off);parts=[]
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            valid=[];failures={}
            for below,tilt,az in itertools.product((1.6,1.75),range(5,71,5),range(-180,180,10)):
                a=math.radians(tilt);b=math.radians(az);laxis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);axis=rot@laxis;bottom=mount-axis*below;pts=cm.lance_points(local,axis,bottom)
                if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
                bad=probe.collision(pts,tris,parts)
                if bad:failures[bad[0]]=failures.get(bad[0],0)+1;continue
                valid.append({'below':below,'tilt':tilt,'azimuth':az,'local_axis':laxis.tolist(),'world_axis':axis.tolist(),'bottom':bottom.tolist(),'top_z':float(pts[:,2].max())})
            records.append({'id':ident,'frame':f,'mount':mount.tolist(),'contact':attachment,'rotation':rot.tolist(),'valid':valid,'failures':failures});(O/'torso_audition.json').write_text(json.dumps({'records':records},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 TORSO',ident,f,'mount',mount.round(3).tolist(),'projection',round(attachment['projection_distance_m'],3),'clear',len(valid),'lowest tilt',min((v['tilt'] for v in valid),default=None),flush=True)
if __name__=='__main__':main()
