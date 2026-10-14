"""Execute the actual old/new diagnostic statements; normal reads must not rescale M."""
from pathlib import Path
import ast,json
import numpy as np
H=Path(__file__).resolve().parent
def run(path):
 tree=ast.parse(path.read_text(encoding='utf8'));nodes=[]
 for node in ast.walk(tree):
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='normal':nodes.append(node)
  if isinstance(node,ast.AugAssign) and isinstance(node.target,ast.Name) and node.target.id=='normal':nodes.append(node)
 assert len(nodes)==2;nodes.sort(key=lambda n:(n.lineno,n.col_offset));M=np.diag([1.,1.,1/3,1.]);ns={'np':np,'M':M};before=M.copy();exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),ns);return float(np.abs(M-before).max()),float(np.linalg.norm(ns['normal']))
bad=run(H/'_work/readback_C0_failed/check_render.py');good=run(H/'check_render.py');assert bad[0]>.6 and good[0]==0 and abs(good[1]-1)<1e-12
(H/'normal_regression.json').write_text(json.dumps({'old_RED_actual_matrix_mutation':bad[0],'new_GREEN_matrix_mutation':good[0],'new_normal_length':good[1],'scope':'Actual diagnostic AST, no Blender/runtime change; not model/contact certification'},indent=2)+'\n',encoding='utf8');print('PASS old RED, corrected copy GREEN; original matrix retains depth scale')
