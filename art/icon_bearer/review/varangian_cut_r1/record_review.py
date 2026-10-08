"""Freeze reviewed media and own delivery rows without replacing other work."""
import hashlib,importlib.util,json,os,subprocess,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
OUT=Path('D:/CodexArtReviews/icon_bearer_varangian_cut_r6')
spec=importlib.util.spec_from_file_location('delivery_board',ROOT/'tools/project_work_items.py')
board=importlib.util.module_from_spec(spec);spec.loader.exec_module(board)
LEDGERS=['WORK_LOG.md','PROJECT_WORK_ITEMS.json','ISSUES.md','art/icon_bearer/ANIMATION_CHECKLIST.json']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def transform(files,current):
    raw=files['PROJECT_WORK_ITEMS.json'];data=json.loads(raw)
    parent=next(p for p in data['deliverables'] if p['id']=='U-ICO')
    item=next(p for p in parent['items'] if p['id']=='U-ICO-04')
    note=' Author requests Varangian sword swing on 2026-10-08: separate complete 3D candidate replays approved Varangian horizontal cut R7 on current Icon model, with original fingers/palm fits and coupled occupied standard arm. Current proposal, exact scene/cloth/checks and review media: art/icon_bearer/review/varangian_cut_r1/CURRENT.json. Existing source approvals and installed attacks/cheer remain intact. New art author review, sprite/native cadence/joins and installation remain pending.'
    if note not in item['evidence']:
        old=json.dumps(item['evidence'],ensure_ascii=False).encode();item['evidence']+=note
        new=json.dumps(item['evidence'],ensure_ascii=False).encode();assert raw.count(old)==1
        raw=raw.replace(old,new);assert json.loads(raw)==data
    files['PROJECT_WORK_ITEMS.json']=raw
    issues=files['ISSUES.md'];a=issues.index(board.START);b=issues.index(board.END)+len(board.END)
    if issues[b:b+1]==b'\n':b+=1
    files['ISSUES.md']=issues[:a]+board.render(data)+issues[b:]
    line='| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Varangian horizontal sword swing adaptation R1~~ | art/icon_bearer/review/varangian_cut_r1/, own U-ICO-04 evidence | PROPOSED 3D: approved Varangian R7 full body/right-arm replay with current Icon model/grips/fingers; coupled standard carry, native rest-axis fix and fresh equipped cloth. Failed trials preserved; exact-source fidelity, saved motion/contact checks and complete production four-angle review recorded. Author verdict/export/native cadence/joins/install pending; existing approved sources and installed cheer preserved. No game/desktop control. |'
    lines=files['WORK_LOG.md'].splitlines(keepends=True)
    matches=[i for i,l in enumerate(lines) if b'Varangian horizontal sword swing adaptation R1' in l]
    assert len(matches)<=1
    nl=b'\r\n' if b'\r\n' in files['WORK_LOG.md'] else b'\n'
    if matches:lines[matches[0]]=line.encode()+nl
    else:lines.insert(1,nl+line.encode()+nl)
    files['WORK_LOG.md']=b''.join(lines)
    raw=files['art/icon_bearer/ANIMATION_CHECKLIST.json'];data=json.loads(raw)
    row=next(r for r in data['rows'] if r['id']=='attack_cut')
    pending={'state':'proposed_3d','author_request':'Use Varangian sword swing','case':'art/icon_bearer/review/varangian_cut_r1/CURRENT.json','scene_sha256':current['candidate_sha256'],'author_review':'pending','exported':False,'installed':False}
    if row.get('pending_revision')!=pending:
        old=row.copy();row['pending_revision']=pending
        # Replace only this action object; preserve every other byte/approval.
        start=raw.rfind(b'  {',0,raw.index(b'"id": "attack_cut"'));end=raw.index(b'\n  }',start)+4
        snippet=raw[start:end];assert json.loads(snippet)==old
        changed=('  '+json.dumps(row,ensure_ascii=False,indent=2).replace('\n','\n  ')).encode()
        raw=raw[:start]+changed+raw[end:];assert json.loads(raw)==data
    files['art/icon_bearer/ANIMATION_CHECKLIST.json']=raw
    return files
def git(args,data=None,env=None,check=True):
    return subprocess.run(['git',*args],cwd=ROOT,input=data,capture_output=True,env=env,check=check)
def commit(current):
    paths=[p.relative_to(ROOT).as_posix() for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    assert all(Path(p).suffix in {'.py','.md','.json','.jpg','.png','.gif','.mp4'} for p in paths)
    source={p:git(['show','HEAD:'+p]).stdout for p in LEDGERS}
    changed=transform(dict(source),current)
    olddata=json.loads(source['PROJECT_WORK_ITEMS.json']);newdata=json.loads(changed['PROJECT_WORK_ITEMS.json'])
    def item(data):return next(r for p in data['deliverables'] for r in p['items'] if r['id']=='U-ICO-04')
    olde=json.dumps(item(olddata)['evidence'],ensure_ascii=False)
    newe=json.dumps(item(newdata)['evidence'],ensure_ascii=False)
    oldline=next(l.decode() for l in source['ISSUES.md'].splitlines() if l.startswith(b'| U-ICO-04 -'))
    newline=next(l.decode() for l in changed['ISSUES.md'].splitlines() if l.startswith(b'| U-ICO-04 -'))
    oldcut=next(r for r in json.loads(source['art/icon_bearer/ANIMATION_CHECKLIST.json'])['rows'] if r['id']=='attack_cut')
    newcut=next(r for r in json.loads(changed['art/icon_bearer/ANIMATION_CHECKLIST.json'])['rows'] if r['id']=='attack_cut')
    anchor='"author_words": '+json.dumps(oldcut['author_words'],ensure_ascii=False)
    replacement=anchor+',\n   "pending_revision": '+json.dumps(newcut['pending_revision'],ensure_ascii=False)
    claim=next(l.decode() for l in changed['WORK_LOG.md'].splitlines() if b'Varangian horizontal sword swing adaptation R1' in l)
    rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[olde,newe]]},
          {'path':'ISSUES.md','text':'','replace':[[oldline,newline]]},
          {'path':'art/icon_bearer/ANIMATION_CHECKLIST.json','text':'','replace':[[anchor,replacement]]},
          {'path':'WORK_LOG.md','text':claim,'after':'# Work log: who is editing what right now'}]
    # Exact replacement anchors must exist in all three versions before any write.
    for version in ('HEAD',':','work'):
        for row in rows:
            raw=(ROOT/row['path']).read_bytes() if version=='work' else git(['show',(':'+row['path'] if version==':' else 'HEAD:'+row['path'])]).stdout
            for old,_ in row.get('replace',[]):assert raw.count(old.encode())==1,(version,row['path'],'changed owned anchor')
    helper=ROOT/'tools/git/rowcommit.py'
    assert sha(helper)=='2b5ecb4e269f0f6a97d67589f46774969345f040894834ecc99a7655d495d5db'
    code=helper.read_text()
    old="data = open(os.path.join(repo, path), 'rb').read().replace(CRLF, LF)"
    assert code.count(old)==1
    # Controlled extension: the shared helper normalizes every whole file, which
    # corrupts binary media containing CRLF bytes. Keep its exact row/index/CAS
    # protocol, applying normalization only to our textual suffixes. Do not edit
    # the shared helper. Post-commit binary hashes are mandatory below.
    code=code.replace(old,"data = open(os.path.join(repo, path), 'rb').read()\n    if os.path.splitext(path)[1] in ('.py', '.md', '.json'): data = data.replace(CRLF, LF)")
    if '--dry-run' in sys.argv:
        print('Verified exact owned anchors in HEAD, index and work; '+str(len(paths))+' own files; official rowcommit binary-preserving extension')
        return
    token=uuid.uuid4().hex
    specpath=OUT/('record-spec-'+token+'.json');msgpath=OUT/('record-message-'+token+'.txt')
    specpath.write_text(json.dumps({'whole':paths,'rows':rows},indent=2),encoding='utf-8')
    msgpath.write_text('art(icon-bearer): adapt approved Varangian horizontal sword cut\n\nVarangian cut adaptation R1, final R4 body / R6 native cloth. Replay the complete R7 body/right-arm action with protected Icon palms/fingers. Native rest-axis carry fix removes a 172.88-degree arm flip; actual current equipment colliders and constant native damping remove sampled cape/helmet/pole crossings. Preserved failed trials, exact-source fidelity and complete multi-angle phase review. Remaining garment contacts and author art approval are open; no export/runtime/install changes.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
    # Finish only this session's existing claim; preserve all other log bytes.
    wp=ROOT/'WORK_LOG.md';raw=wp.read_bytes();lines=raw.splitlines(keepends=True)
    matches=[i for i,l in enumerate(lines) if b'Varangian horizontal sword swing adaptation R1' in l]
    assert len(matches)<=1
    if matches:
        i=matches[0];nl=b'\r\n' if lines[i].endswith(b'\r\n') else b'\n';lines[i]=claim.encode()+nl
        wp.write_bytes(b''.join(lines))
    argv=sys.argv;sys.argv=[str(helper),str(ROOT),str(specpath),str(msgpath)]
    namespace={'__name__':'__main__','__file__':str(helper)}
    try:exec(compile(code,str(helper),'exec'),namespace)
    finally:sys.argv=argv
    new=namespace['commit'].strip()
    assert isinstance(new,str) and len(new)==40
    for p in paths:
        if Path(p).suffix not in {'.py','.md','.json'}:
            assert hashlib.sha256(git(['show',new+':'+p]).stdout).hexdigest()==sha(ROOT/p),'Binary media must survive commit exactly'
    print('SCOPED_COMMIT='+new)
def verify_record(commit_id):
    media=json.loads((HERE/'media/media_receipt.json').read_text())
    for name,entry in media['files'].items():
        path=(HERE/'media'/name).relative_to(ROOT).as_posix()
        assert hashlib.sha256(git(['show',commit_id+':'+path]).stdout).hexdigest()==entry['sha256'],name
    print('PASS committed binary media: '+str(len(media['files']))+' exact hashes')
if __name__=='__main__':
    current=json.loads((HERE/'CURRENT.json').read_text());assert current['state']=='PROPOSED_3D' and not current['installed']
    for p in ('audit.json','receipt.json','fidelity.json'):
        r=json.loads((HERE/p).read_text())
        if p!='fidelity.json':assert r.get('scene_sha256',r.get('candidate_sha256'))==current['candidate_sha256']
    media=json.loads((HERE/'media/media_receipt.json').read_text())
    assert media['agent_review']!='pending' and media['candidate_sha256']==current['candidate_sha256']
    for n,v in media['files'].items():assert sha(HERE/'media'/n)==v['sha256']
    if '--verify' in sys.argv:
        verify_record(sys.argv[sys.argv.index('--verify')+1])
    else:
        commit(current)
