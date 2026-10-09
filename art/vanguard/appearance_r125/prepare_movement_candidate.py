"""Prepare an isolated .60 source candidate, never edit/install the live game."""
import hashlib,json,shutil,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parents[2];O=Path('C:/CodexArtReviews/vanguard-r125')
BASE=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-game-r123/build_73fb9bb9c8/src')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
receipt=json.loads((O/'failed_install/installed.json').read_text());game=Path(receipt['game'])
live=game/'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
assert sha(live)==sha(O/'failed_install/ByzantineUnits.dll'),'Concurrent unit installation: rebase before integration'
out=O/'movement_candidate';out.mkdir(exist_ok=True)
for part in ['runtime/units/src','runtime/shared']:
    dest=out/part
    shutil.copytree(BASE/part,dest,dirs_exist_ok=True,ignore=shutil.ignore_patterns('bin','obj'))
units=out/'runtime/units';shutil.copy2(BASE/'runtime/units/ByzantineUnits.csproj',units/'ByzantineUnits.csproj')
items=ET.parse(units/'ByzantineUnits.csproj')
for item in items.findall('.//Compile')+items.findall('.//EmbeddedResource'):
    include=item.attrib.get('Include','').replace('\\','/')
    if '*' in include:continue
    original=(BASE/'runtime/units'/include).resolve();target=(units/include).resolve()
    assert original.is_relative_to(BASE.resolve()) and target.is_relative_to(out.resolve())
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(original,target)
def replace(path,old,new):
    text=path.read_text(encoding='utf-8-sig');assert text.count(old)==1,(path,text.count(old),old[:90]);path.write_text(text.replace(old,new))
shutil.copy2(HERE/'VanguardMovement.cs',units/'src/VanguardMovement.cs')
path=units/'src/UnitPlacement.cs'
method='''        /// <summary>Read effective native delay for the exact live Vanguard, never a stock Skirmisher.</summary>
        internal unsafe bool TryReadVanguardMovement(int unitId, int global, out int delay, out int walkingDelay)
        {
            delay = walkingDelay = 2;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:vanguard" ||
                    (int)unit->r_UnitChimp != variant.Chimp) return false;
                int normal = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
                int live = unit->r_CurrentSpeed;
                if (normal < 0 || normal > 6 || live < 0 || live > 6) return false;
                delay = live; walkingDelay = normal;
                return true;
            }
        }

'''
# Append after existing members so compiler-generated lambda ordinals stay
# stable. This keeps save/load callbacks identical in the compiled scope audit.
text=path.read_text(encoding='utf-8-sig')
end=text.rfind('    }')
assert end>0 and text[end:].strip()=='}\n}'
path.write_text(text[:end]+method+text[end:])
path=units/'src/UnitSprites.cs'
old='''            if (live.Key == "byzantine:vanguard")
                artSlot = VanguardAnimation.ArtSlot(binding.Image - 1, artSlot, owner, facing,
                    route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt, Interlocked.Read(ref simulationTick));'''
new='''            if (live.Key == "byzantine:vanguard")
            {
                route.TryReadVanguardMovement(binding.UnitId, global, out int delay, out int walkingDelay);
                artSlot = VanguardMovement.ArtSlot(binding.Image - 1, artSlot, facing, delay, walkingDelay, art.HasFrameAt);
                artSlot = VanguardAnimation.ArtSlot(binding.Image - 1, artSlot, owner, facing,
                    route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt, Interlocked.Read(ref simulationTick));
            }'''
replace(path,old,new)
old='''                    artSlot = VanguardAnimation.ArtSlot(slot, artSlot, aiState, facing,
                        route.VanguardMeleeVariant(binding.UnitId, global), vanguardCheer, art.HasFrameAt, Interlocked.Read(ref simulationTick));'''
new='''                    route.TryReadVanguardMovement(binding.UnitId, global, out int delay, out int walkingDelay);
                    artSlot = VanguardMovement.ArtSlot(slot, artSlot, facing, delay, walkingDelay, art.HasFrameAt);
'''+old
replace(path,old,new)
log=O/'movement_compile.log'
with log.open('w') as f:
    result=subprocess.run(['dotnet','build',str(units/'ByzantineUnits.csproj'),'-c','Release','--nologo','--no-incremental',f'-p:GameDir={game}'],cwd=R,stdout=f,stderr=subprocess.STDOUT)
assert result.returncode==0,log.read_text()[-6000:]
report={'state':'OFFLINE CANDIDATE ONLY, not a release or installation','baseline_version':receipt['version'],'baseline_dll':sha(live),'baseline_source':str(BASE),'source_delta':['runtime/units/src/UnitPlacement.cs','runtime/units/src/UnitSprites.cs','runtime/units/src/VanguardMovement.cs'],'output':str(out),'candidate_dll':str(units/'bin/Release/net481/ByzantineUnits.dll'),'candidate_sha256':sha(units/'bin/Release/net481/ByzantineUnits.dll'),'limits':'Existing balance profile keeps native delay2. This changes visual banks only; stock routes/tables and native movement physics are unchanged. Physics equivalence and actual editor integration require author game QA. Production release must use committed inputs, current baseline, locks/ABI/rollback.'}
(O/'movement_candidate.json').write_text(json.dumps(report,indent=2)+'\n')
print('COMPILED OFFLINE Vanguard movement candidate; no live game changes.')
