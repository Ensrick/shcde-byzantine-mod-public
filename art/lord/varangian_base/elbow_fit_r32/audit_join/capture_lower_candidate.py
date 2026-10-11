"""Read-only two-lower-shell native capture on the pinned DQS trial.

Dispatch only after root agrees; never save or fit the native model here.
"""
import bpy,hashlib,json,sys
from pathlib import Path
import numpy as np

REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE=Path(bpy.data.filepath)
SOURCE_SHA='9a9c4a6983a6431da80f8618541712433db13803b61cef79bc55b0e61b57fccb'
AUTHORITY_SHA='6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112'
assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==SOURCE_SHA
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29')]
import gear_kit as gk
from protected_skirt import snapshot
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
baseline_path=Path('C:/CodexArtBackups/lord-varangian/elbow_fit_r32/baseline_v1/baseline.json')
baseline=json.loads(baseline_path.read_text());assert baseline['source_sha256']==AUTHORITY_SHA
names=['Lord_R30_Scale_lower_l','Lord_R30_Scale_lower_r'];raw={};vertices={n:[] for n in names}
for n in names:
    obj=bpy.data.objects[n];raw[n]=snapshot(obj)
    assert raw[n]==baseline['objects'][n]['state'],'Candidate raw shell differs from authority'
    mod=[m for m in obj.modifiers if m.type=='ARMATURE'];assert len(mod)==1 and mod[0].use_deform_preserve_volume
    assert mod[0].object.name=='Lord_R26_Original_Quaternius_Arm_Rig'
for phase in np.arange(240,360.001,.5):
    bpy.context.scene.frame_set(int(phase),subframe=float(phase%1));bpy.context.view_layer.update()
    for n in names:
        points,tri=gk.world_mesh(bpy.data.objects[n]);vertices[n].append(np.array(points))
        assert len(points)==len(raw[n]['co']) and np.isfinite(points).all()
np.savez_compressed(out/'lower_world.npz',frames=np.arange(240,360.001,.5),**{n:np.array(v) for n,v in vertices.items()})
assert all(snapshot(bpy.data.objects[n])==raw[n] for n in names)
receipt={'status':'READ-ONLY ACTUAL CANDIDATE LOWER SHELLS; NO SAVE','candidate':str(SOURCE),'candidate_sha256':SOURCE_SHA,
    'source_sha256':AUTHORITY_SHA,'source_baseline_sha256':hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
    'raw_two_shells_exact':True,'frames':241,'objects':names,'lower_world_sha256':hashlib.sha256((out/'lower_world.npz').read_bytes()).hexdigest(),
    'limits':'Only two actual candidate lower shells captured; other surfaces/rig/body preservation belongs to the separate root saved audit. Baseline union analysis can reuse held source surfaces only after their exact preservation is verified.'}
(out/'lower_receipt.json').write_text(json.dumps(receipt,indent=2))
print('## candidate lower actual capture',out,flush=True)
