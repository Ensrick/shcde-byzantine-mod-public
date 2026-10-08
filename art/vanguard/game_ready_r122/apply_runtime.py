"""Apply only the Vanguard R122 delta to an installed-source copy or the repo.
Never layers the shared checkout's unrelated changes over an installed release.
"""
from pathlib import Path
import sys

root=Path(sys.argv[1]);src=root/'runtime/units/src'
def edit(name,changes):
    p=src/name;s=p.read_text(encoding='utf-8-sig')
    for old,new in changes:
        assert s.count(old)==1,(name,old[:80],s.count(old))
        s=s.replace(old,new)
    p.write_text(s,encoding='utf-8',newline='\r\n')

edit('UnitCatalog.cs',[(
    'Key == "byzantine:fire_siphoner" ? FireSiphonerAnimation.MaxSlot :',
    'Key == "byzantine:fire_siphoner" ? FireSiphonerAnimation.MaxSlot :\n            Key == "byzantine:vanguard" ? VanguardAnimation.MaxSlot :')])

edit('UnitPlacement.cs',[(
    '        /// <summary>Read only the exact Sentinel\'s live ranged target height for its approved draw.</summary>',
    '''        /// <summary>Read the stock A/B/B melee counter only for a live exact-tagged Vanguard.</summary>
        internal unsafe int VanguardMeleeVariant(int unitId, int global)
        {
            if (System.Runtime.InteropServices.Marshal.OffsetOf(typeof(GameUnit),
                nameof(GameUnit.r_TicksSinceRestPulse)).ToInt32() != 0x37C) return -1;
            lock (engineLock)
            {
                if (!GameUnitManagerAPI.Instance.TryGetUnitById(unitId, out GameUnit* unit) || unit == null ||
                    unit->r_GlobalId != (uint)global || unit->r_AliveState != AliveState.IsAlive ||
                    !identities.TryGet(global, out UnitVariant variant) || variant.Key != "byzantine:vanguard" ||
                    (int)unit->r_UnitChimp != variant.Chimp || (int)unit->r_AIState != 106) return -1;
                int value = *(ushort*)((byte*)unit + 0x37C);
                return value <= 2 ? value : -1;
            }
        }

        /// <summary>Read only the exact Sentinel's live ranged target height for its approved draw.</summary>''')])

# Append the new reader after existing declarations. Inserting it early renames
# Roslyn's existing lambda methods; preserve their compiled identities as well.
p=src/'UnitPlacement.cs';s=p.read_text(encoding='utf-8')
start=s.index('        /// <summary>Read the stock A/B/B melee counter')
end=s.index('        /// <summary>Read only the exact Sentinel',start)
method=s[start:end];s=s[:start]+s[end:];end=s.rfind('\n    }\n}')
assert end>0;s=s[:end]+'\n'+method.rstrip()+'\n'+s[end:]
p.write_text(s,encoding='utf-8',newline='\r\n')

edit('UnitSprites.cs',[
    ('plus tagged Fire Siphoners.','plus tagged Fire Siphoners and Vanguards.'),
    ('            RefreshSentinelMeleeAnimations();','            RefreshSentinelMeleeAnimations();\n            RefreshVanguardAnimations();'),
    ('                if (eligible || binding.CheerDrawn)', '''                eligible |= cheerActive && binding.DrawnVariant?.Key == "byzantine:vanguard" &&
                    VanguardAnimation.CanCheer(binding.Image - 1, binding.LastState);
                if (eligible || binding.CheerDrawn)'''),
    ('        private static void RefreshSentinelMeleeAnimations()', '''        private static void RefreshVanguardAnimations()
        {
            pendingRefresh.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                Binding binding = pair.Value;
                if (pair.Key == null || !binding.Drawn || binding.CheerDrawn ||
                    binding.DrawnVariant?.Key != "byzantine:vanguard") continue;
                try { if (RemapChanged(binding)) pendingRefresh.Add(new RefreshRequest(pair.Key, binding)); }
                catch (Exception ex) { LogFailure("Vanguard visual refresh", ex); }
            }
            foreach (RefreshRequest request in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(request.Renderer, request.File, request.Image,
                    request.Colour, request.Alternate, request.ChopFeet, request.Transparency); }
                catch (Exception ex) { LogFailure("Vanguard visual paint", ex); }
            }
            pendingRefresh.Clear();
        }

        private static void RefreshSentinelMeleeAnimations()'''),
    ('            if (live.Key == "byzantine:cataphract")\n                artSlot = CataphractWeaponSlots.ArtSlot', '''            if (live.Key == "byzantine:vanguard")
                artSlot = VanguardAnimation.ArtSlot(binding.Image - 1, artSlot, owner, facing,
                    route.VanguardMeleeVariant(binding.UnitId, global), -1, art.HasFrameAt);
            if (live.Key == "byzantine:cataphract")
                artSlot = CataphractWeaponSlots.ArtSlot'''),
    ('                int[] clipLengths = ghost || cheer || binding == null ? null : art.IdleClipLengths;', '''                if (!ghost && binding != null && variant.Key == "byzantine:vanguard")
                {
                    int vanguardCheer = cheerActive && VanguardAnimation.CanCheer(slot, aiState) ? CheerUpdate() : -1;
                    artSlot = VanguardAnimation.ArtSlot(slot, artSlot, aiState, facing,
                        route.VanguardMeleeVariant(binding.UnitId, global), vanguardCheer, art.HasFrameAt);
                    cheer = vanguardCheer >= 0 && artSlot >= VanguardAnimation.CheerFirst &&
                        artSlot <= VanguardAnimation.MaxSlot;
                }
                int[] clipLengths = ghost || cheer || binding == null ||
                    (variant.Key == "byzantine:vanguard" && artSlot >= VanguardAnimation.PassingFirst)
                    ? null : art.IdleClipLengths;''')])
print('Applied exact Vanguard R122 runtime delta',root)
