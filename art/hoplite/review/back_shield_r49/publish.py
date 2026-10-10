"""Publish camera-only review and the author's unit-ownership correction."""
import json,hashlib,copy,subprocess,sys,importlib.util,ast
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';A=ROOT/'art/hoplite/actions/dig_equipped_shared_r48'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
inputs=json.loads((H/'inputs.json').read_bytes());assert sha(ROOT/inputs['source']['path'])==inputs['source']['sha256'];renders=[]
for folder in ('r49_shield_keys_b','r49_shield_loop'):
 p=A/'out'/folder/'render_manifest.json';m=json.loads(p.read_bytes());assert m['status']=='complete' and m['source_sha256']==inputs['source']['sha256'];assert m['focus']==[0,-.2,1.08] or max(abs(a-b) for a,b in zip(m['focus'],[0,-.2,1.08]))<1e-6
 for row in m['records']:
  for r in row['views'].values():assert sha(p.parent/r['image'])==r['sha256']
 renders.append(pin(p))
manifest={'schema':'hoplite_r49_close_back_shield/1','state':'HOPLITE_ONLY_UNCHANGED_MODEL_CLOSE_REVIEW','inputs':pin(H/'inputs.json'),'source_scene':inputs['source'],'motion_author_approved':True,'camera_only':True,'source_bytes_unchanged':True,'shield_fitting_author_approved':False,'renders':renders,'native600px_static_media':pin(OUT/'media.json'),'complete_close_loop_media':pin(OUT/'loop_media.json'),'preview':pin(OUT/'hoplite_back_shield_close.gif'),'proof_frame':pin(OUT/'hoplite_shield_proof_f00129.png'),'visual_review':pin(H/'VISUAL_REVIEW.md'),'prior_equipped_checks':pin(A/'out/equipped_checks.json'),'receiver_feedback':inputs['receiver_feedback'],'receiver_work_deferred_to_own_agents':True,'installed':False,'scope':'Visibility review only; existing Hoplite shield position/geometry, original approved motion and all other unit source files remain unchanged.'};write(H/'manifest.json',manifest)
p=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=json.loads(p.read_bytes());assert d['accepted_r47_motion']['author_approved'];d.update(latest_request='2026-10-09: Hoplite back shield is hard to see; other-unit floating shield fits belong to their own agents.',manifest=pin(H/'manifest.json'),current_review_notes=str((H/'README.md').relative_to(ROOT)),preview=manifest['preview'],current_direction_review=manifest['renders'][1],next_work='Author close Hoplite back-shield appearance review. Keep approved R47 digging unchanged; do no further Vanguard/Sentinel fitting in this chat. Reverse fill/native phase/sprite/game work remains separate.',author_feedback={'date':'2026-10-09','on':'R48 equipment demonstration and preview framing','quote':inputs['request'],'verdict':'Hoplite fit difficult to see; show close views. Other-unit floating shield fits not approved and owned by their agents.'})
candidate=d['current_dig_candidate'];candidate.update(revision='R49 closer review of unchanged R48 Hoplite back shield',preview=manifest['preview'],review_only=True,scene_unchanged=True);d['current_shared_dig_candidate']['receiver_equipment_feedback']={'quote':inputs['request'],'state':'FLOATING_REPORTED_NOT_APPROVED','ownership':'Their own unit agents; no further fitting here.','body_transfer_checks_remain_valid':True};write(p,d)
p=ROOT/'art/shared_motions/catalog.json';c=json.loads(p.read_bytes());c['motions']['dig_r47_approved']['receiver_equipment_feedback']='R48 transfer demonstrations prove source motion reuse; author reports floating Vanguard/Sentinel shields. Do not promote those equipment fits. Unit owners handle their own fitting.';c['current_dig_equipment_review']=str((H/'manifest.json').relative_to(ROOT));write(p,c)
section='''<!-- HOPLITE_R49_SCOPE_BEGIN -->
## Current ownership and equipment verdict (2026-10-09)

The author limits this chat to the Hoplite. Vanguard and Sentinel have their
own agents. Their R48 demonstrations confirmed motion reuse, but the author
reports that their shields float. **Those equipment fits are not approved.**
Use the approved R47 body/shovel/dirt importer; fit receiving kit in its owner's
chat. Collision-free triangles and a rigid bone mount do not prove a close,
attached-looking fit. The Hoplite model/motion stay unchanged in its R49 closer
side/rear review: `../hoplite/review/back_shield_r49/manifest.json`.

<!-- HOPLITE_R49_SCOPE_END -->

'''
for name in ('HUMAN_MOTION_HANDOFF.md','README.md'):
 p=ROOT/'art/shared_motions'/name;t=p.read_text(encoding='utf-8');start='<!-- HOPLITE_R49_SCOPE_BEGIN -->';end='<!-- HOPLITE_R49_SCOPE_END -->'
 if start in t:t=t[:t.index(start)]+t[t.index(end)+len(end):].lstrip('\n')
 first,rest=t.split('\n',1);p.write_text(first+'\n\n'+section+rest.lstrip('\n'),encoding='utf-8')
p=ROOT/'PROJECT_WORK_ITEMS.json';w=json.loads(p.read_bytes());hop=next(p for p in w['deliverables'] if p['id']=='U-HOP');dig=next(i for i in hop['items'] if i['id']=='U-HOP-02');hop['current_parts']='Non-dig approvals preserved. Complete R47 smooth3.2s loaded digging/toss/recovery is author-approved. R49 gives close Hoplite-only shield views with the R48 model/motion unchanged. Approved shared body importer remains available; other-unit equipment fits were reported floating and are left to their own agents. Hoplite shield appearance verdict, reverse fill/native phases/sprites/game remain open.';e=' 2026-10-09 R49: author says Hoplite back-shield position is hard to see; reports floating Vanguard/Sentinel demonstration shields and assigns those units to their own agents. art/hoplite/review/back_shield_r49/manifest.json preserves exact R48 saved Hoplite scene while showing600px close four-cardinal key poses and complete side/rear-quarter3.2s loop. No fitting/model/pose/timing/game edits. Approved R47 digging/source reuse unchanged; R48 receiver equipment fitting is NOT approved, despite valid body-transfer/collision checks.'
if e not in dig['evidence']:dig['evidence']+=e
write(p,w)
for p,line in [(ROOT/'WORK_LOG.md','2026-10-09 Sol Hoplite R49 RESULT: Author limits this chat to Hoplite and reports floating other-unit demo shield fits; their owners handle them. Exact R48 Hoplite source/model/approved R47 motion unchanged. Native600px close cardinal keys and49-time side/rear loop show back shield through shove/toss/recovery. Initial deep-bend camera clipping preserved; final forward/wider framing resolves it. Updated shared notes distinguish valid body reuse from unapproved attached-looking equipment. No scene copies/fitting edits/game writes. art/hoplite/review/back_shield_r49/manifest.json'),(ROOT/'DESIGN.md','2026-10-09 Hoplite R49 scope direction: Author says Vanguard/Sentinel have their own agents; this chat only reviews Hoplite. R48 demonstrations establish body motion reuse, not approval of floating receiver shield fittings. Keep approved R47 digging intact and show close Hoplite side/rear back-shield views before any fitting decision.')]:
 b=line.encode('utf-8')
 if b not in p.read_bytes().splitlines():
  with p.open('ab') as f:f.write(b'\n'+b+b'\n')
p=ROOT/'ISSUES.md';before=p.read_bytes();r=subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],cwd=ROOT,capture_output=True,check=True)
def own(line):return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
new={x.split(b'|')[1].strip():x for x in p.read_bytes().splitlines() if own(x)};assert len(new)==2;lines=before.splitlines(keepends=True)
for i,line in enumerate(lines):
 if own(line):lines[i]=new[line.split(b'|')[1].strip()]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
p.write_bytes(b''.join(lines));r=subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],cwd=ROOT,capture_output=True);(OUT/'tracking_noargs.log').write_bytes(r.stdout+r.stderr)
spec=importlib.util.spec_from_file_location('_r49_tracking',ROOT/'tools/project_work_items.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);expected=m.render(m.load_and_check());actual={x.split(b'|')[1].strip():x for x in p.read_bytes().splitlines() if own(x)};wanted={x.split(b'|')[1].strip():x for x in expected.splitlines() if own(x)};assert actual==wanted
write(OUT/'tracking_validation.json',{'structured_dependencies_passed':True,'owned_Hoplite_rows_match_renderer':True,'global_noargs_passed':r.returncode==0,'scope':'Owned rows only; global diagnostic retained, foreign board bytes preserved.'})
for p in H.glob('*.py'):ast.parse(p.read_text(encoding='utf-8'))
print('HOPLITE_ONLY_REVIEW_PUBLISHED',inputs['source']['sha256'])
