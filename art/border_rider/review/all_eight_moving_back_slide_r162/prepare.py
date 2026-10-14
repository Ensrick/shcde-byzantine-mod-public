"""Freeze seven original moving shots, their approved standing fits, and forward approval."""
import hashlib,json
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/moving_back_slide_r161'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((P/'review_manifest.json').read_bytes());assert sha(R/m['candidate'])==m['candidate_sha256']
media=[a for a in m['media'] if a['file'].endswith('.gif')];assert len(media)==2
for a in media:assert sha(R/a['file'])==a['sha256']
approval={'date':'2026-10-14','author_words':"Good, let's see the other shooting directions while riding.",'scope':'Shown complete forward moving-shot carried-lance fit only. Original body/horse/shot and prior standing approvals preserved. Not approval of other moving carries, full gear contacts, independent clocks or game integration.','source_commit':'1fe2a94289','candidate':m['candidate'],'candidate_sha256':m['candidate_sha256'],'preview_manifest':(P/'review_manifest.json').relative_to(R).as_posix(),'preview_manifest_sha256':sha(P/'review_manifest.json'),'media':media,'active_source':False,'installed':False}
dest=P/'approval.json'
if dest.exists():assert json.loads(dest.read_bytes())==approval
else:dest.write_text(json.dumps(approval,indent=2)+'\n')
standing=json.loads((R/'art/border_rider/review/all_eight_back_slide_r160/review_manifest.json').read_bytes())['bank'];sources=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes())['actions'];bank=[]
for i,s in enumerate(standing):
    original=next(a for a in sources if a['id']=='moving_aim_'+str(i));assert sha(R/original['candidate'])==original['candidate_sha256'];assert sha(R/s['candidate'])==s['candidate_sha256']
    row={'index':i,'id':original['id'],'label':s['label'],'source':original['candidate'],'source_sha256':original['candidate_sha256'],'approved_reference':s['candidate'],'approved_reference_sha256':s['candidate_sha256'],'reference_prefix':('R157' if i==0 else 'R159' if i==3 else 'R158' if i==4 else 'R160_'+str(i)),'approved_moving_carry':i==0,'valid_frame_range':[691,810],'fps':30}
    if i==0:row.update(candidate=m['candidate'],candidate_sha256=m['candidate_sha256'],native_render=(P/'native_render.json').relative_to(R).as_posix(),native_render_sha256=sha(P/'native_render.json'),audit=(P/'audit_A.json').relative_to(R).as_posix())
    bank.append(row)
(O/'_work').mkdir(exist_ok=True);(O/'inputs.json').write_text(json.dumps({'scope':'Eight distinct relative moving shots. Approved forward source/pixels reused unchanged; seven new carries use corresponding approved standing torso-local paths.','forward_approval':dest.relative_to(R).as_posix(),'forward_approval_sha256':sha(dest),'bank':bank},indent=2)+'\n')
# Reuse the exact working forward recipe, with explicit per-action IO only.
original=(P/'build.py').read_text();text=original.replace('case=json.loads((O/\'case.json\').read_bytes());',"INDEX=globals().get('ACTION_INDEX');assert INDEX in range(1,8);case=json.loads((O/'inputs.json').read_bytes())['bank'][INDEX];")
text=text.replace("O/'_work/forward_reference.npz'","O/'_work'/('standing_reference_'+str(INDEX)+'.npz')")
text=text.replace("O/'_work/Border_Rider_moving_aim_0_R161A.blend'","O/'_work'/('Border_Rider_moving_aim_'+str(INDEX)+'_R162A.blend')")
text=text.replace('R161','R162').replace("O/'raw_source_A.json'","O/('raw_source_'+str(INDEX)+'.json')").replace("O/'source_A.json'","O/('source_'+str(INDEX)+'.json')").replace("O/'audit_A.json'","O/('audit_'+str(INDEX)+'.json')").replace("O/'_work/captured_gear_A.npz'","O/'_work'/('captured_gear_'+str(INDEX)+'.npz')")
text=text.replace('Complete saved synchronized moving-forward shot.','Complete saved synchronized direction-matched moving shot.').replace('Moving-forward carry only; preserve full original horse/rider shooting action.','Direction-matched moving carry; preserve complete original horse/rider shot.')
assert 'case.json' not in text and 'forward_reference.npz' not in text and 'bpy.data.objects[pole.name]' not in text and 'source_A.json' not in text
(O/'native_action.py').write_text(text);(O/'recipe_receipt.json').write_text(json.dumps({'working_recipe':(P/'build.py').relative_to(R).as_posix(),'working_recipe_sha256':sha(P/'build.py'),'adapted_recipe':'native_action.py','adapted_recipe_sha256':sha(O/'native_action.py'),'change':'Only per-action input/output/reference selection and new object prefix. The reopened object is reacquired by name; native material fingerprints remain in memory across save/reopen. No actor, guard or source timing edits.'},indent=2)+'\n')
print('Frozen all8 sources; recorded forward author approval and prepared seven-action recipe.')
