"""Commit only this candidate and four owned ledger rows; protect shared index."""
import hashlib,json,subprocess,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,capture_output=True,check=True).stdout
current=json.loads((HERE/'CURRENT.json').read_text())
assert current['state']=='PROPOSED_3D' and not current['exported'] and not current['installed'] and not current['promotion_allowed']
for name in ('receipt.json','audit.json','settle_audit.json','native_inputs_audit.json','candidate_response.json'):
    r=json.loads((HERE/name).read_text());assert r.get('candidate_sha256',r.get('scene_sha256'))==current['candidate_sha256']
media=json.loads((HERE/'media/media_receipt.json').read_text());assert media['agent_review']!='pending'
assert media['candidate_sha256']==current['candidate_sha256']
for name,r in media['files'].items():assert sha(HERE/'media'/name)==r['sha256']
paths=[p.relative_to(ROOT).as_posix() for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
assert all(Path(p).suffix in {'.py','.ps1','.md','.json','.gif','.jpg','.png','.mp4'} for p in paths)
board=json.loads(git('show','HEAD:PROJECT_WORK_ITEMS.json'))
item=next(r for p in board['deliverables'] for r in p['items'] if r['id']=='U-ICO-04');old=item['evidence']
note=' 2026-10-08 author reports R11 banner/cloak too resistant to motion. R17 cloth-response source proposal and aligned intended-speed review: art/icon_bearer/review/varangian_cut_response_r12/CURRENT.json. R12/R13/R14 fast-cape trials rejected and frozen. Original R11 body/cape clock preserved, native delivery air10 to7 then10 for recovery; independent livelier R12 banner native positions and weighted pendants preserved by original source phase. R15/R16 contacts diagnosed: R17 rebakes native cape with scabbard clearance3mm to8mm and collision iterations8 to16, keeping the existing2mm draw shell outward. Model and weapon positions unchanged. Original accepted body/grips/materials/textures unchanged. Full saved equipped/contact and cache/pin/timing evidence; no output filtering or added standing tail. Cloth response/return remains PROPOSED for author review; original endpoint guard result disclosed without relaxed thresholds. No sprite export, runtime change or installation.'
assert note not in old
issue=next(l.decode() for l in git('show','HEAD:ISSUES.md').splitlines() if l.startswith(b'| U-ICO-04 -'));assert issue.count(old)==1
check=json.loads(git('show','HEAD:art/icon_bearer/ANIMATION_CHECKLIST.json'))
cut=next(r for r in check['rows'] if r['id']=='attack_cut')
pending={'state':'proposed_3d','author_request':'More banner and cloak response, controlled recovery and preserved fast swing','case':'art/icon_bearer/review/varangian_cut_response_r12/CURRENT.json','scene_sha256':current['candidate_sha256'],'body_motion_review':'accepted path preserved','author_words':current['author_words'],'cloth_review':'pending','exported':False,'installed':False}
claim='| 2026-10-08 | Sol (ChatGPT Codex, Icon Bearer chat) | ~~Varangian cut cloth response R12~~ | art/icon_bearer/review/varangian_cut_response_r12/, own U-ICO-04 and checklist evidence | PROPOSED 3D R17: original safe cape/body clock with gentler native delivery drag; livelier independent banners. Failed R12/R13/R14 fast-cape trials frozen. Original body/grips/materials/textures and R12 banner positions preserved; actual cache/pin/timing, equipped contact, complete four-angle and aligned banner review recorded. Author cloth response/return review, sprite export/native joins/install remain open. No game or desktop control. |'
rows=[{'path':'PROJECT_WORK_ITEMS.json','text':'','replace':[[json.dumps(old,ensure_ascii=False),json.dumps(old+note,ensure_ascii=False)]]},
      {'path':'ISSUES.md','text':'','replace':[[issue,issue.replace(old,old+note)]]},
      {'path':'art/icon_bearer/ANIMATION_CHECKLIST.json','text':'','replace':[[json.dumps(cut['pending_revision'],ensure_ascii=False),json.dumps(pending,ensure_ascii=False)]]},
      {'path':'WORK_LOG.md','text':claim,'after':'# Work log: who is editing what right now'}]
for version in ('HEAD',':','work'):
    for row in rows:
        data=(ROOT/row['path']).read_bytes() if version=='work' else git('show',(':'+row['path'] if version==':' else 'HEAD:'+row['path']))
        for anchor,_ in row.get('replace',[]):assert data.count(anchor.encode())==1,(version,row['path'])
helper=ROOT/'tools/git/rowcommit.py';assert sha(helper)=='2b5ecb4e269f0f6a97d67589f46774969345f040894834ecc99a7655d495d5db'
code=helper.read_text();needle="data = open(os.path.join(repo, path), 'rb').read().replace(CRLF, LF)";assert code.count(needle)==1
# Retain the official row/index/CAS protocol; normalize text only. Its original
# unconditional CRLF replacement corrupts binary GIF/JPEG/MP4 bytes.
code=code.replace(needle,"data = open(os.path.join(repo, path), 'rb').read()\n    if os.path.splitext(path)[1] in ('.py', '.ps1', '.md', '.json'): data = data.replace(CRLF, LF)")
if '--dry-run' in sys.argv:
    print('Verified owned anchors and',len(paths),'candidate files');sys.exit(0)
out=Path(current['candidate_file']).parent;token=uuid.uuid4().hex
spec=out/('record-spec-'+token+'.json');msg=out/('record-message-'+token+'.txt')
spec.write_text(json.dumps({'whole':paths,'rows':rows},indent=2),encoding='utf-8')
msg.write_text('art(icon-bearer): give swing cloth more response\n\nR17 source proposal after R11 fabric feedback, preserving rejected fast-cape R12/R13/R14 trials. Original R11 body/cape clock and checkpoint preserved; native delivery air10 to7, returning to10 for recovery. Independent livelier R12 banner native positions, weighted pendants and print aligned by original source phase. R17 corrects native scabbard clearance3mm to8mm and collision iterations8 to16, with the existing2mm draw shell outward. Cape collision surface and rendered vertices come from the unfiltered native simulation. Accepted body/grips, materials and textures unchanged; aligned complete intended-speed four-angle and banner-close media, native cache/pin/input/timing and saved equipped contact audit. Original settling guard retained and actual result disclosed. No standing tail, output filtering, sprite export or runtime/install change. Author cloth review pending.\n\nAgent: Sol (ChatGPT Codex)\n',encoding='utf-8')
wp=ROOT/'WORK_LOG.md';lines=wp.read_bytes().splitlines(keepends=True)
match=[i for i,l in enumerate(lines) if b'Varangian cut cloth response R12' in l];assert len(match)==1
i=match[0];newline=b'\r\n' if lines[i].endswith(b'\r\n') else b'\n';lines[i]=claim.encode()+newline
wp.write_bytes(b''.join(lines))
sys.argv=[str(helper),str(ROOT),str(spec),str(msg)];ns={'__name__':'__main__','__file__':str(helper)}
exec(compile(code,str(helper),'exec'),ns)
committed=ns['commit'].strip();assert len(committed)==40
for path in paths:
    if Path(path).suffix not in {'.py','.ps1','.md','.json'}:assert hashlib.sha256(git('show',committed+':'+path)).hexdigest()==sha(ROOT/path),path
print('SCOPED_COMMIT='+committed)
