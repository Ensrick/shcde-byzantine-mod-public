"""Short supporting leather-loop clearance, no long offset connectors."""
import sys,json,math,itertools
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(r for r in bank['actions'] if r['id']=='standing_aim_4');raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];search=json.loads((O/'surface_search.json').read_bytes());bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));read.frame(751);parts=[];out=[]
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
            p,t=geo.world(ob)
            if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
    for item in search['records']:
        surface=np.array(item['surface']);n=np.array(item['normal']);up=np.array([0.,0.,1.]);vertical=up-n*(up@n);vertical/=np.linalg.norm(vertical);side=np.cross(n,vertical);valid=[]
        for offset,angle in itertools.product((.035,.045),range(-60,61,10)):
            a=math.radians(angle);axis=vertical*math.cos(a)+side*math.sin(a);mount=surface+n*offset;bottom=mount-axis*1.6;pts=cm.lance_points(local,axis,bottom)
            if pts[:,2].max()>3.27 or pts[:,2].min()<.14:continue
            if probe.collision(pts,tris,parts):continue
            valid.append({'angle':angle,'offset_m':offset,'axis':axis.tolist(),'below':1.6,'top_z':float(pts[:,2].max()),'tilt_world_deg':math.degrees(math.acos(axis[2]))})
        if valid:out.append({**item,'valid':valid});print('## R149 SHORT LOOP',item['indices'],'clear',len(valid),'minimum tilt',min(v['tilt_world_deg'] for v in valid),flush=True)
    (O/'short_loop_audition.json').write_text(json.dumps({'id':'standing_aim_4','frame':751,'sources':len(search['records']),'clear_contacts':out},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 SHORT DONE',len(out),'contacts',flush=True)
if __name__=='__main__':main()
