"""Bind the frozen source, current gear and complete fitted capture code closure."""
import importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sp=importlib.util.spec_from_file_location('r48_inputs',HERE/'r48.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
inputs=json.loads((r.PREV/'review_inputs.json').read_text())['source_inputs'].copy();pending=[r];seen=set()
while pending:
    mod=pending.pop()
    if id(mod) in seen:continue
    seen.add(id(mod));path=Path(mod.__file__).resolve()
    if not path.is_relative_to(ROOT):continue
    inputs[path.relative_to(ROOT).as_posix()]=r.a.c.shot.sha(path)
    for obj in vars(mod).values():
        if isinstance(obj,types.ModuleType) and getattr(obj,'__file__',None) and Path(obj.__file__).resolve().is_relative_to(ROOT):pending.append(obj)
for path in [r.SOURCE,r.CANDIDATE,HERE/'fitted.json',HERE/'fit_metrics.json',HERE/'recipe_check.json',HERE/'scope_recipe.json',HERE/'recipe_contacts.json',HERE/'README.md',HERE/'changes.md',HERE/'compose.py',HERE/'inputs.py',HERE/'finish.py']:
    inputs[path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()]=r.a.c.shot.sha(path)
receipt=json.loads((HERE/'review_inputs.json').read_text());receipt['source_inputs']=inputs;receipt['capture_note']='Visible free right arm walking swing; narrow R47 carry, all other protected locals/world motion, left bow arm/grip/time, current gear and approved sprint preserved. Actual code/gear closure after complete final capture.'
(HERE/'review_inputs.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\r\n');print('R48 inputs',len(inputs))
