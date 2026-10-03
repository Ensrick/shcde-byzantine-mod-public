"""Fingerprints reused without executing the old audit's top-level recipe."""
import ast,hashlib,json
from pathlib import Path
import bpy,numpy as np
HERE=Path(__file__).resolve().parent
import motion_common
ac=motion_common.ac
tree=ast.parse((HERE.parent/'carry_candidate/audit_r2.py').read_text())
parts=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('material','capture')]
assert len(parts)==2
exec(compile(ast.Module(body=parts,type_ignores=[]),'protected_fingerprints','exec'))

def manifest():
 meshes,actions=capture();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
 return {'meshes':meshes,'actions':actions,'materials':{m.name:material(m) for m in bpy.data.materials},'images':{i.name:hashlib.sha256(bytes(i.packed_file.data)).hexdigest() if i.packed_file else None for i in bpy.data.images},'bind':{b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones}}

def check(before):
 after=manifest()
 for kind in ('meshes','actions','materials','images','bind'):
  assert all(after[kind].get(k)==v for k,v in before[kind].items()),('protected data changed',kind)
 assert set(after['meshes'])==set(before['meshes'])
 return {kind:len(before[kind]) for kind in before}
