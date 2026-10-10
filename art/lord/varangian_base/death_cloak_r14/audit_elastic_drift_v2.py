"""Same complete attachment measurement with actual refined physical count."""
from pathlib import Path
base=Path(__file__).with_name('audit_elastic_drift_v1.py');code=base.read_text()
old='positions.shape==(444,2580,3)';assert code.count(old)==1
code=code.replace(old,"positions.shape==(444,report['cloth_vertices'],3)")
exec(compile(code,str(base),'exec'),globals())
