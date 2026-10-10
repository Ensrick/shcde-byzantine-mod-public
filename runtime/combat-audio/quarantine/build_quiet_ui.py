"""Committed, scoped correction: preserve native slide animation without UI SFX."""
import argparse,io,json,shutil,subprocess,tarfile
from pathlib import Path
import transaction as t

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--game',required=True);ap.add_argument('--source-ref',required=True);ap.add_argument('--baseline',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
 repo=Path.cwd().resolve();game=Path(a.game).resolve();t.require_tools(repo)
 ref=t.run(['git','rev-parse',a.source_ref]).stdout.strip();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=False);src=out/'src';src.mkdir()
 content=subprocess.check_output(['git','archive','--format=tar',ref,'--',str(t.REL)])
 with tarfile.open(fileobj=io.BytesIO(content)) as archive:
  for m in archive.getmembers():t.within(src,m.name)
  archive.extractall(src,filter='data')
 q=src/t.REL;original=Path(a.baseline).resolve();before=out/'before';before.mkdir();bundle=out/'bundle';bundle.mkdir()
 t.run(['dotnet','build',q/'QuarantineTool.csproj','-c','Release','-nologo','-v','q'],out/'tool-build.log')
 t.run(['dotnet','build',q/'quiet-ui/QuietUI.csproj','-c','Release','-nologo','-v','q','-p:GameDir='+str(game)],out/'helper-build.log')
 t.run(['dotnet','run','--project',q/'quiet-ui/QuietUIChecks.csproj','-c','Release'],out/'quiet-ui-tests.log')
 tool=q/'bin/Release/net9.0/QuarantineTool.dll';helper=q/'quiet-ui/bin/Release/net481/QuietUI.dll'
 predecessor=json.loads((repo/'runtime/combat-audio/SOUND_QUARANTINE_INSTALL_2026-10-09.json').read_text())
 rows=[];scopes=[]
 for target,name in t.UPGRADES.items():
  old=original/target;captured=before/Path(target).name;shutil.copy2(old,captured)
  live=game/target;expected=predecessor['files'][target]['after']
  if t.sha(live)!=expected:raise RuntimeError('Installed quarantine changed; replan.')
  candidate=bundle/Path(target).name;recipe=q/(name+'-quiet-recipe.json')
  cmd=['dotnet',tool,'patch',game,captured,candidate,recipe,out/(name+'-scope.json'),helper]
  t.run(cmd,out/(name+'-patch.log'));cmd[2]='test';cmd[7]=out/(name+'-mutation.json');t.run(cmd,out/(name+'-mutation.log'))
  scopes.append(json.loads((out/(name+'-scope.json')).read_text()))
  rows.append({'source':candidate.name,'target':target,'sha256':t.sha(candidate),'replaces':expected,'version':json.loads(recipe.read_text())['AfterVersion'],'sourceCommit':ref})
 for rel in t.ARCHIVES:
  if (game/rel).exists():raise RuntimeError('Withdrawn SFX pack restored; stop.')
 raw=(game/t.CONFIG).read_bytes()
 for setting in (b'BowCustomRotation = false',b'SwordImpactCustomPercent = 0',b'NonfatalMeleeHurtPercent = 10'):
  if setting not in raw:raise RuntimeError('Hurt-only config changed.')
 t.write(bundle/'new-files.json',rows)
 currency=t.currency(repo,game,out/'currency.json');abi=t.abi(repo,game,out/'abi-candidate.log',bundle)
 t.write(out/'build.json',{'schema':'byzantine_quiet_ui_build/1','sourceCommit':ref,'files':rows,'scope':scopes,'dependencyCurrency':currency,'candidateABI':abi,
  'nativeUIManagedSHA256':t.sha(game/'Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll'),
  'helperSHA256':t.sha(helper),'allOtherSoundQuarantineRetained':True,'quietTransitionCases':32,'boundaries':'Fake Noesis output for actual-source tests; actual game metadata binding, not a live HUD test.'})
 print('BUILT quiet native animation correction;',abi)
if __name__=='__main__':main()
