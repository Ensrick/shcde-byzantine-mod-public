"""Frozen R34-based local support-cloth fit; only four prescribed co subsets."""
import bpy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

OWN=Path(__file__).resolve().parent
REPO=OWN.parents[5]
SOURCE=Path('C:/CodexArtBackups/lord-varangian/boot_gold_r34/candidate/Lord_R34_Gold_Boot_Splints.blend')
SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
PLAN=Path('D:/CodexArtWork/Lord_Cape_Arms_R38/arm_diagnosis/local_plan_v4/PLAN.json')
PLAN_SHA='1fb1fe540d4639f7529472be01e1424fa49948aeede7b5ee0d3141839e9acfc4'
OUT=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path[:0]=[str(REPO/'art/lord/varangian_base/donor_arms_r30'),str(REPO/'art/lord/varangian_base/skirt_restore_r29')]
from stable_signature import signature,differences

def main():
    assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA
    assert sha(PLAN)==PLAN_SHA
    freeze=json.loads((OWN/'FREEZE.json').read_text())
    assert freeze['source_sha256']==SOURCE_SHA and freeze['plan_sha256']==PLAN_SHA
    for name,h in freeze['repo_dependencies'].items():assert sha(REPO/name)==h,('Changed frozen dependency',name)
    out=OUT;out.mkdir(parents=True,exist_ok=False)
    plan=json.loads(PLAN.read_text());assert plan['source_sha256']==SOURCE_SHA
    bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
    before=signature();changes={}
    for name,row in plan['objects'].items():
        ob=bpy.data.objects[name];assert ob.data.shape_keys is None
        assert len(ob.data.vertices)==row['original_vertices'] and row['changed_vertices']>0
        original=np.array([v.co[:] for v in ob.data.vertices],np.float64)
        for edit in row['edits']:
            index=edit['vertex_id'];assert np.array_equal(original[index],np.array(edit['from']))
            target=np.array(edit['to'],np.float64)
            cap=.025 if 'Shoulder' in name else .015
            assert np.linalg.norm(target-original[index])<=cap
            ob.data.vertices[index].co=target
        ob.data.update()
        actual=np.array([v.co[:] for v in ob.data.vertices],np.float64)
        for edit in row['edits']:assert np.array_equal(actual[edit['vertex_id']],np.array(edit['to']))
        assert np.array_equal(actual[row['protected_vertex_ids']],original[row['protected_vertex_ids']])
        changes[name]={'vertices':len(actual),'editable_vertices':row['changed_vertices'],
                       'held_coordinates':len(row['protected_vertex_ids']),
                       'maximum_displacement_m':float(np.linalg.norm(actual-original,axis=1).max()),
                       'hard_cap_m':.025 if 'Shoulder' in name else .015}
    bpy.context.view_layer.update();after=signature();diff=differences(before,after)
    assert set(diff['meshes'])==set(plan['objects'])
    for category,names in diff.items():
        assert category=='meshes' or not names,(category,names)
    for name in plan['objects']:
        old,new=before['meshes'][name].copy(),after['meshes'][name].copy()
        assert old.pop('co')!=new.pop('co') and old==new,(name,'Noncoordinate field changed')
    assert sha(SOURCE)==SOURCE_SHA and sha(PLAN)==PLAN_SHA
    candidate=out/'Lord_R38_Arm_Cloth_Fit.blend'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
    report={'status':'PROPOSED SAVED LOCAL SUPPORT-COORDINATE FIT; FULL SAVED REVIEW PENDING',
            'source':str(SOURCE),'source_sha256':SOURCE_SHA,'candidate':str(candidate),
            'candidate_sha256':sha(candidate),'recipe_sha256':sha(__file__),'plan_sha256':PLAN_SHA,
            'freeze_sha256':sha(OWN/'FREEZE.json'),'changes':changes,'in_memory_signature_changes':diff,
            'native_saves':1,'scope':'Four precise support-cloth coordinate subsets only. Same original topology/UV/materials/weights/bindings/rig/fists/body/actions/skirt/waist/helmet/mace; no cape addition or solve.',
            'limits':'This compact signature covers its declared raw fields, binding subset, actions/material graph inputs and current rig state, not every Blender property or all motion. Fresh saved full walk/half-phase protected geometry and adjoining-surface visibility/coverage review are still required. No acceptance/export/runtime/game/desktop.'}
    (out/'build.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (out/'source_signature.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
    (out/'candidate_signature.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
    print('## R38 saved bounded arm fit',str(candidate),sha(candidate),flush=True)

if __name__=='__main__':main()
