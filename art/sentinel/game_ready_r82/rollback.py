"""Restore this case's exact prior files with the game closed and ABI checked."""
import argparse,datetime,json,os,shutil
from pathlib import Path
from install import read,sha,load,run,inventory,safe,write
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();plan=read(out/'install_plan.json');receipt=read(out/'install_receipt.json');game=Path(plan['game']);backup=Path(receipt['backup']);guard=load('r82_rollback_guard',plan['guard']);lock=load('r82_rollback_lock',plan['lock'])
assert receipt['installed'] and not receipt.get('rolled_back');guard.game_closed();guard.no_other_installer();token=lock.acquire(game,'Sol Sentinel R82 rollback','Restore exact pre-R82 files',minutes=30);assert token
try:
 owned={r['target'] for r in plan['rows']};before=inventory(game)
 for row in plan['rows']:
  assert sha(safe(game,row['target']))==row['sha256'],'Newer owner changed file; refuse rollback'
  if row['before'] is not None:assert sha(backup/row['target'])==row['before']
 archived=backup/('rolled_back_new_'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
 guard.game_closed()
 for row in plan['rows']:
  target=safe(game,row['target'])
  if row['before'] is None:
   dst=archived/row['target'];dst.parent.mkdir(parents=True,exist_ok=True);os.replace(target,dst)
  else:shutil.copy2(backup/row['target'],target)
 now=inventory(game);assert {k:v for k,v in before.items() if k not in owned}=={k:v for k,v in now.items() if k not in owned}
 for row in plan['rows']:assert (sha(safe(game,row['target'])) if safe(game,row['target']).exists() else None)==row['before']
 run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',out/'abi_manual_rollback.json'],out/'abi_manual_rollback.log')
 restored=read(backup/'BepInEx/plugins/ByzantineUnits/info.json')['Version'];write(out/'rollback_receipt.json',{'rolled_back':True,'restored_version':restored,'source_commit':plan['source_commit'],'whole_abi':read(out/'abi_manual_rollback.json')['Summary']});lock.journal(game,{'session':'Sol Sentinel R82','action':'rollback','summary':'Exact pre-R82 files restored; new pages archived; whole ABI pass','receipt':str(out/'rollback_receipt.json')});print('R82 rollback complete')
finally:lock.release(game,token)
