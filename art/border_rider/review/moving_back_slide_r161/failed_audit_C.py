"""Resume the saved-source audit only; no candidate rebuild or scene writes."""
import ast,json,sys,hashlib
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3]
# Execute only explicit, audited initialization and the original full saved-check
# block. Exclude the fitting/build/save body entirely, preserving its failed file.
audit_tree=ast.parse((O/'build.py').read_text());setup=[]
for node in audit_tree.body:
    if isinstance(node,ast.Assert) or isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='dest' for t in node.targets):break
    setup.append(node)
exec(compile(ast.Module(body=setup,type_ignores=[]),str(O/'build.py'),'exec'),globals())
record=json.loads((O/'raw_source_A.json').read_bytes());dest=R/record['candidate'];assert read.sha(dest)==record['candidate_sha256'];source_sha=record['candidate_sha256']
originals=record['original_mesh_fingerprints'];hosts=record['original_host_fingerprints'];mats=record['original_material_fingerprints'];actions=record['original_action_fingerprints'];visible=record['visible_original'];protected=record['protected_samples']
definitions=[n for n in audit_tree.body if isinstance(n,ast.FunctionDef) and n.name in ('pose','preserved')];assert len(definitions)==2;exec(compile(ast.Module(body=definitions,type_ignores=[]),str(O/'build.py'),'exec'),globals())
tail=[n for n in audit_tree.body if n.lineno>=59];assert isinstance(tail[0],ast.Expr) and 'open_mainfile' in ast.unparse(tail[0]);assert not any('save_as_mainfile' in ast.unparse(n) for n in tail)
exec(compile(ast.Module(body=tail,type_ignores=[]),str(O/'build.py'),'exec'),globals())
