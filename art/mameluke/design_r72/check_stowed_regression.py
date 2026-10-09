"""Actual retained bad/good native stowed-blade geometry, independent of previews."""
from pathlib import Path
import bpy,json,hashlib
H=Path(__file__).resolve().parent;rows=[]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for label,receipt in [('initial_red',json.loads((H/'initial_loadout_receipt.json').read_text())),('corrected_green',json.loads((H/'loadout_receipt.json').read_text()))]:
 assert sha(receipt['scene'])==receipt['sha256'];bpy.ops.wm.open_mainfile(filepath=receipt['scene'])
 s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();o=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
 rows.append({'label':label,'scene_sha256':receipt['sha256'],'evaluated_stowed_dimensions_m':list(o.dimensions),
 'blade_stowed_gate':max(o.dimensions)<.25,'nodes':[{'name':m.name,'viewport':m.show_viewport,'render':m.show_render} for m in o.modifiers if m.type=='NODES']})
assert not rows[0]['blade_stowed_gate'] and rows[1]['blade_stowed_gate']
(H/'stowed_regression.json').write_text(json.dumps({'actual_native_red_green':rows,'threshold_m':.25,'scope':'Only stowed blade visibility; not complete action or game acceptance'},indent=2))
print('## native stowed blade regression RED / GREEN reproduced',flush=True)
