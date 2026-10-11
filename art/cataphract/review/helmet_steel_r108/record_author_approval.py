"""Record only the shown helmet verdict; preserve every foreign ledger row."""
from pathlib import Path
import hashlib, json, subprocess, shutil, runpy, sys, os, uuid

H = Path(__file__).resolve().parent
R = H.parents[3]
W = H / '_work' / 'author_verdict_v3'
W.mkdir(parents=True, exist_ok=False)
rel = H.relative_to(R).as_posix()
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
receipt = read(H / 'scene_receipt.json')
assert sha(R / receipt['scene']) == receipt['scene_sha256']
assert not read(H / 'saved_checks.json')['faults']
assert read(H / 'backup_manifest.json')['all_entries_read_back']
approval = {
    'date': '2026-10-11',
    'author_quote': "Great, that will do! What's next?",
    'status': '3D-APPROVED shown helmet tone on steel lamellar and scale',
    'source_commit': '7b91b72005a7f1f27fe1d45f1e8bef498b0b0ca3',
    'scene': receipt['scene'], 'scene_sha256': receipt['scene_sha256'],
    'media': [{'path': rel + '/armor_side_by_side.png',
               'sha256': sha(H / 'armor_side_by_side.png')}],
    'scope': 'Shown R108 brighter textured steel helmet only. Same helmet shown on both steel armor options. No new approval of motion, all loadouts, export or game installation.',
    'not_installed': True,
    'next': 'Current-outfit relaxed idle: gentle horse head turn and separate rare head shake; review current shield mounting and cape/armor contact before production. Preserve approved underlying motion and existing physics.'
}
(H / 'author_approval.json').write_text(json.dumps(approval, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
note = (' R108 helmet tone 3D-APPROVED2026-10-11; author: Great, that will do! What\'s next? '+
        rel+'/author_approval.json pins shown lamellar/scale comparison and native803c869d. '+
        'Helmet-only verdict; full-action/loadout propagation, current rest/cloth fitting, cadence, sprites and game acceptance remain OPEN. No install.')
data = read(R / 'PROJECT_WORK_ITEMS.json')
cat = next(p for p in data['deliverables'] if p['id']=='U-CAT')
json_replaces = []
old = cat['current_parts']; cat['current_parts'] += note
json_replaces.append([json.dumps(old, ensure_ascii=False), json.dumps(cat['current_parts'], ensure_ascii=False)])
for key in ['U-CAT-03', 'U-CAT-05']:
    item = next(i for i in cat['items'] if i['id']==key)
    old = item['evidence']; item['evidence'] += note
    json_replaces.append([json.dumps(old, ensure_ascii=False), json.dumps(item['evidence'], ensure_ascii=False)])
# Render and validate an isolated copy with the official tool; never regenerate
# foreign shared rows that are currently diverged between JSON and ISSUES.md.
snapshot = W / 'board_snapshot'
(snapshot / 'tools').mkdir(parents=True)
shutil.copyfile(R/'tools/project_work_items.py', snapshot/'tools/project_work_items.py')
(snapshot/'PROJECT_WORK_ITEMS.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
shutil.copyfile(R/'ISSUES.md', snapshot/'ISSUES.md')
for parent in data['deliverables']:
    for reference in parent['sources']:
        target = snapshot/reference
        target.parent.mkdir(parents=True, exist_ok=True)
        source = R/reference
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            shutil.copyfile(source, target)
results = []
for args in [['--render'], []]:
    p = subprocess.run(['py','-3',str(snapshot/'tools/project_work_items.py'),*args], cwd=R, capture_output=True, text=True)
    assert p.returncode==0, p.stdout+p.stderr
    results.append(p.stdout.strip())
old_issues=(R/'ISSUES.md').read_text(encoding='utf8')
new_issues=(snapshot/'ISSUES.md').read_text(encoding='utf8')
issue_replaces=[]
for key in ['| U-CAT |','| U-CAT-03 -','| U-CAT-05 -']:
    old=next(line for line in old_issues.splitlines() if line.startswith(key))
    new=next(line for line in new_issues.splitlines() if line.startswith(key))
    assert note in new and note not in old
    issue_replaces.append([old,new])
check={'official_isolated_render_and_validation':results,
       'shared_render_scope':['U-CAT','U-CAT-03','U-CAT-05'],
       'foreign_shared_board_divergence_preserved':True,
       'unchanged_work_item_statuses':True,
       'retained_preflight_failures': ['_work/author_verdict/failure.txt', '_work/author_verdict_v2/failure.txt'],
       'correction': 'Copy directory references as directories; append only owned evidence cells separately in HEAD, shared stage and working ledger versions.'}
(H/'author_record_checks.json').write_text(json.dumps(check,indent=2)+'\n',encoding='utf8')
approval_row = ('| R108 brighter textured steel helmet | 3D-APPROVED 2026-10-11 | '+rel+
                '/author_approval.json; native803c869d; art commit7b91b720 | Author: “Great, that will do! What\'s next?”; shown lamellar/scale helmet tone only | Action propagation, current rest/cloth fitting, sprite timing/export and in-game acceptance remain open; not installed |')
spec={'whole':[rel+'/author_approval.json',rel+'/author_record_checks.json',rel+'/record_author_approval.py'],
      'rows':[{'path':'PROJECT_WORK_ITEMS.json','after':None,'text':'','replace':json_replaces},
              {'path':'ISSUES.md','after':None,'text':'','replace':issue_replaces},
              {'path':'art/cataphract/APPROVALS.md','after':None,'text':approval_row},
              {'path':'WORK_LOG.md','after':None,'text':'2026-10-11 Sol Cataphract R108 AUTHOR APPROVAL / claim released:'+note}]}
(W/'spec.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
(W/'message.txt').write_text('record(cataphract): approve shown R108 helmet tone\n\nAuthor: Great, that will do! What\'s next?\nHelmet-only approval bound to exact scene and comparison hashes.\nPreserve motion/loadout/export/game boundaries and every foreign row.\nOfficial isolated board render/validation; only three owned rows applied.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf8')
def git(*args, data=None, env=None):
    p=subprocess.run(['git',*args],cwd=R,input=data,capture_output=True,env=env)
    assert p.returncode==0,p.stderr.decode(errors='replace')
    return p.stdout
def edit(path, raw):
    text=raw.decode('utf8'); nl='\r\n' if '\r\n' in text else '\n'
    if path=='ISSUES.md':
        lines=text.splitlines(keepends=True); count=0
        for i,line in enumerate(lines):
            parent=line.startswith('| U-CAT |')
            child=any(line.startswith(k) for k in ['| U-CAT-03 -','| U-CAT-05 -'])
            if parent or child:
                body=line.rstrip('\r\n'); ending=line[len(body):]; cells=body.split('|')
                index=5 if parent else 3
                assert note not in cells[index]
                cells[index]=cells[index].rstrip()+note+' '
                lines[i]='|'.join(cells)+ending; count+=1
        assert count==3
        return ''.join(lines).encode('utf8')
    row=next(row for row in spec['rows'] if row['path']==path)
    for old,new in row.get('replace',[]):
        assert text.count(old)==1,(path,old[:70])
        text=text.replace(old,new)
    if row['text']:
        assert row['text'] not in text
        text=text.rstrip('\r\n')+nl+row['text']+nl
    return text.encode('utf8')
head=git('rev-parse','HEAD').decode().strip()
env=dict(os.environ,GIT_INDEX_FILE=str(W/('record_'+uuid.uuid4().hex+'.index')))
git('read-tree',head,env=env); updates=[]; frozen=[]
for path in spec['whole']:
    content=(R/path).read_bytes().replace(b'\r\n',b'\n')
    blob=git('hash-object','-w','--path='+path,'--stdin',data=content).decode().strip()
    git('update-index','--add','--cacheinfo','100644,'+blob+','+path,env=env)
    updates.append((path,blob,None))
for row in spec['rows']:
    path=row['path']; before_stage=git('show',':'+path); before_work=(R/path).read_bytes()
    content=edit(path,git('show',head+':'+path))
    blob=git('hash-object','-w','--path='+path,'--stdin',data=content).decode().strip()
    git('update-index','--cacheinfo','100644,'+blob+','+path,env=env)
    staged=edit(path,before_stage); work=edit(path,before_work)
    blob=git('hash-object','-w','--path='+path,'--stdin',data=staged).decode().strip()
    updates.append((path,blob,work)); frozen.append((path,before_stage,before_work))
paths=git('diff','--cached','--name-only',head,env=env).decode().splitlines()
assert set(paths)==set(spec['whole']+[r['path'] for r in spec['rows']])
tree=git('write-tree',env=env).decode().strip()
commit=git('commit-tree',tree,'-p',head,'-F',str(W/'message.txt'),env=env).decode().strip()
for path,stage,work in frozen:
    assert git('show',':'+path)==stage and (R/path).read_bytes()==work,path
git('update-ref','HEAD',commit,head)
for path,blob,work in updates:
    git('update-index','--add','--cacheinfo','100644,'+blob+','+path)
    if work is not None: (R/path).write_bytes(work)
(W/'commit.txt').write_text(commit+'\n',encoding='utf8')
print('Owned helmet approval commit:',commit)
