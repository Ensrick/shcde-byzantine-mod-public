"""Guarded committed Sentinel-only install; preserve all other live files."""
import argparse,datetime,hashlib,importlib.util,json,os,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;REPO=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def run(cmd,log):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,encoding='utf-8',errors='replace');Path(log).write_text(r.stdout+r.stderr,encoding='utf-8');assert r.returncode==0,(log,(r.stdout+r.stderr)[-2000:])
def inventory(game):return {p.relative_to(game).as_posix():sha(p) for folder in ('BepInEx/plugins','BepInEx/config') for p in (game/folder).rglob('*') if p.is_file()}
def safe(game,relative):
 p=(game/relative).resolve();assert p.is_relative_to(game.resolve()) and relative.startswith('BepInEx/plugins/ByzantineUnits/'),'Target outside Sentinel plugin';return p
def transaction(game,rows,backup,after,fail_at=None):
 """File mutation boundary; caller supplies the production post-install gate."""
 for row in rows:
  target=safe(game,row['target']);expected=row['before'];assert (sha(target) if target.exists() else None)==expected,('Baseline advanced',row['target']);assert sha(row['source'])==row['sha256']
 backup.mkdir(parents=True,exist_ok=False)
 for row in rows:
  if row['before'] is not None:
   dst=backup/row['target'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(safe(game,row['target']),dst);assert sha(dst)==row['before']
 changed=[];staged_files=[]
 try:
  for i,row in enumerate(rows):
   target=safe(game,row['target']);target.parent.mkdir(parents=True,exist_ok=True);staged=target.with_name(target.name+'.r80-staging');assert not staged.exists()
   staged_files.append(staged);shutil.copy2(row['source'],staged)
   if fail_at=='stage'+str(i):raise RuntimeError('Injected partial staging failure')
   assert sha(staged)==row['sha256'];os.replace(staged,target);changed.append(row)
   if fail_at==i:raise RuntimeError('Injected copy failure')
  after()
 except BaseException:
  for staged in staged_files:
   if staged.exists():
    dst=backup/'failed_staging'/staged.relative_to(game);dst.parent.mkdir(parents=True,exist_ok=True);os.replace(staged,dst)
  for row in reversed(changed):
   target=safe(game,row['target']);assert sha(target)==row['sha256'],'Foreign change during transaction'
   if row['before'] is None:
    dst=backup/'failed_new'/row['target'];dst.parent.mkdir(parents=True,exist_ok=True);os.replace(target,dst)
   else:shutil.copy2(backup/row['target'],target)
  for row in rows:assert (sha(safe(game,row['target'])) if safe(game,row['target']).exists() else None)==row['before']
  raise
def tests():
 # Synthetic file/process/ABI boundaries. Actual installer calls game guards,
 # official network checks and whole-install ABI separately.
 for failure in (0,1,2,'stage0','stage1','stage2','abi',None):
  with tempfile.TemporaryDirectory(prefix='sentinel-r80-') as d:
   root=Path(d);game=root/'game';own=game/'BepInEx/plugins/ByzantineUnits';own.mkdir(parents=True);(own/'old').write_bytes(b'old');other=game/'BepInEx/config/other.cfg';other.parent.mkdir(parents=True);other.write_bytes(b'protected')
   rows=[]
   for name in ('old','new1','new2'):
    source=root/name;source.write_bytes(('candidate '+name).encode());rows.append({'target':'BepInEx/plugins/ByzantineUnits/'+name,'source':str(source),'sha256':sha(source),'before':sha(own/name) if (own/name).exists() else None})
   def after():
    if failure=='abi':raise RuntimeError('Injected ABI failure')
   try:transaction(game,rows,root/'backup',after,failure if isinstance(failure,int) or isinstance(failure,str) and failure.startswith('stage') else None)
   except RuntimeError:assert failure is not None
   assert other.read_bytes()==b'protected'
   assert not list(game.rglob('*.r80-staging'))
   for row in rows:assert (sha(safe(game,row['target'])) if safe(game,row['target']).exists() else None)==(row['sha256'] if failure is None else row['before'])
 print('INSTALLER FIXTURES PASS: copy and staging failures0/1/2, post-ABI failure, success; old files restored/new files archived/no partial staging/protected config unchanged')
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--test',action='store_true');p.add_argument('--prepare',action='store_true');a=p.parse_args()
 if a.test:tests();return
 out=a.out.resolve();plan=read(out/'build_plan.json');game=Path(plan['game']);base=read(out/'baseline/baseline.json');atlas=out/'atlas/Sentinel/body_archer';relative='BepInEx/plugins/ByzantineUnits';oldatlas=read(out/'baseline/manifest.json');manifest=read(atlas/'manifest.json')
 assert sha(atlas/'manifest.json')==read(out/'pack_audit.json')['manifest_sha256']
 assert manifest['frames']==66416 and manifest['sentinelR80']['phases']==64
 for page in manifest['pages']:
  assert sha(atlas/page['name'])==page['sha256'].lower() and sha(atlas/page['mask'])==page['maskSha256'].lower()
 if a.prepare:
  info=read(out/'baseline/info.json');info['Version']='0.1.60.3';write(out/'info.json',info)
  rows=[]
  def row(source,target,before):rows.append({'source':str(source),'target':target,'before':before,'sha256':sha(source)})
  row(Path(plan['candidate']),relative+'/ByzantineUnits.dll',base['dll_sha256']);row(out/'info.json',relative+'/info.json',sha(out/'baseline/info.json'))
  for name in ('frames.tsv','manifest.json'):row(atlas/name,relative+'/units/Sentinel/body_archer/'+name,sha(out/'baseline'/name))
  for name in ('coverage.json','sentinel_r80.json'):
   target=relative+'/units/Sentinel/body_archer/'+name;row(atlas/name,target,base['installed_inventory'].get(target))
  for page in manifest['pages'][len(oldatlas['pages']):]:
   for name in (page['name'],page['mask']):row(atlas/name,relative+'/units/Sentinel/body_archer/'+name,None)
  plan['rows']=rows;plan['atlas_sha256']=sha(atlas/'manifest.json');write(out/'install_plan.json',plan);print('R80 INSTALL PLAN',len(rows),'files');return
 plan=read(out/'install_plan.json');assert plan['installer']==str(Path(__file__).resolve()),'Execute committed exported installer'
 for file,digest in plan['tool_hashes'].items():assert sha(file)==digest,'Committed tool changed'
 # Receipt bytes and all deployable asset hashes must themselves be in HEAD.
 repo=Path(plan['repo']);committed=read(repo/'art/sentinel/game_ready_r80/candidate_receipt.json');assert committed['source_commit']==plan['source_commit'];assert committed['dll_sha256']==plan['candidate_dll_sha256'] and committed['atlas_sha256']==plan['atlas_sha256'];assert committed['files']==[{k:r[k] for k in ('target','before','sha256')} for r in plan['rows']]
 head=subprocess.check_output(['git','-C',repo,'show','HEAD:art/sentinel/game_ready_r80/candidate_receipt.json']);assert head== (repo/'art/sentinel/game_ready_r80/candidate_receipt.json').read_bytes(),'Uncommitted delivery receipt'
 guard=load('r80_guard',plan['guard']);lock=load('r80_lock',plan['lock']);guard.game_closed();guard.no_other_installer()
 token=lock.acquire(game,'Sol Sentinel R80','Install approved dig/fill only, Units0.1.60.3',minutes=30);assert token,'Another writer holds install lock'
 stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S');backup=game/'BepInEx/plugins_archive'/('sentinel-dig-r80-'+stamp);receipt=out/'install_receipt.json';before=inventory(game);owned={r['target'] for r in plan['rows']}
 try:
  guard.game_closed();run(['pwsh','-NoProfile','-File',plan['dependency_checker'],'-GamePath',game,'-OutputPath',out/'dependencies_deploy.json'],out/'dependencies_deploy.log')
  latest=read(out/'dependencies_deploy.json');assert latest['passed'] and latest['members']==plan['stack']['members'],'Dependency stack advanced after build'
  run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',out/'abi_preinstall.json'],out/'abi_preinstall.log')
  assert read(out/'abi_preinstall.json')['NativeSha256']==plan['native_sha256'],'Game native build advanced after candidate checks'
  for page in oldatlas['pages']:
   assert sha(game/relative/'units/Sentinel/body_archer'/page['name'])==page['sha256'].lower() and sha(game/relative/'units/Sentinel/body_archer'/page['mask'])==page['maskSha256'].lower(),'Old atlas pixels advanced'
  guard.game_closed()
  def after():
   for row in plan['rows']:assert sha(safe(game,row['target']))==row['sha256']
   now=inventory(game);assert {k:v for k,v in before.items() if k not in owned}=={k:v for k,v in now.items() if k not in owned},'Protected files changed'
   run(['dotnet',plan['tool'],'scope',game,out/'baseline/ByzantineUnits.dll',game/relative/'ByzantineUnits.dll',out/'installed_scope.json',plan['helper']],out/'installed_scope.log')
   run(['dotnet',plan['tool'],'sequence',game,game/relative/'ByzantineUnits.dll',out/'installed_sequence.json'],out/'installed_sequence.log')
   run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',out/'abi_installed.json'],out/'abi_installed.log')
  try:transaction(game,plan['rows'],backup,after)
  except BaseException:
   run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',out/'abi_rollback.json'],out/'abi_rollback.log');write(receipt,{'installed':False,'rolled_back':True,'backup':str(backup),'source_commit':plan['source_commit']});lock.journal(game,{'session':'Sol Sentinel R80','action':'rollback','summary':'R80 failed and exact old files restored/new files archived; whole ABI pass','receipt':str(receipt)});raise
  record={'schema':'sentinel_r80_install/1','installed':True,'at':datetime.datetime.now().astimezone().isoformat(),'version':'0.1.60.3','source_commit':plan['source_commit'],'candidate_receipt_commit':subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip(),'backup':str(backup),'files':[{k:r[k] for k in ('target','before','sha256')} for r in plan['rows']],'protected_files':len(before)-len([k for k in owned if k in before]),'whole_abi':read(out/'abi_installed.json')['Summary'],'dig_frames':3584,'game_acceptance':'pending author','launched_game':False}
  write(receipt,record);lock.journal(game,{'session':'Sol Sentinel R80','action':'change','summary':'Units0.1.60.3 installed: Sentinel64-pose native dig/reverse fill, seven patterns/eight facings; existing gameplay/atlas/sounds unchanged','receipt':str(receipt),'abicheck':record['whole_abi']});print('R80 INSTALLED',json.dumps(record['whole_abi']))
 finally:lock.release(game,token)
if __name__=='__main__':main()
