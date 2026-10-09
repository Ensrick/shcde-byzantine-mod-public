"""Versioned audit repair: string/enum RNA properties have no is_array field.

The first audit fails before producing a result; its bytes/log are retained.
No baseline/candidate check changes, and no native simulation recipe changes.
"""
from pathlib import Path
base=Path(__file__).with_name('audit_garment_mass_setup_v1.py')
code=base.read_text();old='list(value) if p.is_array else value'
assert code.count(old)==1
code=code.replace(old,"list(value) if getattr(p,'is_array',False) else value")
exec(compile(code,str(base),'exec'),globals())
