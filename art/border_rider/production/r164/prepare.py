"""Freeze approved scene pointers and copy proven exporters into an owned revision."""
import hashlib,json,subprocess,shutil
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[3];old=R/'art/border_rider/game_ready_r138'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
review=R/'art/border_rider/review/other_actions_check_r163';m=json.loads((review/'review_manifest.json').read_bytes());i=json.loads((review/'inputs.json').read_bytes())
for a in i['actions']:assert sha(R/a['source'])==a['source_sha256']
for a in m['media']:assert sha(R/a['file'])==a['sha256']
approval=dict(date='2026-10-14',author_words="Those look good, approved. Let's fix the horse/rider timing and sprite layering next so we don't get the flickering or double rider in-game.",scope='Shown R163 non-shooting action/equipment comparison: relaxed/attentive, start-ride-stop, level/high/low thrusts, victory, both deaths, and unchanged linked lift. Original motions/fittings and prior standing/riding shot approvals preserved. No sprite/runtime/install/live acceptance granted.',source_commit='a518695970',review_manifest='art/border_rider/review/other_actions_check_r163/review_manifest.json',review_manifest_sha256=sha(review/'review_manifest.json'),sources=i['actions'],reused_native_reviews=i['reuse'],media=m['media'],active_source=False,installed=False)
(review/'approval.json').write_text(json.dumps(approval,indent=2)+'\n',encoding='utf8')
bank=json.loads((old/'inputs.json').read_bytes())
standing=json.loads((R/'art/border_rider/review/all_eight_back_slide_r160/approval.json').read_bytes())
moving=json.loads((R/'art/border_rider/review/all_eight_moving_back_slide_r162/approval.json').read_bytes())
shots={a['id']:a for a in standing['sources']+moving['sources']}
for row in bank['actions']:
 key=row['id']
 if key in shots:
  s=shots[key];row['candidate']=s['candidate'];row['candidate_sha256']=s['candidate_sha256'];row['source_frame_range']=[691,811];row['source_fps']=30;row['samples']=64;row['duration_seconds']=4.;row['source_phases']=[691+120*j/64 for j in range(64)];row['loop']=True
  receipt=R/('art/border_rider/review/all_eight_back_slide_r160/approval.json' if key.startswith('standing') else 'art/border_rider/review/all_eight_moving_back_slide_r162/approval.json');row['receipt']=receipt.relative_to(R).as_posix();row['receipt_sha256']=sha(receipt);row['source_approvals']={row['receipt']:sha(receipt)}
 elif key=='spear_attentive':
  p=R/'art/border_rider/review/spear_movement_transition_r142/attentive_shot_receipt.json';s=json.loads(p.read_bytes());row['candidate']=Path(s['candidate']).relative_to(R).as_posix();row['candidate_sha256']=s['candidate_sha256'];row['source_frame_range']=[91,411];row['source_phases']=[91+320*j/64 for j in range(64)];row['receipt']=p.relative_to(R).as_posix();row['receipt_sha256']=sha(p)
 elif key=='riding':
  p=R/'art/border_rider/review/rider_balance_r143/balance_shot_receipt.json';s=json.loads(p.read_bytes());row['candidate']=Path(s['candidate']).relative_to(R).as_posix();row['candidate_sha256']=s['candidate_sha256'];row['source_frame_range']=[133,157];row['source_phases']=[133+24*j/32 for j in range(32)];row['duration_seconds']=.8;row['receipt']=p.relative_to(R).as_posix();row['receipt_sha256']=sha(p);row['scope']='Exact steady gait cycle from approved R143 (1.4..2.2s); full entry/stop source remains preserved separately.'
 assert sha(R/row['candidate'])==row['candidate_sha256'],key
bank.update(schema='border-rider-r164-layered-export/1',source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),source_approvals={'art/border_rider/review/other_actions_check_r163/approval.json':sha(review/'approval.json')},state='FROZEN current approved base scenes; independent-clock/layer correction in progress; six-coat/seven-shield export remains separate',installed=False)
assert not (O/'inputs.json').exists(),'Frozen input bank already exists'
(O/'inputs.json').write_text(json.dumps(bank,indent=2)+'\n',encoding='utf8')
for name in ('export_support.py','layer_visibility.py','finish.py','pack.py'):
 code=(old/name).read_text();code=code.replace('R=O.parents[2]','R=O.parents[3]');(O/name).write_text(code,encoding='utf8')
code=(old/'render_batched.py').read_text().replace('R=O.parents[2]','R=O.parents[3]')
code=code.replace("sc.cycles.device='GPU';cam=rs.Camera(cfg)","sc.cycles.device='GPU';sc.render.threads_mode='FIXED';sc.render.threads=2;cam=rs.Camera(cfg)")
# Camera flags, rather than keyed hide_render, must exclude the upper actor in
# every lower beauty/ID pass. The inherited live-frame verification is retained.
code=code.replace("else:phase_indices=list(range(len(times)));facings=row['facings']","else:phase_indices=list(range(len(times)));facings=row['facings']\nif 'proof' in args:phase_indices=[0,16,32,48,63] if row['samples']==64 else [0,len(times)//2,len(times)-1]")
code=code.replace("('batched_benchmark' if benchmark else 'raw')","('proof' if 'proof' in args else 'batched_benchmark' if benchmark else 'raw')")
(O/'render.py').write_text(code,encoding='utf8')
print('Frozen29 action sources including16 approved shooting sources at64 phases; exporter camera-isolation guards retained.')
