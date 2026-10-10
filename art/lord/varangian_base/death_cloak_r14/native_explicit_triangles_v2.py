"""Explicit physical/render triangles with verified deform-group reconstruction."""
from pathlib import Path
base=Path(__file__).with_name('native_explicit_triangles_v1.py');code=base.read_text()
old='from triangulate_cloth_input_v1 import triangulate_initial_cloth'
assert code.count(old)==1;code=code.replace(old,'from triangulate_cloth_input_v2 import triangulate_initial_cloth')
exec(compile(code,str(base),'exec'),globals())
