"""Keep full seam/manifold/649-time area gates on the refined input layout."""
from pathlib import Path
base=Path(__file__).with_name('audit_unified_structure.py');code=base.read_text()
old="faces=[list(p.vertices) for p in ob.data.polygons];assert faces==[list(p.vertices) for p in original.data.polygons]"
new="design_path=folder/'refined_physical_input.npz';assert hashlib.sha256(design_path.read_bytes()).hexdigest()==r['refined_physical_input_sha256'];design=np.load(design_path,allow_pickle=True)\nfaces=[list(p.vertices) for p in ob.data.polygons];assert faces==design['faces'].tolist()"
assert code.count(old)==1;code=code.replace(old,new)
old="assert [p.material_index for p in ob.data.polygons]==[p.material_index for p in original.data.polygons]"
assert code.count(old)==1;code=code.replace(old,"assert np.array_equal(np.array([p.material_index for p in ob.data.polygons]),design['material_indices'])")
old="assert [tuple(p.uv) for p in ob.data.uv_layers.active.data]==[tuple(p.uv) for p in original.data.uv_layers.active.data]"
assert code.count(old)==1;code=code.replace(old,"assert np.array_equal(np.array([tuple(p.uv) for p in ob.data.uv_layers.active.data]),design['uv'])")
code=code.replace('uv_material_face_layout_unchanged=True','refined_input_uv_material_face_layout_exact=True')
code=code.replace('exact source face/UV/material layout','exact refined input face/UV/material layout; original source materials inherited')
exec(compile(code,str(base),'exec'),globals())
