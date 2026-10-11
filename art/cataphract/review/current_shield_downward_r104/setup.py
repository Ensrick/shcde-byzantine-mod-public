"""Derive isolated R104 equipment diagnostics; never rebuild an approved action."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
base=H.parent/'current_shield_lance_r103'
def clone(name):
 q=(base/name).read_text(encoding='utf8').replace('R103','R104').replace('r103','r104').replace('current_shield_lance','current_shield_downward')
 q=q.replace('scale_lance_r93/scene_receipt.json','scale_actions_r94/downward_scene_receipt.json').replace("H.parent/'scale_lance_r93/author_approval.json'","H.parent/'scale_actions_r94/author_approval.json'").replace("H.parent/'scale_lance_r93/scene_receipt.json'","H.parent/'scale_actions_r94/downward_scene_receipt.json'")
 q=q.replace('exact R93 current scale medium lance','exact R94 current scale downward lance').replace('original R93','original R94 downward').replace('R93 has no hidden full shield catalog','R94 downward has no hidden full shield catalog').replace('no original full shield catalog exists in R93','no original full shield catalog exists in R94 downward').replace('Cataphract_Current_Shield_Lance_R104','Cataphract_Current_Shield_Downward_R104')
 return q
for name in ['inventory.py','run.ps1','check.py','verify_saved.py','render.py','finish.py','media.py','backup.py','summarize_contacts.py']:
 q=clone(name)
 if name=='render.py':
  q=q.replace("select('almond_kite/chevrons_white');frame(24)","""contact_rows=[(sum(sum(v.values()) for v in p['crossings'].values()),key,p) for key,v in checks['variants'].items() for p in v['crossing_phases']]
if contact_rows:
 _,contact_key,contact_phase=max(contact_rows,key=lambda x:x[0]);contact_frame=contact_phase['frame'];contact_targets=sorted({n for bodies in contact_phase['crossings'].values() for n in bodies})
else:contact_key='almond_kite/chevrons_white';contact_frame=34;contact_targets=['Cataphract_R9_Joined_Poll_Face_Armor']
select(contact_key);frame(contact_frame)""")
  q=q.replace('def frame(f):s.frame_set(f);bpy.context.view_layer.update()','def frame(f):s.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()')
  q=q.replace("[gk.world_mesh(o)[0] for o in variants['almond_kite/chevrons_white']]+[gk.world_mesh(bpy.data.objects['Cataphract_R9_Joined_Poll_Face_Armor'])[0]]","[gk.world_mesh(o)[0] for o in variants[contact_key]]+[gk.world_mesh(bpy.data.objects[n])[0] for n in contact_targets]")
  q=q.replace("f'{view}_024.png'","f'{view}_region.png'").replace("'key':'almond_kite/chevrons_white','view':view,'frame':24","'key':contact_key,'view':view,'frame':contact_frame")
  q=q.replace('Diagnostic failure evidence, not promotion','Diagnostic compatibility evidence, not promotion').replace('3 frame24 shield/horse contact closeups','3 source-phase shield/horse region closeups').replace('Native complete medium lance','Native complete downward lance')
 if name=='finish.py':
  q=q.replace("f'DIAGNOSTIC crossing interval {row[\"view\"]} frame24'","f'DIAGNOSTIC shield region {row[\"view\"]} frame{row[\"frame\"]}'").replace('teardrop_horse_contact.png','shield_horse_region.png').replace('medium-lance','downward-lance').replace('diagnostic failure evidence','diagnostic compatibility evidence')
 if name=='backup.py':q=q.replace('Teardrop lance contact gate FAILED; no correction or promotion.','Compatibility diagnostic; no correction or promotion.')
 p=H/name;assert not p.exists();p.write_text(q,encoding='utf8');compile(q,str(p),'exec') if p.suffix=='.py' else None
(H/'progress.json').write_text(json.dumps({'stage':'claimed_native_inventory_pending','job':None,'scope':'Isolated complete R94 downward lance equipment diagnostic; R103 collision candidate untouched'},indent=2)+'\n',encoding='utf8')
print('R104 isolated recipes prepared; original action sources unchanged.')
