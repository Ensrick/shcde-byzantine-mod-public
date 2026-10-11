"""Reopened complete half-frame audit of a distinct dense fitting trial."""
import sys,json,os
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/rested_carry_r149')]
import fit_motion,inspect_fitting as read,geometry_reader as geo,propagate as preserve
def main():
    label='g';folder=O;dest=folder/'saved_audit_g.json';assert not dest.exists();bank=json.loads((folder/'fitting_manifest_g.json').read_bytes());results=[]
    for row in bank['sources']:
        if row['id']=='standing_aim_0':
            original=json.loads((O/'saved_audit_f.json').read_bytes());passed=next(r for r in original['records'] if r['id']==row['id']);assert passed['pass'] and passed['candidate_sha256']==row['candidate_sha256'] and read.sha(R/row['candidate'])==row['candidate_sha256'];results.append({**passed,'reused_exact_saved_audit':'saved_audit_f.json'});continue
        path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));sc=bpy.context.scene;read.frame(691)
        for name,digest in row['original_mesh_fingerprints'].items():assert preserve.mesh_digest(bpy.data.objects[name])==digest,name
        actions=preserve.actions();assert all(actions.get(n)==d for n,d in row['original_action_fingerprints'].items());assert read.obj('BR_Spear').hide_render and not read.obj('BR_Spear').visible_camera
        pole=bpy.data.objects[row['new_parts'][0]];guide=bpy.data.objects[row['guide']];excluded=set(row['new_parts']);active=[]
        for f in range(691,812,10):
            read.frame(f)
            for ob in sc.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob.name not in excluded and ob not in active:active.append(ob)
        errors=[];max_height=0.;min_height=99.;seat_error=0.;rigidity=0.;max_gap=0.;first=None;last=None;reference=None
        phases={691+j/2 for j in range(241)}
        windows=[(c['window'][0],c['window'][3]) for c in row['corrections']]
        windows += [(s['path'][0]['frame'],s['path'][-1]['frame']) for s in row.get('dense_segments',[])]
        for a,b in windows:phases.update(a+j/4 for j in range(int((b-a)*4)+1))
        phases=sorted(phases)
        for index,f in enumerate(phases):
            j=int(round((f-691)*2));read.frame(f);p,t=geo.world(pole);tree=BVHTree.FromPolygons(p,t,all_triangles=True);max_height=max(max_height,float(p[:,2].max()));min_height=min(min_height,float(p[:,2].min()));q,_=geo.world(guide);axis=q[1]-q[0];axis/=np.linalg.norm(axis);mount=q[0] if row.get('guide_origin')=='support' else q[0]+axis*row['motion'][j]['below_support_m'];surface,n=fit_motion.sample(row['contact']);expected=surface+n*row['contact']['offset_m'];seat_error=max(seat_error,float(np.linalg.norm(mount-expected)));max_gap=max(max_gap,float(np.linalg.norm(mount-surface)))
            ids=np.linspace(0,len(p)-1,min(48,len(p)),dtype=int);dist=np.linalg.norm(p[ids,None]-p[None,ids],axis=2)
            if reference is None:reference=dist;first=p.copy()
            rigidity=max(rigidity,float(np.max(np.abs(dist-reference))));last=p.copy()
            for ob in active:
                if ob.hide_render or not ob.visible_camera:continue
                other,tri=geo.world(ob)
                if not len(tri) or np.any(p.max(0)<other.min(0)) or np.any(p.min(0)>other.max(0)):continue
                pairs=tree.overlap(BVHTree.FromPolygons(other,tri,all_triangles=True))
                if pairs:errors.append({'frame':f,'object':ob.name,'pairs':len(pairs)})
            if j%60==0:print('## R150 DENSE AUDIT',label,row['id'],f,'crossings',len(errors),flush=True)
        r={'id':row['id'],'candidate_sha256':row['candidate_sha256'],'samples':len(phases),'whole_half_samples':241,'extra_quarter_samples':len(phases)-241,'max_height_m':max_height,'min_height_m':min_height,'max_surface_to_shaft_center_m':max_gap,'max_seating_error_m':seat_error,'max_sampled_rigidity_error_m':rigidity,'loop_geometry_gap_m':float(np.max(np.linalg.norm(last-first,axis=1))),'protected_meshes':len(row['original_mesh_fingerprints']),'protected_actions':len(row['original_action_fingerprints']),'active_original_meshes':[o.name for o in active],'failures':errors,'pass':not errors and max_height<=3.03 and min_height>=.12 and max_gap<=.046 and seat_error<.0015 and rigidity<.00001};results.append(r);dest.write_text(json.dumps({'schema':'r150-right-saved-source-audit/1','records':results,'rigid_body_simulation':False,'independent_horse_clock':'Not certified by these standing-source actions','installed':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R150 DENSE RESULT',label,row['id'],'pass',r['pass'],'height',max_height,'gap',max_gap,'crossings',len(errors),flush=True)
    assert all(r['pass'] for r in results),'Retain failed scenes and audit; do not render as cleared'
if __name__=='__main__':main()
