"""Commit owned art and log only; never bypass the shared board guard."""
from pathlib import Path
import json,os,subprocess,uuid
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';rel=H.relative_to(R).as_posix()
read=lambda p:json.loads(p.read_text(encoding='utf8'))
assert read(H/'self_review.json')['author_review']=='PENDING'
assert not read(H/'saved_checks.json')['faults'] and read(H/'backup_manifest.json')['all_entries_read_back']
def git(*args,data=None,env=None):
    p=subprocess.run(['git',*args],cwd=R,input=data,capture_output=True,env=env)
    assert p.returncode==0,p.stderr.decode(errors='replace');return p.stdout
note='2026-10-11 Sol Cataphract R108 RESULT / claim released: further helmet tone lift PROPOSED; '+rel+'/README.md. Author says R107 still a tad dark. Two private native helmet material slots add a gentle albedo gamma lift; original texture/normal/wear, R107 ramp and metallic/roughness retained. Original geometry, images, armor/team assignments, R106 motion/grip/shield/horse/cloth preserved, saved-native reread and 11 pose samples verified. All14 native matched lamellar/scale before-after/multiview/density stills self-inspected, exact source/evidence backup verified. Author tone verdict, other source propagation, final sprites and game acceptance OPEN; no runtime/export/install. Appearance verdict is tracked in the owned review and work log; shared board statuses/foreign rows remain unchanged.\n'
def append(raw):
    assert b'Cataphract R108 RESULT / claim released' not in raw
    return raw+b'\n'+note.encode('utf8')
head=git('rev-parse','HEAD').decode().strip();env=dict(os.environ,GIT_INDEX_FILE=str(W/('art_record_'+uuid.uuid4().hex+'.index')))
git('read-tree',head,env=env)
paths=[p.relative_to(R).as_posix() for p in H.iterdir() if p.is_file() and p.suffix in ['.py','.ps1','.json','.md','.png','.jpg','.gif','.mp4']]
updates=[]
for path in paths:
    blob=git('hash-object','-w','--path='+path,'--stdin',data=(R/path).read_bytes()).decode().strip()
    git('update-index','--add','--cacheinfo','100644,'+blob+','+path,env=env);updates.append((path,blob))
path='WORK_LOG.md';stage0=git('show',':'+path);work0=(R/path).read_bytes();base=append(git('show',head+':'+path));work=append(work0);stage=append(stage0)
blob=git('hash-object','-w','--path='+path,'--stdin',data=base).decode().strip();git('update-index','--cacheinfo','100644,'+blob+','+path,env=env)
stage_blob=git('hash-object','-w','--path='+path,'--stdin',data=stage).decode().strip()
changed=git('diff','--cached','--name-only',head,env=env).decode().splitlines();assert set(changed)==set(paths+[path])
p=subprocess.run(['pwsh','-NoProfile','-File','tools/check_personal_paths.ps1','-Staged'],cwd=R,env=env,capture_output=True);assert p.returncode==0,p.stdout.decode(errors='replace')+p.stderr.decode(errors='replace')
tree=git('write-tree',env=env).decode().strip();message='art(cataphract): slightly brighten helmet steel\n\nMaterial-only native candidate and matched armor review. Preserve source\ntextures, wear, original geometry and R106 motion. Author verdict pending.\nRecord only owned art and work log; no shared board rewrite.\n\nAgent: Sol (ChatGPT Codex)\n'
commit=git('commit-tree',tree,'-p',head,data=message.encode('utf8'),env=env).decode().strip()
assert git('show',':WORK_LOG.md')==stage0 and (R/'WORK_LOG.md').read_bytes()==work0
git('update-ref','HEAD',commit,head)
for path,blob in updates:git('update-index','--add','--cacheinfo','100644,'+blob+','+path)
git('update-index','--cacheinfo','100644,'+stage_blob+',WORK_LOG.md');(R/'WORK_LOG.md').write_bytes(work)
(W/'commit_receipt.json').write_text(json.dumps({'commit':commit,'parent':head,'paths':changed,'private_index':True,
 'shared_board_unchanged':True,'work_item_evidence_append_deferred':True,'no_runtime_export_or_install':True},indent=2)+'\n',encoding='utf8')
print('Owned R108 art/log commit:',commit)
