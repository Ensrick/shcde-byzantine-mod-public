"""Apply only the committed Sentinel cosmetic delta to actual installed sources."""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--old-version',required=True);ap.add_argument('--version',required=True);a=ap.parse_args()
    assert not a.out.exists(),'Use a fresh isolated build'
    shutil.copytree(a.baseline,a.out,ignore=shutil.ignore_patterns('bin','obj'))
    src=a.out/'runtime/units/src';p=src/'UnitSprites.cs';text=p.read_text(encoding='utf-8')
    needle='''                artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, artSlot, art.HasFrameAt);'''
    text=once(text,needle,needle+'''
                artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, route.SentinelAimBand(binding.UnitId, global),
                    route.HasSentinelRangedTarget(binding.UnitId, global), artSlot, art.HasFrameAt);''')
    needle='''                        artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, artSlot, art.HasFrameAt);'''
    text=once(text,needle,'''                    {
'''+needle+'''
                        if (cheer) binding.SentinelRanged = default;
                        else artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, route.SentinelAimBand(binding.UnitId, global),
                            route.HasSentinelRangedTarget(binding.UnitId, global), artSlot, art.HasFrameAt);
                    }''')
    text=once(text,'internal SentinelMeleeAnimation.State SentinelMelee;','internal SentinelMeleeAnimation.State SentinelMelee;\n            internal SentinelRangedAnimation.State SentinelRanged;')
    p.write_text(text,encoding='utf-8')
    p=src/'SentinelSlots.cs';p.write_text(once(p.read_text(),'MaxSlot = SentinelMeleeAnimation.MaxSlot','MaxSlot = SentinelRangedAnimation.MaxSlot'),encoding='utf-8')
    p=src/'UnitPlacement.cs';text=p.read_text();needle='        internal unsafe int SentinelAimBand(int unitId, int global)'
    method='''        internal unsafe bool HasSentinelRangedTarget(int unitId, int global)
        {
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:sentinel" ||
                    (int)unit->r_UnitChimp != variant.Chimp) return false;
                int targetId = unit->r_RangedAttackTargetUnitId;
                return targetId > 0 && GameUnitManagerAPI.Instance.TryGetUnitById(targetId, out GameUnit* target) &&
                    target != null && target->r_AliveState == AliveState.IsAlive;
            }
        }

'''
    text=once(text,needle,method+needle);p.write_text(text,encoding='utf-8')
    shutil.copy2(HERE/'SentinelRangedAnimation.cs',src/'SentinelRangedAnimation.cs')
    # Approved R72 private melee source, not any concurrent shared working edit.
    import subprocess
    data=subprocess.check_output(['git','show','7d0896b257dcb2732712cdcff0e264d9aff8aa68:runtime/units/src/SentinelMeleeAnimation.cs'],cwd=REPO)
    (src/'SentinelMeleeAnimation.cs').write_bytes(data)
    units=a.out/'runtime/units'
    for rel in ('src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json'):
        p=units/rel;text=p.read_text();assert a.old_version in text; p.write_text(text.replace(a.old_version,a.version),encoding='utf-8')
    # Existing complete production checks remain verbatim; add the dependent
    # selector source so their real SentinelSlots MaxSlot dependency compiles.
    p=units/'checks/UnitsChecks.csproj';text=p.read_text();needle='    <Compile Include="..\\src\\SentinelSlots.cs" Link="SentinelSlots.cs" />'
    p.write_text(once(text,needle,needle+'\n    <Compile Include="..\\src\\SentinelRangedAnimation.cs" Link="SentinelRangedAnimation.cs" />'),encoding='utf-8')
    protected=[]
    changed={'UnitSprites.cs','UnitPlacement.cs','SentinelSlots.cs','SentinelMeleeAnimation.cs','UnitsPlugin.cs'}
    for p in (a.baseline/'runtime/units/src').glob('*.cs'):
        if p.name not in changed:assert sha(p)==sha(src/p.name),p.name;protected.append(p.name)
    (a.out/'Directory.Build.props').write_text('<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>')
    (a.out.parent/'integration_receipt.json').write_text(json.dumps({'baseline':str(a.baseline),'version':a.version,'changed_existing_files':sorted(changed),'protected_source_files':protected,'new_native_writes':False,'live_acceptance':'pending author'},indent=2)+'\n')
    print('Prepared actual-baseline scoped candidate',a.version)
if __name__=='__main__':main()
