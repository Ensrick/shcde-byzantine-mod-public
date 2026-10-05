"""Read-only render dependency closure after capture."""
import importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sp=importlib.util.spec_from_file_location('r41_inputs',HERE/'r41.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
inputs=json.loads((r.PREV/'review_inputs.json').read_text())['source_inputs'].copy()
pending=[r];seen=set()
while pending:
    mod=pending.pop()
    if id(mod) in seen:continue
    seen.add(id(mod));path=Path(mod.__file__).resolve()
    if not path.is_relative_to(ROOT):continue
    inputs[path.relative_to(ROOT).as_posix()]=r.a.c.shot.sha(path)
    for obj in vars(mod).values():
        if isinstance(obj,types.ModuleType) and getattr(obj,'__file__',None) and Path(obj.__file__).resolve().is_relative_to(ROOT):pending.append(obj)
for path in [r.SOURCE,r.CANDIDATE,HERE/'fitted.json',HERE/'scope_audit.json',HERE/'fit_metrics.json',HERE/'compose.py',HERE/'inputs.py',HERE/'proof.py']:
    inputs[path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else path.as_posix()]=r.a.c.shot.sha(path)
receipt=json.loads((HERE/'review_inputs.json').read_text());receipt['source_inputs']=inputs
receipt['capture_note']='Actual unchanged current-gear closure plus scoped R41 recipe; collected after capture without changing scene/motion.'
(HERE/'review_inputs.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('R41 input count',len(inputs))
