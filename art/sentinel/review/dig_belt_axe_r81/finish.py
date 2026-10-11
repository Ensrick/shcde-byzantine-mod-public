"""Freeze the actually inspected preview and owned rows, never infer approval."""
import copy, hashlib, importlib.util,json,subprocess
from pathlib import Path
from unittest.mock import patch
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
PRIVATE=Path('C:/Users/danjo/source/repos/_codex_review_outputs/sentinel_dig_belt_axe_r81')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
r=json.loads((OUT/'build_v3_receipt.json').read_bytes());media=json.loads((OUT/'review_media.json').read_bytes())
visual=json.loads((OUT/'visual_review.json').read_bytes());assert visual['complete_loop_inspected']
checks=json.loads((OUT/'saved_v3_checks.json').read_bytes());assert not any(v['crossings'] for v in checks['contacts'])
native=json.loads((OUT/'native_guard.json').read_bytes());assert native['candidate']['maximum_pivot_error_m']<1e-5
render=json.loads((OUT/'loop_v3/render_manifest.json').read_bytes());assert render['source_sha256']==r['candidate']['sha256'] and render['status']=='complete'
assert sha(ROOT/r['candidate']['path'])==r['candidate']['sha256'] and sha(ROOT/r['source'])==r['source_sha256']
evidence=[pin(OUT/n) for n in ('build_v3_receipt.json','saved_v3_checks.json','native_guard.json','review_media.json','visual_review.json','alternate_belt_fit.json','loop_v3/render_manifest.json')]
evidence+=[pin(H/n) for n in ('case.json','build.py','verify.py','mount.py','native_guard.py','render_review.py','assemble_review.py')]
for key,hashkey in [('render_script','render_script_sha256'),('production_recipe','production_recipe_sha256'),('sprite_config','sprite_config_sha256'),('cycle_path','cycle_sha256')]:
    p=ROOT/render[key];assert sha(p)==render[hashkey];evidence.append(pin(p))
pipeline=json.loads((ROOT/'art/sentinel/game_ready_r80/pipeline_inputs.json').read_bytes())
for path in ('art/hoplite/sprites/render_sprites.py','art/sentinel/game_ready_r66/render.py'):
    assert sha(ROOT/path)==pipeline['files'][path]['sha256'], 'Production helper drifted from frozen R80 '+path
    evidence.append(pin(ROOT/path))
evidence.append(pin(ROOT/'art/sentinel/review/belt_axe_rest_r61/anchor_r61.json'))
evidence+=media['outputs']+media['overview_pages']
manifest={'schema':'sentinel_dig_axe_r81/1','state':'PROPOSED','candidate':r['candidate'],'protected_source':{'path':r['source'],'sha256':r['source_sha256']},
          'source_commit':subprocess.check_output(['git','log','-1','--format=%H','--',r['source']],cwd=ROOT,text=True).strip(),
          'evidence':evidence,'visual_review':visual,'author_approved':False,'installed':False,
          'scope':'Axe rigid attachment/fitting only, stowed at rear-left belt for unchanged complete digging. Other actions remain unchanged. Runtime/atlas update not performed.',
          'remaining':['Exact-source author multi-angle 3D approval','Seven shield/eight facing existing64-pose bank replacement','Closed-game committed atlas-only guarded install/rollback','Author live acceptance']}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
sp=importlib.util.spec_from_file_location('_r81_export_gate',H/'export_gate.py');gate=importlib.util.module_from_spec(sp);sp.loader.exec_module(gate)
assert gate.validate(require_author=False)['passed_offline']
fixtures=[]
try:gate.validate()
except AssertionError as e:
    assert 'awaits author' in str(e);fixtures.append({'case':'actual_unapproved_source','rejected':True,'reason':str(e)})
else:raise AssertionError('Unapproved source allowed through export gate')
read=Path.read_bytes
for label,file,change in [('empty_equipment_contacts','saved_v3_checks.json',lambda d:d.update(contact_objects=[])),
                           ('mesh_contact','saved_v3_checks.json',lambda d:d['contacts'][0].update(crossings={'Male_Peasant_Arms':1})),
                           ('lost_attachment','native_guard.json',lambda d:d['candidate'].update(maximum_pivot_error_m=.02)),
                           ('missing_native_phases','native_guard.json',lambda d:d['candidate'].update(rows=[])),
                           ('failed_preservation','saved_v3_checks.json',lambda d:d.update(other_objects_error_max=.1))]:
    target=OUT/file;d=json.loads(read(target));change(d);payload=json.dumps(d).encode()
    def replaced(p,payload=payload,target=target):return payload if p==target else read(p)
    with patch.object(Path,'read_bytes',replaced):
        try:gate.validate(require_author=False)
        except AssertionError:fixtures.append({'case':label,'rejected':True})
        else:raise AssertionError('Corrupted acceptance condition passed '+label)
candidate=ROOT/r['candidate']['path']
def stale(p):return b'stale-input' if p==candidate else read(p)
with patch.object(Path,'read_bytes',stale):
    try:gate.validate(require_author=False)
    except AssertionError:fixtures.append({'case':'changed_candidate','rejected':True})
    else:raise AssertionError('Changed candidate passed')
(OUT/'export_gate_checks.json').write_text(json.dumps({'offline_passed':True,'fixtures':fixtures,'author_approved':False,'scope':'Real pending approval and in-memory corruption checks of the scoped export gate; no fabricated author verdict and no file mutation.'},indent=2)+'\n')
p=ROOT/'art/sentinel/DIG_CURRENT.json';old=json.loads(p.read_bytes())
new=copy.deepcopy(old);new.update(state='correction_3d_review_pending',request=json.loads((H/'case.json').read_bytes())['request'],
    case='art/sentinel/review/dig_belt_axe_r81/case.json',candidate=r['candidate'],review='art/sentinel/review/dig_belt_axe_r81/README.md',
    preview='art/sentinel/review/dig_belt_axe_r81/out/sentinel_dig_belt_axe_r81.gif',saved_checks='art/sentinel/review/dig_belt_axe_r81/out/saved_v3_checks.json',
    contact_regression='art/sentinel/review/dig_belt_axe_r81/out/native_guard.json',receiver_equipment_author_approved=False,installed=False,
    installed_source=old.get('installed_source',old['candidate']),installed_version=old['version'],retained_approval='R79 body, shovel/dirt, hidden bow and fitted shield; axe attachment acceptance reopened',
    remaining=manifest['remaining'])
new.pop('approval',None);p.write_text(json.dumps(new,indent=2)+'\n',encoding='utf-8')
board=json.loads((ROOT/'PROJECT_WORK_ITEMS.json').read_bytes());parent=next(p for p in board['deliverables'] if p['id']=='U-SEN');item=next(i for i in parent['items'] if i['id']=='U-SEN-03')
old_evidence=item['evidence'];new_evidence='R81 PROPOSED axe attachment correction after installedR80/0.1.60.3 failure. Static-turntable baseline reproduced; v3 hangs from actual rear-left belt, clear of digging arm. Reopened769 half-times preserve65 bones and all other objects/mesh/UV/weights/material slots;97 actual gear contact samples clear. All64 native times pass independent belt-pivot/gravity/loop checks. Complete97-time/three-angle Cycles preview inspected. Author3D review/export/atlas-only install and in-game acceptance OPEN; R80 remains installed. R79 body/shield approval credited. art/sentinel/review/dig_belt_axe_r81/README.md and INCIDENT.md.'
whole=[p for p in H.iterdir() if p.is_file()]
whole += [OUT/n for n in ('Sentinel_Dig_Belt_Axe_R81_v3.blend','build_v3_receipt.json','saved_v3_checks.json','native_guard.json','baseline_red_v3.json','alternate_belt_fit.json','alternate_anchors.json','heading_fit.json','heading_lean_fit.json','belt_fit.json','build_receipt.json','build_v2_receipt.json','saved_checks.json','saved_v2_checks.json','review_media.json','visual_review.json','manifest.json','export_gate_checks.json')]
whole += [ROOT/v['path'] for v in media['outputs']+media['overview_pages']]
whole += [OUT/'loop_v3/render_manifest.json',p]
spec={'whole':[v.relative_to(ROOT).as_posix() for v in whole],
      'rows':[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[old_evidence,new_evidence]]},
              {'path':'ISSUES.md','text':'','replace':[[old_evidence,new_evidence]]},
              {'path':'DESIGN.md','after':None,'text':'2026-10-10 Sentinel dig equipment requirement: stowed axe must stay attached and move with the soldier through the digging/filling cycle. Author report: "I just realized the axe isn\'t moving with him. It\'s not attached during this animation." Preserve approved body/shield/tool motion while correcting the attachment; new fitting approval remains separate.'},
              {'path':'art/sentinel/ANIMATION_CHECKLIST.md','text':'','replace':[
                  ['| Dig moat | R79 source approved; R80 installed, game QA pending | game_ready_r80/install_receipt.json |','| Dig moat | R79 body/shield approved; R81 axe preview pending; R80 installed attachment failure | review/dig_belt_axe_r81/README.md |'],
                  ['| Fill moat (reverse dig) | R80 native reverse installed, game QA pending | game_ready_r80/install_receipt.json |','| Fill moat (reverse dig) | R81 axe correction also applies to reverse; approval/export pending | review/dig_belt_axe_r81/README.md |']]},
              {'path':'WORK_LOG.md','after':None,'text':'2026-10-10 Sol RESULT U-SEN-03 / Sentinel axe R81 PROPOSED: reproduced static-turntable axe in installedR80; kept failed baseline and receipts. Rejected rigid/hanging right-side mounts with arm/tool crossings. Candidatev3 follows rear-left actual belt with downward outward haft;769 saved half-times preserve65 bones and all other objects/meshes/UV/weights/material slots/visibility,97 evaluated contact samples0crossings,64 native phases andloop pass. Complete3-angle97-time Cycles preview and matched before/after inspected; export gate rejects7 missing/corrupt conditions including actual missing approval. Author3D review, export, guarded atlas-only install and liveQA OPEN. R80/Units0.1.60.3 remains installed; no game launch/writes. art/sentinel/review/dig_belt_axe_r81/README.md'}]}
(PRIVATE/'finish_spec.json').write_text(json.dumps(spec));(PRIVATE/'finish_message.txt').write_text('Preview corrected Sentinel digging belt axe with attachment regression gates')
subprocess.run(['C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe','tools/git/rowcommit.py','.',str(PRIVATE/'finish_spec.json'),str(PRIVATE/'finish_message.txt')],cwd=ROOT,check=True)
print('R81_FROZEN_PREVIEW',r['candidate']['sha256'],len(fixtures),'install unchanged')
