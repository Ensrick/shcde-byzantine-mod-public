"""Strict original saved audit with its own helper-relative execution context.

The retained first wrapper failed imports before inspecting the candidate.
Only the audited display object's name changes; no check or sample is removed.
"""
from pathlib import Path
import hashlib
base=Path(__file__).parent.parent/'audit_return_cloth_r10.py'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='a26cdd3a25b75ad4d118667d5dd637b0ab4d9d6450c12a50dfe8b8235530ba65'
code=base.read_text()
assert code.count("cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay']")==1
code=code.replace("cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay']","cape=bpy.data.objects['Lord_R14_Unified_Cloth_Replay']")
exec(compile(code,str(base),'exec'),dict(globals(),__file__=str(base)))
