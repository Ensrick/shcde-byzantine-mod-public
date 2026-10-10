"""Build a local old-production startup reproducer with current composition checks.

No game files are changed. Old controller/world/plugin come from the preserved
pre-correction source commit. Current host/RedBird fixture boundaries are explicit.
"""
import subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[3]
W=R/'runtime/border-rider-actions/_work/incident_20261009_capture/hybrid_real_red'
old='9e6755eef1'
S=R/'runtime/mounted-hybrid'
(W/'src').mkdir(parents=True,exist_ok=True);(W/'checks').mkdir(exist_ok=True)
for p in (S/'src').glob('*.cs'):
    if p.name in ('HybridController.cs','NativeWorld.cs','Plugin.cs'):
        data=subprocess.check_output(['git','-C',str(R),'show',f'{old}:runtime/mounted-hybrid/src/{p.name}'])
    else:data=p.read_bytes()
    (W/'src'/p.name).write_bytes(data)
for p in (S/'checks').glob('*.cs'):(W/'checks'/p.name).write_bytes(p.read_bytes())
(W/'checks/Program.cs').write_text('''using System;
using System.IO;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using ByzantineMountedHybrid;
internal static class Program {
 static int Main(string[] args) {
  IntPtr m=NativeLibrary.Load(Path.Combine(args[0],"Stronghold Crusader Definitive Edition_Data","Plugins","x86_64","CrusaderDE.dll"));
  byte[] image=new byte[HybridController.ImageLength];Marshal.Copy(m,image,0,image.Length);
  using var existing=new ExistingQueryOwner(m);
  using var old=new HybridController(new ManualLogSource());
  try{old.Install(m,image);Console.WriteLine("UNEXPECTED: old production accepted the occupied query entry");return 2;}
  catch(InvalidOperationException ex){Console.Error.WriteLine("RED old production Install: "+ex.Message);return ex.Message.Contains("18E9A0")?1:3;}
 }
}
''')
proj=(S/'checks/HybridChecks.csproj').read_text()
proj=proj.replace('../../units/src/NativeGuard.cs',(R/'runtime/units/src/NativeGuard.cs').as_posix())
(W/'checks/HybridChecks.csproj').write_text(proj)
print(W/'checks/HybridChecks.csproj')
