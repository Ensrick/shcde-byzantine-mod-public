"""Bounded art-only edits over the actual installed source snapshot."""
from pathlib import Path
H=Path(__file__).resolve().parent
def edit(name,old,new):
 p=H/'src'/name;s=p.read_text(encoding='utf-8');assert s.count(old)==1,(name,old[:60],s.count(old));p.write_text(s.replace(old,new),encoding='utf-8')
edit('UnitPlacement.cs','private bool coatSaveRegistered;', 'private bool coatSaveRegistered;\n        private bool shieldSaveRegistered;\n        private readonly VanguardShieldState vanguardShields = new VanguardShieldState();\n        private const string ShieldSaveKey = "ByzantineUnits.VanguardShields.v1";\n        internal int VanguardShieldFor(int global) => (int)vanguardShields.GetOrDefault(global);')
edit('UnitPlacement.cs','if (variant.Key == "byzantine:cataphract") cataphractVariants.Assign(globalId, ownerPlayerId);','if (variant.Key == "byzantine:cataphract") cataphractVariants.Assign(globalId, ownerPlayerId);\n                    if (variant.Key == "byzantine:vanguard") vanguardShields.Assign(globalId, ownerPlayerId);')
edit('UnitPlacement.cs','coatSaveRegistered = true;','''coatSaveRegistered = true;
            if (!ModSaveDataAPI.Instance.RegisterModDataHandler(ShieldSaveKey,
                context => vanguardShields.Save(),
                (bytes, context) => { try { vanguardShields.Load(bytes); }
                    catch (Exception ex) { vanguardShields.Clear(); log.LogWarning("Vanguard shield data rejected; default art retained. " + ex.Message); }
                    Interlocked.Increment(ref revision); },
                () => { vanguardShields.Clear(); Interlocked.Increment(ref revision); }))
            { Dispose(); throw new InvalidOperationException("Vanguard shield save handler unavailable."); }
            shieldSaveRegistered = true;''')
edit('UnitPlacement.cs','if (variant.Key == "byzantine:cataphract")\n                            {','''if (variant.Key == "byzantine:vanguard")
                                vanguardShields.Assign(global, Math.Max(1, Math.Min(8, (int)unit->r_ControllableForPlayerId)));
                            if (variant.Key == "byzantine:cataphract")
                            {''')
edit('UnitPlacement.cs','cataphractVariants.Remove(global);','cataphractVariants.Remove(global);\n                        vanguardShields.Remove(global);')
edit('UnitPlacement.cs','if (coatSaveRegistered)\n            {','''if (shieldSaveRegistered)
            {
                shieldSaveRegistered = false;
                try { ModSaveDataAPI.Instance.UnregisterModDataHandler(ShieldSaveKey); }
                catch (Exception ex) { log.LogWarning("Vanguard shield save handler unwind: " + ex.Message); }
            }
            if (coatSaveRegistered)
            {''')
edit('UnitSprites.cs','private static VariantArt[] cataphractGoldCoats;','private static VariantArt[] cataphractGoldCoats;\n        private static VariantArt[] vanguardShields;\n        private static VariantArt VanguardArt(VariantArt fallback, int global) => vanguardShields == null || global <= 0 ? fallback : vanguardShields[placement.VanguardShieldFor(global)];')
edit('UnitSprites.cs','VariantArt[] horseCoats = null, VariantArt[] goldCoats = null)','VariantArt[] horseCoats = null, VariantArt[] goldCoats = null, VariantArt[] shieldPatterns = null)')
edit('UnitSprites.cs','cataphractGoldCoats = goldCoats;','''cataphractGoldCoats = goldCoats;
            if (shieldPatterns != null && (shieldPatterns.Length != 9 || Array.Exists(shieldPatterns, a => a == null || a.Variant.Key != "byzantine:vanguard")))
                throw new ArgumentException("Vanguard requires all nine exact shield patterns.", nameof(shieldPatterns));
            vanguardShields = shieldPatterns;''')
edit('UnitSprites.cs','cataphractGoldCoats = null;','cataphractGoldCoats = null;\n                vanguardShields = null;')
edit('UnitSprites.cs','VariantArt art = ArtFor(variant, appearance);','VariantArt art = ArtFor(variant, appearance);\n                if (variant.Key == "byzantine:vanguard") art = VanguardArt(art, ghost ? 0 : global);')
edit('UnitSprites.cs','VariantArt art = drawn == null ? null : ArtFor(drawn, drawnAppearance);','VariantArt art = drawn == null ? null : ArtFor(drawn, drawnAppearance);\n            if (drawn?.Key == "byzantine:vanguard") art = VanguardArt(art, binding.DrawnGlobal);')
edit('UnitSprites.cs','binding.Drawn = true; binding.DrawnVariant = variant;','binding.Drawn = true; binding.DrawnVariant = variant; binding.DrawnGlobal = global;')
edit('UnitSprites.cs','internal HorseCoat DrawnCoat;','internal HorseCoat DrawnCoat;\n            internal int DrawnGlobal;')
edit('UnitsPlugin.cs','UnitSprites.Install(logSource, loaded, placement, cataphractCoats, cataphractGoldCoats);','''VariantArt[] vanguardPatterns = null;
                VariantArt vanguardBase = loaded.Find(a => a.Variant.Key == "byzantine:vanguard");
                if (vanguardBase != null)
                {
                    string[] names = { "chevrons_white", "chevrons_gold", "diagonal_white", "diagonal_gold", "cross_bs_gold", "four_discs_gold", "crescent_star", "flower_border", "chi_rho_gold" };
                    try
                    {
                        var candidates = new VariantArt[9];
                        for (int i = 0; i < names.Length; i++)
                        {
                            candidates[i] = UnitArtLoader.Load(Path.Combine(unitsDirectory, "Vanguard", "shields", names[i], vanguardBase.Variant.File.Name), vanguardBase.Variant, shader);
                            for (int slot = 0; slot < candidates[i].Normal.Length; slot++)
                            {
                                if (candidates[i].Normal[slot] == null) candidates[i].Normal[slot] = vanguardBase.Normal[slot];
                                if (candidates[i].Alternate[slot] == null) candidates[i].Alternate[slot] = vanguardBase.Alternate[slot];
                            }
                        }
                        vanguardPatterns = candidates;
                        logSource.LogInfo("Vanguard: all9 approved shield patterns loaded; saved per-player remaining-pool cycle.");
                    }
                    catch (Exception ex) { logSource.LogError("Vanguard shield bank rejected; base art retained. " + ex.Message); }
                }
                UnitSprites.Install(logSource, loaded, placement, cataphractCoats, cataphractGoldCoats, vanguardPatterns);''')
print('R135 runtime appearance-only patch prepared')
