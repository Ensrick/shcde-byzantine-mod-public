"""Apply the author's scope correction; measured carrier findings stay historical."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;UNIT=HERE.parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8',newline='\r\n')
def main():
    p=UNIT/'ANIMATION_CHECKLIST.json';q=read(p)
    words=["Axes don't stab. Let's see your attempt at an axe swing. There is no fall from ladder. That's nonsense.","There's only 2 deaths, melee and arrow","Fire deaths are the same for everyone.","Maybe it's disease death that has no blood?"]
    q['author_scope_override']={'date':'2026-10-05','author_words':words,'scope':'One axe-swing family; two unit-specific deaths, melee and arrow. Fire death is shared. No stab or ladder fall in this unit review queue. Bloodless disease-death attribution unconfirmed.'}
    removed={'melee_stab','ladder_fall','death_backward'}
    q['rows']=[r for r in q['rows'] if r['id'] not in removed]
    for r in q['rows']:
        if r['id']=='melee_swing':r.update(label='Hand-axe swing (primary / alternate carrier blocks)',slots='792-839, 864-887',historical_action='Sentinel_Melee')
        if r['id']=='death_forward':r.update(id='death_melee',label='Melee death',slots='Melee-caused death blocks; mapping separate from number of authored motions')
    q['review_order']=['melee_swing','standing_rest','celebrate','ladder_up','ladder_down','dig_moat','fill_moat','death_melee','death_arrow'];q['next_required_review']='melee_swing'
    q['excluded']=[r for r in q['excluded'] if r.get('id') not in removed]+[{'id':k,'required':False,'status':'excluded_by_author_scope','evidence':words[:2]} for k in sorted(removed)]
    q['shared_fire_death']={'scope':'Shared for everyone per author; not a new Sentinel-specific motion'}
    q['bloodless_death']={'status':'cause_not_confirmed','evidence':'art/hoplite/CARRIER_PIKEMAN.md#deaths-states-111-116-and-the-corpse-state-110','finding':'Pikeman clean backward collapse is bloodless and also selected by some melee/siege writers. Notes do not prove disease as its cause. Do not add a disease motion merely from this hypothesis.'}
    write(p,q)
    t=read(UNIT/'CURRENT_REVIEW.json');t['next_review']={'actions':['melee_swing'],'status':'preparing_current_look_review','authority':'ANIMATION_CHECKLIST.json','review':'review/axe_swing_r50'};t['last_author_scope_override']=q['author_scope_override'];t['status']='preparing_required_axe_swing_r50';write(UNIT/'CURRENT_REVIEW.json',t)
    md=['# Sentinel animation checklist','','Author scope updated 2026-10-05. [Machine-readable queue](ANIMATION_CHECKLIST.json) and [approval receipts](CURRENT_REVIEW.json).','','**Next: axe swing. Two unit-specific deaths: melee and arrow.**','','| Animation | Status | Version / evidence |','|---|---|---|']
    for r in q['rows']:md.append('| '+r['label']+' | '+('Author-approved in 3D' if r['status']=='author_approved_3d' else 'Current Sentinel review pending')+' | '+r.get('action',r.get('historical_evidence',''))+' |')
    md+=['','Seven approved groups remain intact. Nine entries remain for current Sentinel review;', 'climb/down and dig/fill share motions. Earlier versions exist, but are not current-look approvals.','','**Excluded by current author instruction:** axe stab, ladder fall, separate backward death.','R49 hit remains archived: the Archer has no hit/flinch state. R32 ready-to-shoot idle remains optional.','Fire death is shared for everyone and is outside new Sentinel-specific motion work.','','The bloodless death may be disease-related, but that attribution is **unconfirmed**.','The existing Pikeman research documents a clean bloodless collapse also used by some melee','and siege causes. Preserve that finding without treating it as a confirmed disease animation.','','Default movement uses walk at Crossbowman speed; approved sprint is for the faster-speed add-on.','Approved level shot R27 retains separately approved R29 recurve deformation; up/down are R31.','The carrier sit/rest block has a standing-rest replacement separate from relaxed idle.','','After 3D approvals: freeze inputs, map carrier timing/facings/shared slots, render and validate','sprites, then deployment and author in-game acceptance. Carrier data may expose additional','states; it does not override the author\'s selected animation scope.','']
    (UNIT/'ANIMATION_CHECKLIST.md').write_text('\n'.join(md),encoding='utf-8',newline='\n')
    print('Author scope recorded: axe swing; two deaths; no stab/ladder fall/separate backward death; fire shared.')
if __name__=='__main__':main()
