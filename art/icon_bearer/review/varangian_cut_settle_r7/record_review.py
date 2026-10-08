"""Commit this art case and only its owned action/delivery evidence."""
import hashlib,json,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def git(*args):
    return subprocess.run(['git',*args],cwd=ROOT,capture_output=True,check=True).stdout

def main():
    current=json.loads((HERE/'CURRENT.json').read_text())
    assert current['state']=='PROPOSED_3D' and not current['installed'] and not current['exported']
    for name in ('receipt.json','audit.json','settle_audit.json'):
        r=json.loads((HERE/name).read_text())
        assert r.get('scene_sha256',r.get('candidate_sha256'))==current['candidate_sha256'],name
    observed=json.loads((HERE/'settle_audit.json').read_text())['candidate']['settled_at_actual_body_recovery']
    assert observed==current['settling_gate']['passed']
    assert not current['promotion_allowed'],'This is a preserved proposal, not an approved export/install'
    media=json.loads((HERE/'media/media_receipt.json').read_text())
    assert media['agent_review']!='pending' and media['candidate_sha256']==current['candidate_sha256']
    for n,v in media['files'].items():assert sha(HERE/'media'/n)==v['sha256']
    paths=[p.relative_to(ROOT).as_posix() for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    assert all(Path(p).suffix in {'.py','.md','.json','.jpg','.png','.gif','.mp4'} for p in paths)
    board=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'))
    item=next(r for p in board['deliverables'] for r in p['items'] if r['id']=='U-ICO-04')
    old=item['evidence']
    note=' 2026-10-08 author accepts the adapted Varangian swing motion but rejects late cloak return. Slower native cloth trials and R11 intended-speed four-angle review: art/icon_bearer/review/varangian_cut_settle_r7/CURRENT.json. Exact original body/grips and weighted pendants preserved on one piecewise source clock; no added standing tail. Cloak returns much closer to rest, but the endpoint position/velocity guard remains RED. Wind taper is not a proven settling fix. Requested air12 was actually clamped to10; effective-input diagnostics corrected. Cloth return/author review, sprite export/native joins and installation remain open; installed art/runtime untouched.'
    assert note not in old
    oldline=next(l.decode() for l in git('show','HEAD:ISSUES.md').splitlines() if l.startswith(b'| U-ICO-04 -'))
    assert oldline.count(old)==1
    cut=next(r for r in json.loads(git('show','HEAD:art/icon_bearer/ANIMATION_CHECKLIST.json'))['rows'] if r['id']=='attack_cut')
    pending={'state':'proposed_3d','author_request':'Settle cloak before accepted Varangian swing completes; preserve fast playback','case':'art/icon_bearer/review/varangian_cut_settle_r7/CURRENT.json','scene_sha256':current['candidate_sha256'],'body_motion_review':'accepted','author_words':current['author_words'],'cloth_review':'pending','exported':False,'installed':False}
    claim='| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Varangian cut cloth settling R7~~ | art/icon_bearer/review/varangian_cut_settle_r7/, own U-ICO-04 evidence | PROPOSED 3D R11: accepted full body/grips/pendants preserved; native cloth slowed and reviewed at original speed without a standing tail. Actual endpoint guard remains RED; wind taper does not establish settling. Failed trials, effective-input/clamp diagnostics, equipped audit and four-angle review preserved. Cloth return/author review/export/native joins/install open. No game or desktop control. |'
    rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(old,ensure_ascii=False),json.dumps(old+note,ensure_ascii=False)]]},
          {'path':'ISSUES.md','text':'','replace':[[oldline,oldline.replace(old,old+note)]]},
          {'path':'art/icon_bearer/ANIMATION_CHECKLIST.json','text':'','replace':[[json.dumps(cut['pending_revision'],ensure_ascii=False),json.dumps(pending,ensure_ascii=False)]]},
          {'path':'WORK_LOG.md','text':claim,'after':'# Work log: who is editing what right now'}]
    for version in ('HEAD',':','work'):
        for row in rows:
            data=(ROOT/row['path']).read_bytes() if version=='work' else git('show',(':'+row['path'] if version==':' else 'HEAD:'+row['path']))
            for old_anchor,_ in row.get('replace',[]):assert data.count(old_anchor.encode())==1,(version,row['path'])
    helper=ROOT/'tools/git/rowcommit.py'
    assert sha(helper)=='2b5ecb4e269f0f6a97d67589f46774969345f040894834ecc99a7655d495d5db'
    code=helper.read_text()
    needle="data = open(os.path.join(repo, path), 'rb').read().replace(CRLF, LF)"
    assert code.count(needle)==1
    # Preserve the official shared-index/row/CAS protocol; prevent its known
    # unconditional newline normalization from altering binary media bytes.
    code=code.replace(needle,"data = open(os.path.join(repo, path), 'rb').read()\n    if os.path.splitext(path)[1] in ('.py', '.md', '.json'): data = data.replace(CRLF, LF)")
    if '--dry-run' in sys.argv:
        print('Exact owned anchors verified in HEAD/index/work; '+str(len(paths))+' own case files')
        return
    out=Path(current['candidate_file']).parent;token=uuid.uuid4().hex
    specpath=out/('record-spec-'+token+'.json');msgpath=out/('record-message-'+token+'.txt')
    specpath.write_text(json.dumps({'whole':paths,'rows':rows},indent=2),encoding='utf-8')
    msgpath.write_text('art(icon-bearer): preserve slower cloth trials and fast review\n\nR11 after rejected R7/R8/R9/R10. The author accepts the adapted Varangian body motion and reports late cape return. Preserve its path and weapon grasps; invert a slower late-recovery simulation clock into original phase timing. Actual cape endpoint guard remains RED despite a much closer rest shape. Wind taper is not a verified fix. Correct diagnostics for Blender air12 clamping to10 and hidden-solver RNA evaluation; preserve native banner caches and weighted pendants exactly. Full equipped multi-angle proposal, no standing tail, export/install blocked pending cloth correction/review.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
    wp=ROOT/'WORK_LOG.md';lines=wp.read_bytes().splitlines(keepends=True)
    matches=[i for i,l in enumerate(lines) if b'Varangian cut cloth settling R7' in l];assert len(matches)==1
    i=matches[0];nl=b'\r\n' if lines[i].endswith(b'\r\n') else b'\n';lines[i]=claim.encode()+nl
    wp.write_bytes(b''.join(lines))
    argv=sys.argv;sys.argv=[str(helper),str(ROOT),str(specpath),str(msgpath)]
    ns={'__name__':'__main__','__file__':str(helper)}
    try:exec(compile(code,str(helper),'exec'),ns)
    finally:sys.argv=argv
    committed=ns['commit'].strip();assert len(committed)==40
    for path in paths:
        if Path(path).suffix not in {'.py','.md','.json'}:
            assert hashlib.sha256(git('show',committed+':'+path)).hexdigest()==sha(ROOT/path),path
    print('SCOPED_COMMIT='+committed)

if __name__=='__main__':main()
