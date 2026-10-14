"""Exact protected-source attachment witnesses; no overlap is approved here."""
from pathlib import Path
import json,hashlib,time
import numpy as np
from strict_surface_contacts import contacts,regression

REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
OUT=WORK/'mapping_review/source_attachment_witnesses_v1'
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def points(m,v):return (np.c_[v,np.ones(len(v))]@m.T)[:,:3]

def main():
    started=time.monotonic();regression();gp=WORK/'existing_actions/current_geometry_v1/RESULT.json';g=load(gp)
    assert sha(gp)=='e6c1a5ee5dfabd759ea12eb184cfccd4c3692867bcaff6a53351704cfccec555'
    assert sha(g['surfaces_npz'])==g['surfaces_sha256']
    z=np.load(g['surfaces_npz']);inventory=load(WORK/'inventory/INVENTORY.json')
    assert g['source_sha256']==inventory['source_sha256'] and g['phase']==inventory['frame']==240
    rig=next(r for r in inventory['rigs'] if r['name']=='Lord_R26_Original_Quaternius_Arm_Rig')
    native={p['name']:np.array(p['matrix']) for p in rig['pose_bones']};world=np.array(g['arm_rig_world'])
    assert np.max(abs(world-np.array(rig['matrix_world'])))<1e-7
    allparts={o['name']:o for o in g['objects'] if o['triangles'] and o['name'] not in ('Ground','Lord_Mace')}
    arms={n:o for n,o in allparts.items() if o['parent']==rig['name'] and o['parent_type']=='BONE'
           or any(m.get('object')==rig['name'] and m['type']=='ARMATURE' for m in o['modifiers'])}
    bodies={n:o for n,o in allparts.items() if n not in arms};assert len(arms)==13
    existing_capture=WORK/'calm_walk/geometry_capture_v2/CAPTURE.json';cg=load(existing_capture);cz=np.load(existing_capture.with_name('geometry.npz'))
    assert sha(existing_capture.with_name('geometry.npz'))==cg['geometry_sha256']
    rows=[]
    for name,a in arms.items():
        av=z[a['array_prefix']+'_world'];at=z[a['array_prefix']+'_triangles'];side=name[-1] if name.endswith(('_r','_l')) else None
        binding=dict(parent=a['parent'],parent_type=a['parent_type'],parent_bone=a['parent_bone'],modifiers=a['modifiers'],materials=a['materials'])
        if name in cg['parts']:
            entry=cg['parts'][name];weight=cz[entry['key']+'_weights'];bones=cz['bones'];ids=np.flatnonzero(weight.sum(0)>1e-12)
            binding['captured_actual_source_skin_bones']={str(bones[i]):dict(total_weight=float(weight[:,i].sum()),weighted_vertices=int((weight[:,i]>1e-12).sum())) for i in ids}
            binding['skin_source_receipt_sha256']=sha(existing_capture)
            binding['skin_npz_sha256']=cg['geometry_sha256']
        elif name=='Lord_R30_Original_Closed_Hands':
            binding['skin_source_status']='Original source raw/fist guarded; native visible-hand source vertex IDs/weights must be captured before classification.'
        else:binding['skin_source_status']='Rigid original bone parent, no skinning approximation required.'
        contacts_by_target=[]
        for target,b in bodies.items():
            bv=z[b['array_prefix']+'_world'];bt=z[b['array_prefix']+'_triangles'];result=contacts(av,at,bv,bt)
            if not result['noncoplanar_crossing_pairs']:continue
            witnesses=np.array(result['crossings_world']);joint_local={}
            for s in ([side] if side else ['l','r']):
                for role,bone in [('shoulder','upperarm_'+s),('elbow','lowerarm_'+s),('wrist','hand_'+s)]:
                    local=points(np.linalg.inv(world@native[bone]),witnesses)
                    joint_local[s+'_'+role]=dict(bone=bone,points=local.tolist(),distance_m=np.linalg.norm(local,axis=1).tolist())
            contacts_by_target.append(dict(target=target,target_binding=dict(parent=b['parent'],parent_type=b['parent_type'],parent_bone=b['parent_bone'],modifiers=b['modifiers'],materials=b['materials']),
                    arm_triangle_ids=result['weapon_triangles'],body_triangle_ids=result['body_triangles'],world_points=result['crossings_world'],
                    source_joint_local=joint_local,broad_pairs=result['broad_pairs'],parallel_edge_observations=result['parallel_edge_observations'],
                    status='UNCLASSIFIED SOURCE REFERENCE; counts/face IDs alone never authorize candidate contacts'))
        rows.append(dict(object=name,binding=binding,contacts=contacts_by_target))
        print('SOURCE_ATTACHMENTS',name,sum(len(t['arm_triangle_ids']) for t in contacts_by_target),flush=True)
    OUT.mkdir(parents=True,exist_ok=False)
    result=dict(status='PROTECTED-SOURCE ATTACHMENT WITNESSES ONLY; NO SOURCE/CANDIDATE CONTACT APPROVAL',source_sha256=g['source_sha256'],
                geometry_result_sha256=sha(gp),geometry_npz_sha256=g['surfaces_sha256'],recipe_sha256=sha(__file__),
                kernel_sha256=sha(Path(__file__).with_name('strict_surface_contacts.py')),phase=240,arms=len(arms),body_targets=len(bodies),rows=rows,
                elapsed_seconds=time.monotonic()-started,
                unavailable_evidence=['Actual evaluated triangle material IDs and original raw polygon/source vertex mapping are absent from source sidecar.','Signed penetration depth/visibility is not an intersection count.','No native overhead capture or candidate/source per-phase comparison yet.'],
                limits='Actual source evaluated triangle witnesses and actual joint-local provenance; descriptive geometry only. Different skin weights/parents/materials invalidate comparison. Candidate contacts need localized anatomy/material/root-binding and penetration/visibility review. Coplanar, closed-volume and continuous motion not certified. No blanket source-count waiver.')
    f=OUT/'SOURCE_ATTACHMENT_WITNESSES.json';f.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print('COMPLETE',f,sha(f),flush=True)

if __name__=='__main__':main()
