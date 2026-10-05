"""Freeze the actual current-gear/code closure after final production capture."""
import importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sp=importlib.util.spec_from_file_location('hit_inputs',HERE/'r49.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
inputs=json.loads((HERE.parent/'walk_free_swing_r48/review_inputs.json').read_text())['source_inputs'].copy();pending=[r];seen=set()
while pending:
 mod=pending.pop()
 if id(mod) in seen:continue
 seen.add(id(mod));p=Path(mod.__file__).resolve()
 if not p.is_relative_to(ROOT):continue
 inputs[p.relative_to(ROOT).as_posix()]=r.a.c.shot.sha(p)
 for obj in vars(mod).values():
  if isinstance(obj,types.ModuleType) and getattr(obj,'__file__',None) and Path(obj.__file__).resolve().is_relative_to(ROOT):pending.append(obj)
for p in [r.SOURCE,r.CANDIDATE,HERE/'fitted.json',HERE/'fit_metrics.json',HERE/'scope_recipe.json',HERE/'recipe_contacts.json',HERE/'README.md',HERE/'compose.py',HERE/'inputs.py',HERE/'finish.py']:
 inputs[p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()]=r.a.c.shot.sha(p)
rec=json.loads((HERE/'review_inputs.json').read_text());rec['source_inputs']=inputs;rec['capture_note']='Final complete equipped chest hit: original human recoil reference, accepted R39 carry/foot targets, donor-derived core motion and bounded free-arm response. Approved R48 walk/R45 sprint protected.';(HERE/'review_inputs.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf-8',newline='\r\n');print('R49 closure',len(inputs))
