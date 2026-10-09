"""Record only this initial-pose proposal and owned Hoplite delivery fields."""
import copy,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
ROOT=H.parents[3]
def ref(p):
    return {'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
checks=json.loads((H/'out/saved_start_checks_r2.json').read_bytes())
assert checks['mechanical_passed'] and not checks['geometry_passed']
p=ROOT/'art/hoplite/actions/DIG_CURRENT.json'
before=p.read_bytes();a=json.loads(before)
a['historical_r39_static_review']=copy.deepcopy(a['current_dig_candidate'])
a['historical_r39_static_review']['author_start_verdict']={'date':'2026-10-09','words':["From the side profiles, I can see he's doing an air sit","He needs to stand up more straight"],'scope':'R39 initial stance rejected; shove remains unapproved and is not the new endpoint.'}
proposal={'revision':'R40 upright initial stance','state':'STATIC_INITIAL_REVIEW_PENDING_SHOVEL_PLACEMENT_AND_LEFT_COAT_OPEN',
          'scene':ref(H/'out/upright_start.blend'),'candidate':ref(H/'out/upright_start.blend'),
          'recipe':ref(H/'out/build_start_c.json'),'verification':ref(H/'out/saved_start_checks_r2.json'),
          'preview':ref(H/'out/upright_start_4view.png'),'media_manifest':ref(H/'out/review_c/render_manifest.json'),
          'mechanical_passed':True,'equipped_geometry_passed':False,'complete_native_loop':False,
          'author_approved':False,'installed':False,
          'scope':'ONE initial pose only; no shove/end/interpolation/full action/shared accepted bank/sprite export/install.',
          'change':'Pelvis up8cm and22cm toward fixed feet; chest inclination45.64to23.64deg. Right knee41.15to24.27deg, left39.10to45.86deg. Exact original leg lengths/soles/forward knee sides retained.',
          'preserved':'Both entire M36 hand-tool matrices/shaft stations/fingers and local arms/clavicles unchanged; LEFT underhand and RIGHT overhand. Upper body/tool rigid transport, original caps/assets and back shield mount preserved.',
          'shovel_placement_concern':'Coupled upright movement raises blade to55.75cm and lowers shaft pitch to26.29deg; not final approved working hold.',
          'geometry':'Actual full selected arms/sleeves vs shield and shield/cuirass clear. LEFT distal skin/coat9 new identities vs p14,0 new vs M36 seed; inherited refusal remains open.',
          'pixel_review':'Root inspected all4 native cardinal images plus front-right. Same-agent saved verification; not independent review.'}
a['current_dig_candidate']=copy.deepcopy(proposal)
a['current_static_initial_pose']=copy.deepcopy(proposal)
a['current_static_study']=copy.deepcopy(proposal)
a['current_static_end_pose']=None
a['current_motion']=None
a['latest_request']='2026-10-09 author rejects R39 initial air sit; modify START only to stand more straight. Preserve LEFT underhand/RIGHT overhand; latest wrist-angle freedom remains available but selected pose keeps both exact grips.'
a['dig_motion_status']='R40 ONE upright starting-pose proposal ready; source joint/contact checks pass, shovel height/inclination and inherited LEFT coat contacts remain open. Author initial verdict pending; no accepted full dig/fill.'
a['current_direction_review']=proposal['media_manifest']
a['preview']=proposal['preview'];a['manifest']=proposal['media_manifest']
a['author_approved']=False;a['installed']=False
a['current_arm_drive_study']={'state':'DEFERRED_UNTIL_INITIAL_STANCE_REVIEW','scope':'R39 push is retained historically; no new endpoint or motion from R40 initial.'}
a['active_full_motion_development']=None
a['latest_author_dig_correction']={'date':'2026-10-09','type':'AUTHOR_REJECTED_START_AIR_SIT','words':['We need to modify the start position. From the side profiles, I can see he\'s doing an air sit','He needs to stand up more straight'],'scope':'ONE initial stance before push or animation.'}
a['author_feedback']['active_chunk']='R40 upright initial stance only';a['author_feedback']['scope']=a['latest_request']
a['current_grip_study']['superseded_by']=proposal['preserved']
a['limitations']=[proposal['scope'],proposal['shovel_placement_concern'],proposal['geometry'],'Current pose approval pending; saved-pose checks are a same-agent second pass.']
a['next_work']='Review R40 upright initial stance from4 directions; resolve higher/shallower shovel and inherited LEFT coat contacts before making a compatible static shove. No connecting animation until the static setup is suitable; full dig/fill/export/sharing/game remain open.'
assert p.read_bytes()==before
p.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p=ROOT/'PROJECT_WORK_ITEMS.json';before=p.read_bytes();w=json.loads(before)
hop=next(x for x in w['deliverables'] if x['id']=='U-HOP')
hop['current_parts']='Installed/historical approvals retained. R39 initial air sit rejected; R40 ONE higher/upright starting stance proposed with exact grips/feet. Shovel placement and inherited LEFT coat contacts remain open; no new motion acceptance/export/install.'
i=next(x for x in hop['items'] if x['id']=='U-HOP-02');i['status']='open'
i['evidence']+=' 2026-10-09 author rejects R39 air sit and requests stand more straight. R40 ONE initial native art/hoplite/actions/dig_upright_start_r40/out/upright_start.blend, four-view preview out/upright_start_4view.png. Same-agent reopened native caps/assets/exact both grips/soles/forward knees pass. Hips up/forward and chest more upright; RIGHT knee straightens, LEFT supports wider stance. Shovel becomes higher/shallower; LEFT coat9 inherited source-new identities remain refused. Static start verdict pending; no compatible new push/full motion/game.'
assert p.read_bytes()==before;p.write_text(json.dumps(w,ensure_ascii=False)+'\n',encoding='utf-8')
with (ROOT/'WORK_LOG.md').open('a',encoding='utf-8') as f:
    f.write('\n2026-10-09 Sol Hoplite R40 RESULT: ONE upright start proposed at '+proposal['scene']['sha256']+'. Hip up8cm/forward22cm, torso45.64to23.64deg; right knee straighter, left support flex slightly increases. Exact M36 BOTH grips/fingers/arm bases/soles/source assets/caps/shield mount preserved. Reopened same-agent checks PASS; LEFT coat9 source-new identities inherited from M36,0 new vs seed, geometry remains refused. Native4 cardinal views and front-right self-reviewed. Shovel now55.75cm high/pitch26.29deg; placement not approved. A/B/D refusals and initial checker toe-selection error preserved, r2 correctly checks spine subtree separately from legs. Author initial verdict/U-HOP-02 OPEN; no motion/bank/sprites/export/install/game/desktop.\n')
decision='2026-10-09 Hoplite dig starting stance (author direction, not pose acceptance): stand more straight; remove the air-sit silhouette seen in side profiles. Modify the initial stance first, preserving LEFT underhand and RIGHT overhand shovel use; review the static stance before its push or complete animation.'
with (ROOT/'DESIGN.md').open('a',encoding='utf-8') as f:f.write('\n'+decision+'\n')
print('R40 initial authority and owned Hoplite delivery evidence updated')
