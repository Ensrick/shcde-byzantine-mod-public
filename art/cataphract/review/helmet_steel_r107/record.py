"""Private-index commit of owned art and exact evidence fields only."""
from pathlib import Path
import json,subprocess,os,uuid,ast,re,runpy
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';rel=H.relative_to(R).as_posix()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
assert read(H/'self_review.json')['author_review']=='PENDING'
assert not read(H/'saved_checks.json')['faults']
assert read(H/'backup_manifest.json')['all_entries_read_back']
def git(*args,data=None,env=None):
    p=subprocess.run(['git',*args],cwd=R,input=data,capture_output=True,env=env);assert p.returncode==0,p.stderr.decode(errors='replace');return p.stdout
def spans(text):
 decoder=json.JSONDecoder();stack=[];quoted=False;escaped=False;found=[];ids=[]
 targets={'U-CAT':'current_parts','U-CAT-03':'evidence'}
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
 assert set(ids)==set(targets) and len(ids)==2
 return found
board=runpy.run_path(str(R/'tools/project_work_items.py'))
def matching(project,issues):
    expected=board['render'](json.loads(project.decode('utf8')));start=issues.index(board['START']);end=issues.index(board['END'])+len(board['END'])
    if issues[end:end+1]==b'\n':end+=1
    assert issues[start:end]==expected,'Foreign board divergence: stop before commit or shared writes'
matching((R/'PROJECT_WORK_ITEMS.json').read_bytes(),(R/'ISSUES.md').read_bytes())
note=' R107 helmet steel PROPOSED; art/cataphract/review/helmet_steel_r107/README.md. Author finds both helmets a tad dark; private copies of the two actual helmet materials brighten only their original worn-steel tone ramp. Original texture/normal/wear, metallic/roughness, geometry, team assignments and R106 action/grip/shield/horse/cloth unchanged. Saved native preservation and 11 pose samples verified; matched lamellar/scale and native-density review self-inspected, exact private backup. Receipt failure retained and read-only recovery verified. Author tone verdict, other source propagation, final sprites and game acceptance remain open; no runtime/export/install.'
def owned(path,raw):
    if path=='PROJECT_WORK_ITEMS.json':
        text=raw.decode('utf8');before=text
        for start,end,value in sorted(spans(text),reverse=True):
            assert 'R107 helmet steel PROPOSED' not in value;text=text[:start]+json.dumps(value+note,ensure_ascii=False)+text[end:]
        def mask(t):
            for start,end,value in sorted(spans(t),reverse=True):t=t[:start]+'"OWNED"'+t[end:]
            return t
        assert mask(before)==mask(text);return text.encode('utf8')
    nl='\r\n' if b'\r\n' in raw else '\n';lines=raw.decode('utf8','surrogateescape').splitlines(keepends=True)
    if path=='ISSUES.md':
        count=0
        for i,line in enumerate(lines):
            if line.startswith('| U-CAT |') or any(line.startswith('| '+k+' -') for k in ['U-CAT-03']):
                body=line.rstrip('\r\n');ending=line[len(body):];cols=body.split('|');idx=5 if line.startswith('| U-CAT |') else 3;assert 'R107 helmet steel PROPOSED' not in cols[idx];cols[idx]=cols[idx].rstrip()+note+' ';lines[i]='|'.join(cols)+ending;count+=1
        assert count==2
    else:
        assert path=='WORK_LOG.md';lines.append(nl+'2026-10-11 Cataphract R107 RESULT / claim released: '+note.strip()+nl)
    return ''.join(lines).encode('utf8','surrogateescape')
head=git('rev-parse','HEAD').decode().strip();env=dict(os.environ,GIT_INDEX_FILE=str(W/('record_'+uuid.uuid4().hex+'.index')));git('read-tree',head,env=env)
whole=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ['.py','.ps1','.json','.md','.png','.jpg','.gif','.mp4']];updates=[]
for path in whole:
    data=(R/path).read_bytes();blob=git('hash-object','-w','--path='+path,'--stdin',data=data).decode().strip();git('update-index','--add','--cacheinfo','100644,'+blob+','+path,env=env);updates.append((path,blob,None,None,None))
predicted={}
for path in ['PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md']:
    base=owned(path,git('show',head+':'+path));blob=git('hash-object','-w','--path='+path,'--stdin',data=base).decode().strip();git('update-index','--cacheinfo','100644,'+blob+','+path,env=env)
    stage0=git('show',':'+path);work0=(R/path).read_bytes();stage=owned(path,stage0);work=owned(path,work0);predicted[path]=work;blob=git('hash-object','-w','--path='+path,'--stdin',data=stage).decode().strip();updates.append((path,blob,work,stage0,work0))
matching(predicted['PROJECT_WORK_ITEMS.json'],predicted['ISSUES.md'])
paths=git('diff','--cached','--name-only',head,env=env).decode().splitlines();assert set(paths)==set(whole+['PROJECT_WORK_ITEMS.json','ISSUES.md','WORK_LOG.md'])
check=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=R,env=env,capture_output=True);assert check.returncode==0,check.stdout.decode(errors='replace')+check.stderr.decode(errors='replace')
msg=W/'commit_message.txt';msg.write_text('art(cataphract): slightly brighten helmet steel\n\nAdjust only the native worn-steel ramps on two private helmet materials.\nPreserve original textures, wear, metallic/roughness, model and R106 action.\nSaved native preservation, matched lamellar/scale material review and exact\nprivate backup. Retain receipt failure and read-only recovery evidence.\nAuthor review pending; no sprites/runtime/export/install.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf8')
tree=git('write-tree',env=env).decode().strip();commit=git('commit-tree',tree,'-p',head,'-F',str(msg),env=env).decode().strip()
for path,blob,work,stage0,work0 in updates:
    if work is not None:assert git('show',':'+path)==stage0 and (R/path).read_bytes()==work0,path
git('update-ref','HEAD',commit,head)
for path,blob,work,stage0,work0 in updates:
    git('update-index','--add','--cacheinfo','100644,'+blob+','+path)
    if work is not None:(R/path).write_bytes(work)
before=(R/'ISSUES.md').read_bytes();p=subprocess.run(['py','-3','tools/project_work_items.py','--render'],cwd=R,capture_output=True);assert p.returncode==0 and (R/'ISSUES.md').read_bytes()==before
p=subprocess.run(['py','-3','tools/project_work_items.py'],cwd=R,capture_output=True);assert p.returncode==0,p.stdout.decode(errors='replace')+p.stderr.decode(errors='replace')
(W/'commit_receipt.json').write_text(json.dumps({'commit':commit,'parent':head,'paths':paths,'board_check':p.stdout.decode(),'private_index':True,'no_runtime_or_install':True},indent=2)+'\n',encoding='utf8');print('Owned art/evidence commit:',commit)
