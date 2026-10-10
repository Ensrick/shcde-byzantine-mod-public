"""Committed Hoplite-only transaction with closed-game guard, ABI and rollback."""
import argparse,datetime,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out'])
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def run(cmd,log):
 assert not log.exists(),log
 with log.open('wb') as f:r=subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 assert r.returncode==0,(log,r.returncode)
def inventory(root):return {p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()}
def game_inventory(game):return {p.relative_to(game).as_posix():sha(p) for f in ('BepInEx/plugins','BepInEx/config') for p in (game/f).rglob('*') if p.is_file()}
def owned(p):return p.startswith('BepInEx/plugins/ByzantinePreview/units/Hoplite/') or p in ('BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll','BepInEx/plugins/ByzantinePreview/info.json')
def transaction(game,package,backup,before,after,closed=lambda:None,fail=None):
 game=game.resolve();plugin=(game/'BepInEx/plugins/ByzantinePreview').resolve();unit=plugin/'units/Hoplite';assert plugin.is_relative_to(game) and unit.is_relative_to(plugin)
 assert inventory(unit)=={p.split('units/Hoplite/',1)[1]:h for p,h in before.items() if p.startswith('BepInEx/plugins/ByzantinePreview/units/Hoplite/')},'Hoplite asset baseline advanced'
 for name in ('ByzantinePreview.dll','info.json'):assert sha(plugin/name)==before['BepInEx/plugins/ByzantinePreview/'+name]
 backup.mkdir(parents=True,exist_ok=False);staging=backup/'staging/Hoplite';staging.parent.mkdir();shutil.copytree(package/'units/Hoplite',staging);assert inventory(staging)==inventory(package/'units/Hoplite')
 for name in ('ByzantinePreview.dll','info.json'):shutil.copy2(plugin/name,backup/name)
 swapped=False;unit_backed=False;changed=[]
 try:
  closed();os.replace(unit,backup/'Hoplite');unit_backed=True
  if fail=='removed':raise RuntimeError('Injected after old directory moved')
  closed();os.replace(staging,unit);swapped=True
  if fail=='unit':raise RuntimeError('Injected after new directory moved')
  for name in ('ByzantinePreview.dll','info.json'):
   closed();temp=backup/('new_'+name);shutil.copy2(package/name,temp);assert sha(temp)==sha(package/name);os.replace(temp,plugin/name);changed.append(name)
   if fail==name:raise RuntimeError('Injected runtime metadata failure')
  closed();after()
 except BaseException:
  closed()
  for name in reversed(changed):assert sha(plugin/name)==sha(package/name);shutil.copy2(backup/name,plugin/name)
  if swapped:assert inventory(unit)==inventory(package/'units/Hoplite');os.replace(unit,backup/'failed_Hoplite')
  if unit_backed:os.replace(backup/'Hoplite',unit)
  assert all(sha(plugin/n)==before['BepInEx/plugins/ByzantinePreview/'+n] for n in ('ByzantinePreview.dll','info.json'))
  assert inventory(unit)=={p.split('units/Hoplite/',1)[1]:h for p,h in before.items() if p.startswith('BepInEx/plugins/ByzantinePreview/units/Hoplite/')}
  raise
def tests():
 for failure in ('removed','unit','ByzantinePreview.dll','info.json','abi',None):
  with tempfile.TemporaryDirectory(prefix='hoplite-r50-install-') as d:
   root=Path(d);game=root/'game';plugin=game/'BepInEx/plugins/ByzantinePreview';unit=plugin/'units/Hoplite';unit.mkdir(parents=True);(unit/'old.png').write_bytes(b'old atlas')
   for name in ('ByzantinePreview.dll','info.json'):(plugin/name).write_bytes(('old '+name).encode())
   other=plugin/'units/Vanguard';other.mkdir();(other/'unchanged').write_bytes(b'foreign');cfg=game/'BepInEx/config/test.cfg';cfg.parent.mkdir(parents=True);cfg.write_bytes(b'config')
   package=root/'package';(package/'units/Hoplite').mkdir(parents=True);(package/'units/Hoplite/new.png').write_bytes(b'new atlas')
   for name in ('ByzantinePreview.dll','info.json'):(package/name).write_bytes(('new '+name).encode())
   before=game_inventory(game)
   def after():
    if failure=='abi':raise RuntimeError('Injected post-ABI failure')
   try:transaction(game,package,root/'backup',before,after,fail=failure)
   except RuntimeError:assert failure is not None
   now=game_inventory(game);assert {p:h for p,h in now.items() if not owned(p)}=={p:h for p,h in before.items() if not owned(p)}
   if failure is not None:assert now==before
   else:assert inventory(unit)==inventory(package/'units/Hoplite')
 print('TRANSACTION FIXTURES PASS: directory, DLL, metadata, post-ABI rollback and successful swap; foreign unit/config preserved')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--test',action='store_true');ap.add_argument('--prepare',action='store_true');a=ap.parse_args()
 if a.test:tests();return
 plan=read(OUT/'build_plan.json');game=Path(plan['game']);package=OUT/'package';base=read(OUT/'baseline.json');repo=Path(plan['repo'])
 if a.prepare:
  assert read(OUT/'decoded_checks.json')['frames']==14*(1270+240+256+480+128+96+2304+2304)
  shutil.copy2(plan['candidate'],package/'ByzantinePreview.dll')
  receipt={'schema':'hoplite_r50_candidate/1','source_commit':plan['source_commit'],'version':'0.1.9','dll_sha256':sha(package/'ByzantinePreview.dll'),'assets_sha256':sha(package/'units/Hoplite/assets.sha256'),'package_files':inventory(package),'baseline_owned':{p:h for p,h in base['installed_inventory'].items() if owned(p)},'game_acceptance':'pending author','scope':'Hoplite only; other units and sound policy preserved'}
  write(repo/'art/hoplite/game_ready_r50/candidate_receipt.json',receipt);print('INSTALL PLAN READY',len(receipt['package_files']),'files');return
 assert str(Path(__file__).resolve())==plan['installer'],'Use isolated committed installer'
 for p,digest in plan['tool_hashes'].items():assert sha(p)==digest,('Committed tool changed',p)
 receipt_path='art/hoplite/game_ready_r50/candidate_receipt.json';committed=read(repo/receipt_path);assert subprocess.check_output(['git','-C',repo,'show','HEAD:'+receipt_path])==(repo/receipt_path).read_bytes(),'Candidate receipt is uncommitted'
 assert committed['source_commit']==plan['source_commit'] and inventory(package)==committed['package_files']
 guard=load('r50_guard',plan['guard']);lock=load('r50_lock',plan['lock']);guard.game_closed();guard.no_other_installer();token=lock.acquire(game,'Sol Hoplite R50','Install approved dig/fill, shields and sleeves; Hoplite only',minutes=30);assert token,'Another writer holds install lock'
 stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');backup=game/'BepInEx/plugins_archive'/('hoplite-r50-'+stamp);result_path=OUT/'install_receipt.json';before=game_inventory(game)
 try:
  guard.game_closed();assert {p:h for p,h in before.items() if owned(p)}==committed['baseline_owned'],'Owned installed inputs advanced'
  log=game/'BepInEx/LogOutput.log'
  if log.exists():shutil.copy2(log,OUT/'log_before_install.txt')
  run(['pwsh','-NoProfile','-File',plan['dependency_checker'],'-GamePath',game,'-OutputPath',OUT/'dependencies_deploy.json'],OUT/'dependencies_deploy.log');latest=read(OUT/'dependencies_deploy.json');assert latest['passed'] and latest['members']==plan['stack']['members'],'Dependency stack advanced'
  run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',OUT/'abi_preinstall.json'],OUT/'abi_preinstall.log');assert read(OUT/'abi_preinstall.json')['NativeSha256'].lower()==plan['native_sha256']
  guard.game_closed()
  def after():
   plugin=game/'BepInEx/plugins/ByzantinePreview';assert inventory(plugin/'units/Hoplite')=={p.split('units/Hoplite/',1)[1]:h for p,h in committed['package_files'].items() if p.startswith('units/Hoplite/')}
   now=game_inventory(game);assert {p:h for p,h in now.items() if not owned(p)}=={p:h for p,h in before.items() if not owned(p)},'Protected plugin/config changed during transaction'
   run(['dotnet',plan['tool'],'scope',game,OUT/'baseline/ByzantinePreview.dll',plugin/'ByzantinePreview.dll',OUT/'installed_scope.json'],OUT/'installed_scope.log')
   run([plan['tests'],plugin/'ByzantinePreview.dll'],OUT/'installed_sequence.log')
   run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',OUT/'abi_installed.json'],OUT/'abi_installed.log')
  try:transaction(game,package,backup,before,after,guard.game_closed)
  except BaseException:
   restored={p:h for p,h in game_inventory(game).items() if owned(p)}=={p:h for p,h in before.items() if owned(p)}
   run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',OUT/'abi_rollback.json'],OUT/'abi_rollback.log');write(result_path,{'installed':False,'rolled_back':restored,'recovery_pending':not restored,'backup':str(backup)});lock.journal(game,{'session':'Sol Hoplite R50','action':'rollback' if restored else 'recovery-pending','receipt':str(result_path)});raise
  result={'schema':'hoplite_r50_install/1','installed':True,'at':datetime.datetime.now().astimezone().isoformat(),'version':'0.1.9','source_commit':plan['source_commit'],'candidate_receipt_commit':subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip(),'backup':str(backup),'files':committed['package_files'],'protected_files':sum(not owned(p) for p in before),'whole_abi':read(OUT/'abi_installed.json')['Summary'],'dense_dig_phases':60,'dig_fill_native_updates':60,'spawnable_shields':6,'plain_spawns':False,'ladder_scale':.9,'normal_scale':.99,'other_units_unchanged':True,'game_acceptance':'pending author','launched_game':False}
  write(result_path,result);lock.journal(game,{'session':'Sol Hoplite R50','action':'change','summary':'Preview0.1.9: Hoplite60-pose digging/reverse filling, six smooth shield designs, sleeve joins; other units and gameplay/sounds preserved','receipt':str(result_path),'abicheck':result['whole_abi']});print('INSTALLED HOPLITE R50',result['whole_abi'])
 finally:lock.release(game,token)
if __name__=='__main__':main()
