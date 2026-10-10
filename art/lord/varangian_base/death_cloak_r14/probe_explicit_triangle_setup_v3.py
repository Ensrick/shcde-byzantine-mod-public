"""Saved standalone topology/controller rebuild, with explicit action slot."""
from pathlib import Path
base=Path(__file__).with_name('probe_explicit_triangle_setup_v2.py');code=base.read_text()
assert code.count('from triangulate_cloth_input_v2 import triangulate_initial_cloth')==1
code=code.replace('from triangulate_cloth_input_v2 import triangulate_initial_cloth','from triangulate_cloth_input_v3 import triangulate_initial_cloth')
exec(compile(code,str(base),'exec'),globals())
