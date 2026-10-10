"""Full guarded proposal finalizer for the refined physical collar input."""
from pathlib import Path
base=Path(__file__).with_name('finalize_outer_guard_review_v1.py');code=base.read_text()
assert code.count("folder=root/'outer_guard_v1'")==1
code=code.replace('outer_guard_v1','refined_patch_v1').replace('PROPOSED_OUTER_GUARD_REVIEW','PROPOSED_REFINED_PATCH_REVIEW')
code=code.replace('Connected native2580-vertex mantle/seam/cape','Connected native2754-vertex mantle/seam/cape with174 extra free collar simulation vertices; original2580 vertex/key coordinates exact and copied UVs/materials interpolated')
code=code.replace("a=load(folder/'reopened_audit.json')", "assert r['cloth_vertices']==2754\na=load(folder/'reopened_audit.json')")
# Require the complete refined input fingerprint, rather than assuming the
# source garment has an identical face count/layout after refinement.
marker="assert topology['candidate_sha256']==r['candidate_sha256']"
assert code.count(marker)==1
code=code.replace(marker,"assert topology['refined_input_uv_material_face_layout_exact'] and topology['vertices']==2754\nassert sha(folder/'refined_physical_input.npz')==r['refined_physical_input_sha256']\n"+marker)
exec(compile(code,str(base),'exec'),globals())
