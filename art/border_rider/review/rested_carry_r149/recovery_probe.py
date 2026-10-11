"""Bounded secondary pole motion only; reproduce failed native recovery."""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import fit_motion as fm,probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
def main():
    dest=O/'recovery_probe_i.json';assert not dest.exists();base=json.loads((O/'direct_rest_g.json').read_bytes());raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];bpy.ops.wm.open_mainfile(filepath=str(R/base['source']));options=[]
    for tilt in (50,52.5,55,57.5,60):
        for az in (-55,-50,-45,-40,-35):
            a=math.radians(tilt);b=math.radians(az);options.append({'tilt':tilt,'azimuth':az,'local_axis':[math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)],'failures':[]})
    for j in range(39):
        f=781+j/2;read.frame(f);surface,n=fm.sample(base['contact']);mount=surface+n*.035;clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,clasp);parts=[]
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        for option in options:
            axis=rot@np.array(option['local_axis']);pts=cm.lance_points(local,axis,mount-axis*1.75);bad=probe.collision(pts,tris,parts)
            if pts[:,2].max()>3.27 or pts[:,2].min()<.14:bad=('height',0)
            if bad:option['failures'].append({'frame':f,'object':bad[0],'pairs':bad[1]})
        if j%10==0:print('## R149 RECOVERY',f,'surviving',sum(not v['failures'] for v in options),flush=True)
    clear=[v for v in options if not v['failures']];selected=min(clear,key=lambda v:abs(v['tilt']-50)+abs(v['azimuth']+45)) if clear else None
    dest.write_text(json.dumps({'source':base['source'],'source_sha256':base['source_sha256'],'samples':39,'options':options,'selected':selected,'installed':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 RECOVERY RESULT',selected,flush=True)
if __name__=='__main__':main()
