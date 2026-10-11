"""Reopen exact native sources: flank ownership, rigid shaft, contact, actors."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import probe,inspect_fitting as read,geometry_reader as geo,body_frame,propagate as preserve
from preservation_contract_g import material,host

def regression(row,reference):
    bpy.ops.wm.open_mainfile(filepath=str(R/row['candidate']));tack=bpy.data.objects['BR_R89_Display_BR_Tack'];read.frame(691);tref,_=geo.world(tack);values=[]
    for f in (691,711,731,751,771,791,811):
        read.frame(f);p,_=geo.world(bpy.data.objects[row['guide']]);axis=p[1]-p[0];axis/=np.linalg.norm(axis);bottom=p[0]-axis*1.85 if row.get('guide_origin')=='support' else p[0];current,_=geo.world(tack);rot,off,res=body_frame.fit(tref,current);local=rot.T@(bottom-off);values.append({'frame':f,'horse_reference_bottom':local.tolist()})
    return {'candidate_sha256':read.sha(R/row['candidate']),'samples':values,'right_flank_pass':all(v['horse_reference_bottom'][0]<-.3 for v in values),'raised_pass':all(v['horse_reference_bottom'][2]>.8 for v in values),'anchor_error':max(float(np.linalg.norm(np.array(v['horse_reference_bottom'])-reference)) for v in values)}

def main():
    out=O/'saved_audit.json';assert not out.exists();bank=json.loads((O/'fitting_manifest.json').read_bytes());old=json.loads((R/'art/border_rider/review/right_shoulder_carry_r150/fitting_manifest_g.json').read_bytes())['sources'][0];red=regression(old,np.array(bank['sources'][0]['lower_reference']));assert not red['right_flank_pass'] and not red['raised_pass'],'Actual R150 must fail current requirement';results=[]
    for row in bank['sources']:
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));read.frame(691);hosts={n:host(bpy.data.objects[n]) for n in row['original_mesh_fingerprints']};mats={m.name:material(m) for m in bpy.data.materials};native={}
        for f in (691,706,721,736,751,766,781,796,811):
            read.frame(f);native[f]={n:hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest() for n in hosts if not bpy.data.objects[n].hide_render and bpy.data.objects[n].visible_camera}
        path=R/row['candidate'];assert read.sha(path)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));read.frame(691);assert all(host(bpy.data.objects[n])==v for n,v in hosts.items());assert all(material(bpy.data.materials[n])==v for n,v in mats.items());assert all(preserve.mesh_digest(bpy.data.objects[n])==v for n,v in row['original_mesh_fingerprints'].items());actions=preserve.actions();assert all(actions.get(n)==v for n,v in row['original_action_fingerprints'].items())
        for f,poses in native.items():
            read.frame(f);assert all(hashlib.sha256(geo.world(bpy.data.objects[n])[0].astype('<f4').tobytes()).hexdigest()==v for n,v in poses.items())
        read.frame(691);tack=bpy.data.objects['BR_R89_Display_BR_Tack'];tref,_=geo.world(tack);pole=bpy.data.objects[row['new_parts'][0]];active=[]
        for f in range(691,812,10):
            read.frame(f)
            for ob in bpy.context.scene.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob.name not in row['new_parts'] and ob not in active:active.append(ob)
        errors=[];anchor_error=0.;max_contact=0.;max_height=0.;min_height=99.;rigidity=0.;reference=None;first=None;last=None;bottoms=[]
        for j in range(481):
            f=691+j/4;read.frame(f);p,t=geo.world(pole);guide,_=geo.world(bpy.data.objects[row['guide']]);axis=guide[1]-guide[0];axis/=np.linalg.norm(axis);bottom=guide[0];cur,_=geo.world(tack);rot,off,res=body_frame.fit(tref,cur);local=rot.T@(bottom-off);anchor_error=max(anchor_error,float(np.linalg.norm(local-np.array(row['lower_reference']))));bottoms.append(local.tolist());max_height=max(max_height,float(p[:,2].max()));min_height=min(min_height,float(p[:,2].min()));parts=[]
            for ob in active:
                if ob.hide_render or not ob.visible_camera:continue
                other,tri=geo.world(ob)
                if len(tri):parts.append((ob.name,other.min(0),other.max(0),BVHTree.FromPolygons(other,tri,all_triangles=True)))
            hit=probe.collisions(p,t,parts)
            if hit:errors.append({'frame':f,'collisions':hit})
            seat=bottom+axis*((1.98-bottom[2])/axis[2]);cp,ct=geo.world(bpy.data.objects['BR_R89_Loop_Fitted_Cloth']);tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);_,_,_,d=tree.find_nearest(Vector(seat));max_contact=max(max_contact,d);dist=np.linalg.norm(p[:,None]-p[None,:],axis=2)
            if reference is None:reference=dist;first=p.copy()
            rigidity=max(rigidity,float(np.max(np.abs(reference-dist))));last=p
            if j%120==0:print('## R151 AUDIT',row['id'],f,'hits',len(errors),'anchor_error',anchor_error,flush=True)
        result={'id':row['id'],'candidate_sha256':row['candidate_sha256'],'samples':481,'lower_anchor':row['lower_reference'],'max_horse_frame_lower_error_m':anchor_error,'lower_x_range_m':[min(v[0] for v in bottoms),max(v[0] for v in bottoms)],'lower_z_range_m':[min(v[2] for v in bottoms),max(v[2] for v in bottoms)],'max_upper_cloth_distance_m':max_contact,'max_height_m':max_height,'min_height_m':min_height,'max_rigidity_error_m':rigidity,'loop_gap_m':float(np.max(np.linalg.norm(last-first,axis=1))),'original_meshes':len(hosts),'original_materials':len(mats),'original_actions':len(row['original_action_fingerprints']),'original_evaluated_body_poses':9,'failures':errors,'pass':not errors and anchor_error<.001 and max_contact<.095 and rigidity<.00001};results.append(result);out.write_text(json.dumps({'schema':'r151-native-quarter-audit/1','R150_RED':red,'records':results,'horse_clock_coverage':'Matched stationary source only; independent riding/upper clocks not certified','author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8');print('## R151 RESULT',row['id'],result['pass'],len(errors),flush=True)
    assert all(r['pass'] for r in results),'Failed native trials preserved; do not promote'
if __name__=='__main__':main()
