"""Freeze scoped derivations; approved previous scripts stay byte-identical."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;P=H.parent/'design_r70'
c=(P/'simulate_props.py').read_text(encoding='utf-8')
c=c.replace("B=json.loads((H/'body_receipt.json').read_text())","B=json.loads((H/'loadout_receipt.json').read_text())")
c=c.replace("sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']","sabre=bpy.data.objects['Mameluke_Arabic_Lance_R42']")
start=c.index("proxy=mesh('MAM_R70_Shield_Physics'");end=c.index("weapon=mesh('MAM_R70_Sabre_Physics'")
c=c[:start]+"# Original approved shield trajectory is a passive actual surface, not re-simulated.\nfor o in [shield,handle]:\n rb=rigid(o,'PASSIVE','MESH');rb.kinematic=True;rb.mesh_source='FINAL';rb.use_deform=True\n\n"+c[end:]
c=c.replace("wb.mass=1.3","wb.mass=2.0").replace("[('shield',proxy),('sabre',weapon)]","[('sabre',weapon)]")
c=c.replace("raw={'shield':[],'sabre':[]}","raw={'sabre':[]}")
c=c.replace("'hollow_handle_compound_cells':len(groups)","'hollow_handle_compound_cells':'Original shield preserved as passive actual mesh'")
c=c.replace("len(groups)","0")
c=c.replace("required=set(colliders)|", "required=set(colliders)|{shield.name,handle.name}|")
c=c.replace("'shield_mass_kg':4.0,'sabre_mass_kg':1.3", "'shield_mass_kg':'Not simulated; original approved action preserved','lance_mass_kg':2.0")
c=c.replace("props_native_raw_complete_kit.npz","lance_native_raw.npz")
c=c.replace("MAM_R70_","MAM_R72_").replace("own Bullet shield/sabre release","own Bullet lance release")
c=c.replace('range(1,15)', 'range(1,8)').replace('(14,True),(15,False)', '(7,True),(8,False)')
c=c.replace("'release':15,'kinematic_frames':[1,14]", "'release':8,'kinematic_frames':[1,7]")
c=c.replace('lance_native_raw.npz','lance_native_early_release.npz')
(H/'simulate_lance.py').write_text(c,encoding='utf-8')
records={str(P/'simulate_props.py'):hashlib.sha256((P/'simulate_props.py').read_bytes()).hexdigest()}
(H/'recipe_sources.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print('Prepared scoped native lance simulation; source unmodified')
