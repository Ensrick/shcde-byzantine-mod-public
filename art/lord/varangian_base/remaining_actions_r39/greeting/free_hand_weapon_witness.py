"""Offline free-left-fist versus actual mace, from the red observer arrays.

The supporting right fist is excluded by verified original hand vertex weights.
Initial intentional left grip is disclosed; it is not a universal exemption.
Inclusive edge/triangle points are not closed-volume or coplanar certification.
"""
from pathlib import Path
import argparse,ast,hashlib,json
import numpy as np
HELPER=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/cape_arms_r38/fold002_audit/full121/audit.py')
EXPECTED_HELPER='d057cd7ad63653cbc704936f1c3de8280e39049df524ad3f28e552cb42038400'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    assert not args.out.exists();args.out.mkdir(parents=True,exist_ok=False)
    root=args.capture;receipt=json.loads((root/'CAPTURE.json').read_text())
    original=json.loads((root/'ORIGINAL_SOURCE.json').read_text())
    assert receipt['status'].startswith('RED')
    names=['Lord_R30_Original_Closed_Hands','Lord_Mace']
    for name in names+['ORIGINAL_SOURCE']:
        filename=name+'.npz' if name in names else name+'.json'
        assert sha(root/filename)==receipt['files'][filename]['sha256']
    assert sha(HELPER)==EXPECTED_HELPER
    syntax=ast.parse(HELPER.read_text(encoding='utf-8'))
    method=next(n for n in syntax.body if isinstance(n,ast.FunctionDef) and n.name=='points')
    namespace={'np':np};exec(compile(ast.Module(body=[method],type_ignores=[]),str(HELPER),'exec'),namespace)
    points=namespace['points'];data={}
    for name in names:
        with np.load(root/(name+'.npz'),allow_pickle=False) as file:
            data[name]=dict(world=file['world'],triangles=file['triangles'])
    hands=data[names[0]];mace=data[names[1]];metadata=original['raw'][names[0]]
    assert metadata['raw_to_evaluated_vertex_identity_verified'],'Left hand cannot be selected through unverified raw vertex IDs'
    weights=np.asarray([sum(w for n,w in row.items() if n.endswith('_l')) for row in metadata['weights']])
    left_ids=np.where(np.min(weights[hands['triangles']],axis=1)>.999)[0]
    assert len(left_ids)>0 and len(left_ids)<len(hands['triangles']),'Left/right hand separation did not identify distinct original hand faces'
    records=[];native=[]
    for phase in range(565):
        hv=hands['world'][phase];mv=mace['world'][phase]
        hand_triangles=hv[hands['triangles'][left_ids]]
        mace_triangles=mv[mace['triangles']]
        # Frozen points() tolerates dimensionless 1e-7 segment/barycentric
        # excursions. Convert that to a conservative measured world allowance;
        # a fixed 1 nm box padding could prune an inclusively accepted pair.
        maximum_edge=max(float(np.max(np.linalg.norm(t-np.roll(t,1,axis=1),axis=2)))
                         for t in (hand_triangles,mace_triangles))
        broadphase_pad=6e-7*maximum_edge+1e-12
        hmin=hand_triangles.min(axis=(0,1));hmax=hand_triangles.max(axis=(0,1))
        mmin=mace_triangles.min(axis=1);mmax=mace_triangles.max(axis=1)
        indices=np.where(np.all((mmax>=hmin-broadphase_pad)&(mmin<=hmax+broadphase_pad),axis=1))[0]
        contacts=[]
        for hand_id,triangle in zip(left_ids,hand_triangles):
            low=triangle.min(axis=0);high=triangle.max(axis=0)
            nearby=indices[np.all((mmax[indices]>=low-broadphase_pad)&(mmin[indices]<=high+broadphase_pad),axis=1)]
            for mace_id in nearby:
                intersections=points(triangle,mace_triangles[mace_id])
                if intersections:
                    contacts.append(dict(hand_triangle_id=int(hand_id),mace_triangle_id=int(mace_id),world_points_m=intersections))
        record=dict(frame=phase/2,broadphase_allowance_m=broadphase_pad,
                    inclusive_face_pairs=[[p['hand_triangle_id'],p['mace_triangle_id']] for p in contacts],count=len(contacts))
        records.append(record)
        if phase%12==0:native.append(dict(frame=phase/2,witnesses=contacts))
    entry=set(map(tuple,records[0]['inclusive_face_pairs']))
    for row in records:row['new_face_pairs_vs_entry']=[list(p) for p in sorted(set(map(tuple,row['inclusive_face_pairs']))-entry)]
    (args.out/'ALL_HALF_PHASES.json').write_text(json.dumps(records),encoding='utf-8')
    (args.out/'NATIVE_48_WITNESSES.json').write_text(json.dumps(native),encoding='utf-8')
    report=dict(status='RED free-hand/weapon localization, not grip or visual acceptance',capture=str(root),
                capture_sha256=sha(root/'CAPTURE.json'),recipe_sha256=sha(__file__),helper_sha256=sha(HELPER),
                selected_original_left_hand_triangles=left_ids.tolist(),entry_inclusive_contacts=records[0],
                peak=max(records,key=lambda r:r['count']),
                phases_with_intersections=sum(bool(r['count']) for r in records),
                phases_with_new_pairs=sum(bool(r['new_face_pairs_vs_entry']) for r in records),
                limits='Original vertex weights identify left hand independently from the intentionally held right fist. Starting support contact and any introduced pairs are disclosed, not waived. Existing inclusive edge/triangle predicate is not BVH equivalence, closed-volume containment, coplanar or continuous certification. Full current-material motion review remains required.')
    (args.out/'WITNESS.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(dict(status=report['status'],phases_with_intersections=report['phases_with_intersections'],phases_with_new_pairs=report['phases_with_new_pairs'],peak_frame=report['peak']['frame'])),flush=True)
if __name__=='__main__':main()
