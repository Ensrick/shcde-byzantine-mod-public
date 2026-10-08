from intake import *
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';d=json.loads(p.read_text(encoding='utf-8'))
d['shield_death_contact_review']='art/cataphract/review/shield_collision_r71/README.md'
d['shield_death_contact_status']='PROPOSED R71 loose-shield alternative: round and white-chevron teardrop complete native fall, original body/cloth/lance/arrow/blood protected. Actual surface contacts sampled385 phases each; full native multi-angle review. Stay-strapped choice not resolved; other teardrop geometry groups, export and game pending. Historical R69 fall/spear approval preserved.'
d['shield_death_contact_receipts']=['art/cataphract/review/shield_collision_r71/round_scene_receipt.json','art/cataphract/review/shield_collision_r71/teardrop_scene_receipt.json']
p.write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
p=R/'art/cataphract/APPROVALS.md';t=p.read_text(encoding='utf-8')
row='| Death shield collision | PROPOSED R71; loose attachment and author visual verdict pending | review/shield_collision_r71; scene receipts, saved checks, physical catalog and visual review | Native rigid-body round and white-chevron teardrop alternatives; body/fists/materials/cloth/lance/arrow/blood retained. Sampled actual surface checks and whole-action native views | R69 fall/spear approval historical; stay-strapped route, other teardrop geometry, export and game not accepted |'
if '| Death shield collision |' not in t:t=t.replace('In-game ACCEPTED verdicts:',row+'\n\nIn-game ACCEPTED verdicts:')
p.write_text(t,encoding='utf-8')
p=R/'PROJECT_WORK_ITEMS.json';d=json.loads(p.read_text(encoding='utf-8'));cat=next(x for x in d['deliverables'] if x['id']=='U-CAT')
cat['current_parts']=cat['current_parts'].split(' Shield contact R71:')[0]+' Shield contact R71: round/white-chevron teardrop loose-shield native proposals, sampled actual contacts and complete views; original approved fall protected. Attachment choice, other teardrop geometry and author verdict pending. No install.'
item=next(x for x in cat['items'] if x['id']=='U-CAT-02')
item['evidence']=item['evidence'].split(' R71 shield contact:')[0]+' R71 shield contact: art/cataphract/review/shield_collision_r71/README.md. Native rigid-body released round/teardrop candidates,385-phase actual surface contact and protected-body checks each; complete multi-angle views. Attachment choice and author review pending; other teardrop geometry groups need their own trials. No export/install. R69/R70 sources retained.'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=R/'WORK_LOG.md';lines=p.read_text(encoding='utf-8').splitlines()
for i,line in enumerate(lines):
 if 'Cataphract chat)' in line and '| Shield death collisions R71 |' in line:
  lines[i]=line.split('| ACTIVE:')[0]+'| PROPOSED: loose-shield native round/white-chevron teardrop candidates; rejected trials retained. Exact approved fall/fists/materials/garments/pole/arrow/blood preserved,385 contact phases each and complete fixed native views. Attachment choice, other physical teardrop groups and author verdict pending. No export/install/game |'
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
