from intake import *
import shutil
p=H/'teardrop_scene_receipt.json'
if p.exists():
 d=json.loads(p.read_text(encoding='utf-8'));original=Path(d['scene']);backup=original.with_name(original.stem+'_rejected_floor_v8.blend');shutil.copy2(original,backup);d['scene']=str(backup)
 (H/'teardrop_rejected_floor_v8_scene_receipt.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
 shutil.copy2(W/'teardrop_candidate_raw.npz',W/'teardrop_rejected_floor_v8_raw.npz')
 shutil.copy2(H/'teardrop_saved_checks.json',H/'teardrop_rejected_floor_v8_saved_checks.json')
t=(H/'simulate_with_hands.py').read_text(encoding='utf-8')
old="proxy.matrix_world=initial; proxy.rotation_mode='QUATERNION'"
new=old+"\ncompound_parts=[]\nif shape=='teardrop':\n from strap_segments import cells\n compound_parts=cells(visible)"
assert old in t;t=t.replace(old,new)
old="for f in range(1,15):\n proxy.matrix_world=shield_keys[f-1]"
new="""if shape=='teardrop':
 # Native Compound Parent keeps the gaps in a concave grip instead of
 # replacing a complete loop by its filled convex hull.
 b.collision_shape='COMPOUND'
 leaf=mesh_object('R71_Compound_Board',(points-np.array(center)).tolist(),faces)
 leaf.parent=proxy;leaf.matrix_parent_inverse=Matrix.Identity(4);leaf.matrix_basis=Matrix.Identity(4)
 rb(leaf,'ACTIVE','CONVEX_HULL')
 for i,(name,vertices) in enumerate(compound_parts):
  child=mesh_object('R71_Compound_Grip_Cell_'+str(i),(vertices-np.array(center)).tolist(),[])
  child.parent=proxy;child.matrix_parent_inverse=Matrix.Identity(4);child.matrix_basis=Matrix.Identity(4)
  rb(child,'ACTIVE','CONVEX_HULL')
 print('## native compound grip cells',len(compound_parts),flush=True)
for f in range(1,15):
 proxy.matrix_world=shield_keys[f-1]"""
assert old in t;t=t.replace(old,new)
# rb(child) does not reassign the parent's b local variable. Its mass/keys
# stay on the compound parent, and child rigid bodies only supply subshapes.
t=t.replace("'envelope_m':.015", "'envelope_m':.015,'compound_grip_cells':len(compound_parts),'compound_cell_width_m':.035")
(H/'simulate_compound.py').write_text(t,encoding='utf-8')
