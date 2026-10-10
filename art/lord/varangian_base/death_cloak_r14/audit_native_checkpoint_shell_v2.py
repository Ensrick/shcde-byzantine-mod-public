"""Exclude the simulated garment itself from protected body/equipment selection.

V1 includes it because the editable setup leaves the cloth visible. Keep that
failed receipt; correct the selection without dropping any source body part.
"""
from pathlib import Path
base=Path(__file__).with_name('audit_native_checkpoint_shell_v1.py')
code=base.read_text()
old="ob.name!='Lord_R11_Continuous_Cloak'"
assert code.count(old)==1
code=code.replace(old,"ob.name not in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']")
code=code.replace("f'checkpoint_shell_{frames[0]}_{frames[-1]}.json'","f'checkpoint_shell_corrected_{frames[0]}_{frames[-1]}.json'")
exec(compile(code,str(base),'exec'),globals())
