"""Frozen failed-phase mount and margin diagnostics, no source writes."""
import sys,json,collections,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import solve_collision as solve,carry_motion as cm,inspect_fitting as read,geometry_reader as geo,body_frame,shoulder_socket as socket
def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(r for r in bank['actions'] if r['id']=='standing_aim_4');src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];axes=solve.directions();out=[]
    read.frame(691);p,t=geo.world(read.obj('Warrior_Part_Upper'));definition=socket.identify(p,t);tri=p[definition['indices']];normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);definition['reverse_winding']=float(normal@np.array(definition['reference_normal']))<0;(O/'socket.json').write_text(json.dumps(definition,indent=2)+'\n',encoding='utf-8',newline='\n');print('## R148 socket',definition,flush=True)
    for f in (691,728,735,751,781):
        read.frame(f);actual,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,actual);parts=[]
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        for offset in (.12,.18,.24,.30):
            d=dict(definition);d['offset_m']=offset;p,_=geo.world(read.obj('Warrior_Part_Upper'));mount,surface,normal=socket.sample(p,d);counts=collections.Counter();clear=[];hardclear=[]
            for j,axis in enumerate(axes):
                bottom=mount-axis*.78;p=cm.lance_points(local,axis,bottom);tree=BVHTree.FromPolygons(p,tris,all_triangles=True);bad=False;margin=False
                for name,lo,hi,bvh in parts:
                    if np.any(p.max(0)<lo) or np.any(p.min(0)>hi):continue
                    if tree.overlap(bvh):counts['crossing '+name]+=1;bad=True;break
                if not bad:
                    hardclear.append(j)
                    for name,lo,hi,bvh in parts:
                        for q in np.linspace(bottom,mount+axis*.3,25):
                            if np.any(q<lo-.025) or np.any(q>hi+.025):continue
                            hit=bvh.find_nearest(Vector(q))
                            if hit[0] is not None and hit[3]<.025:counts['margin '+name]+=1;margin=True;break
                        if margin:break
                    if not margin:clear.append(j)
            out.append({'frame':f,'offset':offset,'mount':mount.tolist(),'surface':surface.tolist(),'hard_clear_axes':hardclear,'margin_clear_axes':clear,'failures':dict(counts)});print('## R148 DIAG',f,offset,mount.round(3).tolist(),'hard',len(hardclear),'margin',len(clear),flush=True)
    (O/'surface_diagnostics.json').write_text(json.dumps({'sources':[{'path':row['candidate'],'sha256':row['candidate_sha256']}],'records':out},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
