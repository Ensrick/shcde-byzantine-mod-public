"""Fitted-mantle replay with increased collision margin/solver accuracy."""
from pathlib import Path
base=Path(__file__).with_name('native_pattern.py');code=base.read_text()
marker="recipe=here.parent/'rear_cloth_r10/reference_recipe_r12.py'"
assert code.count(marker)==1
setup="bpy.data.objects['R2 physical cloak | Shoulder wrap'].hide_render=True\nbpy.data.objects['Broad shoulder drape and clasp fronts'].hide_render=False\n"
code=code.replace(marker,setup+marker)
old="displayed_mantle='R2 physical cloak | Shoulder wrap'"
assert code.count(old)==1;code=code.replace(old,"displayed_mantle='Broad shoulder drape and clasp fronts'")
old="if n=='Lord_Mace':ob.collision.thickness_outer=.01"
assert code.count(old)==1
code=code.replace(old,"if n in ['Lord_Mace','Broad shoulder drape and clasp fronts']:ob.collision.thickness_outer=.01")
old=" ('s.bending_stiffness=.05;'"
assert code.count(old)==1
code=code.replace(old," ('s.quality=12;','s.quality=24;'),\n ('c.collision_quality=8;','c.collision_quality=12;'),\n"+old)
exec(compile(code,str(base),'exec'),globals())
report.update(replaced_cloak_layer='R2 physical cloak | Shoulder wrap',fitted_mantle_source='Original fitted torso-bone-driven Broad mantle',mantle_collision_margin_m=.01,
 scope='Cloak-only display repair with fitted original mantle; native cloth quality24/collision quality12 and10mm mantle/mace outer margins. Original assets/actions/body/fists/armour/mace retained. No raw smoothing/projection/loop closure, sprites or install.')
(OUT/'report.json').write_text(json.dumps(report,indent=2))
