"""Isolated scoped commit; preserve unrelated worktree and staged ledger changes."""
import os,json,subprocess,tempfile
from pathlib import Path
REPO=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
def git(*args,env=None,input=None):
 r=subprocess.run(['git',*args],cwd=REPO,env=env,input=input,capture_output=True)
 if r.returncode:print(r.stderr.decode(errors='replace'));r.check_returncode()
 return r.stdout
assert (HERE/'media_review.json').is_file()
own=['art/vanguard/animation_review/javelin_arm_plane_r111','art/vanguard/animation_review/javelin_throw_revision_r110/rejection.json','art/vanguard/APPROVALS.md','art/vanguard/animation_review/CURRENT_REVIEW.json','art/vanguard/animation_review/GAME_STATE_CHECKLIST.md']
marker='Reopen rejected throwing-arm correction R111';p=REPO/'WORK_LOG.md';s=p.read_text();rows=[r for r in s.splitlines() if r.startswith('| 2026-10-07 | Sol (Codex, Vanguard chat) |') and marker in r];assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Reopen rejected throwing-arm correction R111~~ | art/vanguard/animation_review/javelin_arm_plane_r111/, R110 rejection and own Vanguard approval/work-item rows | PROPOSED complete right-arm-plane/palm-path correction; R110 failed author review frozen.801 saved poses,101 weapon/201 actual arm-contact phases,200 complete material phases/four views and48 paired close-up images/three views inspected. Original fingers/body/brace/left kit exact; no export/install; author verdict pending |'
p.write_text(s.replace(rows[0],new,1),newline='\n')
section=(HERE/'design_section.txt').read_bytes();p=REPO/'DESIGN.md';s=p.read_bytes()
if section.strip() not in s:p.write_bytes(s+section)
working_board=json.loads((REPO/'PROJECT_WORK_ITEMS.json').read_text());evidence=next(i for d in working_board['deliverables'] if d['id']=='U-VAN' for i in d['items'] if i['id']=='U-VAN-02')['evidence']
working_issues=(REPO/'ISSUES.md').read_bytes();wanted=[r for r in working_issues.splitlines() if r.startswith(b'| U-VAN-02 - ')];assert len(wanted)==1
def project(path,raw):
 if path=='WORK_LOG.md':
  matches=[r for r in raw.splitlines() if marker.encode() in r and r.startswith(b'| 2026-10-07 | Sol (Codex, Vanguard chat) |')]
  assert len(matches)<=1
  return raw.replace(matches[0],new.encode(),1) if matches else raw.rstrip()+b'\n'+new.encode()+b'\n'
 if path=='DESIGN.md':return raw if section.strip() in raw else raw+section
 if path=='PROJECT_WORK_ITEMS.json':
  data=json.loads(raw);item=next(i for d in data['deliverables'] if d['id']=='U-VAN' for i in d['items'] if i['id']=='U-VAN-02');item['evidence']=evidence
  return (json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()
 if path=='ISSUES.md':
  matches=[r for r in raw.splitlines() if r.startswith(b'| U-VAN-02 - ')];assert len(matches)==1;return raw.replace(matches[0],wanted[0],1)
 raise AssertionError(path)
shared=['WORK_LOG.md','DESIGN.md','PROJECT_WORK_ITEMS.json','ISSUES.md'];head=git('rev-parse','HEAD').decode().strip();payloads={p:project(p,git('show','HEAD:'+p)) for p in shared}
fd,index=tempfile.mkstemp(prefix='vanguard-r111-',suffix='.index');os.close(fd);os.unlink(index);env=os.environ.copy();env['GIT_INDEX_FILE']=index
try:
 git('read-tree','HEAD',env=env);git('add','--',*own,env=env)
 for p,raw in payloads.items():blob=git('hash-object','-w','--stdin',input=raw).decode().strip();git('update-index','--cacheinfo',f'100644,{blob},{p}',env=env)
 changed=git('diff','--cached','--name-only',env=env).decode().splitlines();assert changed and all(p in shared or any(p==root or p.startswith(root+'/') for root in own) for p in changed)
 git('diff','--cached','--check',env=env)
 r=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=REPO,env=env,capture_output=True,text=True);print(r.stdout);print(r.stderr);r.check_returncode()
 assert git('rev-parse','HEAD').decode().strip()==head,'HEAD changed; rerun scoped commit from latest HEAD.'
 message='art(vanguard): refit javelin elbow plane and follow-through\n\nRecord author rejection of R110 and preserve frozen scene/media. Refit the complete right chain from an outward/back preparation into free-hand extension and quicker lowering while retaining original fingers, mount, body, wider brace, left kit and materials.\n\nCapture rejected target/branch trials, calibrated rig convention, soft reach and continuous entry safeguards. Reopen801 poses,101 weapon contacts and201 actual forearm/hand contact phases; review full four-view material motion and three-view paired close-ups. PROPOSED; author approval/native export/install pending.\n\nAgent: Sol (ChatGPT Codex)'
 print(git('commit','-m',message,env=env).decode())
 # Do not replace the regular index wholesale: retain another session's staged shared rows.
 for p in shared:
  raw=git('show',':'+p);blob=git('hash-object','-w','--stdin',input=project(p,raw)).decode().strip();git('update-index','--cacheinfo',f'100644,{blob},{p}')
 for root in own:
  for line in git('ls-tree','-r','HEAD','--',root).decode().splitlines():
   meta,p=line.split('\t');mode,kind,blob=meta.split();git('update-index','--add','--cacheinfo',f'{mode},{blob},{p}')
finally:Path(index).unlink(missing_ok=True)
