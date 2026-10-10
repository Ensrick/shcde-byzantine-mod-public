"""Re-tessellate the retained deformed cloth quads before locating contacts.

Rest-pose triangle indices can differ from evaluated native quad tessellation.
This preserves source faces but uses actual retained positions for triangulation.
"""
from pathlib import Path
base=Path(__file__).with_name('inspect_soft_contact_v1.py')
code=base.read_text()
old="cloth.data.calc_loop_triangles();tri=np.array([tuple(t.vertices) for t in cloth.data.loop_triangles])"
new="probe=cloth.data.copy();probe.vertices.foreach_set('co',q.ravel());probe.update();probe.calc_loop_triangles();tri=np.array([tuple(t.vertices) for t in probe.loop_triangles])"
# The v1 wrapper contains no literal geometry expression; apply it to its frozen parent.
parent=Path(__file__).with_name('inspect_failed_neck_contacts_v1.py')
code=parent.read_text();assert code.count(old)==1
code=code.replace(old,new)
code=code.replace('contact_faces_by_fixed_vertex_count=counts','contact_faces_by_goal_vertex_count=counts,physical_goals_fixed=False,triangulation_from_deformed_quads=True')
code=code.replace("f'neck_contacts_{frame:03d}.json'","f'neck_contacts_deformed_{frame:03d}.json'")
exec(compile(code,str(parent),'exec'),globals())
