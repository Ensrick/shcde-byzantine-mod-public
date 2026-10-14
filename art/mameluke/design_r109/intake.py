from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=H.parents[2]
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r109')
assert not O.exists();O.mkdir(parents=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
prev=H.parent/'design_r108';current=json.loads((prev/'CURRENT_REVIEW.json').read_text());media=json.loads((prev/'media_receipt.json').read_text());proof={}
for style,z in current['native_banks'].items():assert sha(z['scene'])==z['sha256'];proof[style]=z
root=Path(media['review']).parent
for name,digest in media['files'].items():assert sha(root/name)==digest
approval={'date':'2026-10-14','quote':"Looks good, let's move on to the slow riding animations for both armor types and weapon variants.",'native_banks':proof,'shown_media_receipt_sha256':sha(prev/'media_receipt.json'),'verified_review_files':len(media['files']),'scope':'All seven displayed R108 complete native idles approved. Earlier R104/R105/R107 lamellar saber approvals retained. No approval of later riding, variants, sprites, runtime or game.','author_native_approved':True,'installed':False}
p=prev/'AUTHOR_APPROVAL_2026-10-14.json';assert not p.exists();p.write_text(json.dumps(approval,indent=2)+'\n',encoding='utf-8')
case={'request':approval['quote'],'allowed':'Adopt complete approved R82/R83 slow ride, with fitted R98 carrier motion, onto current R108 outfits and grips. Four style/loadout combinations. Preserve timing, original hands/fingers, anatomy, materials and existing approvals. Action-specific animated walking barding copies retain current material slots.','protected':'All original meshes/UV/weights/materials/images/rest/limits/actions. Only new action/rigid prop mount and dedicated walking garment display bindings.','native_fps':40,'frames':[1,33],'cycle_seconds':0.8,'preview':'Complete native time at20fps; two cycles repeated honestly; game and lower quarter views, full horse/lance plus static angles.','author_review':'pending','installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
print('R108 author approval verified and recorded; R109 namespace created.')
