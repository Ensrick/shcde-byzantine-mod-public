"""Derive unit/loadout-specific checks; approved check recipes stay frozen."""
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent/'design_r70'
c=(P/'check_equipped.py').read_text(encoding='utf-8')
c=c.replace("B=json.loads((H/'body_receipt.json').read_text())", "B=json.loads((H.parent/'design_r70/body_receipt.json').read_text())")
c=c.replace("sys.path.insert(0,str(H));import grip_contacts", "sys.path.insert(0,str(H.parent/'design_r70'));import grip_contacts")
c=c.replace("'Mameluke_Sabre_Roll_Corrected_R10']]", "'Mameluke_Arabic_Lance_R42']]")
c=c.replace("grip_local=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])", "grip_local=Vector((0,0,S['station']))")
c=c.replace("Matrix(B['sabre_fixed_hand_mount'])@grip_local", "Vector(S['palm_local'])")
c=c.replace("saber vs own mitten", "lance vs own mitten")
# Record actual palm attachment error while kinematic. Native original fingers
# remain untouched; a translation-only hand origin is not the calibrated palm.
c=c.replace("row={'frame':f", "grip_error=((parts[2].matrix_world@grip_local)-(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@Vector(S['palm_local'])).length if f<=S['release']-1 else None\n    if grip_error is not None and grip_error>=.00001:\n        (H/'failed_native_grip.json').write_text(json.dumps({'scene_sha256':S['sha256'],'frame':f,'grip_error_m':grip_error},indent=2))\n        raise AssertionError((f,'original palm drift',grip_error))\n    row={'grip_error_m':grip_error,'frame':f")
(H/'check_equipped.py').write_text(c,encoding='utf-8')
c=(P/'check_render_bow.py').read_text(encoding='utf-8')
c=c.replace("'Mameluke_Sabre_Roll_Corrected_R10']]", "'Mameluke_Sabre_Roll_Corrected_R10','Mameluke_Arabic_Lance_R42']]")
(H/'check_render_bow.py').write_text(c,encoding='utf-8')
c=(P/'render.py').read_text(encoding='utf-8').replace('Mameluke_R70_Ordinary_Death_Review','Mameluke_R72_Lance_Death_Review')
(H/'render.py').write_text(c,encoding='utf-8')
c=(H.parent/'design_r71/compose.py').read_text(encoding='utf-8').replace('mameluke_arrow_death_r71.gif','mameluke_ordinary_lance_death_r72.gif')
(H/'compose.py').write_text(c,encoding='utf-8')
print('Scoped native lance contact, bow, render and review recipes ready')
