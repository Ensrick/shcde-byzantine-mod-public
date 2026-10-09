"""Same actual saved mass-weight gate for proven33 rear sockets."""
from pathlib import Path
base=Path(__file__).with_name('audit_pin_weights.py');code=base.read_text()
assert code.count('len(weights)==29')==1
code=code.replace('len(weights)==29','len(weights)==33 and set(weights)==set(range(1491,1491+33))')
exec(compile(code,str(base),'exec'),globals())
