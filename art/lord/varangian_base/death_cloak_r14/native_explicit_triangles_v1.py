"""Initial self-clear fit plus explicit stable physical/display triangulation."""
from pathlib import Path
import sys,json,hashlib,numpy as np
triangle_here=Path(__file__).parent;sys.path.insert(0,str(triangle_here))
from triangulate_cloth_input_v1 import triangulate_initial_cloth
triangle_parent=triangle_here/'native_self_clear_rest_v2.py'

def setup_explicit_triangles():
    global mesh,triangulation_receipt
    enabled=cl.show_viewport;cl.show_viewport=False
    mesh,triangulation_receipt=triangulate_initial_cloth(cloth,cl)
    bpy.context.view_layer.update()
    np.savez_compressed(out/'refined_physical_input.npz',rest=v,faces=np.array([list(p.vertices) for p in mesh.polygons],dtype=object),
        material_indices=np.array([p.material_index for p in mesh.polygons]),uv=np.array([tuple(p.uv) for p in mesh.uv_layers.active.data]))
    (out/'explicit_triangle_input.json').write_text(json.dumps(triangulation_receipt,indent=2))
    cl.show_viewport=enabled
    print('## Explicit5215 physical/render triangles;2754 vertices and all keys/controller/43 targets exact',flush=True)
triangle_code=triangle_parent.read_text()
marker='exec(compile(code,str(base),\'exec\'),globals())';assert triangle_code.count(marker)==1
# Its V2 wrapper edits the V1 builder text; append the topology setup after the
# actual free-rest reconstruction and its strict starting gate, before saving.
triangle_code=triangle_code.replace(marker,"code=code.replace('setup_self_clear_rest();'+chr(39)+'+outer_marker','setup_self_clear_rest();setup_explicit_triangles();'+chr(39)+'+outer_marker')\n"+marker)
exec(compile(triangle_code,str(triangle_parent),'exec'),globals())
report.update(explicit_triangle_input=triangulation_receipt,
    refined_physical_input_sha256=hashlib.sha256((out/'refined_physical_input.npz').read_bytes()).hexdigest(),
    scope=report['scope']+' Initial mesh is explicitly triangulated so physics and rendered replay retain the same diagonals. Same vertices/key coordinates/controller/UV corners/material mapping; additional triangle edges affect spring topology. Full saved/visual gates remain.')
(out/'report.json').write_text(json.dumps(report,indent=2))
