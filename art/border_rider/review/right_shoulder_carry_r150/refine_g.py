"""Quarter-phase regression for the last rear-recovery crossing."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/rested_carry_r149')]
import probe,inspect_fitting as read,geometry_reader as geo,carry_motion as cm,body_frame
from fit_motion import sample
from refine_f import axis as previous
from refine_d import weight

def axis(row,f,delta):
    v,below=previous(row,f);t=math.acos(np.clip(v[2],-1,1))+math.radians(delta)*weight(f,[785,788.5,791.5,796]);a=math.atan2(v[1],v[0]);return np.array([math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)]),below

def main():
    dest=O/'quarter_refine_g.json';assert not dest.exists();row=next(r for r in json.loads((O/'refined_f.json').read_bytes())['records'] if r['id']=='standing_aim_4');src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));raw=np.load(P/'_work/canonical_lance.npz');local=raw['points'];tri=raw['triangles'];ref=np.load(P/'_work/body_reference.npz')['points'];choices=[{'delta':d,'failures':[]} for d in (-3,-2,-1,0,1,2,3,4,5)]
    for j in range(45):
        f=785+j/4;read.frame(f);surface,n=sample(row['contact']);mount=surface+n*row['contact']['offset_m'];cur,_=geo.world(bpy.data.objects['BR_R89_Chest_Clasp']);rot,off,res=body_frame.fit(ref,cur);parts=[]
        for ob in bpy.context.scene.objects:
            if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                p,t=geo.world(ob)
                if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        for c in choices:
            if c['failures']:continue
            a,below=axis(row,f,c['delta']);a=rot@a;points=cm.lance_points(local,a,mount-a*below);bad=probe.collisions(points,tri,parts)
            if points[:,2].max()>3.03 or points[:,2].min()<.12:bad=('height',0)
            if bad:c['failures'].append({'frame':f,'object':bad[0],'pairs':bad[1]})
    clear=[c for c in choices if not c['failures']];chosen=min(clear,key=lambda c:abs(c['delta'])) if clear else None
    dest.write_text(json.dumps({'id':row['id'],'window':[785,788.5,791.5,796],'choices':choices,'chosen':chosen,'samples':45,'author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8');print('## R150 QUARTER FIT',chosen,flush=True);assert chosen
if __name__=='__main__':main()
