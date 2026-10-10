"""Fit only the initial garment from the next settled, body-normalized sample."""
import bpy,sys,json,numpy as np,shutil
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert REV=='r11' and not (OUT/'manifest.json').exists()
prior=BASE/'r9';r=json.loads((prior/'manifest.json').read_text());source=prior/r['candidate'];assert sha(source)==r['candidate_sha256'];assert (prior/'failures/initial_seam_not_settled/receipt.json').exists()
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;rig=bpy.data.objects[RIG];o=bpy.data.objects[r['garment']]
samples=np.load(prior/'joined_samples.npz')['positions'];old=samples.copy();sc.frame_set(0);bpy.context.view_layer.update();chest0=rig.matrix_world@rig.pose.bones['spine_03'].matrix;sc.frame_set(1);bpy.context.view_layer.update();chest1=rig.matrix_world@rig.pose.bones['spine_03'].matrix;transport=chest0@chest1.inverted()
samples[0]=np.array([transport@Vector(p) for p in samples[1]])
for key in (o.data.shape_keys.key_blocks[0],o.data.shape_keys.key_blocks['Joined fitted cloth 000']):key.data.foreach_set('co',samples[0].ravel())
assert np.array_equal(samples[1:],old[1:]),'All later native physics samples must remain exact'
np.savez_compressed(OUT/'joined_samples.npz',positions=samples)
shutil.copy2(prior/'physics_setup.json',OUT/'physics_setup.json')
sc.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Melee_Joined_Cloak_R11.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),joined_samples_sha256=sha(OUT/'joined_samples.npz'),initial_frame_method='Next settled native cloth sample, transported from source chest1 to chest0; only Basis and cloth000 changed. Later162 physics samples exact.',cloth_method='Fresh coupled native sewing cloth from R7 with consistent render seam and bound KEY replay; artist-fitted initial state from body-normalized native sample1. Original body/release/shield/blood unchanged.')
record('manifest.json',r);record('initial_shape_receipt.json',{'candidate_sha256':r['candidate_sha256'],'parent_sha256':sha(source),'first_frame_maximum_change_m':float(np.linalg.norm(samples[0]-old[0],axis=1).max()),'later162_physics_samples_bitwise_preserved':True,'body_normalizing_matrix':[list(row) for row in transport],'scope':'Initial displayed garment only; not a new full physics solve or source-body motion change. Full reopened actual contact/replay/pixel verification required.'})
print('INITIALIZED_JOINED_CLOTH',r['candidate_sha256'],flush=True)
