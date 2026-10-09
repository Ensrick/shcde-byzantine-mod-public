"""Replace failed independent old mantle cloth with the source's fitted mantle.

Only cloak display/solver changes. Original data/actions remain archived intact;
fists, mace, equipped armour and approved death body motion remain unchanged.
"""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('native_pattern.py');code=base.read_text()
marker="recipe=here.parent/'rear_cloth_r10/reference_recipe_r12.py'"
assert code.count(marker)==1
setup="bpy.data.objects['R2 physical cloak | Shoulder wrap'].hide_render=True\nbpy.data.objects['Broad shoulder drape and clasp fronts'].hide_render=False\n"
code=code.replace(marker,setup+marker)
old="displayed_mantle='R2 physical cloak | Shoulder wrap'"
assert code.count(old)==1;code=code.replace(old,"displayed_mantle='Broad shoulder drape and clasp fronts'")
exec(compile(code,str(base),'exec'),globals())
report.update(replaced_cloak_layer='R2 physical cloak | Shoulder wrap',fitted_mantle_source='Original source Broad shoulder drape and clasp fronts, torso-bone driven',
 scope='Cloak-only display repair: replace drifting old baked R2 mantle with original fitted mantle; free native cape with floor/mace and cut allowances. Original source asset data/actions/body/fists/armour/mace retained. No raw smoothing/projection/loop closure, sprites or install.')
(OUT/'report.json').write_text(json.dumps(report,indent=2))
