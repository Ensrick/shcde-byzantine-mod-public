"""Resume the saved-source audit only; no candidate rebuild or scene writes."""
import ast,json,sys,hashlib
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
# Execute only explicit, audited initialization and the original full saved-check
# block. Exclude the fitting/build/save body entirely, preserving its failed file.
audit_tree=ast.parse((O/'build.py').read_text());setup=[]
for node in audit_tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='dest' for t in node.targets):break
    setup.append(node)
assigned={n.id for node in setup for n in ast.walk(node) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
assigned.update(a.asname or a.name.split('.')[0] for node in setup if isinstance(node,(ast.Import,ast.ImportFrom)) for a in node.names)
assert {'hard','side_ref','standing_tack','geo','body_frame','material','preserve'}.issubset(assigned),assigned
assert not any(token in ast.unparse(ast.Module(body=setup,type_ignores=[])) for token in ('save_as_mainfile','from_pydata','shape_key_add','open_mainfile'))
exec(compile(ast.Module(body=setup,type_ignores=[]),str(O/'build.py'),'exec'),globals())
record=json.loads((O/'raw_source_A.json').read_bytes());dest=R/record['candidate'];assert read.sha(dest)==record['candidate_sha256'];source_sha=record['candidate_sha256']
originals=record['original_mesh_fingerprints'];hosts=record['original_host_fingerprints'];mats=record['original_material_fingerprints'];actions=record['original_action_fingerprints'];visible=record['visible_original'];protected=record['protected_samples']
# JSON stores native shader link tuples as lists. Reacquire native fingerprints
# from the exact untouched original instead of relaxing a saved-file comparison.
assert read.sha(R/record['source'])==record['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(R/record['source']));read.frame(691)
native_materials={n:material(bpy.data.materials[n]) for n in mats};canonical=lambda v:json.dumps(v,sort_keys=True)
serialization={'source_sha256':record['source_sha256'],'material_count':len(mats),'direct_json_comparison_equal':all(native_materials[n]==mats[n] for n in mats),'all_fields_canonical_json_equal':all(canonical(native_materials[n])==canonical(mats[n]) for n in mats),'finding':'Native shader links are tuples; archived JSON links are lists. Values, shaders, texture bindings and bytes must match without exclusions.'}
assert serialization['all_fields_canonical_json_equal'];(O/'serialization_diagnostic.json').write_text(json.dumps(serialization,indent=2)+'\n');mats=native_materials
definitions=[n for n in audit_tree.body if isinstance(n,ast.FunctionDef) and n.name in ('pose','preserved')];assert len(definitions)==2;exec(compile(ast.Module(body=definitions,type_ignores=[]),str(O/'build.py'),'exec'),globals())
tail=[n for n in audit_tree.body if n.lineno>=59];assert isinstance(tail[0],ast.Expr) and 'open_mainfile' in ast.unparse(tail[0]);assert not any('save_as_mainfile' in ast.unparse(n) for n in tail)
exec(compile(ast.Module(body=tail,type_ignores=[]),str(O/'build.py'),'exec'),globals())
