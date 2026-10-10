"""Apply the new queued-callback check to unchanged old committed production."""
import subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parents[3]
W=R/'runtime/border-rider-actions/_work/incident_20261009_capture/lifetime_red_75c11513'
commit='75c11513fff605e6e5c3dd9aded6806cf379a16e'
paths=subprocess.check_output(['git','-C',str(R),'ls-tree','-r','--name-only',commit,
    'runtime/mounted-hybrid','runtime/units/src/NativeGuard.cs'],text=True).splitlines()
for name in paths:
    target=W/name;target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(subprocess.check_output(['git','-C',str(R),'show',commit+':'+name]))
checks=W/'runtime/mounted-hybrid/checks'
(checks/'LateCallbackChecks.cs').write_bytes((R/'runtime/mounted-hybrid/checks/LateCallbackChecks.cs').read_bytes())
program=(checks/'Program.cs').read_text();assert program.count('  c.Dispose();')==1
(checks/'Program.cs').write_text(program.replace('  c.Dispose();','  LateCallbackChecks.Run(c,module,(IntPtr)stock,stockInitial,priorQueryOwner,Need,()=>shots);'))
project=(checks/'HybridChecks.csproj').read_text()
(checks/'HybridChecks.csproj').write_text(project.replace('<Compile Include="ExistingQueryOwner.cs"/>','<Compile Include="ExistingQueryOwner.cs"/><Compile Include="LateCallbackChecks.cs"/>'))
game='C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'
run=subprocess.run(['dotnet','run','--project',str(checks/'HybridChecks.csproj'),'-c','Release',
    '-p:GameDir='+game,'--',game,'--coexistence'],capture_output=True,text=True,cwd=R)
log=run.stdout+run.stderr
(W/'red.log').write_text(log)
assert run.returncode==1 and 'FAIL queued callback survives teardown' in log,(run.returncode,log[-2000:])
sanitized=log.replace(str(R),'<repo>').replace(str(R).replace('\\','/'),'<repo>')
(R/'runtime/mounted-hybrid/review_20261009/queued-callback-RED.txt').write_text(sanitized)
print('RED reproduced on unchanged committed production75c11513: queued callback faults after Dispose; native forwarding lost')
