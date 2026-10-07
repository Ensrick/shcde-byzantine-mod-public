"""Commit scoped art and only this session's shared ledger/work-item rows."""
import os,subprocess,tempfile,json
from pathlib import Path
REPO=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
def git(*args,env=None,input=None):
 r=subprocess.run(['git',*args],cwd=REPO,env=env,input=input,capture_output=True)
 if r.returncode:print(r.stdout.decode(errors='replace'));print(r.stderr.decode(errors='replace'));r.check_returncode()
 return r.stdout
paths=['art/vanguard/animation_review/javelin_throw_grip_r109','art/vanguard/APPROVALS.md','art/vanguard/animation_review/CURRENT_REVIEW.json','art/vanguard/animation_review/GAME_STATE_CHECKLIST.md']
paths+=['art/vanguard/animation_review/javelin_attentive_r108/'+n for n in ('README.md','manifest.json','media_review.json','approval.json')]
assert (HERE/'media_review.json').is_file()
marker='Correct spare-javelin grip through approved throw R109; record R108 approval';ledger=REPO/'WORK_LOG.md';working=ledger.read_text(encoding='utf-8');rows=[r for r in working.splitlines() if r.startswith('| 2026-10-07 | Sol (Codex, Vanguard chat) |') and marker in r];assert len(rows)==1
new='| 2026-10-07 | Sol (Codex, Vanguard chat) | ~~Correct spare-javelin grip through approved throw R109; record R108 approval~~ | art/vanguard/animation_review/javelin_throw_grip_r109/, javelin_attentive_r108/, APPROVALS.md, CURRENT_REVIEW.json, GAME_STATE_CHECKLIST.md; U-VAN-02 work item and own DESIGN section | R108 lower attentive idle 3D-approved by author. R109 PROPOSED spare-location-only full throw: original body/fingers/shield/right throw/release preserved; 1921 pose and 481 contact samples, 300 complete material phases/five views plus 16 matched grip images inspected. Author review/native export/install pending |'
ledger.write_text(working.replace(rows[0],new,1),encoding='utf-8',newline='\n')
head=git('rev-parse','HEAD').decode().strip();old=git('show','HEAD:WORK_LOG.md');assert marker.encode() not in old
payloads={'WORK_LOG.md':old.rstrip()+b'\n'+new.encode()+b'\n'}
section=(HERE/'design_section.txt').read_bytes();design=git('show','HEAD:DESIGN.md');assert section.strip() not in design;payloads['DESIGN.md']=design+section
p=REPO/'DESIGN.md';d=p.read_bytes();assert section.strip() not in d;p.write_bytes(d+section)
board=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'));current=json.loads((REPO/'PROJECT_WORK_ITEMS.json').read_text());parent=next(p for p in board['deliverables'] if p['id']=='U-VAN');live=next(p for p in current['deliverables'] if p['id']=='U-VAN');parent['current_parts']=live['current_parts'];next(i for i in parent['items'] if i['id']=='U-VAN-02')['evidence']=next(i for i in live['items'] if i['id']=='U-VAN-02')['evidence'];payloads['PROJECT_WORK_ITEMS.json']=(json.dumps(board,ensure_ascii=False,indent=2)+'\n').encode()
issues=git('show','HEAD:ISSUES.md');working_issues=(REPO/'ISSUES.md').read_bytes()
for prefix in (b'| U-VAN |',b'| U-VAN-02 - '):
 oldrows=[r for r in issues.splitlines() if r.startswith(prefix)];newrows=[r for r in working_issues.splitlines() if r.startswith(prefix)];assert len(oldrows)==len(newrows)==1;issues=issues.replace(oldrows[0],newrows[0],1)
payloads['ISSUES.md']=issues
blobs={p:git('hash-object','-w','--stdin',input=v).decode().strip() for p,v in payloads.items()}
fd,index=tempfile.mkstemp(prefix='vanguard-r109-',suffix='.index');os.close(fd);os.unlink(index);env=os.environ.copy();env['GIT_INDEX_FILE']=index
try:
 git('read-tree','HEAD',env=env);git('add','--',*paths,env=env)
 for path,blob in blobs.items():git('update-index','--cacheinfo',f'100644,{blob},{path}',env=env)
 names=git('diff','--cached','--name-only',env=env).decode().splitlines();assert names and all(n in blobs or any(n==p or n.startswith(p+'/') for p in paths) for n in names)
 git('diff','--cached','--check',env=env)
 r=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=REPO,env=env,capture_output=True,text=True);print(r.stdout);print(r.stderr);r.check_returncode()
 assert git('rev-parse','HEAD').decode().strip()==head,'Another chat committed; rebuild scoped staging from current HEAD.'
 message='art(vanguard): seat spare shafts through approved javelin throw\n\nRecord R108 (57c268cb) 3D approval: author "Good! What\'s next". Preserve R107 ranged-combat-only role.\n\nR109 uses R85 full motion and corrected R105 actual shaft targets; change only spare location channels. Exact body/fingers/shield/right throw/socket/release; original geometry and spare rotations preserved. Independently check 1921 saved poses and 481 sampled spare contacts; inspect 300 material phases/five views and 16 matched grip images. Corrected throw proposed, not exported/installed. U-VAN-02 remains open.\n\nAgent: Sol (ChatGPT Codex)'
 print(git('commit','-m',message,env=env).decode());git('reset','-q','HEAD','--',*paths)
 for path,blob in blobs.items():git('update-index','--cacheinfo',f'100644,{blob},{path}')
finally:Path(index).unlink(missing_ok=True)
