"""Reproduce the library API's mutable input-list alias before fixing production."""
import bpy, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *
require_sources()
rows = []
for mode in ['original_alias', 'copied_input']:
    bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False)
    names = ['Overnight arrow shaft', 'Overnight arrow fletching']
    with bpy.data.libraries.load(str(SOURCE), link=False) as (a, b):
        b.objects = names if mode == 'original_alias' else list(names)
    actual = {o.name for o in b.objects}
    original_gate = actual == set(names)
    rows.append({'mode': mode, 'input_types_after_load': [type(n).__name__ for n in names],
                 'actual_names': sorted(actual), 'original_name_gate_passes': original_gate})
    assert original_gate == (mode == 'copied_input'), rows
write('import_regression.json', {'actual_native_library_load': rows,
                                 'passed': True, 'candidate_saved': False})
print('NATIVE_IMPORT_ALIAS_RED_GREEN', rows, flush=True)
