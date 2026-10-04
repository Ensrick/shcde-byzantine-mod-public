"""Read the existing complete idle's ordered pose samples; never edit source."""
import bpy,json,numpy as np,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
WORK=HERE/'_work';WORK.mkdir(exist_ok=True)
root=R/'art/cataphract/review/varangian_torso_r1/_work'
scene=root/'cataphract_varangian_native_cloak.blend';poses=root/'protected_poses.npz'
bpy.ops.wm.open_mainfile(filepath=str(scene))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];names=[b.name for b in rig.pose.bones]
data=np.load(poses)['poses'];assert data.shape==(12,len(names),4,4)
selected=['spine_01','spine_02','spine_03','neck_01','Head']
rows={n:data[:,names.index(n)].tolist() for n in selected}
rest={n:[list(r) for r in rig.data.bones[n].matrix_local] for n in selected}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(WORK/'source_motion.json').write_text(json.dumps({'source_scene':str(scene.relative_to(R)),
 'source_scene_sha256':sha(scene),'source_poses':str(poses.relative_to(R)),'source_poses_sha256':sha(poses),
 'source_recipe':'art/cataphract/b3/cat_idle.py',
 'source_description':'Existing procedural mounted carry + native horse Idle; not a new library rider clip',
 'source_recipe_sha256':sha(R/'art/cataphract/b3/cat_idle.py'),'samples':rows,'source_bone_order':names,'selected_rest':rest},indent=2))
current=json.loads((R/'art/horse/kenchoo_coats/darker_black_r43/receipt.json').read_text())['actors'][0]
assert sha(R/current['scene'])==current['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/current['scene']))
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
drift={n:float(np.abs(np.array(rest[n])-np.array(rig.data.bones[n].matrix_local)).max()) for n in selected}
assert max(drift.values())<2e-6,drift
(HERE/'rest_mapping_check.json').write_text(json.dumps({'source':str(scene.relative_to(R)),'source_sha256':sha(scene),
 'current':current['scene'],'current_sha256':current['scene_sha256'],'selected_bones':selected,'rest_matrix_max_error':drift,
 'scope':'Five inherited spine/head local frames compatible; current protected limb hierarchy is intentionally retained'},indent=2))
