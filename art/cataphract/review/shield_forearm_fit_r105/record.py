"""Private-index R105 correction/evidence commit; preserve concurrent rows/staging."""
from pathlib import Path
import json,ast,re,subprocess,os,uuid,runpy
R=Path.cwd();H=R/'art/cataphract/review/shield_forearm_fit_r105'
def git(*args,data=None,env=None):
 p=subprocess.run(['git',*args],cwd=R,input=data,capture_output=True,env=env);assert p.returncode==0,p.stderr.decode(errors='replace');return p.stdout
def assert_matching_delivery_rows(project_raw,issues_raw):
 board=runpy.run_path(str(R/'tools/project_work_items.py'))
 expected=board['render'](json.loads(project_raw.decode('utf8')));start=issues_raw.index(board['START']);end=issues_raw.index(board['END'])+len(board['END'])
 if issues_raw[end:end+1]==b'\n':end+=1
 assert issues_raw[start:end]==expected,'Pre-existing delivery-board divergence: refuse shared commit/render; preserve foreign rows'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
review=read(H/'self_review.json');a=read(H/'fit_c_checks.json');b=read(H/'medium_d_checks.json');backup=read(H/'backup_manifest.json')
assert review['native_views_inspected']==328 and review['author_review']=='PENDING'
assert a['phases']==b['phases']==201 and not a['hard_board_crossings'] and not b['hard_board_crossings'] and not b['rein_body_crossings']
assert max(b['rein_anchored_and_opposite_errors_m'])<2e-6 and backup['all_entries_read_back']
head=git('rev-parse','HEAD').decode().strip()
note=' R105 forearm-shield correction PROPOSED (author review pending): art/cataphract/review/shield_forearm_fit_r105/README.md. Author rejects R103/R104 twisted attachment and stopping at diagnostics; their failed candidates/backups remain historical and uninstalled. Actual white-chevron teardrop mounted upright to the preserved original forearm/fist on complete approved R94 downward and R93 forward lance sources. Board/paint/rim clear all33 native visible body surfaces at201 integer/half phases per saved action; actor/horse/spear/cape/plume signatures exact, except separately declared forward loose-rein middle-span route. Fixed rein ends/opposite rein verified against original evaluated coordinates; no measured moved-rein/body crossings. Rear leather support contacts recorded separately;160mm board stand-off/strap fit requires author visual verdict.328 actual native views self-reviewed, complete40fps2.5sec clips and matched before/after closeups; exact scene/evidence backup verified. Only representative teardrop/two lance actions; full catalog propagation, other action contacts, rest/cadence/routing/masks/atlas and author/game acceptance remain OPEN. No runtime, install or source replacement.'
old=R/'art/cataphract/review/sprite_pilot_r96/record.py';text=old.read_text(encoding='utf8');node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='json_evidence_spans');s=ast.get_source_segment(text,node)
s=s.replace("targets={'U-CAT':'current_parts','U-CAT-02':'evidence','U-CAT-03':'evidence','U-CAT-05':'evidence'}","targets={'U-CAT':'current_parts','U-CAT-03':'evidence','U-CAT-05':'evidence'}").replace('len(ids)==4','len(ids)==3');ns={'json':json,'re':re};exec(s,ns);spans=ns['json_evidence_spans']
claim='2026-10-11 Sol CLAIM Cataphract R105: owns art/cataphract/review/shield_forearm_fit_r105 and exact U-CAT-03/05/parent evidence. Author rejects R103/R104 attachment fit; correct rigid shield mount on preserved forearm, inspect complete attacks and native contact/visual checks. Preserve failed diagnostics/backups, all original fists, rider/horse motion, textures, anatomy and cloth. No runtime, install, game or desktop.'
entry='~~'+claim+'~~\n2026-10-11 Sol R105 RESULT / claim released: '+note.strip()
def owned(path,raw):
 if path=='PROJECT_WORK_ITEMS.json':
  t=raw.decode('utf8');masked=t
  for start,end,value in sorted(spans(t),reverse=True):
   assert 'R105 forearm-shield correction' not in value
   masked=masked[:start]+'"OWNED"'+masked[end:];t=t[:start]+json.dumps(value+note,ensure_ascii=False)+t[end:]
  masked2=t
  for start,end,value in sorted(spans(t),reverse=True):masked2=masked2[:start]+'"OWNED"'+masked2[end:]
  assert masked==masked2;return t.encode('utf8')
 nl='\r\n' if b'\r\n' in raw else '\n';lines=raw.decode('utf8','surrogateescape').splitlines(keepends=True)
 if path=='ISSUES.md':
  seen=0
  for i,line in enumerate(lines):
   if line.startswith('| U-CAT |') or line.startswith('| U-CAT-03 -') or line.startswith('| U-CAT-05 -'):
    body=line.rstrip('\r\n');ending=line[len(body):];cols=body.split('|');j=5 if line.startswith('| U-CAT |') else 3
    assert 'R105 forearm-shield correction' not in cols[j];cols[j]=cols[j].rstrip()+note+' ';lines[i]='|'.join(cols)+ending;seen+=1
  assert seen==3
 else:
  assert path=='WORK_LOG.md';matches=[i for i,l in enumerate(lines) if 'Sol CLAIM Cataphract R105:' in l];assert len(matches)<=1
  if matches:
   i=matches[0];body=lines[i].rstrip('\r\n');assert body==claim;lines[i]=entry.replace('\n',nl)+lines[i][len(body):]
  else:lines.append(('' if raw.endswith(b'\n') else nl)+entry.replace('\n',nl)+nl)
 return ''.join(lines).encode('utf8','surrogateescape')
env=dict(os.environ,GIT_INDEX_FILE=str(H/'_work'/('record_'+uuid.uuid4().hex+'.index')));git('read-tree',head,env=env)
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ['.py','.ps1','.json','.md','.png','.gif','.mp4','.txt']];updates=[]
for path in whole:
 value=git('hash-object','-w','--path='+path,'--stdin',data=(R/path).read_bytes()).decode().strip();git('update-index','--add','--cacheinfo','100644,'+value+','+path,env=env);updates.append((path,value,None,None,None))
for path in ['PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md']:
 base=owned(path,git('show',head+':'+path));value=git('hash-object','-w','--path='+path,'--stdin',data=base).decode().strip();git('update-index','--cacheinfo','100644,'+value+','+path,env=env)
 oldstage=git('show',':'+path);oldwork=(R/path).read_bytes();stage=owned(path,oldstage);work=owned(path,oldwork);value=git('hash-object','-w','--path='+path,'--stdin',data=stage).decode().strip();updates.append((path,value,work,oldstage,oldwork))
paths=git('diff','--cached','--name-only',head,env=env).decode().splitlines();assert set(paths)==set(whole+['PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md'])
predicted_work={path:work for path,value,work,oldstage,oldwork in updates if work is not None}
assert_matching_delivery_rows(predicted_work['PROJECT_WORK_ITEMS.json'],predicted_work['ISSUES.md'])
check=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],env=env,cwd=R,capture_output=True);assert check.returncode==0,check.stdout.decode(errors='replace')+check.stderr.decode(errors='replace')
msg=H/'_work/commit_message.txt';msg.write_text('art(cataphract): fit shield to forearm through lance attacks\n\nCorrect the author-rejected R103/R104 walking-origin shield fit on\ncomplete R94 downward and R93 forward lance sources. Rear grip stays\non the original fist; hard board/rim/paint have no measured crossings\nagainst33 visible surfaces at201 phases per saved action. Forward\nloose-rein routing is separately declared; endpoints/opposite rein and\nall protected actor/weapon/cloth motion remain exact.328 native views\nself-reviewed with full40fps clips and matched attachment comparisons.\nAuthor review pending; all variants and game integration remain open.\nExact backup verified; no source replacement or runtime install.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf8')
tree=git('write-tree',env=env).decode().strip();commit=git('commit-tree',tree,'-p',head,'-F',str(msg),env=env).decode().strip()
for path,value,work,oldstage,oldwork in updates:
 if work is not None:assert git('show',':'+path)==oldstage and (R/path).read_bytes()==oldwork,path
git('update-ref','HEAD',commit,head)
for path,value,work,oldstage,oldwork in updates:
 git('update-index','--add','--cacheinfo','100644,'+value+','+path)
 if work is not None:(R/path).write_bytes(work)
before=(R/'ISSUES.md').read_bytes();p=subprocess.run(['py','-3','tools/project_work_items.py','--render'],capture_output=True,cwd=R);assert p.returncode==0,p.stderr.decode(errors='replace');assert (R/'ISSUES.md').read_bytes()==before
p2=subprocess.run(['py','-3','tools/project_work_items.py'],capture_output=True,cwd=R);assert p2.returncode==0,p2.stderr.decode(errors='replace')
(H/'_work/commit_receipt.json').write_text(json.dumps({'commit':commit,'parent':head,'paths':paths,'only_owned_json_fields_and_markdown_rows':True,'board_validate':p2.stdout.decode(),'personal_paths_check':check.stdout.decode(),'installed':False},indent=2)+'\n',encoding='utf8');print('R105 scoped correction commit',commit);print(p2.stdout.decode().strip())
