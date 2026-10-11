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
code=(R/'art/cataphract/review/sprite_pilot_r96/record.py').read_text(encoding='utf8');node=next(n for n in ast.parse(code).body if isinstance(n,ast.FunctionDef) and n.name=='json_evidence_spans');ns={'json':json,'re':re};exec(ast.get_source_segment(code,node),ns);spans=ns['json_evidence_spans']
board=runpy.run_path(str(R/'tools/project_work_items.py'))
def matching(project,issues):
    expected=board['render'](json.loads(project.decode('utf8')));start=issues.index(board['START']);end=issues.index(board['END'])+len(board['END'])
    if issues[end:end+1]==b'\n':end+=1
    assert issues[start:end]==expected,'Foreign board divergence: stop before commit or shared writes'
matching((R/'PROJECT_WORK_ITEMS.json').read_bytes(),(R/'ISSUES.md').read_bytes())
note=' R106 forward-thrust height PROPOSED; '+rel+'/README.md. Author says R105 shield is better, asks slightly higher forward thrust and lamellar/scale comparison; no blanket approval. Native complete100frame/40fps action retained; five-degree coupled right shoulder elevation raises lance tip194mm, preserves original hinge/wrist/fist/mount and rest/recovery.201 saved integer/half poses checked; original horse/shield/cloth/other controls exact; lower body and left bracer isolated from right bracer in boots-named mesh. No measured tested lance/body/shield or right forearm/chest crossings. Matched current steel armor comparisons use same helmet/pose/light; helmet tone remains unchanged and visibly darker. Multi-angle complete native action self-reviewed; exact backup verified. Author review, other loadouts/actions and full sprite/game acceptance remain open. No runtime/install/source overwrite.'
def owned(path,raw):
    if path=='PROJECT_WORK_ITEMS.json':
        text=raw.decode('utf8');before=text
        for start,end,value in sorted(spans(text),reverse=True):
            assert 'R106 forward-thrust height PROPOSED' not in value;text=text[:start]+json.dumps(value+note,ensure_ascii=False)+text[end:]
        def mask(t):
            for start,end,value in sorted(spans(t),reverse=True):t=t[:start]+'"OWNED"'+t[end:]
            return t
        assert mask(before)==mask(text);return text.encode('utf8')
    nl='\r\n' if b'\r\n' in raw else '\n';lines=raw.decode('utf8','surrogateescape').splitlines(keepends=True)
    if path=='ISSUES.md':
        count=0
        for i,line in enumerate(lines):
            if line.startswith('| U-CAT |') or any(line.startswith('| '+k+' -') for k in ['U-CAT-02','U-CAT-03','U-CAT-05']):
                body=line.rstrip('\r\n');ending=line[len(body):];cols=body.split('|');idx=5 if line.startswith('| U-CAT |') else 3;assert 'R106 forward-thrust height PROPOSED' not in cols[idx];cols[idx]=cols[idx].rstrip()+note+' ';lines[i]='|'.join(cols)+ending;count+=1
        assert count==4
    else:
        assert path=='WORK_LOG.md';lines.append(nl+'2026-10-11 Cataphract R106 RESULT / claim released: '+note.strip()+nl)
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
msg=W/'commit_message.txt';msg.write_text('art(cataphract): raise forward thrust and compare armor options\n\nPreserve the R105 shield fit and full native action. A bounded five-degree\nshoulder layer raises delivery without altering the original fist, wrist,\nelbow, weapon mount, horse or cloth.201 equipped phases and actual native\nmultiview review; original steel lamellar/scale comparisons, helmet unchanged.\nSeparate failed checker semantics from actual motion and preserve evidence.\nAuthor review pending; exact native backup, no runtime/export/install.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf8')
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
