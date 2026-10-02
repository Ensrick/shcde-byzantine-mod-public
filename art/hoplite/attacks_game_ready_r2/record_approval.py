"""Commit only this task; preserve concurrent DESIGN.md changes via an isolated index."""
import os,subprocess
from pathlib import Path
ROOT=Path.cwd();HERE=Path(__file__).resolve().parent
owned=['art/hoplite/attacks_game_ready_r2','art/hoplite/APPROVALS.md','runtime/preview/src/HopliteAttackSequence.cs','runtime/preview/src/HopliteAppearanceArt.cs','runtime/preview/src/HoplitePlacement.cs','runtime/preview/src/SpriteSwap.cs','runtime/preview/checks/HopliteAttackChecks.cs','runtime/preview/checks/PreviewChecks.csproj','runtime/preview/checks/Program.cs']
def run(*args,env=None,data=None):
 p=subprocess.run(['git',*args],cwd=ROOT,env=env,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 if p.returncode:raise RuntimeError(p.stderr.decode('utf-8',errors='replace'))
 return p.stdout.decode('utf-8')
note=(HERE/'approval_note.md').read_text(encoding='utf-8');design=run('show','HEAD:DESIGN.md')
for path in (ROOT/'DESIGN.md',ROOT/'art/hoplite/APPROVALS.md'):
 text=path.read_text(encoding='utf-8')
 if '### Hoplite three attacks approved for native playback' not in text:path.write_text(text+'\n\n'+note,encoding='utf-8')
if '### Hoplite three attacks approved for native playback' not in design:design+='\n\n'+note
staged=run('diff','--cached','--name-only').splitlines()
assert not any(n in owned or n.startswith(owned[0]+'/') for n in staged),staged
env=os.environ.copy();env['GIT_INDEX_FILE']=str(HERE/'out/approval.index')
run('read-tree','HEAD',env=env);run('add','--',*owned,env=env)
blob=run('hash-object','-w','--stdin',data=design.encode('utf-8')).strip();run('update-index','--cacheinfo','100644',blob,'DESIGN.md',env=env)
print(run('commit','-m','Hoplite: approve three stabs and route smooth native-window playback',env=env))
run('reset','--',*owned,'DESIGN.md')
print('Foreign staging preserved:',len(staged))
