"""Read-only comparison of the source's original fitted mantle duplicate."""
from pathlib import Path
base=Path(__file__).with_name('inspect_mantle_motion.py');code=base.read_text()
old="ob=bpy.data.objects['R2 physical cloak | Shoulder wrap']"
assert code.count(old)==1;code=code.replace(old,"ob=bpy.data.objects['Broad shoulder drape and clasp fronts']")
exec(compile(code,str(base),'exec'),globals())
