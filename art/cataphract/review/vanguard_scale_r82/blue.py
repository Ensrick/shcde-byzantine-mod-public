"""Unobstructed imported-sleeve team-color diagnostic, front camera only."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent
# Reuse exact frozen-scene preservation and lighting setup; do not repeat other views.
script=(H/'render.py').read_text(encoding='utf-8');setup=script.split("render('mounted'",1)[0]
exec(compile(setup,str(H/'render.py'),'exec'),globals())
changed=[]
for m in {m for x in rec['outfit_parts'] for m in bpy.data.objects[x['candidate_object']].data.materials if m and m.get('team_colour')}:
 node=m.node_tree.nodes.get('R125_TeamTint');assert node
 strength=float(m.get('team_mask_strength',.94));node.inputs[2].default_value=(*(((1-strength)+strength*v)**2.2 for v in (.109,.29,.80)),1);changed.append(m.name)
assert len(changed)==2
render('sleeves_blue',(0,-.30,1.75),(0,1,-.10),1.35,(720,840))
d=json.loads((H/'render_receipt.json').read_text(encoding='utf-8'));assert d['scene_sha256']==rec['scene_sha256']
d['rows']=[r for r in d['rows'] if r['path']!='sleeves_blue.png']+rows
d['blue_diagnostic']='Front camera exposes both imported sleeve regions; only imported palette controls change in render memory. Other model regions retain source red. No saved model edits.'
(H/'render_receipt.json').write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
