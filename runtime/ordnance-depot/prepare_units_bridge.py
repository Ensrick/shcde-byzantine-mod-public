"""Isolated compile-only integration. Never edit another owner's Units files or the live game.

Require an explicit frozen source snapshot. The Fire repair is a separate opt-in;
hash it as an input, rather than silently assuming the working checkout is the installed .60.
"""
import argparse,hashlib,json,shutil,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--game',type=Path,required=True);p.add_argument('--with-fire-repair',action='store_true');a=p.parse_args()
base=a.baseline.resolve();out=a.out.resolve();assert not out.exists(),'Use fresh output; failed candidates must stay intact'
out.mkdir(parents=True);u=out/'runtime/units';sources={}
for folder in ['runtime/units/src','runtime/shared']:
    shutil.copytree(base/folder,out/folder)
shutil.copy2(base/'runtime/units/ByzantineUnits.csproj',u/'ByzantineUnits.csproj')
for item in ET.parse(u/'ByzantineUnits.csproj').findall('.//Compile')+ET.parse(u/'ByzantineUnits.csproj').findall('.//EmbeddedResource'):
    value=item.attrib.get('Include','').replace('\\','/')
    if '*' in value:continue
    original=(base/'runtime/units'/value).resolve();target=(u/value).resolve()
    assert original.is_relative_to(base) and target.is_relative_to(out)
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,target)
if a.with_fire_repair:
    for name in ['FireSiphonerRange.cs','FireSiphonerPlanner.cs']:
        source=R/'runtime/units/src'/name;shutil.copy2(source,u/'src'/name);sources[str(source.relative_to(R))]=sha(source)
shutil.copy2(H/'ByzantineSupplyApi.cs',u/'src/ByzantineSupplyApi.cs')
def change(path,old,new):
    s=path.read_text(encoding='utf-8-sig');assert s.count(old)==1,(path,old[:100],s.count(old));path.write_text(s.replace(old,new))
combat=u/'src/FireSiphonerCombat.cs'
change(combat,'                if (bursts.Count >= 64 && !bursts.ContainsKey(args.SourceUnitId)) return;',
'''                if (!ByzantineSupplyApi.MayFire(args.SourceUnitId, (uint)global))
                { args.SkipOriginalFunction = true; args.ReturnValue = 0; return; }
                if (bursts.Count >= 64 && !bursts.ContainsKey(args.SourceUnitId)) return;''')
change(combat,'                if (!flames.CaptureRelease(args.SourceUnitId, global, tick)) return;',
'''                if (!ByzantineSupplyApi.SpendFire(args.SourceUnitId, (uint)global))
                { args.SkipOriginalFunction = true; args.ReturnValue = 0; return; }
                if (!flames.CaptureRelease(args.SourceUnitId, global, tick))
                {
                    ByzantineSupplyApi.RefundRejectedFire(args.SourceUnitId, (uint)global);
                    if (ByzantineSupplyApi.HasProvider) { args.SkipOriginalFunction = true; args.ReturnValue = 0; }
                    return;
                }''')
change(combat,'            log.LogInfo("Fire Siphoner combat ready:',
              '            ByzantineSupplyApi.SetFireBackendReady(true);\n            log.LogInfo("Fire Siphoner combat ready:')
text=combat.read_text();at=text.index('public void Dispose()');pos=text.index('disposed = true;',at)+len('disposed = true;')
combat.write_text(text[:pos]+' ByzantineSupplyApi.SetFireBackendReady(false);'+text[pos:])
rangefile=u/'src/FireSiphonerRange.cs'
for signature in ['private int Acquire(IntPtr manager, int source)','private int InRange(IntPtr manager, int source, int target)']:
    s=rangefile.read_text();at=s.index(signature);pos=s.index('            try\n            {',at)+len('            try\n            {')
    gate='''
                if (manager == this.manager && ExactSource(source) &&
                    GameUnitManagerAPI.Instance.TryGetUnitById(source, out GameUnit* supplied) && supplied != null &&
                    !ByzantineSupplyApi.MayFire(source, supplied->r_GlobalId)) return 0;'''
    rangefile.write_text(s[:pos]+gate+s[pos:])
log=out/'compile.log'
with log.open('w') as f:r=subprocess.run(['dotnet','build',str(u/'ByzantineUnits.csproj'),'-c','Release','--nologo','--no-incremental',f'-p:GameDir={a.game}'],cwd=R,stdout=f,stderr=subprocess.STDOUT)
if r.returncode:raise RuntimeError(log.read_text()[-6000:])
live=a.game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
report=dict(state='COMPILE-ONLY INTEGRATION, NOT INSTALLED OR RELEASE-READY',baseline_dll=sha(live),
            baseline_snapshot=str(base),optional_fire_repair=a.with_fire_repair,repair_inputs=sources,
            owned_deltas=['ByzantineSupplyApi.cs','FireSiphonerCombat.OnRelease/.ctor/Dispose','FireSiphonerRange.Acquire/InRange'],
            candidate_dll=str(u/'bin/Release/net481/ByzantineUnits.dll'),candidate_sha256=sha(u/'bin/Release/net481/ByzantineUnits.dll'),
            pending=['assembled production lifecycle/coexistence','whole adapter native harness','whole-unit kit/paint export','author game QA'],
            note='Maintains baseline version: must not be deployed as a release. Fire backend repair remains its owner\'s separate prerequisite.')
(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(report['state'])
