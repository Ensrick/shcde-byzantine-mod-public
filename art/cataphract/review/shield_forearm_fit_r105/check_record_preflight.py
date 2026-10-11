"""Actual production guard: reject mismatched generated rows before HEAD/write."""
from pathlib import Path
import ast,json,runpy
H=Path(__file__).resolve().parent;R=H.parents[3]
source=(H/'record.py').read_text(encoding='utf8');node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='assert_matching_delivery_rows');ns={'R':R,'runpy':runpy,'json':json};exec(ast.get_source_segment(source,node),ns);guard=ns['assert_matching_delivery_rows']
project=(R/'PROJECT_WORK_ITEMS.json').read_bytes();issues=(R/'ISSUES.md').read_bytes();guard(project,issues)
assert b'R105 forearm-shield correction' in issues
bad=issues.replace(b'R105 forearm-shield correction',b'R105 deliberately mismatched row',1)
try:guard(project,bad)
except AssertionError:pass
else:raise AssertionError('Guard accepted mismatched mirror')
assert (R/'ISSUES.md').read_bytes()==issues and (R/'PROJECT_WORK_ITEMS.json').read_bytes()==project
print('PASS production record guard: matching current board accepted; injected mismatch rejected; no writes')
