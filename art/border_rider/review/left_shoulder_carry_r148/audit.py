"""Reopen fitted sources and check actual whole/half-frame equipped geometry."""
import sys,json,os
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136')]
import inspect_fitting as read,geometry_reader as geo,propagate as preserve
def main():
    bank=json.loads((O/'fitting_manifest.json').read_bytes());cal=json.loads((P/'calibration.json').read_bytes());records=[];smoke=os.environ.get('R148_SMOKE')=='1';prior=json.loads((O/'failed_audit_d.json').read_bytes()) if (O/'failed_audit_d.json').exists() else None
    for row in bank['sources']:
        src=R/row['source'];candidate=R/row['candidate'];assert read.sha(src)==row['source_sha256'];assert read.sha(candidate)==row['candidate_sha256']
        if prior and row['id'].endswith('_0'):
            cached=next(r for r in prior['sources'] if r['id']==row['id']);assert cached['candidate_sha256']==row['candidate_sha256'] and cached['pass'];record=dict(cached);record['unchanged_exact_candidate_audit_reused']={'path':'failed_audit_d.json','sha256':read.sha(O/'failed_audit_d.json')};records.append(record);continue
        bpy.ops.wm.open_mainfile(filepath=str(candidate));sc=bpy.context.scene
        if not smoke:
            for n,h in row['original_mesh_fingerprints'].items():assert preserve.mesh_digest(bpy.data.objects[n])==h
            actions=preserve.actions();assert all(actions.get(n)==h for n,h in row['original_action_fingerprints'].items())
        assert read.obj('BR_Spear').hide_render and not read.obj('BR_Spear').visible_camera
        new=[bpy.data.objects[n] for n in row['new_parts']];lance=new[0];active=[]
        for f in range(691,812,10):
            read.frame(f)
            for ob in sc.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera and ob not in new and ob not in active:active.append(ob)
        horse=read.obj('Kenchoo_Body_CC0_Gaits_PROOF');horses=[]
        for f in range(691,812,5):
            read.frame(f);p,t=geo.world(horse);horses.append((p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
        failures=[];rigidity=0.;root=None;crossed=0;tips=[]
        phases=(list(range(691,812,10))+list(range(750,764))) if smoke else [691+step/2 for step in range(241)]
        for f in phases:
            read.frame(f);p,t=geo.world(lance);tree=BVHTree.FromPolygons(p,t,all_triangles=True);dist=np.linalg.norm(p[:,None]-p[None,:],axis=2)
            if root is None:root=dist
            rigidity=max(rigidity,float(np.max(np.abs(dist-root))))
            for ob in active:
                if ob.hide_render or not ob.visible_camera:continue
                q,qt=geo.world(ob)
                if np.any(p.max(0)<q.min(0)) or np.any(p.min(0)>q.max(0)):continue
                pairs=tree.overlap(BVHTree.FromPolygons(q,qt,all_triangles=True))
                if pairs:failures.append({'frame':f,'object':ob.name,'pairs':len(pairs),'test':'equipped_lance'})
            for ob in ([] if smoke else new):
                q,qt=geo.world(ob);lo=q.min(0);hi=q.max(0);gear_tree=BVHTree.FromPolygons(q,qt,all_triangles=True)
                for j,(hlo,hhi,htree) in enumerate(horses):
                    crossed+=1
                    if np.any(hi<hlo) or np.any(lo>hhi):continue
                    pairs=gear_tree.overlap(htree)
                    if pairs:failures.append({'frame':f,'horse_phase':691+j*5,'object':ob.name,'pairs':len(pairs),'test':'independent_horse'})
            tips.append(p[np.argmax(p[:,2])])
        record={'id':row['id'],'candidate_sha256':row['candidate_sha256'],'protected_meshes':0 if smoke else len(row['original_mesh_fingerprints']),'protected_actions':0 if smoke else len(row['original_action_fingerprints']),'whole_half_frames':len(phases),'independent_horse_pairings':crossed,'rigidity_error_m':rigidity,'loop_tip_gap_m':float(np.linalg.norm(tips[-1]-tips[0])),'original_geometry_material_uv_key_action_data_preserved':not smoke,'active_original_meshes':[o.name for o in active],'failures':failures,'pass':not failures and rigidity<.00001,'limitations':'Finite equipped samples and independently timed native horse poses. Intended mount/cloth contact is not free-body/cloth physics or sprite-layer proof.'};records.append(record);(O/('smoke_e.json' if smoke else 'saved_audit.json')).write_text(json.dumps({'schema':'r148-reopened-source-audit/1','sources':records,'installed':False},indent=2)+'\n',encoding='utf-8',newline='\n');print('## R148 AUDIT',row['id'],'failures',len(failures),'rigidity',rigidity,flush=True);assert read.sha(src)==row['source_sha256'];assert read.sha(candidate)==row['candidate_sha256']
    assert all(r['pass'] for r in records),[(r['id'],r['failures'][:5]) for r in records if not r['pass']]
if __name__=='__main__':main()
