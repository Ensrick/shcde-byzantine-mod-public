"""Test fixed, anatomically directed carry; reject wrong-flank candidates.

The full shaft follows the measured torso, not a vibrating garment normal.
Its small collar remains on the actual visible back surface. No body edits.
"""
import sys,json,math,time
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144')]
import fit_motion as fm,probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
def main():
    dest=O/'direct_rest_g.json';assert not dest.exists();contact=json.loads((O/'surface.json').read_bytes());contact['offset_m']=.035
    raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tris=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());row=next(r for r in bank['actions'] if r['id']=='standing_aim_0');src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));candidates=[]
    for tilt in (30,35,40,45,50):
        for az in (-45,-30,-15):
            a=math.radians(tilt);b=math.radians(az);axis=np.array([math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)])
            for below in (1.6,1.75,1.9):candidates.append({'tilt':tilt,'azimuth':az,'local_axis':axis.tolist(),'below':below,'failures':[]})
    poses=[];began=time.time()
    for f in range(691,812,5):
        read.frame(f);surface,n=fm.sample(contact);mount=surface+n*.035;clasp,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,clasp);assert res<1e-5;parts=[]
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        for candidate in candidates:
            axis=rot@np.array(candidate['local_axis']);bottom=mount-axis*candidate['below'];pts=cm.lance_points(local,axis,bottom);bad=probe.collision(pts,tris,parts)
            if pts[:,2].max()>3.27 or pts[:,2].min()<.14:bad=('height',0)
            if f==691 and (bottom[0]>=0 or bottom[1]<=surface[1]):bad=('wrong flank/back direction',0)
            if bad:candidate['failures'].append({'frame':f,'object':bad[0],'pairs':bad[1]})
        poses.append({'frame':f,'mount':mount.tolist(),'rotation':rot.tolist()});print('## R149 DIRECT',f,'complete fixed fits',sum(not c['failures'] for c in candidates),'seconds',round(time.time()-began,1),flush=True)
        dest.write_text(json.dumps({'id':row['id'],'source':row['candidate'],'source_sha256':row['candidate_sha256'],'contact':contact,'poses':poses,'candidates':candidates,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8',newline='\n')
    clear=[c for c in candidates if not c['failures']]
    # Prefer the requested low top and the shaft nearer the horse's flank,
    # rather than minimizing its angle to the sky.
    selected=min(clear,key=lambda c:abs(c['tilt']-40)*.02+abs(c['azimuth']+30)*.005+abs(c['below']-1.75)) if clear else None
    data=json.loads(dest.read_bytes());data['selected']=selected;data['coarse_pass']=selected is not None;dest.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n');print('## R149 DIRECT RESULT',selected,flush=True)
if __name__=='__main__':main()
