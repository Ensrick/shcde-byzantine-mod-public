"""Record the author's equipped approval and inspect installed dig art read-only."""
import hashlib,json,subprocess,sys,importlib.util
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[4]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
claim='2026-10-10 Sol Hoplite R49 approval CLAIM: Record author approval of unchanged equipped digging and inspect current installed dig art read-only. Own this approval case, DIG_CURRENT equipped verdict and U-HOP/U-HOP-02 rows; no game, runtime, model, animation or other-unit edits.'
with (ROOT/'WORK_LOG.md').open('ab') as f:f.write(b'\n'+claim.encode()+b'\n')
game=Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
directory=game/'BepInEx/plugins/ByzantinePreview/units/Hoplite/body_pikeman_dig'
p=directory/'manifest.json';m=json.loads(p.read_bytes())
sources=[r for r in m['replacements'] if r['group']=='dig_private'];assert len(sources)==1
assert sources[0]['sources'][0]['action']=='Hoplite_B4_Dig_Phases'
checks=[]
for page in m['pages']:
 for name,key in [('name','sha256'),('mask','maskSha256')]:
  f=directory/page[name];actual=sha(f);assert actual.lower()==page[key].lower();checks.append({'name':f.name,'sha256':actual})
assert sha(directory/'frames.tsv').lower()==m['framesSha256'].lower()
audit={'date':'2026-10-10','state':'OLDER_B4_DIG_ATLAS_INSTALLED_NEW_R47_R48_NOT_INSTALLED','game':str(game),'manifest_path':str(p),'manifest_sha256':sha(p),'file':m['file'],'frames':m['frames'],'sprite_scale':m['spriteScale'],'dig_provenance':sources,'page_hash_checks':checks,'frames_sha256':sha(directory/'frames.tsv'),'current_runtime_route':'runtime/preview/src/HopliteDigSequence.cs','route_contract':'15 phases / eight facings, native slots482..601; fill reverses native slots','game_writes':False,'new_motion_live_verified':False}
write(H/'installed_dig_audit.json',audit)
scene=ROOT/'art/hoplite/actions/dig_equipped_shared_r48/out/hoplite_equipped_dig.blend';assert sha(scene)=='dc99fcbd9d86e9742105bed87273f6b251dc0d81a09eb0a48fd072633d0519c0'
approval={'date':'2026-10-10','state':'AUTHOR_APPROVED_EQUIPPED_HOPLITE_R49_3D_ONLY','quote':"It's good, did we ever wire things up proper in-game",'review_commit':'597c724cc7a7d5a79e25358dba3ca81268be6c76','scene':pin(scene),'review_manifest':pin(H.parent/'manifest.json'),'preview':pin(H.parent/'out/hoplite_back_shield_close.gif'),'scope':'Hoplite approved digging with shield on back, no spear/ground. No new receiver-unit approval. No export/install/live-game acceptance implied.','installed':False,'installed_audit':pin(H/'installed_dig_audit.json')};write(H/'AUTHOR_APPROVAL.json',approval)
p=ROOT/'art/hoplite/actions/DIG_CURRENT.json';d=json.loads(p.read_bytes());assert d['accepted_r47_motion']['author_approved'];d.update(latest_request='2026-10-10: author approves equipped Hoplite dig and asks whether it is wired into the game.',dig_motion_status='R47_COMPLETE_MOTION_EQUIPPED_R49_AUTHOR_APPROVED',manifest=pin(H/'AUTHOR_APPROVAL.json'),current_review_notes=H.relative_to(ROOT).as_posix()+'/README.md',next_work='Hoplite-only approved digging: map smooth motion into native dig/fill windows, export all required appearance/facing sprites, install from a committed checked package, then await author in-game verdict. Actual current private dig atlas remains older B4.',author_feedback={'date':'2026-10-10','quote':approval['quote'],'verdict':'Equipped Hoplite R49 approved in3D; game integration status queried, new motion not installed.'})
d['current_dig_candidate'].update(state=d['dig_motion_status'],equipped_author_approved=True,author_approved=True,author_approval=pin(H/'AUTHOR_APPROVAL.json'),installed=False);write(p,d)
p=ROOT/'PROJECT_WORK_ITEMS.json';w=json.loads(p.read_bytes());hop=next(x for x in w['deliverables'] if x['id']=='U-HOP');dig=next(x for x in hop['items'] if x['id']=='U-HOP-02');hop['current_parts']='Non-dig approvals preserved. Complete R47 smooth3.2s loaded dig/toss/recovery and R49 equipped Hoplite back-shield appearance are author-approved. Shared approved body importer remains available; other-unit fits belong to their own agents. Actual installed Hoplite dig remains older B4. Native dig/fill mapping, sprites, installation and in-game acceptance of new digging remain open.';dig['evidence']+=' 2026-10-10: author approves unchanged equipped Hoplite R49: "It\'s good, did we ever wire things up proper in-game". Approval and read-only installed-byte audit in art/hoplite/review/back_shield_r49/approval_20261010/AUTHOR_APPROVAL.json. Actual120-frame body_pikeman_dig atlas provenance is Hoplite_B4_Dig_Phases; page/mask/table hashes match installed manifest. New R47/R48 motion is not exported/installed. Dig/fill source route exists; no game write or new live acceptance.';dig['acceptance']='Complete R47 loaded motion and R49 equipped Hoplite back shield are author-approved in3D. Native dig/fill game-window mapping, all appearance/facing sprite export, committed installation and author in-game acceptance remain pending. Other-unit fittings are owned by their own agents.';write(p,w)
approval_note='2026-10-10 Hoplite R49 EQUIPPED 3D APPROVED: Author: "It\'s good, did we ever wire things up proper in-game". Exact R48 scene dc99fcbd9d86e9742105bed87273f6b251dc0d81a09eb0a48fd072633d0519c0 reviewed in commit597c724cc7a7d5a79e25358dba3ca81268be6c76. Approved R47 motion and Hoplite back shield; no ground/spear. Approval/audit: review/back_shield_r49/approval_20261010/AUTHOR_APPROVAL.json. Actual game dig still older B4; new sprite export/install/live acceptance pending. No approval of other-unit equipment.'
result='2026-10-10 Sol Hoplite R49 approval RESULT: Equipped Hoplite author approval recorded; immutable approved scene retained. Read-only actual installed120-frame dig atlas page/mask/table hashes match manifest, whose active dig_private source is Hoplite_B4_Dig_Phases. New R47/R48 motion is not installed. No game/runtime/other-unit writes.'
decision='2026-10-10 Hoplite R49 approval direction: Author approves equipped Hoplite: "It\'s good, did we ever wire things up proper in-game". Preserve approved motion/back shield. Old B4 remains installed; native mapping/sprites/install and live acceptance of new dig are pending, separate from this3D approval.'
for path,line in [('art/hoplite/APPROVALS.md',approval_note),('WORK_LOG.md',result),('DESIGN.md',decision)]:
 with (ROOT/path).open('ab') as f:f.write(b'\n'+line.encode()+b'\n')
p=ROOT/'ISSUES.md';before=p.read_bytes();subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py'),'--render'],cwd=ROOT,capture_output=True,check=True)
def own(line):return line.startswith(b'| U-HOP |') or line.startswith(b'| U-HOP-02 -')
rows={x.split(b'|')[1].strip():x for x in p.read_bytes().splitlines() if own(x)};assert len(rows)==2;lines=before.splitlines(keepends=True)
for i,line in enumerate(lines):
 if own(line):lines[i]=rows[line.split(b'|')[1].strip()]+(b'\r\n' if line.endswith(b'\r\n') else b'\n')
p.write_bytes(b''.join(lines));r=subprocess.run([sys.executable,str(ROOT/'tools/project_work_items.py')],cwd=ROOT,capture_output=True);(H/'tracking_noargs.log').write_bytes(r.stdout+r.stderr)
spec=importlib.util.spec_from_file_location('_approval_tracking',ROOT/'tools/project_work_items.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);expected=mod.render(mod.load_and_check());assert [x for x in p.read_bytes().splitlines() if own(x)]==[x for x in expected.splitlines() if own(x)]
write(H/'tracking_validation.json',{'structured_dependencies_passed':True,'owned_rows_match_renderer':True,'global_noargs_passed':r.returncode==0,'foreign_rows_preserved':True})
print('Approved equipped Hoplite recorded; verified older B4 dig is still installed; no game writes.')
