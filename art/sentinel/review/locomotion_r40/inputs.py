"""Record unchanged render/pose input closure after the completed capture."""
import importlib.util,json,hashlib,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sp=importlib.util.spec_from_file_location('r40_inputs_native',HERE/'native.py');n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n);a=n.a
inputs=a.c.shot.inputs();pending=[n,a];seen=set()
while pending:
 mod=pending.pop()
 if id(mod) in seen:continue
 seen.add(id(mod));path=Path(mod.__file__).resolve()
 if not path.is_relative_to(ROOT):continue
 inputs[path.relative_to(ROOT).as_posix()]=a.c.shot.sha(path)
 for obj in vars(mod).values():
  if isinstance(obj,types.ModuleType) and getattr(obj,'__file__',None):
   p=Path(obj.__file__).resolve()
   if p.is_relative_to(ROOT):pending.append(obj)
for path in [a.SOURCE,a.CANDIDATE,a.DONOR,HERE/'fitted.json',HERE/'transfer.json',HERE/'recipe_check.json',HERE/'polish.json',HERE/'review.py',HERE/'compose.py',HERE.parent/'alert_elbow_open_r39/alert_base.json',HERE.parent/'recurve_unwind_r29/bow.py']:
 inputs[path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()]=a.c.shot.sha(path)
p=HERE/'review_inputs.json';receipt=json.loads(p.read_text());receipt['source_inputs']=inputs;receipt['capture_note']='Code/asset closure recorded after completed capture; these render/pose inputs stayed unchanged during final render and audit. Input receipt collection does not alter native scene or motion.';p.write_text(json.dumps(receipt,indent=2)+'\n')
print('## R40 source inputs',len(inputs))
