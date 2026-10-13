"""Original-source radial fit magnitude from actual remaining metal witnesses."""
import bpy
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA
    out=ROOT/'local_plan_v2';out.mkdir(parents=True,exist_ok=False)
    old_path=ROOT/'local_plan_v1/PLAN.json';witness_path=ROOT/'remaining_overlay_v1/WITNESSES.json'
    audit_path=ROOT/'fit_audit_v1/AUDIT.json';motion_path=ROOT/'fit_audit_v1/changed_motion.npz'
    old=json.loads(old_path.read_text());witness=json.loads(witness_path.read_text());audit=json.loads(audit_path.read_text())
    assert old['source_sha256']==audit['source_sha256']==SOURCE_SHA
    assert witness['source_sha256']==audit['candidate_sha256']=='6ecc5e6ef1ba740b3ab77dceabb9b80d535e27e0431c1604029a8509a8dd0caf'
    assert sha(motion_path)==audit['changed_motion_sha256']
    motion=np.load(motion_path,allow_pickle=False);plan={};infeasible=[]
    for name,prior in old['objects'].items():
        ob=bpy.data.objects[name];co=np.array([v.co[:] for v in ob.data.vertices],np.float64)
        assert len(co)==prior['original_vertices'] and ob.data.shape_keys is None
        base={e['vertex_id']:e['radial_reduction'] for e in prior['edits']}
        increments={};proof=[]
        for w in witness['witnesses']:
            if w['cloth_object']!=name:continue
            i=w['native_vertex_id'];f=base.get(i,0)
            if f<=0:
                infeasible.append({'object':name,'vertex':i,'reason':'No measured radial response for newly exposed held vertex'});continue
            fi=int(round((w['frame']-240)*2));P0=motion['source__'+name][fi,i];P1=motion['candidate__'+name][fi,i]
            assert np.linalg.norm(P1-np.array(w['cloth_world']))<1e-7
            n=np.array(w['metal_normal']);Q=np.array(w['metal_world'])
            velocity=(P1-P0)/f
            rate=float(-np.dot(n,velocity));signed=float(np.dot(n,P1-Q))
            if rate<=1e-6:
                infeasible.append({'object':name,'vertex':i,'frame':w['frame'],'target':w['metal_object'],
                                   'reason':'Radial direction cannot enter this actual metal witness plane','normal_inward_rate_m':rate});continue
            required=max(0.,(signed+.0015)/rate)
            increments[i]=max(increments.get(i,0),required)
            proof.append({'vertex_id':i,'frame':w['frame'],'target':w['metal_object'],
                'native_triangle':w['metal_native_triangle_id'],'signed_outside_m':signed,
                'normal_inward_rate_m_per_unit_reduction':rate,'required_extra_reduction':required,
                'requested_inward_normal_clearance_m':.0015})
        assert increments,(name,'Empty witness selection')
        adjacency={i:set() for i in range(len(co))}
        for polygon in ob.data.polygons:
            for i in polygon.vertices:adjacency[i].update(j for j in polygon.vertices if i!=j)
        feather={}
        for i,amount in increments.items():
            for j in adjacency[i]-set(increments):feather[j]=max(feather.get(j,0),amount*.35)
        factors=base.copy()
        for i,amount in {**feather,**increments}.items():factors[i]=base.get(i,0)+amount
        guides=prior['rest_guides'];S,E,W=[np.array(guides[k]) for k in ('shoulder','elbow','wrist')]
        up=(E-S)/np.linalg.norm(E-S);low=(W-E)/np.linalg.norm(W-E)
        edits=[]
        for i,f in sorted(factors.items()):
            if 'Shoulder' in name or np.dot(co[i]-E,low)<0:A,d=S,up
            else:A,d=E,low
            center=A+np.dot(co[i]-A,d)*d
            target=np.asarray(co[i]+f*(center-co[i]),np.float32).astype(np.float64)
            delta=float(np.linalg.norm(target-co[i]));cap=.025 if 'Shoulder' in name else .015
            if delta>cap:
                infeasible.append({'object':name,'vertex':i,'reason':'Actual witness target exceeds author cap',
                                   'delta_m':delta,'cap_m':cap})
            edits.append({'vertex_id':i,'persistent_source_id':next((e['persistent_source_id'] for e in prior['edits'] if e['vertex_id']==i),None),
                          'role':'remaining_overlay_witness' if i in increments else 'witness_feather' if i in feather else 'retained_v1_source_prescription',
                          'radial_reduction':f,'from':co[i].tolist(),'to':target.tolist(),'delta_m':delta})
        plan[name]={'seed_ids':sorted(increments),'feather_ids':sorted(feather),'edits':edits,
            'original_vertices':len(co),'changed_vertices':len(edits),'max_displacement_m':max(e['delta_m'] for e in edits),
            'hard_displacement_bound_m':.025 if 'Shoulder' in name else .015,'rest_guides':guides,
            'protected_vertex_ids':sorted(set(range(len(co)))-set(factors)),
            'actual_surface_witness_equations':proof,
            'protected_fields':'All complements/topology/UV/materials/weights/shape metadata/modifiers/bindings remain exact.'}
    result={'status':'INFEASIBLE WITNESS TARGETS; DO NOT BUILD' if infeasible else 'PROPOSED EXACT ORIGINAL-SOURCE FIT; NO EDIT OR SAVE',
            'source':str(SOURCE),'source_sha256':SOURCE_SHA,'recipe_sha256':sha(__file__),
            'old_plan_sha256':sha(old_path),'witness_sha256':sha(witness_path),'saved_audit_sha256':sha(audit_path),
            'actual_changed_motion_sha256':sha(motion_path),'objects':plan,'infeasible':infeasible,
            'limits':'Native source/candidate response measures a radial direction at actual current posed vertex with fixed skin. Each actual nearby metal witness requests1.5mm inward normal clearance. New absolute coordinates derive from immutable R34, retaining first-fit improvements rather than repeatedly shrinking a candidate. Linear response is diagnostic and the fresh native must validate every predicted witness. Moving normals/partial-face exposure and seam coverage still require actual saved queries and pixels. No whole-arm, metal, rig, fist, action or material mutation.'}
    (out/'PLAN.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'status':result['status'],'objects':{n:{'seeds':len(r['seed_ids']),'changed':r['changed_vertices'],'max_delta_m':r['max_displacement_m']} for n,r in plan.items()},'infeasible':infeasible[:8]},indent=2),flush=True)

if __name__=='__main__':main()
