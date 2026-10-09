"""Install one owned directory atomically, from stage.py's committed checked package."""
import argparse,subprocess,json,hashlib,datetime,shutil,sys,os
from pathlib import Path
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools/game_install'));import install_lock
sys.path.insert(0,str(R/'tools/abi'));import install_abi_migration as guards
from stage import sha,run
def verify(plan,candidate,game):
 assert plan['schema']=='border_rider_art_install/1'
 actual={p.relative_to(candidate).as_posix():sha(p) for p in candidate.rglob('*') if p.is_file()};assert actual==plan['files'],'Candidate files changed'
 for name,h in plan['reference_hashes'].items():assert sha(game/name)==h,'Build dependency changed: '+name
 assert sha(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')==plan['preview_sha256'],'Preview identity contract changed'
 assert sha(game/'BepInEx/plugins/000shcdese/SHCDESE.dll')==plan['se_sha256'],'SE changed since build'
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',required=True);ap.add_argument('--dry-run',action='store_true');a=ap.parse_args()
 stage=Path(a.stage).resolve();plan=json.loads((stage/'plan.json').read_bytes());game=Path(plan['game']).resolve();candidate=stage/'candidate'
 # Exact build source exists, and installer/gates themselves must be committed.
 run(['git','cat-file','-e',plan['source_commit']+'^{commit}'])
 dirty=run(['git','status','--porcelain','--','runtime/border-rider-actions/install.py','runtime/border-rider-actions/stage.py','tools/abi','tools/game_install']).strip();assert not dirty,'Installer/tool source dirty: '+dirty
 guards.game_closed();guards.no_other_installer();verify(plan,candidate,game)
 session='Sol Border Rider R138 '+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
 token=install_lock.acquire(str(game),session,'Border Rider0.1.0 approved base art; other plugins/config preserved',minutes=20)
 if token is None:raise SystemExit('Another game install is active; no files changed.')
 try:
  run(['pwsh','-NoProfile','-File',R/'tools/dependencies/check_script_extender.ps1','-GamePath',game,'-OutputPath',stage/'currency-install.json'],stage/'currency-install.txt')
  currency=json.loads((stage/'currency-install.json').read_bytes());assert currency['passed'] and currency['installedSha256'].lower()==plan['se_sha256']
  abi=R/'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'
  run(['dotnet',abi,'--game',game,'--native','--quiet','--json',stage/'whole-before.json'],stage/'whole-before.txt')
  if a.dry_run:print('DRY RUN PASS: current dependency, candidate, whole stack, game closed and lock. No plugin files written.');return
  stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');backup=game/'BepInEx/plugins_archive'/('border-rider-actions-'+stamp);backup.mkdir(parents=True,exist_ok=False)
  target=game/'BepInEx/plugins/ByzantineBorderRiderActions';assert target.resolve().is_relative_to((game/'BepInEx/plugins').resolve())
  assert backup.resolve().is_relative_to((game/'BepInEx/plugins_archive').resolve())
  if target.exists():raise RuntimeError('Existing BorderRiderActions requires an explicit upgrade baseline; refused.')
  log=game/'BepInEx/LogOutput.log'
  if log.exists():shutil.copyfile(log,backup/'before-LogOutput.log')
  assembled=backup/'candidate';shutil.copytree(candidate,assembled);verify(plan,assembled,game)
  before=guards.inventory(game,set());guards.game_closed();guards.no_other_installer();verify(plan,assembled,game)
  installed=False
  try:
   # One rename exposes the complete plugin+art, not a half-copied DLL or bank.
   assembled.rename(target);installed=True
   assert {p.relative_to(target).as_posix():sha(p) for p in target.rglob('*') if p.is_file()}==plan['files']
   skip={str((target/name).relative_to(game).as_posix()) for name in plan['files']};assert guards.inventory(game,skip)==before,'Protected files changed'
   run(['dotnet',abi,'--game',game,'--native','--quiet','--json',stage/'whole-after.json'],stage/'whole-after.txt')
   run(['dotnet',R/'tools/abi/AbiTests/bin/Release/net9.0/AbiTests.dll','plugin-graph','--game',game],stage/'plugin-graph.txt')
  except BaseException:
   guards.game_closed()
   if installed:target.rename(backup/'failed-candidate')
   run(['dotnet',abi,'--game',game,'--native','--quiet'],stage/'rollback-abi.txt');raise
  receipt={**plan,'schema':'border_rider_art_installed/1','installed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'backup':str(backup),'protected_files':len(before),'whole_abi':json.loads((stage/'whole-after.json').read_bytes())['Summary'],'game_started':False,'live_acceptance':'pending author','rollback':'Move only BepInEx/plugins/ByzantineBorderRiderActions back into this backup under the game install lock, game closed; then whole AbiCheck.'}
  (stage/'installed.json').write_text(json.dumps(receipt,indent=2)+'\n');shutil.copyfile(stage/'installed.json',backup/'receipt.json')
  install_lock.journal(str(game),dict(session=session,action='change',summary='Installed ByzantineBorderRiderActions0.1.0,29 base actions Bay/ChiRho; no other plugin/config changed',receipt=str(stage/'installed.json'),abicheck='PASS whole install --native; Broken0 Errors0'))
  print('INSTALLED Border Rider0.1.0; all other',len(before),'files preserved; whole AbiCheck PASS. Receipt:',stage/'installed.json')
 finally:install_lock.release(str(game),token)
if __name__=='__main__':main()
