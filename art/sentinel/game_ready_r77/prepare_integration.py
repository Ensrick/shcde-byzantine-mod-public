"""Apply only the committed Sentinel cosmetic delta to actual installed sources."""
import argparse,hashlib,json,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def once(text,old,new):
    assert text.count(old)==1,(old,text.count(old));return text.replace(old,new)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--old-version',required=True);ap.add_argument('--version',required=True);ap.add_argument('--repo',type=Path,default=REPO);a=ap.parse_args()
    assert not a.out.exists(),'Use a fresh isolated build'
    shutil.copytree(a.baseline,a.out,ignore=shutil.ignore_patterns('bin','obj'))
    src=a.out/'runtime/units/src';p=src/'UnitSprites.cs';text=p.read_text(encoding='utf-8')
    needle='''                artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, artSlot, art.HasFrameAt);'''
    text=once(text,needle,needle+'''
                artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                    Interlocked.Read(ref simulationTick), global, owner, binding.Image - 1,
                    facing, sentinelAimBand, sentinelHasTarget, artSlot, art.HasFrameAt);''')
    needle='''                artSlot = SentinelSlots.ArtSlot(binding.Image - 1, artSlot, owner,
                    route.SentinelAimBand(binding.UnitId, global), global, false, art.HasFrameAt);'''
    text=once(text,needle,'''                int sentinelAimBand = route.SentinelAimBand(binding.UnitId, global, out bool sentinelHasTarget);
                artSlot = SentinelSlots.ArtSlot(binding.Image - 1, artSlot, owner,
                    sentinelAimBand, global, false, art.HasFrameAt);''')
    needle='''                        artSlot = SentinelMeleeAnimation.ArtSlot(ref binding.SentinelMelee,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, artSlot, art.HasFrameAt);'''
    text=once(text,needle,'''                    {
'''+needle+'''
                        if (cheer) binding.SentinelRanged = default;
                        else artSlot = SentinelRangedAnimation.ArtSlot(ref binding.SentinelRanged,
                            Interlocked.Read(ref simulationTick), global, aiState, slot,
                            facing, sentinelAimBand, sentinelHasTarget, artSlot, art.HasFrameAt);
                    }''')
    needle='''                    artSlot = SentinelSlots.ArtSlot(slot, artSlot, aiState,
                        ghost || binding == null ? 0 : route.SentinelAimBand(binding.UnitId, global),
                        global, ghost, art.HasFrameAt);'''
    text=once(text,needle,'''                    bool sentinelHasTarget = false;
                    int sentinelAimBand = ghost || binding == null ? 0 :
                        route.SentinelAimBand(binding.UnitId, global, out sentinelHasTarget);
                    artSlot = SentinelSlots.ArtSlot(slot, artSlot, aiState,
                        sentinelAimBand, global, ghost, art.HasFrameAt);''')
    text=once(text,'internal SentinelMeleeAnimation.State SentinelMelee;','internal SentinelMeleeAnimation.State SentinelMelee;\n            internal SentinelRangedAnimation.State SentinelRanged;')
    # The inherited general remap logger keys every distinct slot delta.
    # Dense frames would create thousands of first-use lines. Sentinel uses
    # seven fixed action keys only, after sprite/material assignment succeeds.
    needle='!idleClip && variant.Key != "byzantine:fire_siphoner" &&'
    text=once(text,needle,needle+' variant.Key != "byzantine:sentinel" &&')
    needle='''                if (loggedOnce.Add($"applied:{variant.Index}{(ghost ? ":ghost" : "")}"))'''
    diagnostic='''                if (!ghost && !cheer && binding != null && variant.Key == "byzantine:sentinel")
                {
                    string diagnosticKey = SentinelRangedAnimation.DiagnosticKey(artSlot, aiState, binding.SentinelRanged.Ready);
                    if (diagnosticKey != null && loggedOnce.Add(diagnosticKey))
                        log.LogInfo($"{diagnosticKey}: first managed frame assigned (native {slot}, art {artSlot}, direction {facing}); native cadence unchanged. Author game acceptance pending.");
                }
'''
    text=once(text,needle,diagnostic+needle)
    p.write_text(text,encoding='utf-8')
    p=src/'SentinelSlots.cs';p.write_text(once(p.read_text(),'MaxSlot = SentinelMeleeAnimation.MaxSlot','MaxSlot = SentinelRangedAnimation.MaxSlot'),encoding='utf-8')
    p=src/'UnitPlacement.cs';text=p.read_text();needle='        internal unsafe int SentinelAimBand(int unitId, int global)'
    start=text.index(needle);end=text.index('        /// <summary>Read only the exact Fire Siphoner',start)
    reader=text[start:end]
    reader=once(reader,needle,needle[:-1]+', out bool livingTarget)')
    reader=once(reader,'            lock (engineLock)','            livingTarget = false;\n            lock (engineLock)')
    reader=once(reader,'unit->r_GlobalId != (uint)global ||','unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||')
    reader=once(reader,'                    int difference =','                    livingTarget = true;\n                    int difference =')
    # Reuse the existing locked target read with an out flag. Adding a method
    # changed compiler-generated static/save callback names in earlier candidates;
    # this leaves all unrelated method identities and bodies byte-equivalent.
    text=text[:start]+reader+text[end:]
    # No Unity object access from the native unload callback. A managed atomic
    # epoch invalidates only Sentinel cosmetic state on its next paint, even
    # when a pooled renderer/global ID survives or is restored unchanged.
    needle='''                    Interlocked.Increment(ref revision);
                },
                () =>'''
    start=text.index('            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(UnitCatalog.SaveKey,')
    end=text.index('            saveRegistered = true;',start)
    session=text[start:end]
    session=once(session,needle,'''                    Interlocked.Increment(ref revision);
                    SentinelRangedAnimation.ResetSession();
                },
                () =>''')
    session=once(session,'                    armed = null;','                    armed = null;\n                    SentinelRangedAnimation.ResetSession();')
    text=text[:start]+session+text[end:]
    text=once(text,'        public void Dispose()\n        {\n            Disarm();','        public void Dispose()\n        {\n            Disarm();\n            SentinelRangedAnimation.ResetSession();')
    p.write_text(text,encoding='utf-8')
    shutil.copy2(HERE/'SentinelRangedAnimation.cs',src/'SentinelRangedAnimation.cs')
    # Approved R72 private melee source, not any concurrent shared working edit.
    import subprocess
    data=subprocess.check_output(['git','show','7d0896b257dcb2732712cdcff0e264d9aff8aa68:runtime/units/src/SentinelMeleeAnimation.cs'],cwd=a.repo)
    (src/'SentinelMeleeAnimation.cs').write_bytes(data)
    units=a.out/'runtime/units'
    for rel in ('src/UnitsPlugin.cs','ByzantineUnits.csproj','info.json'):
        p=units/rel;text=p.read_text();assert a.old_version in text; p.write_text(text.replace(a.old_version,a.version),encoding='utf-8')
    # Add the dependent selector source; adapt only the obsolete SDK metadata
    # assertions to the exact types and offsets proven by compiled_checks.
    p=units/'checks/UnitsChecks.csproj';text=p.read_text();needle='    <Compile Include="..\\src\\SentinelSlots.cs" Link="SentinelSlots.cs" />'
    p.write_text(once(text,needle,needle+'\n    <Compile Include="..\\src\\SentinelRangedAnimation.cs" Link="SentinelRangedAnimation.cs" />'),encoding='utf-8')
    p=units/'checks/Program.cs';text=p.read_text()
    text=once(text,'"r_ControllableForPlayerId", "N00000569", "r_AliveState"','"r_ControllableForPlayerId", "r_IsKilledByProjectile", "r_AliveState"')
    text=once(text,'.All(n => se.HasField(unitType, n, false)),\n            "SHCDESE: GameUnit fine position, owner bytes and alive state"',
        '.All(n => se.HasField(unitType, n, false)) &&\n            unitType.GetFields().Select(h => se.Reader.GetFieldDefinition(h)).Single(f => se.Reader.GetString(f.Name) == "r_ControllableForPlayerId").DecodeSignature(new SignatureNames(se), null) == "UInt16" &&\n            unitType.GetFields().Select(h => se.Reader.GetFieldDefinition(h)).Single(f => se.Reader.GetString(f.Name) == "r_IsKilledByProjectile").DecodeSignature(new SignatureNames(se), null) == "UInt16",\n            "SHCDESE: GameUnit fine position, exact UInt16 owner/projectile words and alive state"')
    text=once(text,'["r_ControllableForPlayerId"] = 0x92, ["N00000569"] = 0x93,','["r_ControllableForPlayerId"] = 0x92,')
    text=once(text,'["N0000019A"] = 0x29C,','["r_IsKilledByProjectile"] = 0x29C,')
    p.write_text(text,encoding='utf-8')
    p=units/'CHANGELOG.md';p.write_bytes(p.read_bytes()+b'\n'+(HERE/'CHANGELOG.md').read_bytes())
    # SE2.14 names the owner as the existing little-endian UInt16 at0x92
    # and splits the former UInt32 at0x29c into two UInt16 fields. These
    # sites only read the owner/low word. No offset or native write changes.
    import re
    compatibility={}
    for name in ('FireSiphonerCombat.cs','IconBearerAura.cs','UnitPlacement.cs','VanguardPitchScoop.cs'):
        p=src/name;text=p.read_text()
        owner=r'(\w+)(->|\.)r_ControllableForPlayerId \| \(\1\2N00000569 << 8\)'
        text,n=re.subn(owner,r'\1\2r_ControllableForPlayerId',text)
        low=text.count('N0000019A')
        # References and explanatory comments now use the named low word.
        text=text.replace('N0000019A','r_IsKilledByProjectile')
        assert 'N00000569' not in text,name
        compatibility[name]={'owner_reads':n,'low_word_references':low}
        p.write_text(text,encoding='utf-8')
    for name,reads in {
        'FireSiphonerRange.cs':('a->r_ControllableForPlayerId','b->r_ControllableForPlayerId'),
        'UnitPlacement.cs':('unit->r_ControllableForPlayerId != ownerPlayerId','(int)unit->r_ControllableForPlayerId')
    }.items():
        p=src/name;text=p.read_text()
        for old in reads:
            new=old.replace('r_ControllableForPlayerId','r_ControllableForPlayerId')
            if old.startswith('(int)'):new=old.replace('(int)','(byte)')
            elif ' != ' in old:new='(byte)'+old
            else:new='(byte)'+old
            text=once(text,old,new)
        p.write_text(text,encoding='utf-8');compatibility.setdefault(name,{})['preserved_low_owner_reads']=len(reads)
    protected=[]
    changed={'UnitSprites.cs','UnitPlacement.cs','SentinelSlots.cs','SentinelMeleeAnimation.cs','UnitsPlugin.cs',*compatibility}
    for p in (a.baseline/'runtime/units/src').glob('*.cs'):
        if p.name not in changed:assert sha(p)==sha(src/p.name),p.name;protected.append(p.name)
    (a.out/'Directory.Build.props').write_text('<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>')
    (a.out.parent/'integration_receipt.json').write_text(json.dumps({'baseline':str(a.baseline),'version':a.version,'changed_existing_files':sorted(changed),'se214_read_compatibility':compatibility,'protected_source_files':protected,'new_native_writes':False,'live_acceptance':'pending author'},indent=2)+'\n')
    print('Prepared actual-baseline scoped candidate',a.version)
if __name__=='__main__':main()
