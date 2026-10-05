"""Retain failed trials; select stable R50 cloak and new native plume output."""
import bpy,json,numpy as np,shutil
from pathlib import Path
H=Path(__file__).resolve().parent
P=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50')
W=P.parent/'quiet_cloak_r51'
reject=W/'rejected_second_trial';reject.mkdir(exist_ok=True)
for path in [W/'native_physics_raw.npz',H/'physics_settings.json',H/'raw_audit.json']:
    shutil.copy2(path,reject/path.name)
before=np.load(P/'native_physics_raw.npz');trial=np.load(W/'native_physics_raw.npz')
selected={n:trial[n].copy() if n=='Cataphract_Plume' else before[n].copy() for n in before.files}
np.savez_compressed(W/'native_physics_raw.npz',**selected)
settings=json.loads((H/'physics_settings.json').read_text())
old=json.loads((H.parent/'heavy_walk_r50/physics_settings.json').read_text())
name='Cataphract_Native_Cloth_Cloak_R1'
settings['garments'][name]=old['garments'][name]
settings['garments'][name]['scope']='Stable R50 native cloak, with explicit subsequent phase-relative temporal damping; failed re-simulations retained separately'
bpy.ops.wm.open_mainfile(filepath=str(P/'Native_Physics_Setup_R50.blend'))
ob=bpy.data.objects[old['garments'][name]['output_object']]
mod=next(m for m in ob.modifiers if m.type=='CLOTH');group=ob.vertex_groups[mod.settings.vertex_group_mass]
pins=[v.index for v in ob.data.vertices if any(g.group==group.index and g.weight>=.99 for g in v.groups)]
assert len(pins)==15
settings['cloak_protected_pin_indices']=pins
settings['solver']='Mixed preserved native R50 barding/cloak and new native R51 plume; cloak temporal damping is an explicit bake edit'
(H/'physics_settings.json').write_text(json.dumps(settings,indent=2))
print('## selected stable cloak, new plume, original sewn roots',len(pins),flush=True)
