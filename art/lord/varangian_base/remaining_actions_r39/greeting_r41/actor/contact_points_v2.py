"""Preserve real short intersection segments for the unchanged grip gate."""
from pathlib import Path
import ast,hashlib
import numpy as np

HELPER_SHA='d057cd7ad63653cbc704936f1c3de8280e39049df524ad3f28e552cb42038400'

def corrected_points(helper):
    helper=Path(helper)
    assert hashlib.sha256(helper.read_bytes()).hexdigest()==HELPER_SHA
    text=helper.read_text(encoding='utf-8')
    original='np.linalg.norm(position - old) < 1e-7'
    assert text.count(original)==1,'Original point-dedup boundary differs'
    text=text.replace(original,'np.linalg.norm(position - old) < 1e-10')
    definition=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='points')
    namespace={'np':np}
    exec(compile(ast.Module(body=[definition],type_ignores=[]),str(helper),'exec'),namespace)
    return namespace['points']
