"""Actual Blender mathutils control-expression regression, not animation QA."""
from pathlib import Path
import ast,json
from mathutils import Euler,Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());F=Path(I['output'])/'failed_euler_api/motion.py'
def expr(p):
 t=ast.parse(p.read_text());fn=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='pose')
 n=next(n for n in ast.walk(fn) if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='lerp')
 return compile(ast.Expression(n.value),str(p),'eval')
ns={'z':{'controls':{'test':Euler((.1,.2,.3))}},'d':{'controls':{'test':Euler((.4,.5,.6))}},'n':'test','w':.5,'Vector':Vector}
try:eval(expr(F),ns)
except AttributeError as e:assert "'Euler' object has no attribute 'lerp'" in str(e);red=str(e)
else:raise AssertionError('Failed production expression did not fail')
values=[]
for w in [0,.5,1]:
 ns['w']=w;q=eval(expr(H/'motion.py'),ns);expected=Vector((.1+.3*w,.2+.3*w,.3+.3*w));assert (q-expected).length<2e-7;values.append(list(q))
(H/'euler_regression.json').write_text(json.dumps({'red':red,'green':values,'scope':'Original and corrected actual production AST expression in Blender mathutils. Not motion, persistence, contact or author acceptance.'},indent=2));print('## Euler production expression RED/GREEN passed',flush=True)
