from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r110');assert not O.exists();O.mkdir(parents=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
prev=H.parent/'design_r109';c=json.loads((prev/'CURRENT_REVIEW.json').read_text());m=json.loads((prev/'media_receipt.json').read_text());root=Path(m['review']).parent
for z in c['native_banks'].values():assert sha(z['scene'])==z['sha256']
for name,digest in m['files'].items():assert sha(root/name)==digest
approval={'date':'2026-10-14','quote':"Looks good, let's move on to the full-speed riding animations for both armor types and weapon variants.",'native_banks':c['native_banks'],'shown_media_receipt_sha256':sha(prev/'media_receipt.json'),'verified_review_files':len(m['files']),'scope':'All four displayed R109 complete native slow-riding combinations approved. No later full-speed, palette/coats, sprites/runtime or game acceptance implied.','author_native_approved':True,'installed':False}
p=prev/'AUTHOR_APPROVAL_2026-10-14.json';assert not p.exists();p.write_text(json.dumps(approval,indent=2)+'\n',encoding='utf-8')
case={'request':approval['quote'],'allowed':'Complete approved R76/R84 full-speed horse/rider balance and forward lance, on current R109 outfits and original hands. Explicit original native galloping horse/body/armor/tack surfaces with current material role bindings; keep current fitted left arm. Four complete native previews before next work.','protected':'Original meshes, UVs, weights, fists/fingers, current fit, shaders, images, rest/limits and source actions. New dedicated action, rigid gear parents and displayed horse source copies only.','native_fps':40,'frames':[1,33],'cycle_seconds':0.8,'author_review':'pending','installed':False}
(H/'case.json').write_text(json.dumps(case,indent=2)+'\n',encoding='utf-8')
print('R109 author approval verified; R110 full-speed case started.')
