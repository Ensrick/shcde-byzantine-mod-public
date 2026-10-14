"""Complete native motion diagnostic, explicitly retaining failed garment fitting."""
import json,hashlib,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_overhead_r1';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();rel=lambda p:p.relative_to(R).as_posix()
b=read(O/'build_receipt_s.json');m=read(O/'manifest_s.json');v=read(H/'VISUAL_REVIEW_S.json');ph=read(H/'PHASE_VISUAL_S.json');videos=read(O/'video_receipt_s.json');k=read(O/'kinematics_s.json');assert m['sampled_poses']==129;assert v['state']=='COMPLETE_NATIVE_BANK_SELF_REVIEW' and len(v['opened_banks'])==18 and v['native_frames_inspected']==195;assert sha(O/b['candidate'])==b['candidate_sha256']==m['candidate_sha256']==v['candidate_sha256']==ph['candidate_sha256']
for mapping in [read(H/'SOURCES.json')['files'],read(R/'art/varangian/review_tools/axe_combat_idle_r1/REVIEW_RECEIPT.json')['files'],v['opened_banks'],ph['opened']]:
 for n,d in mapping.items():assert sha(R/n)==d,n
for view,q in videos.items():assert q['frames']==128 and q['fps']==30 and sha(O/q['file'])==q['sha256']
for stage in ['blend_s','proof_s','render_s','package_s','encode_s']:assert read(O/(stage+'_worker.json'))['state']=='COMPLETE'
(H/'README.md').write_text('''# Varangian one-handed axe overhead R1 S

Complete motion DIAGNOSTIC for author review. Physical sleeve/cloth fitting OPEN.
Full backswing, body/right-foot-step strike, accelerated planar axe-head path and
guard recovery. Original local wrists/fingers, rigid grip, fitted forearm shield,
outfit/team materials preserved. Source guard appearance at entry and closure.

Main strike fits actual head position and blade normal, not just wrist and haft.
Native R delivery diagnostic accelerates0.51→13.05m/s, head velocity plane-error
fraction below0.001 through most delivery. S retains that strike and cleared P
guard preparation/recovery. Actual native half-frame joint turn max13.57deg.
References: approved axe idle A, sword R4 checkpoint, original CC0 Quaternius A/B
complete native reference auditions; actual provenance/coverage in SOURCES and
REFERENCE_*_VISUAL. These references are not clinical biomechanics certificates.

All129 saved poses checked; native guard/grip/source/foot/cloth contact results
remain in manifest_s.json. Six pre-key shirt/chest contact phases remain near
delivery. CHECK_FAILED stays recorded; physical sleeve fitting is unresolved.
Raw cloak/arm-joint garment crossings are also reported separately from chest.
Cloak remains source fitted kinematic cloth; no fresh Cloth solve or claim of
complete clothing-layer clearance. This is a motion review, not an export gate.

All195 native game/quarter/side frames, including closure, opened in18 chronological
banks. Equipped/unobstructed arm phases inspected; self-review only. Three exact
30fps420x480 MP4s repeat the complete64-frame action twice. No realtime playback
or independent review claimed. All182 approved idle files and13 inputs unchanged.
Author motion verdict pending; prior approvals retained. No sprite/export/install,
runtime/game/desktop changes or Downloads scratch. Failed scenes/helpers/logs and
receipts are retained in the owned failures folder; see INCIDENT.

- [Game angle](../../review/axe_overhead_r1/overhead_game_s.mp4)
- [Quarter angle](../../review/axe_overhead_r1/overhead_quarter_s.mp4)
- [Side angle](../../review/axe_overhead_r1/overhead_side_s.mp4)
''')
with (H/'INCIDENT.md').open('a') as out:out.write('''

Final S motion DIAGNOSTIC: fitting only wrist/haft let the blade leave its path.
Native P projection still failed this requirement; Q pronation alone could not
correct the shoulder trajectory. R fits actual axe-head arc plus blade-plane
normal through the complete accelerating delivery. Saved native probe shows
delivery0.51→13.05m/s, plane-velocity fraction mostly below0.001, max13.57deg
half-frame joint step. S uses this main strike with source-cleared preparation
and recovery. Complete media is for author motion review, not physical approval.
Six pre-key delivery shirt/chest-contact phases and raw cloak/joint layers remain
OPEN. Do not close/export/install on this receipt. Source appearance/hands and
approved idle unchanged. Native check failures and limits are preserved.
''')
paths=[p for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json']+[O/b['candidate']]+[p for p in O.glob('*') if p.is_file() and p.suffix in ['.json','.jpg','.mp4','.log','.err']]+list((O/'proof_s').glob('*.png'))+[p for p in (O/'failures').rglob('*') if p.is_file()]
r={'state':'COMPLETE_MOTION_DIAGNOSTIC_AUTHOR_PENDING_SLEEVE_FIT_OPEN','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'candidate':rel(O/b['candidate']),'candidate_sha256':b['candidate_sha256'],'source':b['source'],'source_sha256':b['source_sha256'],'native_sampled_poses':129,'native_inspected_frames':195,'opened_banks':18,'opened_stills':len(ph['opened']),'videos':videos,'kinematics':k,'native_check_state':m['state'],'native_check_failures':m['failures'],'visual_self_review':v,'limits':m['limits']+['Physical sleeve/cloth fit unresolved; complete motion review only. No closure or export/install gate.','Self-inspected native frame banks; no independent review/realtime video playback.'],'author_review':'PENDING','deployment':'NONE','files':{rel(p):sha(p) for p in sorted(set(paths))},'canonical_helper_text_sha256':{rel(p):hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in H.rglob('*') if p.is_file() and p.suffix in ['.py','.md','.json'] and p.name!='REVIEW_RECEIPT.json'}}
(H/'REVIEW_RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n');(O/'progress.json').write_text(json.dumps({'state':r['state'],'candidate_sha256':b['candidate_sha256'],'native_check_failures':m['failures'],'author_approved':False},indent=2)+'\n');print('COMPLETE_DIAGNOSTIC_S_PINNED')
