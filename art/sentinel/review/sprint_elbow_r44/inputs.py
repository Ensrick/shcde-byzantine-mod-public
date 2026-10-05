"""Bind actual original sprint, current gear and scoped render code."""
import importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sp=importlib.util.spec_from_file_location('r44_inputs',HERE/'r44.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
inputs=json.loads((r.PREV/'review_inputs.json').read_text())['source_inputs'].copy();pending=[r];seen=set()
while pending:
    mod=pending.pop()
    if id(mod) in seen:continue
    seen.add(id(mod));path=Path(mod.__file__).resolve()
    if not path.is_relative_to(ROOT):continue
    inputs[path.relative_to(ROOT).as_posix()]=r.a.c.shot.sha(path)
    for obj in vars(mod).values():
        if isinstance(obj,types.ModuleType) and getattr(obj,'__file__',None) and Path(obj.__file__).resolve().is_relative_to(ROOT):pending.append(obj)
for path in [r.SOURCE,r.CANDIDATE,HERE/'fitted.json',HERE/'fit_metrics.json',HERE/'recipe_check.json',HERE/'scope_recipe.json',HERE/'recipe_contacts.json',HERE/'README.md',HERE/'compose.py',HERE/'inputs.py']:
    inputs[path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()]=r.a.c.shot.sha(path)
receipt=json.loads((HERE/'review_inputs.json').read_text());receipt['source_inputs']=inputs;receipt['capture_note']='Scoped measured torso pitch and right elbow correction and actual production gear/code closure; read-only collection after complete final capture.'
(HERE/'review_inputs.json').write_text(json.dumps(receipt,indent=2)+'\n');print('R44 inputs',len(inputs))
