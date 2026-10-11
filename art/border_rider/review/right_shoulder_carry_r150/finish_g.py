"""Bind final evidence; never manufacture author acceptance or rewrite failures."""
import json,hashlib
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bank=json.loads((O/'fitting_manifest_g.json').read_bytes());audit=json.loads((O/'saved_audit_g.json').read_bytes());contract=json.loads((O/'preservation_contract_g.json').read_bytes());layout=json.loads((O/'layout_manifest_g.json').read_bytes());renders=json.loads((O/'render_manifest_g.json').read_bytes())
assert len(bank['sources'])==2 and all(r['pass'] for r in audit['records']) and all(r['pass'] for r in contract['records'])
bindings={r['id']:r['candidate_sha256'] for r in bank['sources']}
assert bindings=={r['id']:r['candidate_sha256'] for r in audit['records']}=={r['id']:r['candidate_sha256'] for r in contract['records']}
for row in bank['sources']:
    assert sha(R/row['candidate'])==row['candidate_sha256'];assert sha(R/row['source'])==row['source_sha256']
for row in layout['files']:assert sha(O/row['file'])==row['sha256']
for row in renders['frames']:assert sha(O/row['file'])==row['sha256']
remaining='Author source verdict, other six stationary and all moving bow aims, independent gait/upper clocks, equipment joins, six coats/all shield patterns and shapes, eight facings, native layers/export/assignment/install and live QA'
failed=[]
for name in ('audition_a.json','motion_search_b.json','saved_audit_c.json','refined_d.json','refined_e.json','saved_audit_f.json','native_agreement_c.json'):
    failed.append({'file':name,'sha256':sha(O/name)})
logs=[]
for p in sorted((R/'art/varangian/_scratch/logs').glob('br_r150*')):
    logs.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p)})
withdrawn=[]
for folder in ('left_shoulder_carry_r148','rested_carry_r149'):
    p=R/'art/border_rider/review'/folder/'review_manifest.json';withdrawn.append({'file':p.relative_to(R).as_posix(),'sha256':sha(p),'current_disposition':'WITHDRAWN/SUPERSEDED by author RIGHT-side reset, immutable historical evidence'})
failure={'schema':'r150-failure-review/1','issue':'U-BOR-01','author_request':'Undo changes since left-shoulder proposal; correct intended attachment to RIGHT shoulder and horse RIGHT flank; diagonal on torso turn.','installed_changes':False,'findings':[{'severity':'major','cause':'Historical LEFT attachment is superseded by current RIGHT request','evidence':'preservation_contract_g.json reopens actual R149I native mount and fails current RIGHT contract; new native scenes pass it','confidence':'measured','correction':'reconstruct from protected R147 actors, never left trial geometry'},{'severity':'major','cause':'Five-frame fitting auditions omit brief cape/horse/harness crossings','evidence':'C complete saved native audit fails at58 object/phase records across two actions','confidence':'measured','correction':'separate bounded smooth local prop pivots, complete reopened E audit'},{'severity':'moderate','cause':'D fitting predicted wall-frame direction at a loop clock alias','evidence':'native_agreement_c.json: at810.5 actual source clock595; up to0.97m wrong predicted prop','confidence':'reproduced','correction':'E uses actual evaluated source phase; original actor timing and keys preserved'}],'preserved_failed_trials':failed,'private_logs':logs,'withdrawn_evidence':withdrawn,'remaining':remaining,'reviewer':'Sol self-audit; no independent review or author approval claimed'}
failure['findings'][1]['correction']='Separate bounded smooth local prop pivots, complete reopened F/G whole/half and targeted-quarter audits'
failure['findings'].append({'severity':'moderate','cause':'Normalizing an interpolated guide about the butt displaces its support, and half-frame sampling omitted a horse crossing at790.25','evidence':'saved_audit_f.json: rear349 checks fail one horse crossing and2.04mm max seating error','confidence':'reproduced','correction':'G uses a support-centred native guide and derives the butt by normalized axis times1.85m; separate45-quarter-pose probe selects1degree eased recovery tilt; verify actual saved G action'})
failure['current_source']='Forward F exact unchanged passed source plus rear G separate support-centred correction'
(O/'FAILURE_REVIEW.json').write_text(json.dumps(failure,indent=2)+'\n',encoding='utf-8')
manifest={'schema':'r150-right-shoulder-review/1','state':'PROPOSED RIGHT-shoulder complete stationary forward/rear trials; author review and complete bank OPEN','baseline':'protected R147 actor bank, no R148/R149 fitting/compensation','source_bank':'fitting_manifest_g.json','source_bank_sha256':sha(O/'fitting_manifest_g.json'),'audit':'saved_audit_g.json','audit_sha256':sha(O/'saved_audit_g.json'),'preservation':'preservation_contract_g.json','preservation_sha256':sha(O/'preservation_contract_g.json'),'render':'render_manifest_g.json','render_sha256':sha(O/'render_manifest_g.json'),'layout':'layout_manifest_g.json','layout_sha256':sha(O/'layout_manifest_g.json'),'failure_review_sha256':sha(O/'FAILURE_REVIEW.json'),'full_lance_length_m':2.76,'shaft_center_to_actual_garment_m':.038,'whole_half_samples':sum(r['samples'] for r in audit['records']),'source_actions':list(bindings),'rigid_body_simulation':False,'sprites_exported':False,'installed':False,'author_review':'pending','complete_visual_review':'pending self-review; fill only after inspecting all decoded views','remaining':remaining,'recipes':{p.name:sha(p) for p in O.glob('*.py')}}
manifest['whole_half_samples']=sum(r['whole_half_samples'] for r in audit['records'])
manifest['total_saved_samples']=sum(r['samples'] for r in audit['records'])
manifest['extra_quarter_samples']=sum(r['extra_quarter_samples'] for r in audit['records'])
manifest['unchanged_forward_audit_reuse']='Exact source SHA matched F saved302-pose PASS and original-material/host preservation; no forward modifications'
manifest['rear_native_support_origin']='Support centre; normalized axis derives lower end, avoiding contact slip during interpolation'
(O/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
print('Final native/media bindings and failure evidence verified; visual and author review separate.')
