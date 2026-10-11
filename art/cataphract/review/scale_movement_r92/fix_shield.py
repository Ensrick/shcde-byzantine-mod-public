from pathlib import Path
import bpy,json,sys,shutil,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c,gear_kit as gk
gait=sys.argv[-1];rf=H/(gait+'_scene_receipt.json');rec=json.loads(rf.read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];backup=W/(gait+'_Before_Shield_Mount_Repair.blend');assert not backup.exists();shutil.copy2(p,backup);bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];carrier=bpy.data.objects['Cataphract_Shield'];relative=Matrix(json.loads((H/'shield_mount_reference.json').read_text())['forearm_relative']);carrier.parent=rig;carrier.parent_type='BONE';carrier.parent_bone='lowerarm_l';carrier.matrix_parent_inverse=Matrix.Translation((0,-rig.data.bones['lowerarm_l'].length,0));carrier.matrix_basis=relative
rows=[]
for f in range(0,129,2):
 s.frame_set(f);bpy.context.view_layer.update();expected=rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix@relative;err=float(np.max(np.abs(np.array(carrier.matrix_world)-np.array(expected))));assert err<2e-6,(f,err);rows.append({'frame':f,'matrix_error':err})
assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items());s.frame_set(0);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);rec['scene_sha256']=c.sha(p);rec['shield_mount']='Primary-scene R91 forearm-relative reference; explicit bone tail compensation,65 sampled attachment matrices';rec['shield_mount_checks']=rows;rf.write_text(json.dumps(rec,indent=2)+'\n');print('## R92 corrected shield mount',gait,max(x['matrix_error'] for x in rows),flush=True)
