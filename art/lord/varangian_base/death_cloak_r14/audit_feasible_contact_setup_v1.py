"""Compare actual saved43-support setups; only contact iterations may differ."""
from pathlib import Path
base=Path(__file__).with_name('audit_contact_quality_setup_v1.py')
code=base.read_text()
assert code.count("'refined_spring_v1/'")==1
code=code.replace("'refined_spring_v1/'","'feasible_shoulders_v1/'")
exec(compile(code,str(base),'exec'),globals())
