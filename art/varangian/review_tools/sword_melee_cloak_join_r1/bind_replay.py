"""Restore KEY action binding on R8; no geometry or native motion edits."""
import bpy,sys,json,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
assert REV=='r9' and not (OUT/'manifest.json').exists()
prior=BASE/'r8';r=json.loads((prior/'manifest.json').read_text());assert sha(prior/r['candidate'])==r['candidate_sha256'];assert (prior/'failures/frozen_action_slot_lost/receipt.json').exists()
bpy.ops.wm.open_mainfile(filepath=str(prior/r['candidate']),load_ui=False);o=bpy.data.objects[r['garment']];anim=o.data.shape_keys.animation_data;assert anim.action_slot is None
slots=[s for s in anim.action.slots if s.target_id_type=='KEY'];assert len(slots)==1;anim.action_slot=slots[0];assert anim.action_slot.identifier=='KEKey.020'
bpy.context.scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0;candidate=OUT/'Varangian_Sword_Melee_Joined_Cloak_R9.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
for name in ('joined_samples.npz','physics_setup.json'):shutil.copy2(prior/name,OUT/name)
r.update(candidate=candidate.name,candidate_sha256=sha(candidate),parent_display_sha256=sha(prior/json.loads((prior/'manifest.json').read_text())['candidate']),frozen_cloth_action_slot=slots[0].identifier)
record('manifest.json',r);record('binding_repair.json',{'candidate_sha256':r['candidate_sha256'],'raw_physics_parent':r['parent_physics_scene_sha256'],'bound_slot_identifier':slots[0].identifier,'bound_slot_handle':slots[0].handle,'geometry_native_arrays_original_actions_unchanged':True,'scope':'Only frozen garment animation binding; full native actual replay/contact/color review still required'})
print('BOUND_NATIVE_CLOTH_REPLAY',r['candidate_sha256'],flush=True)
