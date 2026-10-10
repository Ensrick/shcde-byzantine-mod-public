"""Native local collision-sampling refinement on the untouched death body."""
from pathlib import Path
import sys,json,hashlib,numpy as np
patch_here=Path(__file__).parent;sys.path.insert(0,str(patch_here))
from refine_collar_patch import refine_patch
patch_parent=patch_here/'native_outer_guard_v1.py'
patch_gate=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/outer_guard_v1/refined_patch_preflight.json')
assert json.loads(patch_gate.read_text())['pass_input']
def setup_refined_patch():
 global v,patch_geometry_receipt
 was_enabled=cl.show_viewport;cl.show_viewport=False
 original=v.copy();patch_geometry_receipt=refine_patch(cloth)
 v=np.array([tuple(p.co) for p in cloth.data.shape_keys.key_blocks['Fixed connected fabric rest'].data],dtype=np.float32)
 assert np.array_equal(v[:2580],original.astype(np.float32)) and len(v)==2754
 # Use the exact new input in the final saved structure audit. This is the
 # recipe's initial model, not native cloth output or a replay adjustment.
 np.savez_compressed(out/'refined_physical_input.npz',rest=v,
  faces=np.array([list(p.vertices) for p in cloth.data.polygons],dtype=object),
  material_indices=np.array([p.material_index for p in cloth.data.polygons]),
  uv=np.array([tuple(p.uv) for p in cloth.data.uv_layers.active.data]))
 (out/'refined_patch_setup.json').write_text(json.dumps(patch_geometry_receipt,indent=2))
 cl.show_viewport=was_enabled
 print('## Physical collar patch refined',len(v),'vertices; original120 goals exact',flush=True)
patch_code=patch_parent.read_text();patch_marker="'setup_single_envelope();'+outer_marker"
assert patch_code.count(patch_marker)==1
patch_code=patch_code.replace(patch_marker,"'setup_single_envelope();setup_refined_patch();'+outer_marker")
exec(compile(patch_code,str(patch_parent),'exec'),globals())
report.update(refined_patch_geometry=patch_geometry_receipt,
 refined_physical_input_sha256=hashlib.sha256((out/'refined_physical_input.npz').read_bytes()).hexdigest(),
 refined_patch_preflight_sha256=hashlib.sha256(patch_gate.read_bytes()).hexdigest(),
 refined_patch_parent_sha256=hashlib.sha256(patch_parent.read_bytes()).hexdigest(),
 refined_patch_helper_sha256=hashlib.sha256((patch_here/'refine_collar_patch.py').read_bytes()).hexdigest(),
 scope='Native full death cloak from clear V5 initial3D rest and sole closed outer helmet envelope. Local collar patch adds174 free simulation vertices; copied cloth UVs/materials interpolate, original2580 vertex/key coordinates and120 elastic goals remain exact. Protected body/fists/mace/armour/materials/actions and archived garment remain unchanged. All actual2mm shell/body/gear/floor gates retained;48 steps,gravity only,no exemptions or raw/display projection/smoothing. Full saved topology/material/UV and complete visual gates remain mandatory.')
(out/'report.json').write_text(json.dumps(report,indent=2))
