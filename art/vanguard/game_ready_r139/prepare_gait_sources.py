"""Derive two narrowly patched source files from the committed .66 inputs.
Never compile dirty shared runtime source or write the game install.
"""
import subprocess
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[2]
REF='3132995fe58c6879d65f24795ea324fa53df60c8'
def source(name):
    return subprocess.check_output(['git','show',REF+':art/vanguard/game_ready_r137/src/'+name],cwd=R).decode('utf8')
def once(text,old,new):
    assert text.count(old)==1,old[:140]
    return text.replace(old,new)

p=source('UnitPlacement.cs')
anchor='        /// <summary>Read only the exact Fire Siphoner\'s motion and current ranged target height.</summary>'
method='''        /// <summary>Read actual base movement delay for a live exact Vanguard.
        /// Smaller native delays are faster. Exclude terrain/run bonuses held in
        /// r_CurrentSpeed2; this is presentation, not a speed or state write.</summary>
        internal unsafe bool TryReadVanguardMotion(int unitId, int global, out int delay, out int standardDelay)
        {
            delay = -1; standardDelay = -1;
            if (unitId <= 0 || global <= 0) return false;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:vanguard" ||
                    (int)unit->r_UnitChimp != variant.Chimp) return false;
                delay = unit->r_CurrentSpeed;
                standardDelay = GameUnitManagerAPI.Instance.GetDefaultSpeed(eChimps.CHIMP_TYPE_XBOWMAN);
                return delay >= 0 && delay <= 32767 && standardDelay >= 0 && standardDelay <= 32767;
            }
        }

'''
p=once(p,anchor,method+anchor)
(H/'src/UnitPlacement.cs').write_text(p,encoding='utf8')

p=source('UnitSprites.cs')
old='''                artSlot = VanguardAnimation.ArtSlot(binding.Image - 1, artSlot, owner, facing,
                    route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt, Interlocked.Read(ref simulationTick));'''
new='''                artSlot = VanguardAnimation.ArtSlot(binding.Image - 1, artSlot, owner, facing,
                    route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt, Interlocked.Read(ref simulationTick));
                bool exactMotion = route.TryReadVanguardMotion(binding.UnitId, global, out int delay, out int standardDelay);
                artSlot = VanguardGait.Select(binding.Image - 1, artSlot, owner, facing,
                    delay, standardDelay, exactMotion, art.HasFrameAt);'''
# Make the already existing single-line branch a block for the shared decision.
prefix='''            if (live.Key == "byzantine:vanguard")
'''
p=once(p,prefix+old,prefix+'            {\n'+new+'\n            }')
anchor='''                int[] clipLengths = ghost || cheer || binding == null ||'''
insert='''                int vanguardDelay = -1, vanguardStandardDelay = -1;
                bool vanguardMotionRead = false;
                if (!ghost && binding != null && variant.Key == "byzantine:vanguard")
                {
                    vanguardMotionRead = route.TryReadVanguardMotion(binding.UnitId, global,
                        out vanguardDelay, out vanguardStandardDelay);
                    artSlot = VanguardGait.Select(slot, artSlot, aiState, facing,
                        vanguardDelay, vanguardStandardDelay, vanguardMotionRead, art.HasFrameAt);
                }
'''
p=once(p,anchor,insert+anchor)
anchor='''                renderer.sharedMaterial = frame.ChopMaterials[chopFeet > 0 ? Math.Min(6, chopFeet / 4) : 0];'''
insert='''
                if (!ghost && binding != null && variant.Key == "byzantine:vanguard")
                {
                    VariantArt baseArt = ArtFor(variant, appearance);
                    FrameArt baseFrame = (!cheer && alternateFrame ? baseArt.Alternate[artSlot] : null) ?? baseArt.Normal[artSlot];
                    VanguardGait.Observe(log, global, slot, artSlot, aiState, facing, alternateFrame,
                        vanguardDelay, vanguardStandardDelay, vanguardMotionRead,
                        ReferenceEquals(frame, baseFrame), ReferenceEquals(renderer.sprite, frame.Sprite));
                }'''
p=once(p,anchor,anchor+insert)
(H/'src/UnitSprites.cs').write_text(p,encoding='utf8')
print('Prepared exact .66-derived source delta: read-only motion, shared draw/refresh gait decision and capped assigned-frame provenance.')
