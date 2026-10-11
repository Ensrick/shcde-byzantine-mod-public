"""Scoped commit preserving other owners' staged/working rows."""
from pathlib import Path
import json,subprocess,os,uuid,hashlib,ast,re
R=Path.cwd();H=R/'art/cataphract/review/sprite_pilot_r96';rel=H.relative_to(R).as_posix();review=json.loads((H/'self_review.json').read_text(encoding='utf8'));assert review['decoded_sprite_poses_inspected']==256
for p in H.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
note=' R95 shown scale cheers/mace deaths 3D-APPROVED2026-10-11; review/scale_finish_r95/author_approval.json. Single finish for motion previews. R96 approved_sources.json pins11 native scale actions; offline eight-facing walk pilot: '+rel+'/README.md, render_receipt.json, finish_receipt.json, self_review.json.256 sprites(128primary+128x), native 3D team eligibility, exact evaluated-pose snapshots and triangle-projected shadows. Live-hierarchy drift baseline reproduced; snapshot rigid-facing checks pass. Agent visual self-review, no author/game acceptance, atlas, bank assignment or install. Current-outfit gentle/rare idle and remaining loadout coverage open.'
note+=' Native basis timing probe finds a32frame gait repeating four times in128frames; pilot sampling is blocked from production until one-gait sampling and cloth seam coverage are resolved.'
p=R/'art/cataphract/CURRENT_RIDER_REVIEW.json';d=json.loads(p.read_text(encoding='utf8'));d['sprite_pilot_review']=rel+'/README.md';d['sprite_pilot_status']=note.strip();d['approved_scale_action_manifest']=rel+'/approved_sources.json';p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
p=R/'art/cataphract/APPROVALS.md';t=p.read_text(encoding='utf8');row='| Eight-facing walk sprite pilot R96 | PROPOSED offline sprite review2026-10-11 | '+rel+'/README.md; self_review.json | Approved R92 native walk, source-preserving evaluated snapshots, 256 primary/x sprites and 3D masks/shadows self-reviewed. | Complete bank/variants/game QA pending; no install |'
if row not in t:p.write_text(t+'\n'+row+'\n',encoding='utf8')
progress=json.loads((H/'progress.json').read_text());progress['stage']='walk_pilot_self_reviewed_sources_ready';progress['job']=None;progress['finisher']=None;progress['completed'].append('Whole eight-facing walk pilot visually self-reviewed; source/mask/shadow checks complete');progress['pending']=['Resolve32frame native gait and cloth seam sampling before production','Current-outfit gentle/rare head-shake native fitting and review','Remaining lance/shield compatibility and full source coverage','Complete variant/atlas/native carrier timing and routing','Author sprite/game QA'];(H/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ['.py','.ps1','.json','.md','.png','.gif']]+['art/cataphract/CURRENT_RIDER_REVIEW.json','art/cataphract/APPROVALS.md','art/cataphract/review/scale_finish_r95/author_approval.json']
def git(*args,data=None,env=None):
 p=subprocess.run(['git',*args],cwd=R,input=data,capture_output=True,env=env);assert p.returncode==0,p.stderr.decode(errors='replace');return p.stdout
def json_evidence_spans(text):
 decoder=json.JSONDecoder();stack=[];quoted=False;escaped=False;found=[];ids=[]
 targets={'U-CAT':'current_parts','U-CAT-02':'evidence','U-CAT-03':'evidence','U-CAT-05':'evidence'}
 for i,ch in enumerate(text):
  if quoted:
   if escaped:escaped=False
   elif ch=='\\':escaped=True
   elif ch=='"':quoted=False
   continue
  if ch=='"':quoted=True
  elif ch=='{':stack.append(i)
  elif ch=='}':
   begin=stack.pop();obj,end=decoder.raw_decode(text,begin);assert end==i+1
   ident=obj.get('id')
   if ident not in targets:continue
   key=targets[ident];matches=[]
   for m in re.finditer('"'+key+'"\\s*:\\s*',text[begin:i+1]):
    start=begin+m.end();value,stop=decoder.raw_decode(text,start)
    if value==obj[key]:matches.append((start,stop,value))
   assert len(matches)==1,(ident,key,len(matches));found+=matches;ids.append(ident)
 assert set(ids)==set(targets) and len(ids)==4
 return found
def owned(path,raw):
 if path=='PROJECT_WORK_ITEMS.json':
  text=raw.decode('utf8')
  for start,end,value in sorted(json_evidence_spans(text),reverse=True):
   text=text[:start]+json.dumps(value+note,ensure_ascii=False)+text[end:]
  return text.encode('utf8')
 nl='\r\n' if b'\r\n' in raw else '\n';lines=raw.decode('utf8','surrogateescape').splitlines(keepends=True)
 if path=='ISSUES.md':
  seen=0
  for i,line in enumerate(lines):
   if line.startswith('| U-CAT |') or any(line.startswith('| '+k+' -') for k in ['U-CAT-02','U-CAT-03','U-CAT-05']):
    body=line.rstrip('\r\n');ending=line[len(body):];cols=body.split('|');idx=5 if line.startswith('| U-CAT |') else 3;cols[idx]=cols[idx].rstrip()+note+' ';lines[i]='|'.join(cols)+ending;seen+=1
  assert seen==4
 elif path=='WORK_LOG.md':
  row='| 2026-10-11 | Sol (ChatGPT Codex, Cataphract chat) | R95 shown approvals and R96 offline walk pilot | '+rel+'; own CURRENT/APPROVALS/U-CAT evidence rows | '+note.strip()+' |';matches=[i for i,l in enumerate(lines) if 'Codex cataphract R96' in l and 'CLAIM:' in l]
  if matches:
   assert len(matches)==1;i=matches[0];body=lines[i].rstrip('\r\n');lines[i]=row+lines[i][len(body):]
  else:lines.append(('' if not raw or raw.endswith(b'\n') else nl)+row+nl)
 elif path=='DESIGN.md':
  row='Cataphract animation preview policy (author, 2026-10-11): show one armor finish per motion preview; do not duplicate gold/steel clips when only the armor color changes. Preserve independent material/team-mask/export validation.'
  if row not in [l.rstrip('\r\n') for l in lines]:lines.append(nl+row+nl)
 return ''.join(lines).encode('utf8','surrogateescape')
head=git('rev-parse','HEAD').decode().strip();env=dict(os.environ,GIT_INDEX_FILE=str(H/'_work'/('record_'+uuid.uuid4().hex+'.index')));git('read-tree',head,env=env);updates=[]
for path in whole:
 raw=(R/path).read_bytes()
 if (R/path).suffix not in ['.gif','.png']:raw=raw.replace(b'\r\n',b'\n')
 blob=git('hash-object','-w','--path='+path,'--stdin',data=raw).decode().strip();git('update-index','--add','--cacheinfo','100644,'+blob+','+path,env=env);updates.append((path,blob,None))
for path in ['PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md','DESIGN.md']:
 raw=owned(path,git('show',head+':'+path));blob=git('hash-object','-w','--path='+path,'--stdin',data=raw).decode().strip();git('update-index','--cacheinfo','100644,'+blob+','+path,env=env);stage=owned(path,git('show',':'+path));blob=git('hash-object','-w','--path='+path,'--stdin',data=stage).decode().strip();updates.append((path,blob,owned(path,(R/path).read_bytes())))
msg=H/'_work/commit_message.txt';msg.write_text('art(cataphract): freeze approved sources and eight-facing walk pilot\n\nRecord R95 shown-action verdict and single-finish preview preference.\nPreserve approved evaluated native poses for primary/x walking sprites,\n3D-derived team masks and projected shadows; pin exact source inputs.\n256 sprite poses self-reviewed. Full bank/game QA remain open; no install.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf8');tree=git('write-tree',env=env).decode().strip();commit=git('commit-tree',tree,'-p',head,'-F',str(msg),env=env).decode().strip();git('update-ref','HEAD',commit,head)
for path,blob,raw in updates:
 git('update-index','--add','--cacheinfo','100644,'+blob+','+path)
 if raw is not None:(R/path).write_bytes(raw)
print('Scoped source/review commit:',commit)
