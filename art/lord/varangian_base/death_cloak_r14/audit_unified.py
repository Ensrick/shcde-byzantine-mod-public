"""Original strict saved cloth/body/assets gate on the new unified replay."""
from pathlib import Path
base=Path(__file__).parent.parent/'audit_return_cloth_r10.py';code=base.read_text()
assert code.count("cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay']")==1
code=code.replace("cape=bpy.data.objects['Lord_R10_Raw_Cloth_Replay']","cape=bpy.data.objects['Lord_R14_Unified_Cloth_Replay']")
exec(compile(code,str(base),'exec'),globals())
