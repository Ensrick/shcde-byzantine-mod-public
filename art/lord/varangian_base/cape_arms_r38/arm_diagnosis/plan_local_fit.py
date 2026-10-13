"""Read-only proposal: precise escaped cloth IDs, original bone-axis inset."""
import bpy
import hashlib
import json
from pathlib import Path
import numpy as np

OWN=Path(__file__).resolve().parent
ROOT=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
VIS=ROOT/'visibility_v1/visibility.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA
    out=ROOT/'local_plan_v1';out.mkdir(parents=True,exist_ok=False)
    vis=json.loads(VIS.read_text()); assert vis['source_sha256']=='cf2dbb7905a9c83be2d3a02f9ea6a91116cf0ad6ae6500388718d7589be1a092'
    rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    plan={}
    for name,raw in vis['source_rows'].items():
        side=name[-1]; shoulder='Shoulder' in name
        ob=bpy.data.objects[name]
        assert ob.data.shape_keys is None, ('Do not fit unidentified inherited shape controls',name)
        assert len(ob.data.vertices)==len(raw['vertices'])
        co=np.array([v.co[:] for v in ob.data.vertices],np.float64)
        assert np.array_equal(co,np.array([v['raw_co'] for v in raw['vertices']],np.float64))
        # Source correspondence and geometry identity have separately been proven
        # across all121 evaluated R34/R37 phases. Keep rear connection cloth held.
        views={'front','quarter','right_quarter','left_side' if side=='l' else 'right_side'}
        seeds={i for row in vis['rows'] if row['object']==name and row['view'] in views
               for i in row['visible_native_vertices']}
        assert seeds
        adjacency={i:set() for i in range(len(co))}
        for polygon in ob.data.polygons:
            for i in polygon.vertices: adjacency[i].update(j for j in polygon.vertices if j!=i)
        ring=set().union(*(adjacency[i] for i in seeds))-seeds
        selected=seeds|ring
        factors={i:(.22 if shoulder else .14)*(1 if i in seeds else .35) for i in selected}
        # Work in mesh coordinates; original rig rest frames are transformed to
        # that frame. Longitudinal projection is not clamped or shortened.
        inv=ob.matrix_world.inverted()
        S=np.array(inv@(rig.matrix_world@rig.data.bones['upperarm_'+side].head_local))
        E=np.array(inv@(rig.matrix_world@rig.data.bones['lowerarm_'+side].head_local))
        W=np.array(inv@(rig.matrix_world@rig.data.bones['hand_'+side].head_local))
        u=(E-S)/np.linalg.norm(E-S); low=(W-E)/np.linalg.norm(W-E)
        expected=co.copy(); edits=[]
        for i in sorted(selected):
            if shoulder or np.dot(co[i]-E,low)<0:A,d=S,u
            else:A,d=E,low
            center=A+np.dot(co[i]-A,d)*d
            q=co[i]+factors[i]*(center-co[i])
            expected[i]=np.asarray(q,np.float32).astype(np.float64)
            edits.append({'vertex_id':i,'persistent_source_id':raw['vertices'][i]['persistent_source_id'],
                          'role':'visible_seed' if i in seeds else 'one_ring_feather',
                          'radial_reduction':factors[i], 'from':co[i].tolist(),'to':expected[i].tolist(),
                          'delta_m':float(np.linalg.norm(expected[i]-co[i]))})
        maximum=max(e['delta_m'] for e in edits)
        bound=.021 if shoulder else .009
        assert maximum<=bound,(name,maximum,bound)
        plan[name]={'seed_ids':sorted(seeds),'feather_ids':sorted(ring),'edits':edits,
                    'original_vertices':len(co),'changed_vertices':len(edits),'max_displacement_m':maximum,
                    'hard_displacement_bound_m':bound,'rest_guides':{'shoulder':S.tolist(),'elbow':E.tolist(),'wrist':W.tolist()},
                    'protected_vertex_ids':sorted(set(range(len(co)))-selected),
                    'protected_fields':'Complement coordinates, all topology/UV/materials/weights/shape metadata/modifiers/bindings remain exact.'}
    assert sha(SOURCE)==SOURCE_SHA
    result={'status':'PROPOSAL ONLY; NO MODEL EDIT OR SAVE', 'source':str(SOURCE),'source_sha256':SOURCE_SHA,
            'recipe_sha256':sha(__file__),'visibility_input':str(VIS),'visibility_sha256':sha(VIS),
            'objects':plan,'limits':'Visible cloth is not automatically a defect. The paired source stills justify these local forward/outer bulges; rear connection faces are excluded from visibility seeds but the one-ring feather can share boundary IDs. Simple radial inset may reopen a seam and must be rejected on visual coverage failure; not a generic shoulder rigging fix. No metal/body/rig/fist/action/material edits authorized here.'}
    (out/'PLAN.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({n:{k:v for k,v in r.items() if k in ('original_vertices','changed_vertices','max_displacement_m','hard_displacement_bound_m')} for n,r in plan.items()},indent=2),flush=True)

if __name__=='__main__':main()
