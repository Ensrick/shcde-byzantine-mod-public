"""Rebase only deployment metadata; retain the reviewed export and atlas hashes.

Read-only against the game. The committed installer checks this captured baseline
again under the install lock before making any changes.
"""
import argparse,datetime,subprocess
from pathlib import Path
from install import read,write,sha,run

p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--commit',required=True);a=p.parse_args()
out=a.out.resolve();repo=a.repo.resolve();original=read(repo/'art/sentinel/game_ready_r82/candidate_receipt.json');plan=read(out/'install_plan.json');game=Path(plan['game']);plugin=game/'BepInEx/plugins/ByzantineUnits'
assert sha(out/'atlas/Sentinel/body_archer/manifest.json')==original['atlas_sha256']
for row in original['files']:
 if not row['target'].endswith('/info.json'):
  target=game/row['target'];assert (sha(target) if target.exists() else None)==row['before'],('Sentinel baseline changed',row['target'])
base=read(out/'baseline/baseline.json');info=read(plugin/'info.json');previous=info['Version'];version=previous+'.1'
base.update(dll_sha256=sha(plugin/'ByzantineUnits.dll'),runtime_dll_version=previous,installed_package_version=previous)
stage=out/('deployment_'+version);stage.mkdir(exist_ok=False);write(stage/'baseline.json',base)
info['Version']=version;write(stage/'info.json',info)
source=out/('source_'+a.commit[:12]);folder=source/'art/sentinel/game_ready_r82';folder.mkdir(parents=True,exist_ok=False)
for name in ('install.py','rollback.py','rebase.py'):
 (folder/name).write_bytes(subprocess.check_output(['git','-C',repo,'show',a.commit+':art/sentinel/game_ready_r82/'+name]))
plan['tool_hashes'].pop(plan['installer'],None);plan.update(source_commit=a.commit,export_source_commit=original['source_commit'],version=version,baseline=(stage/'baseline.json').relative_to(out).as_posix(),candidate_receipt='art/sentinel/game_ready_r82/rebased_candidate_receipt.json',installer=str(folder/'install.py'))
plan['tool_hashes'][str(folder/'install.py')]=sha(folder/'install.py')
for row in plan['rows']:
 if row['target'].endswith('/info.json'):
  row.update(source=str(stage/'info.json'),before=sha(plugin/'info.json'),sha256=sha(stage/'info.json'))
write(out/'install_plan.json',plan)
run(['dotnet',plan['tool'],'sequence',game,plugin/'ByzantineUnits.dll',stage/'sequence.json'],stage/'sequence.log')
run(['dotnet',plan['tool'],'pipeline',game,plugin/'ByzantineUnits.dll',stage/'pipeline.json'],stage/'pipeline.log')
run(['dotnet',plan['abi'],'--game',game,'--native','--quiet','--json',stage/'abi.json'],stage/'abi.log')
evidence={'state':'RENDERED, INSTALL_PENDING','captured_at':datetime.datetime.now().astimezone().isoformat(),'reason':'Shared Vanguard installation advanced the runtime and package while Sentinel export waited for CDT. Preserve the new runtime; only rebase metadata and exact predecessor guards.','previous_package_version':previous,'art_package_version':version,'runtime_dll_sha256':base['dll_sha256'],'export_source_commit':original['source_commit'],'deployment_source_commit':a.commit,'reviewed_atlas_unchanged':True,'sentinel_predecessors_unchanged':True,'sequence':read(stage/'sequence.json'),'pipeline':read(stage/'pipeline.json'),'whole_abi':read(stage/'abi.json')['Summary'],'game_acceptance':'pending author','reviewer':'Sol (ChatGPT Codex), primary-agent self-audit'}
write(out/'deployment_rebase.json',evidence);write(repo/'art/sentinel/game_ready_r82/deployment_rebase.json',evidence)
candidate=dict(original);candidate.update(source_commit=a.commit,export_source_commit=original['source_commit'],version=version,runtime_dll_sha256=base['dll_sha256'],files=[{k:r[k] for k in ('target','before','sha256')} for r in plan['rows']],evidence={**original['evidence'],'deployment_rebase.json':sha(out/'deployment_rebase.json')})
write(repo/plan['candidate_receipt'],candidate)
run(['python',folder/'install.py','--test'],stage/'installer_fixtures.log')
print('R82 REBASED:',previous,'->',version,'runtime preserved',base['dll_sha256'])
