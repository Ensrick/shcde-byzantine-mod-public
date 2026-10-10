"""Small complete moving-rear carry audition with actual equipped geometry."""
import sys,json,itertools,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146';sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import probe,carry_motion as cm,body_frame,inspect_fitting as read,geometry_reader as geo
def main():
    bank=json.loads((O/'fitting_manifest.json').read_bytes());row=next(r for r in bank['sources'] if r['id']=='moving_aim_4');src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));ref=np.load(P/'_work/body_reference.npz')['points'];raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];poses=[];allparts=[];active=[]
    for f in range(691,812,5):
        read.frame(f)
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob not in active:active.append(ob)
    for f in range(691,812):
        read.frame(f);p,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,_=body_frame.fit(ref,p);poses.append({'frame':f,'rotation':rot.tolist(),'translation':off.tolist()});parts=[]
        for ob in active:
            if ob.hide_render or not ob.visible_camera:continue
            p,t=geo.world(ob)
            if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        allparts.append(parts)
    results=[]
    for ly,below in itertools.product((.04,.08,.10,.12,.16),(.68,.55,.45)):
        option=dict(row['option']);option['lean_y']=ly;option['below']=below;support,axes,bottom=probe.trajectory(poses,option);bad=[]
        for i,parts in enumerate(allparts):
            p=cm.lance_points(local,axes[i],bottom[i]);tree=BVHTree.FromPolygons(p,tris,all_triangles=True)
            for name,lo,hi,bvh in parts:
                if np.any(p.max(0)<lo) or np.any(p.min(0)>hi):continue
                pairs=tree.overlap(bvh)
                if pairs:bad.append({'frame':691+i,'part':name,'pairs':len(pairs)})
        results.append({'option':option,'failures':bad});print('## R148 moving probe',ly,below,'failures',len(bad),flush=True)
    valid=[r for r in results if not r['failures']];(O/'moving_probe.json').write_text(json.dumps({'source':row['source'],'source_sha256':row['source_sha256'],'sources_per_option':121,'options':results},indent=2)+'\n',encoding='utf-8',newline='\n')
    if valid:
        chosen=min(valid,key=lambda r:(-r['option']['below'],abs(r['option']['lean_y']-.16)))['option'];(O/'moving_chosen.json').write_text(json.dumps(chosen,indent=2)+'\n',encoding='utf-8',newline='\n');print('## R148 moving chosen',chosen,flush=True)
    assert valid,'No fixed moving carry clears this bounded audition'
if __name__=='__main__':main()
