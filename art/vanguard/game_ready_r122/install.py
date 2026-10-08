"""Stage and validate a scoped release; install only with the game closed.

Preserves the actual installed plugin/other mods. Moves the old atlas to a
recoverable backup, checks all unrelated hashes, and rolls back this scope on error.
"""
import argparse,hashlib,json,shutil,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
def write(p,obj):p.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
def within(parent,child):
    assert child.resolve().is_relative_to(parent.resolve()),(parent,child)
def closed():
    r=subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',"if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){exit 2}"],capture_output=True)
    return r.returncode==0
def fingerprint(paths):return {str(f):sha(f) for p in paths if p.exists() for f in p.rglob('*') if f.is_file()}

ap=argparse.ArgumentParser();ap.add_argument('--dry-run',action='store_true');args=ap.parse_args()
root=Path(json.loads((HERE/'plan.json').read_text())['output']);plan=json.loads((root/'build.json').read_text())
record=REPO/'runtime/units/installed.json';before=json.loads(record.read_text(encoding='utf-8-sig'))
game=Path(before['game']);target=game/'BepInEx/plugins/ByzantineUnits';atlas=target/'units/Vanguard/body_skirmisher'
candidate=root/'atlas/body_skirmisher';audit=json.loads((root/'atlas_audit.json').read_text())
assert sha(record)==plan['baselineRecordSha256'] and sha(target/'ByzantineUnits.dll')==plan['baselineDllSha256'],'Installed release changed: stop and re-audit'
assert sha(atlas/'manifest.json')==audit['baseline']['manifest'] and sha(atlas/'frames.tsv')==audit['baseline']['frames']
assert audit['all_new_crops_roundtrip'] and audit['all_new_frames_have_team_shadow'] and audit['source_hashes_unchanged']
for name,digest in audit['baseline']['pages'].items():assert sha(atlas/name)==digest and sha(candidate/name)==digest
run=Path(plan['run']);stage=run/('staged-plugin-'+time.strftime('%Y%m%d-%H%M%S'));assert not stage.exists();within(run,stage)
shutil.copytree(target,stage);stage_atlas=stage/'units/Vanguard/body_skirmisher';within(stage,stage_atlas)
shutil.move(str(stage_atlas),str(run/'old-staged-vanguard'));shutil.copytree(candidate,stage_atlas)
for source,name in [(Path(plan['dll']),'ByzantineUnits.dll'),(Path(plan['info']),'info.json')]:shutil.copy2(source,stage/name)
units=Path(plan['units'])
def production(assets,log):
    with log.open('w') as f:r=subprocess.run(['dotnet',str(units/'checks/bin/Release/net9.0/UnitsChecks.dll'),str(game),str(units),str(assets),'installed'],stdout=f,stderr=subprocess.STDOUT)
    text=log.read_text(encoding='utf-8');assert r.returncode==0 and 'ALL CHECKS PASSED' in text,(log,text[-5000:])
    return sum(s.startswith('PASS ') for s in text.splitlines())
passed=production(stage/'units',run/'preflight.log');print('STAGED production checks',passed,flush=True)
if args.dry_run or not closed():
    write(root/'staging_receipt.json',dict(stage=str(stage),checks=passed,installed=False,reason='dry run' if args.dry_run else 'game running'))
    print('STAGED ONLY: game running or dry-run requested. No installed files changed.');raise SystemExit(0)
changed={'ByzantineUnits.dll','info.json'};prefix='units/Vanguard/body_skirmisher/'
owned={str(p):sha(p) for p in target.rglob('*') if p.is_file() and p.relative_to(target).as_posix() not in changed and not p.relative_to(target).as_posix().startswith(prefix)}
def external_fingerprint():
    return {str(p):sha(p) for d in [game/'BepInEx/plugins',game/'BepInEx/config']
            for p in d.rglob('*') if p.is_file() and not p.is_relative_to(target)}
external=external_fingerprint()
backup=REPO/'runtime/units/backups'/('vanguard-r122-'+time.strftime('%Y%m%d-%H%M%S'));within(REPO/'runtime/units/backups',backup);within(target,atlas)
assert not backup.exists();backup.mkdir(parents=True)
shutil.copy2(record,backup/'installed.json')
for name in changed:shutil.copy2(target/name,backup/name)
moved=False
try:
    assert closed(),'Game started during preflight; no installation'
    assert sha(record)==plan['baselineRecordSha256'] and sha(target/'ByzantineUnits.dll')==plan['baselineDllSha256'],'Installed state changed during preflight'
    assert sha(atlas/'manifest.json')==audit['baseline']['manifest']
    shutil.move(str(atlas),str(backup/'body_skirmisher'));moved=True
    shutil.copytree(stage_atlas,atlas)
    shutil.copy2(plan['dll'],target/'ByzantineUnits.dll');shutil.copy2(plan['info'],target/'info.json')
    for path,digest in {**owned,**external}.items():assert sha(path)==digest,'Unrelated file changed: '+path
    assert external_fingerprint()==external,'External files added/removed during installation'
    for p in candidate.iterdir():assert sha(atlas/p.name)==sha(p)
    assert sha(target/'ByzantineUnits.dll')==plan['dllSha256']
    post=production(target/'units',run/'installed-checks.log')
    before['files']=[f for f in before['files'] if f['path'].replace('\\','/') not in changed and not f['path'].replace('\\','/').startswith(prefix)]
    for p in target.rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(target).as_posix()
        if rel in changed or rel.startswith(prefix):before['files'].append(dict(path=rel.replace('/','\\'),sha256=sha(p),bytes=p.stat().st_size))
    before.update(version=plan['version'],sourceCommit=plan['sourceCommit'],buildFolder=plan['source'],installedAt=time.strftime('%Y-%m-%dT%H:%M:%S%z'),builtFrom='Committed Vanguard R122 delta over exact installed0.1.55 sources; all unrelated methods and assets preserved')
    event=dict(version=plan['version'],sourceCommit=plan['sourceCommit'],backup=str(backup),assemblySha256=plan['dllSha256'],atlasManifestSha256=sha(atlas/'manifest.json'),stagedChecks=passed,installedChecks=post,unrelatedOwnedFilesPreserved=len(owned),externalFilesHashVerified=len(external),compiledScopeReport=plan['compiledScope'],newFrames=audit['new_frames'],digging='Existing120 frames preserved; correction remains blocked',liveAcceptance='pending author in-game review',gameStarted=False)
    before.setdefault('vanguardAnimationUpdates',[]).append(event);write(record,before);write(root/'install_receipt.json',event)
    print('INSTALLED Vanguard R122 /',plan['version'],'backup',backup,flush=True)
except Exception:
    if moved:
        if atlas.exists():shutil.move(str(atlas),str(backup/'failed-candidate'))
        shutil.move(str(backup/'body_skirmisher'),str(atlas))
        for name in changed:shutil.copy2(backup/name,target/name)
        shutil.copy2(backup/'installed.json',record)
    raise
