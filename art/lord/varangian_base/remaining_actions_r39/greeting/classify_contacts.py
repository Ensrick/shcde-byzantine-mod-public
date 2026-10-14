"""Pure-array source versus greeting contact witnesses; never an acceptance gate.

Input is the explicitly red native observer. Evaluated face identity, actual
material indices, original skin bindings and body/arm joint-local coordinates
are retained. Plane straddle is a surface-plane excursion, not penetration.
"""
from pathlib import Path
import argparse,ast,hashlib,json
import numpy as np
OWN=Path(__file__).resolve().parent
HELPER=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/cape_arms_r38/fold002_audit/full121/audit.py')
EXPECTED_HELPER='d057cd7ad63653cbc704936f1c3de8280e39049df524ad3f28e552cb42038400'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def normalized_plane(a,b):
    n=np.cross(b[1]-b[0],b[2]-b[0]); length=np.linalg.norm(n)
    assert length>1e-12,'Degenerate referenced contact triangle'
    distances=(a-b[0])@(n/length)
    return dict(signed_m=distances.tolist(),
                straddle_m=min(max(0.,float(-distances.min())),max(0.,float(distances.max()))))

def bone_binding(metadata,triangle):
    """No weight attribution through unverified evaluated vertex IDs."""
    if not metadata['raw_to_evaluated_vertex_identity_verified']:
        return dict(status='Evaluated to raw vertex identity unverified',rig=None,weights={})
    rig=next((m['rig'] for m in metadata['modifiers'] if m['type']=='ARMATURE'),None)
    if not rig and metadata['parent_type']=='BONE':
        return dict(status='Actual original rigid bone-parent attachment',rig=metadata['parent'],
                    weights={},dominant_bone=metadata['parent_bone'],parent=metadata['parent'],
                    parent_type=metadata['parent_type'],parent_bone=metadata['parent_bone'])
    totals={}
    for i in triangle:
        for name,weight in metadata['weights'][int(i)].items():totals[name]=totals.get(name,0.)+weight/3
    return dict(status='Actual original triangle vertex weights',rig=rig,weights=totals,
                dominant_bone=max(totals,key=totals.get) if totals else None,
                parent=metadata['parent'],parent_type=metadata['parent_type'],parent_bone=metadata['parent_bone'])

def local_points(points,binding,joints):
    rig=binding.get('rig');bone=binding.get('dominant_bone')
    if not rig or not bone or rig not in joints or bone not in joints[rig]['pose']:return None
    frame=np.asarray(joints[rig]['world'])@np.asarray(joints[rig]['pose'][bone])
    inverse=np.linalg.inv(frame)
    result=[]
    for p in points:result.append((inverse@np.r_[p,1.])[:3].tolist())
    return dict(rig=rig,bone=bone,points_m=result)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    assert not args.out.exists();args.out.mkdir(parents=True,exist_ok=False)
    root=args.capture
    receipt=json.loads((root/'CAPTURE.json').read_text())
    assert receipt['status'].startswith('RED')
    for name,row in receipt['files'].items():assert sha(root/name)==row['sha256'],('Captured input changed',name)
    original=json.loads((root/'ORIGINAL_SOURCE.json').read_text())
    assert sha(original['surfaces'])==original['surfaces_sha256']
    assert sha(original['receipt'])==original['receipt_sha256'], 'Source object-to-array mapping receipt changed'
    assert sha(original['inclusive_witness'])==original['inclusive_witness_sha256'], 'Original inclusive source witness changed'
    assert sha(HELPER)==EXPECTED_HELPER
    parsed=ast.parse(HELPER.read_text(encoding='utf-8'))
    definition=next(n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name=='points')
    namespace={'np':np};exec(compile(ast.Module(body=[definition],type_ignores=[]),str(HELPER),'exec'),namespace)
    intersection=namespace['points']
    source_receipt=json.loads(Path(original['receipt']).read_text())
    objects={o['name']:o for o in source_receipt['objects']}
    source_file=np.load(original['surfaces'],allow_pickle=False)
    source={};current={}
    for name in original['raw']:
        prefix=objects[name]['array_prefix']
        source[name]=(source_file[prefix+'_world'],source_file[prefix+'_triangles'])
        # NpzFile member access decompresses on every read. Cache each array
        # once before traversing thousands of contact witnesses.
        with np.load(root/(name+'.npz'),allow_pickle=False) as archive:
            current[name]=dict(world=archive['world'],triangles=archive['triangles'])
        assert np.array_equal(source[name][1],current[name]['triangles']),('Source face identity mismatch',name)
    contacts=json.loads((root/'CONTACTS.json').read_text())
    poses=json.loads((root/'POSES.json').read_text())
    originals={n:set(map(tuple,p)) for n,p in original['native_original_bvh_triangle_pairs'].items()}
    entry={n:set(map(tuple,p)) for n,p in contacts[0]['triangle_pairs'].items()}
    phase_summary=[];summaries={};native_witnesses=[]
    # The first native attempt exposed left-arm contacts as well as the initial
    # right phase-6 change. Localize every actually captured pair, not just the
    # first pair that caused an actor build to stop.
    pairs=list(originals)
    for index,row in enumerate(contacts):
        assert row['frame']==poses[index]['frame']==index/2
        summary=dict(frame=row['frame'],pairs={})
        for key,crosses in row['triangle_pairs'].items():
            crosses=set(map(tuple,crosses));introduced=sorted(crosses-originals[key]);entry_new=sorted(crosses-entry[key])
            summary['pairs'][key]=dict(count=len(crosses),new_vs_original_phase240=[list(p) for p in introduced],
                                       new_vs_standing_entry=[list(p) for p in entry_new])
            if key not in pairs:continue
            a,b=key.split('/');ta=current[a]['triangles'];tb=current[b]['triangles']
            for i,j in sorted(crosses):
                at=current[a]['world'][index][ta[i]];bt=current[b]['world'][index][tb[j]]
                source_at=source[a][0][ta[i]];source_bt=source[b][0][tb[j]]
                plane=normalized_plane(at,bt);original_plane=normalized_plane(source_at,source_bt)
                identity=key+'|'+str(i)+','+str(j)
                witness=dict(frame=row['frame'],arm=a,torso=b,arm_triangle_id=int(i),torso_triangle_id=int(j),
                             original_bvh_pair=(i,j) in originals[key],standing_entry_bvh_pair=(i,j) in entry[key],
                             candidate_plane=plane,original_source_same_face_plane=original_plane,
                             straddle_change_m=plane['straddle_m']-original_plane['straddle_m'])
                if identity not in summaries or plane['straddle_m']>summaries[identity]['candidate_plane']['straddle_m']:
                    summaries[identity]=witness
                if index%12!=0:continue
                points=intersection(at,bt);source_points=intersection(source_at,source_bt)
                arm_binding=bone_binding(original['raw'][a],ta[i]);torso_binding=bone_binding(original['raw'][b],tb[j])
                arm_meta=original['raw'][a];torso_meta=original['raw'][b]
                def material(meta,t):
                    slot=meta['triangle_material_ids'][t]
                    return dict(slot=slot,material=meta['materials'][slot]['material'] if slot<len(meta['materials']) else None)
                witness.update(arm_vertex_ids=ta[i].tolist(),torso_vertex_ids=tb[j].tolist(),
                               candidate_intersection_points_m=points,original_same_face_intersection_points_m=source_points,
                               arm_binding=arm_binding,torso_binding=torso_binding,
                               arm_material=material(arm_meta,i),torso_material=material(torso_meta,j),
                               candidate_arm_joint_local=local_points(points,arm_binding,poses[index]['joints']),
                               candidate_torso_joint_local=local_points(points,torso_binding,poses[index]['joints']),
                               original_arm_joint_local=local_points(source_points,arm_binding,original['source_joints']),
                               original_torso_joint_local=local_points(source_points,torso_binding,original['source_joints']))
                native_witnesses.append(witness)
        phase_summary.append(summary)
    (args.out/'ALL_HALF_PHASE_PAIRS.json').write_text(json.dumps(phase_summary),encoding='utf-8')
    (args.out/'NATIVE_48_WITNESSES.json').write_text(json.dumps(native_witnesses),encoding='utf-8')
    (args.out/'PEAK_FACE_WITNESSES.json').write_text(json.dumps(list(summaries.values()),indent=2),encoding='utf-8')
    report=dict(status='RED contact localization only; no garment/contact/visual acceptance',capture=str(root),
                capture_sha256=sha(root/'CAPTURE.json'),recipe_sha256=sha(__file__),helper_sha256=sha(HELPER),
                frames=565,native_witness_frames=48,pairs_localized=pairs,
                phase6=[r for r in phase_summary if r['frame']==6][0],
                all_new_source_pairs={key:sorted({tuple(p) for r in phase_summary for p in r['pairs'][key]['new_vs_original_phase240']}) for key in originals},
                files={n:dict(sha256=sha(args.out/n),bytes=(args.out/n).stat().st_size) for n in ('ALL_HALF_PHASE_PAIRS.json','NATIVE_48_WITNESSES.json','PEAK_FACE_WITNESSES.json')},
                limitations='Original face identity does not authorize inherited contact. Dominant bone is a descriptive original weight summary, not a rigid-binding claim. Joint-local points are actual current/source evaluated frame transforms. Plane straddle is not volume penetration or nearest visibility. Native sampled witnesses plus all half-phase face identities; no continuous/containment/coplanar clearance or author review.')
    (args.out/'CLASSIFICATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(dict(status=report['status'],native_witnesses=len(native_witnesses),unique_peak_faces=len(summaries),phase6=report['phase6']['pairs'][pairs[0]])),flush=True)
if __name__=='__main__':main()
