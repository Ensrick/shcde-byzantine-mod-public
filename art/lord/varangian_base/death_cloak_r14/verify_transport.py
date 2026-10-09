"""Decode complete-death transport at first/middle/final samples, no art writes."""
from pathlib import Path
base=Path(__file__).parent.parent/'rear_cloth_r10/verify_action_transport.py'
code=base.read_text()
old="exec(compile(code,str(base),'exec'),globals())"
assert code.count(old)==1
code=code.replace(old,"assert code.count('(1, 91, 181)')==1\ncode=code.replace('(1, 91, 181)', '(1, 163, 325)')\n"+old)
exec(compile(code,str(base),'exec'),globals())
