"""Locate retained elastic-goal contact faces using the actual setup and raw sample."""
from pathlib import Path
base=Path(__file__).with_name('inspect_failed_neck_contacts_v1.py')
code=base.read_text().replace('contact_faces_by_fixed_vertex_count=counts','contact_faces_by_goal_vertex_count=counts,physical_goals_fixed=False')
exec(compile(code,str(base),'exec'),globals())
