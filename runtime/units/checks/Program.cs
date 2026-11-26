using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using ByzantineUnits;
using ByzantineHorse;

/// <summary>
/// Offline checks for the Byzantine units plugin, from assembly metadata, sources and art files. It
/// never starts the game and never writes anywhere.
///  1. The catalog and the saved identity format (round trip, and rejection of bad data).
///  2. Separation from ByzantinePreview and the Expansion mod: no shared save key, GUID or name prefix.
///  3. The Script Extender and the game provide every enum value, member and slot count the plugin uses.
///  4. Every member the built DLL references resolves in the installed game.
///  5. Every atlas that exists passes the same manifest and SHA-256 verification the plugin runs,
///     fits its carrier's slots, and its block coverage is reported (COVER lines).
///  6. The Varangian voice route: the voice API, the Sword_ table against the game, and
///     VarangianVoices.dat against its WAV masters (VoiceChecks.cs).
/// Usage: UnitsChecks [gameDir] [unitsDir] [artRoot] source-png
///   source-png: editable source audit only; artRoot is runtime\preview\out (atlas at artRoot\identity_units\&lt;unit&gt;\&lt;file&gt;,
///           else artRoot\units\&lt;unit&gt;\&lt;file&gt;; the first that exists is used)
///   Native DDS deployment/installed validation belongs to the authenticated DDS release transaction.
/// </summary>
internal static class Program
{
    private static int failures;

    private static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--identities-only")
        {
            CheckIdentities();
            UnitIdentityCodecChecks.Result result = UnitIdentityCodecChecks.Check(Report);
            Console.WriteLine(JsonSerializer.Serialize(new {
                schema = "units-identity-codec-checks/1", rawExit = failures == 0 ? 0 : 1,
                originalIdentityChecksInvoked = true, additionalCases = result.TotalCases,
                failedAdditionalNames = result.FailedNames,
                scope = "Actual UnitIdentities and UnitCatalog BCL codec only; no game/media/native, pre-effect reservation, archive atomicity, production build or installation acceptance"
            }));
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 1 && args[0] == "--selection-bar-runtime-only")
        {
            SelectionBarRuntimeChecks.Result result = SelectionBarRuntimeChecks.Check(Report);
            SelectionBarRuntimeChecks.Result lifecycle = SelectionBarLifecycleChecks.Check(Report);
            result.TotalCases += lifecycle.TotalCases; result.FailedNames.AddRange(lifecycle.FailedNames);
            Console.WriteLine(JsonSerializer.Serialize(new {
                schema = "units-actual-selection-bar-managed-checks/1", rawExit = failures == 0 ? 0 : 1,
                totalCases = result.TotalCases, failedNames = result.FailedNames,
                scope = "Actual SelectionBar and Policy source; typed doubled Noesis/hook/log/native boundaries; no native detour lifetime, game, UI, production build or install acceptance"
            }));
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 1 && args[0] == "--vanguard-route-logs-only")
        {
            VanguardLogChecks.Result result = VanguardLogChecks.Check(Report);
            Console.WriteLine(JsonSerializer.Serialize(new {
                schema = "units-vanguard-route-log-checks/1", rawExit = failures == 0 ? 0 : 1,
                totalCases = result.TotalCases, failedNames = result.FailedNames,
                observations = result.Observations,
                scope = "Actual BCL Vanguard route-log state only; no VanguardGait/real logger/Unity hook/native/render/full SDK/installed/game-performance acceptance"
            }));
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 1 && args[0] == "--sprite-log-keys-only")
        {
            SpriteLogChecks.Result result = SpriteLogChecks.Check(Report);
            Console.WriteLine(JsonSerializer.Serialize(new {
                schema = "units-sprite-log-key-checks/1", rawExit = failures == 0 ? 0 : 1,
                totalCases = result.TotalCases, failedNames = result.FailedNames,
                observations = result.Observations,
                scope = "Actual managed sprite log state only; no Unity hook/native/render/full SDK/installed/game-performance acceptance"
            }));
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 1 && args[0] == "--missing-slot-logs-only")
        {
            MissingSlotLogChecks.Result result = MissingSlotLogChecks.Check(Report);
            Console.WriteLine(JsonSerializer.Serialize(new {
                schema = "units-missing-slot-log-checks/1", rawExit = failures == 0 ? 0 : 1,
                totalCases = result.TotalCases, failedNames = result.FailedNames,
                observations = result.Observations,
                scope = "Actual managed missing-slot budget only; no Unity hook, native/render, full SDK, installed or performance acceptance"
            }));
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 3 && args[0] == "--source-art-format-only")
        {
            SourceArtFormatChecks.Check(args[1], args[2], Report);
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 1 && args[0] == "--cheer-only")
        {
            CheckEditorCheer();
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 2 && args[0] == "--editor-pixie-only")
        {
            EditorPixieChecks.Check(args[1], Report);
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 3 && args[0] == "--selection-bar-only")
        {
            SelectionBarChecks.Check(args[1], args[2], Report);
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        if (args.Length == 5 && args[0] == "--voices-only")
        {
            VoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            SentinelVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            VanguardVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            IconBearerVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            FireSiphonerVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            CataphractVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        string game = args.Length > 0 ? args[0]
            : @"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition";
        string units = Path.GetFullPath(args.Length > 1 ? args[1]
            : Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));
        string artRoot = Path.GetFullPath(args.Length > 2 ? args[2] : Path.Combine(units, "..", "preview", "out"));
        string layout = args.Length > 3 ? args[3] : "";
        string managed = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed");
        string extender = Path.Combine(game, "BepInEx", "plugins", "000shcdese");
        string core = Path.Combine(game, "BepInEx", "core");
        string built = Path.Combine(units, "bin", "Release", "net481", "ByzantineUnits.dll");
        Console.WriteLine($"game: {game}\nunits: {units}\nart: {artRoot} ({layout})");
        if (layout != "source-png") { Fail("Full art checks require explicit source-png (editable PNG audit only). Native DDS installation uses the authenticated DDS release transaction; legacy source/installed modes are retired."); return 1; }

        CheckCatalog();
        CheckEditorMenu(units);
        CheckIdentities();
        CheckSlotRemap();
        MissingSlotLogChecks.Check(Report);
        SpriteLogChecks.Check(Report);
        VanguardLogChecks.Check(Report);
        SentinelSlotChecks.Check(Report);
        SentinelGameplayChecks.Check(Report);
        FireSiphonerAnimationChecks.Check(Report);
        FireStreamChecks.Check(game, units, Report);
        CheckRelaxedIdle();
        CheckMoatRule(units);
        CheckAuraRule();
        CheckRingGeometry();
        CheckAuraSources(units);
        CheckFireSite(game, units);
        CheckPitchScoopRule(game);
        CheckPitchScoopSources(units);
        CheckCataphractWeaponSlots();
        CheckEditorCheer();
        SelectionBarChecks.Check(game, units, Report);
        CheckSeparation(units);
        using (var csharp = new Md(Path.Combine(managed, "Assembly-CSharp.dll")))
        using (var se = new Md(Path.Combine(extender, "SHCDESE.dll")))
        {
            CheckExtender(se, extender);
            CheckGame(csharp);
        }
        string version = "?";
        try
        {
            using JsonDocument info = JsonDocument.Parse(File.ReadAllText(Path.Combine(units, "info.json")));
            version = info.RootElement.GetProperty("Version").GetString();
            Report(info.RootElement.GetProperty("GUID").GetString() == "ByzantineUnits", "info.json GUID is ByzantineUnits");
        }
        catch (Exception ex) { Fail("info.json unreadable: " + ex.Message); }
        if (File.Exists(built))
        {
            CheckBuiltAssembly(built, new[] { managed, extender, core, Path.Combine(game, "BepInEx", "plugins", "ByzantineTeamHeraldry") }, version);
            CheckBalanceAbi(built);
        }
        else Fail("built plugin not found: " + built);
        CheckSourceGuards(units);
        CheckArt(artRoot, layout, units);
        VoiceChecks.Check(game, units, artRoot, layout, Report);
        SentinelVoiceChecks.Check(game, units, artRoot, layout, Report);
        VanguardVoiceChecks.Check(game, units, artRoot, layout, Report);
        IconBearerVoiceChecks.Check(game, units, artRoot, layout, Report);
        FireSiphonerVoiceChecks.Check(game, units, artRoot, layout, Report);
        CataphractVoiceChecks.Check(game, units, artRoot, layout, Report);
        ArmorOrderChecks.Check(game, artRoot, layout, Report);

        Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
        return failures == 0 ? 0 : 1;
    }

    private static void CheckEditorMenu(string units)
    {
        const string key = "test:editor-bridge";
        int invoked = 0;
        Report(!ByzantineEditorMenuApi.IsActive && !ByzantineEditorMenuApi.IsAvailable,
            "Editor bridge starts inactive and unavailable until its HUD attaches");
        Report(ByzantineEditorMenuApi.RegisterExternal(key, "Preview", () => false,
            () => { invoked++; return true; }, "first.png"), "Editor bridge accepts first exact owner");
        Report(ByzantineEditorMenuApi.RegisterExternal(key, "Preview", () => true,
            () => { invoked += 10; return true; }, "second.png"), "Editor bridge same-owner retry replaces callbacks");
        Report(!ByzantineEditorMenuApi.RegisterExternal(key, "OtherMod", () => true,
            () => { invoked += 100; return true; }, "hijack.png"), "Editor bridge rejects another owner for the same key");
        var action = ByzantineEditorMenuApi.GetExternal(key);
        Report(action != null && action.Ready() && action.TryArm() && invoked == 10 &&
            action.IconPath == "second.png", "Editor bridge retains the authorized callback and icon path");
        Report(ByzantineEditorMenuApi.GetExternal("byzantine:border_rider") == null,
            "Unregistered Border Rider has no stock placement fallback");
        Report(ByzantineEditorMenuApi.RegisterAuxiliary("test:cheer", "Preview", () => true,
            () => true, null) && ByzantineEditorMenuApi.GetAuxiliary("test:cheer") != null,
            "Auxiliary Cheer registration is independent of unit placement");
        ByzantineEditorMenuApi.SetActive(true);
        Report(!ByzantineEditorMenuApi.IsActive,
            "Registering callbacks alone cannot claim an unavailable menu");
        ByzantineEditorMenuApi.SetAvailable(true);
        ByzantineEditorMenuApi.SetActive(true);
        Report(ByzantineEditorMenuApi.IsActive, "Editor bridge exposes active tab state");
        ByzantineEditorMenuApi.SetAvailable(false);
        Report(!ByzantineEditorMenuApi.IsActive && !ByzantineEditorMenuApi.IsAvailable,
            "Detaching the menu clears availability and active state");

        string assets = Path.Combine(units, "assets");
        string[] names = { "hoplite", "sentinel", "vanguard", "border_rider", "cataphract",
            "varangian_danish_axe", "varangian_sword_shield", "varangian_one_hand_axe",
            "icon_bearer", "fire_siphoner" };
        Report(Directory.GetFiles(assets, "menu_*.png").Length == names.Length,
            "Editor menu has exactly ten unit-choice icons");
        foreach (string name in names)
            Report(PngSize(Path.Combine(assets, "menu_" + name + ".png"), 44, 55),
                "Editor tile " + name + " is a 44x55 real-art PNG");
        foreach (string state in new[] { "normal", "hover", "active", "disabled" })
            Report(PngSize(Path.Combine(assets, "tab_" + state + ".png"), 60, 70),
                "Editor tab " + state + " is a native-resolution 60x70 PNG displayed at 30x35");
    }

    private static bool PngSize(string path, int width, int height)
    {
        if (!File.Exists(path)) return false;
        byte[] bytes = File.ReadAllBytes(path);
        return bytes.Length >= 24 && bytes[0] == 137 && bytes[1] == 80 && bytes[2] == 78 && bytes[3] == 71 &&
            bytes[16] == 0 && bytes[17] == 0 && bytes[18] == 0 && bytes[19] == width &&
            bytes[20] == 0 && bytes[21] == 0 && bytes[22] == 0 && bytes[23] == height;
    }

    // 1. Catalog and identities ----------------------------------------------------------------------

    private static void CheckCatalog()
    {
        UnitVariant[] v = UnitCatalog.Variants;
        Report(v.Length == 8 && v.Select((x, i) => x.Index == i).All(b => b), "Catalog: eight variants, indexed in order");
        var keys = new HashSet<string>(StringComparer.Ordinal)
        {
            "byzantine:vanguard", "byzantine:sentinel", "byzantine:fire_siphoner", "byzantine:varangian",
            "byzantine:cataphract", "byzantine:icon_bearer",
        };
        Report(keys.SetEquals(v.Select(x => x.Key)), "Catalog: keys are exactly " + string.Join(", ", keys));
        Report(v.Select(x => x.Key + "|" + x.Loadout).Distinct().Count() == v.Length, "Catalog: no duplicate key and loadout");
        var varangian = v.Where(x => x.Key == "byzantine:varangian").Select(x => x.Loadout).ToList();
        Report(varangian.Count == 3 && new HashSet<string> { "danish_axe", "sword_shield", "one_hand_axe" }.SetEquals(varangian),
            "Catalog: the Varangian has exactly the loadouts danish_axe, sword_shield and one_hand_axe");
        Report(v.Where(x => x.Key != "byzantine:varangian").All(x => x.Loadout == null), "Catalog: only the Varangian carries a loadout");
        Report(v.Select(x => x.Folder).Distinct().Count() == v.Length && v.Select(x => x.Label).Distinct().Count() == v.Length &&
               v.SelectMany(x => x.Sources).Distinct().Count() == 2 * v.Length, "Catalog: folders, art sources and button labels are unique");
        Report(v.All(x => x.Sources.Length == 2 && x.Sources[0] == "identity_units/" + x.Folder && x.Sources[1] == "units/" + x.Folder),
            "Catalog: every unit prefers identity_units/<unit> over units/<unit>");
        Report(v.Where(x => x.Loadout != null).All(x => x.ManifestUnit == "Varangian/" + x.Loadout && x.Folder == "Varangian/" + x.Loadout),
            "Catalog: each Varangian loadout has its own atlas (Varangian/<loadout>), never another loadout's");
        foreach (IGrouping<string, UnitVariant> unit in v.GroupBy(x => x.Unit))
            Report(unit.Select(x => (x.Chimp, x.Mapper, x.File.Gm)).Distinct().Count() == 1,
                $"Catalog: {unit.Key} uses one carrier for all its buttons");
        foreach (CarrierFile file in v.Select(x => x.File).Distinct())
        {
            bool ordered = true;
            int previous = -1;
            foreach (SlotBlock block in file.Blocks)
            {
                ordered &= block.First > previous && block.Last >= block.First && block.Last <= file.MaxSlot;
                previous = block.Last;
            }
            Report(ordered && file.Blocks.Length > 0, $"Catalog: {file.Name} blocks are ordered, disjoint and within 0-{file.MaxSlot}");
        }
    }

    private static void CheckIdentities()
    {
        UnitVariant vanguard = UnitCatalog.Variants[0], cataphract = UnitCatalog.Variants[3];
        UnitVariant axe = UnitCatalog.Variants[5], shield = UnitCatalog.Variants[6];
        var placed = new UnitIdentities();
        bool added = placed.Add(111, vanguard) && placed.Add(333, axe) && placed.Add(555, shield) && !placed.Add(111, vanguard);
        bool conflict = false;
        try { placed.Add(111, cataphract); }
        catch (InvalidOperationException) { conflict = true; }
        Report(added && conflict && placed.Count == 3 && placed.TryGet(333, out UnitVariant a) && ReferenceEquals(a, axe) &&
               !placed.TryGet(222, out _) && !placed.TryGet(112, out _) && !placed.TryGet(0, out _),
            "Identities mark exact global IDs only; a global ID never changes unit");

        var loaded = new UnitIdentities();
        loaded.Add(999, cataphract);
        byte[] saved = placed.Save();
        loaded.Load(saved);
        Report(loaded.Count == 3 && loaded.TryGet(111, out UnitVariant b) && ReferenceEquals(b, vanguard) &&
               loaded.TryGet(555, out UnitVariant c) && ReferenceEquals(c, shield) && !loaded.TryGet(999, out _),
            "Identities round-trip with Varangian loadouts and replace the previous map's tags on load");

        var empty = new UnitIdentities().Save();
        var fromEmpty = new UnitIdentities();
        fromEmpty.Add(7, vanguard);
        fromEmpty.Load(empty);
        Report(empty.Length == 12 && fromEmpty.Count == 0, "An empty identity set still saves a full 12-byte payload that clears stale tags");

        bool allRejected = true;
        for (int length = 0; length < saved.Length; length++)
            allRejected &= Rejects(saved.Take(length).ToArray());
        allRejected &= Rejects(saved.Concat(new byte[] { 0 }).ToArray());
        Report(allRejected, $"Every truncation of a saved payload (0-{saved.Length - 1} bytes) and a trailing byte are rejected");

        Report(Rejects(Payload(1, 1, (5, "byzantine:vanguard", ""), magic: 0x48504C54)), "A payload with another mod's magic (ByzantinePreview HPLT) is rejected");
        Report(Rejects(Payload(2, 1, (5, "byzantine:vanguard", ""))), "An unknown format version is rejected");
        Report(Rejects(Payload(1, 1, (5, "byzantine:hoplite", ""))), "An unknown unit key is rejected");
        Report(Rejects(Payload(1, 1, (5, "byzantine:varangian", ""))), "A Varangian without a loadout is rejected");
        Report(Rejects(Payload(1, 1, (5, "byzantine:varangian", "two_hand_sword"))), "An unknown Varangian loadout is rejected");
        Report(Rejects(Payload(1, 1, (5, "byzantine:vanguard", "danish_axe"))), "A loadout on a unit other than the Varangian is rejected");
        Report(Rejects(Payload(1, 2, (5, "byzantine:vanguard", ""), (5, "byzantine:sentinel", ""))), "A duplicate global ID is rejected");
        Report(Rejects(Payload(1, 1, (0, "byzantine:vanguard", ""))) && Rejects(Payload(1, 1, (-4, "byzantine:vanguard", ""))),
            "Zero and negative global IDs are rejected");
        Report(Rejects(Payload(1, -1)) && Rejects(Payload(1, 100001)), "Negative and oversized counts are rejected");
        Report(Rejects(Payload(1, 1, (5, "Byzantine:Vanguard", ""))), "Keys are case-sensitive");
        Report(!Rejects(Payload(1, 2, (5, "byzantine:vanguard", ""), (9, "byzantine:varangian", "one_hand_axe"))),
            "A hand-written valid payload is accepted");

        var live = new UnitIdentities();
        live.Load(saved);
        try { live.Load(saved.Take(saved.Length - 1).ToArray()); } catch (InvalidDataException) { }
        bool unchanged = live.Count == 3 && live.TryGet(111, out _);
        live.Remove(111);
        bool removed = !live.TryGet(111, out _) && live.Count == 2;
        live.Clear();
        Report(unchanged && removed && live.Count == 0,
            "A rejected load leaves live tags unchanged; delete and map unload remove tags");
    }

    /// <summary>
    /// The celebrate remaps against the carrier docs' request formulas: CARRIER_KNIGHT.md (state 3,
    /// 8 x phase + 377 / 1097 + facing, phases 13-24) and CARRIER_ARCHER.md (state 7,
    /// 639 + 4 x phase + facing pair, phases 1-12).
    /// </summary>
    private static void CheckCataphractWeaponSlots()
    {
        Func<int, bool> all = _ => true, none = _ => false;
        bool mapped = true;
        foreach ((int first, int last) in new[] { (0, 255), (384, 719) })
            for (int slot = first; slot <= last; slot++)
                mapped &= CataphractWeaponSlots.ArtSlot(slot, CataphractWeapon.Lance, all) == slot + 720 &&
                    CataphractWeaponSlots.ArtSlot(slot + 720, CataphractWeapon.Mace, all) == slot;
        Report(mapped, "Cataphract weapon choice maps every authored movement, idle, celebrate and melee frame between parity banks");
        bool safe = true;
        for (int slot = 0; slot <= 1823; slot++)
        {
            if ((slot >= 256 && slot <= 383) || (slot >= 976 && slot <= 1103) || slot >= 1440)
                safe &= CataphractWeaponSlots.ArtSlot(slot, CataphractWeapon.Mace, all) == slot &&
                    CataphractWeaponSlots.ArtSlot(slot, CataphractWeapon.Lance, all) == slot;
            safe &= CataphractWeaponSlots.ArtSlot(slot, CataphractWeapon.Native, all) == slot &&
                CataphractWeaponSlots.ArtSlot(slot, CataphractWeapon.Mace, none) == slot &&
                CataphractWeaponSlots.ArtSlot(slot, CataphractWeapon.Lance, none) == slot;
        }
        Report(safe, "Cataphract weapon choice leaves shared deaths and gaps alone and never remaps to missing art");
    }

    private static void CheckSlotRemap()
    {
        Func<int, bool> all = _ => true, none = _ => false;
        bool knight = true;
        for (int phase = 13; phase <= 24; phase++)
            for (int facing = 0; facing < 8; facing++)
            {
                int evenRequest = 8 * phase + 377 + facing, oddRequest = 8 * phase + 1097 + facing;
                int evenAuthored = 480 + 8 * (phase - 13) + facing, oddAuthored = 1200 + 8 * (phase - 13) + facing;
                knight &= SlotRemap.ArtSlot(44, evenRequest, 3, 0, all) == evenAuthored &&
                          SlotRemap.ArtSlot(44, oddRequest, 3, 0, all) == oddAuthored;
            }
        Report(knight, "Knight celebrate (state 3): all 192 requests (481-576, 1201-1296) draw the authored frame of " +
            "their own phase and facing (480-575, 1200-1295)");
        bool knightGate = true;
        for (int state = 0; state <= 130; state++)
            for (int slot = 0; slot <= 1823; slot++)
                for (int facing = 0; facing < 8; facing += 3)
                {
                    int expect = state == 3 && ((slot >= 481 && slot <= 576) || (slot >= 1201 && slot <= 1296)) ? slot - 1 : slot;
                    knightGate &= SlotRemap.ArtSlot(44, slot, state, facing, all) == expect;
                }
        Report(knightGate && SlotRemap.ArtSlot(44, 576, 106, 0, all) == 576 && SlotRemap.ArtSlot(44, 1296, 106, 0, all) == 1296,
            "Knight remap moves only state-3 requests 481-576 and 1201-1296; melee (state 106) keeps its first frames 576 and 1296");
        SlotBlock[] knightBlocks = UnitCatalog.Variants.Single(v => v.Key == "byzantine:cataphract").File.Blocks;
        SlotBlock mace = knightBlocks.Single(b => b.Name == "celebrate, mace"), lance = knightBlocks.Single(b => b.Name == "celebrate, lance");
        Report(mace.First == 480 && mace.Last == 575 && lance.First == 1200 && lance.Last == 1295,
            "Knight remap targets are exactly the catalog's celebrate blocks 480-575 and 1200-1295");

        // The Sentinel's frame for phase p, facing pair h, as unit_sentinel.py packs it: at the
        // requested slot 643 + 4 (p - 1) + h, except phase 12 of pairs 1-3 (the idle's 688-690).
        bool archer = true;
        for (int phase = 1; phase <= 12; phase++)
            for (int pair = 0; pair < 4; pair++)
            {
                int request = 639 + 4 * phase + pair; // during a pass (DEC:183878)
                archer &= SlotRemap.ArtSlot(18, request, 7, 0, all) == (request <= 687 ? request : request - 48);
            }
        Report(archer, "Archer celebrate (state 7) during a pass: requests 643-687 keep the Sentinel frame at the " +
            "requested slot; 688-690 (phase 12, facing pairs 1-3) draw 640-642");
        bool passEnd = true;
        for (int facing = 0; facing < 8; facing++)
        {
            int request = 640 + facing / 2; // end of a pass (DEC:183873)
            passEnd &= SlotRemap.ArtSlot(18, request, 7, facing, all) == 643 + facing / 2;
        }
        Report(passEnd, "Archer celebrate end of pass (640 + facing pair): every facing draws its own pair's phase 1 " +
            "(643-646), pair 3 (request 643, the same slot as pair 0's phase 1) by the live facing");
        bool live643 = true;
        for (int facing = 0; facing < 8; facing++)
        {
            live643 &= SlotRemap.ArtSlot(18, 643, 7, facing, all) == 643 + facing / 2 &&
                       SlotRemap.ArtSlot(18, 643, 7, facing, s => s != 643 + facing / 2) == 643;
            for (int state = 0; state <= 130; state++)
                if (state != 7) live643 &= SlotRemap.ArtSlot(18, 643, state, facing, all) == 643;
        }
        Report(live643 && SlotRemap.ArtSlot(18, 643, SlotRemap.EffectiveState(0, 7), 7, all) == 646,
            "Request 643 in state 7 draws phase 1 of the live facing pair (r_Direction / 2); other states keep 643, " +
            "and a missing frame keeps 643");
        Func<int, bool> asBuilt = s => !(s >= 640 && s <= 642);
        Report(SlotRemap.ArtSlot(18, 688, 7, 0, asBuilt) == 684 && SlotRemap.ArtSlot(18, 689, 7, 0, asBuilt) == 685 &&
               SlotRemap.ArtSlot(18, 690, 7, 0, asBuilt) == 686 && SlotRemap.ArtSlot(18, 641, 7, 0, asBuilt) == 644,
            "Without frames at 640-642 (the Sentinel atlas as built), phase 11 of the same facing pair (684-686) stands in for phase 12");
        bool archerGate = true;
        for (int state = 0; state <= 130; state++)
            for (int slot = 0; slot <= 1751; slot++)
                for (int facing = 0; facing < 8; facing++)
                {
                    int expect = slot >= 640 && slot <= 642 ? slot + 3
                        : state == 7 && slot >= 688 && slot <= 690 ? slot - 48
                        : state == 7 && slot == 643 ? 643 + facing / 2 : slot;
                    archerGate &= SlotRemap.ArtSlot(18, slot, state, facing, all) == expect;
                }
        Report(archerGate && SlotRemap.ArtSlot(18, 688, 8, 0, all) == 688 && SlotRemap.ArtSlot(18, 690, 11, 0, all) == 690,
            "Archer remap moves 640-642 (requested only at a celebrate pass end) in any state, and 643 and 688-690 only " +
            "in state 7; the idles (states 8 and 11) keep 688-690");
        bool carried = SlotRemap.EffectiveState(0, 3) == 3 && SlotRemap.EffectiveState(0, 7) == 7 &&
                       SlotRemap.EffectiveState(1, 3) == 1 && SlotRemap.EffectiveState(106, 3) == 106 &&
                       SlotRemap.EffectiveState(0, 0) == 0 &&
                       SlotRemap.ArtSlot(44, 576, SlotRemap.EffectiveState(0, 3), 0, all) == 575 &&
                       SlotRemap.ArtSlot(44, 576, SlotRemap.EffectiveState(106, 3), 0, all) == 576 &&
                       SlotRemap.ArtSlot(18, 689, SlotRemap.EffectiveState(0, 7), 0, all) == 641;
        Report(carried, "State 0 (deciding, writes no image) keeps the previous state's choice: a cheer's last frame " +
            "stays corrected until the next state paints; melee 576 is still its own");
        // Skirmisher (the Vanguard): in the alert idle (8) every loop B request draws loop A, and in
        // the relaxed idle (11) the end-of-pass frame (loop A's first frame) draws loop B's first pose.
        bool idles = true;
        for (int state = 0; state <= 130; state++)
            for (int slot = 0; slot <= 2427; slot++)
            {
                bool loopB = (slot >= 1112 && slot <= 1239) || (slot >= 1368 && slot <= 1495);
                bool endOfPass = (slot >= 984 && slot <= 991) || (slot >= 1240 && slot <= 1247);
                bool thrust = slot >= 512 && slot <= 639;
                int phase = (slot - 504) / 8, later = (phase + 4 - 1) % 16 + 1; // used only for 512-639
                int expect = state == 8 && loopB ? slot - 128 : state == 11 && endOfPass ? slot + 128 :
                    state == 107 && thrust ? 8 * later + 504 + (slot & 7) : slot;
                idles &= SlotRemap.ArtSlot(212, slot, state, slot & 7, all) == expect &&
                         SlotRemap.MayRemap(212, slot) == (loopB || endOfPass || thrust);
            }
        Report(idles && SlotRemap.ArtSlot(212, 1112, 8, 0, all) == 984 && SlotRemap.ArtSlot(212, 1495, 8, 7, all) == 1367 &&
               SlotRemap.ArtSlot(212, 1239, SlotRemap.EffectiveState(0, 8), 7, all) == 1111 &&
               SlotRemap.ArtSlot(212, 1300, 8, 4, all) == 1300 && SlotRemap.ArtSlot(212, 1112, 8, 0, none) == 1112,
            "Vanguard alert idle (state 8): every loop B request of either kit (1112-1239, 1368-1495) draws the same step of " +
            "loop A 128 slots earlier, also through state 0; loop A, the relaxed idle (11) and every other state stay native");
        Report(idles && SlotRemap.ArtSlot(212, 984, 11, 0, all) == 1112 && SlotRemap.ArtSlot(212, 1247, 11, 7, all) == 1375 &&
               SlotRemap.ArtSlot(212, 991, SlotRemap.EffectiveState(0, 11), 7, all) == 1119 &&
               SlotRemap.ArtSlot(212, 984, 8, 0, all) == 984 && SlotRemap.ArtSlot(212, 984, 7, 0, all) == 984 &&
               SlotRemap.ArtSlot(212, 984, 11, 0, none) == 984,
            "Vanguard relaxed idle (state 11): the one-update end-of-pass frame, loop A's first frame (984-991, 1240-1247), " +
            "draws loop B's first pose 128 slots later, also through state 0; alert and celebrate keep loop A's first frame");
        // Every request of one building-attack pass, then the end-of-pass frame: the hit sound's
        // phase 8 must show 12, and the drawn phases must still run in order round the loop.
        var drawnPass = Enumerable.Range(1, 16).Select(p => (SlotRemap.ArtSlot(212, 8 * p + 504 + 3, 107, 3, all) - 504 - 3) / 8).ToList();
        int endFrame = (SlotRemap.ArtSlot(212, 512 + 3, 107, 3, all) - 504 - 3) / 8;
        bool looped = drawnPass.Select((p, i) => i == 0 || p == drawnPass[i - 1] % 16 + 1).All(b => b);
        Report(idles && drawnPass[7] == 12 && drawnPass[0] == 5 && drawnPass[15] == 4 && endFrame == 5 && looped &&
               SlotRemap.ArtSlot(212, 568, 106, 0, all) == 568 && SlotRemap.ArtSlot(212, 568, 107, 0, none) == 568 &&
               SlotRemap.ArtSlot(212, 640, 107, 0, all) == 640 &&
               SlotRemap.ArtSlot(212, 568, SlotRemap.EffectiveState(0, 107), 0, all) == 600 &&
               SlotRemap.Describe(212, 107) == "building attack" && SlotRemap.Describe(212, 8) == "alert idle" &&
               SlotRemap.Describe(212, 11) == "relaxed idle end-of-pass" && SlotRemap.Describe(44, 3) == "celebrate",
            "Vanguard building attack (state 107): each thrust request (512-639) draws the phase 4 later round the 16, " +
            "so the hit sound's phase 8 shows the blade at full length (12), the loop keeps its order and the " +
            "end-of-pass frame shows 5; melee (106) and variant B stay native");
        bool otherFiles = true;
        foreach (int gm in UnitCatalog.CoveredGms().Where(g => g != 44 && g != 18 && g != 212))
            for (int state = 0; state <= 130; state++)
                for (int slot = 0; slot <= 2427; slot += 7)
                    otherFiles &= SlotRemap.ArtSlot(gm, slot, state, 0, all) == slot;
        Report(otherFiles && SlotRemap.ArtSlot(44, 500, 3, 0, none) == 500 && SlotRemap.ArtSlot(18, 689, 7, 0, none) == 689 &&
               SlotRemap.ArtSlot(18, 641, 7, 0, none) == 641,
            "No other sprite file is remapped, and a remap never picks a slot our atlas lacks");
        bool covered = true;
        foreach ((int gm, int maxSlot) in new[] { (18, 1751), (44, 1823), (212, 2427) })
            for (int state = 0; state <= 130; state++)
                for (int slot = 0; slot <= maxSlot; slot++)
                    for (int facing = 0; facing < 8; facing++)
                        covered &= SlotRemap.ArtSlot(gm, slot, state, facing, all) == slot || SlotRemap.MayRemap(gm, slot);
        Report(covered, "Every request a remap can move is one the sprite route re-checks when the AI state or facing changes");
    }

    // The Vanguard's occasional relaxed-idle clips (RelaxedIdle, IDLE_CLIPS.md).
    private static void CheckRelaxedIdle()
    {
        UnitVariant vanguard = UnitCatalog.Variants.Single(x => x.Key == "byzantine:vanguard");
        IdleClip[] clips = vanguard.IdleClips;
        bool layout = clips != null && clips.Length == 3 && vanguard.File.MaxSlot == 2427 && clips[0].First == 2428 &&
            clips[0].Kit == IdleKit.Javelin && clips[1].Kit == IdleKit.Sword && clips[2].Kit == IdleKit.Sword &&
            clips[2].Last == 3195 && vanguard.MaxArtSlot == VanguardAnimation.MaxSlot;
        for (int i = 0; layout && i < clips.Length; i++)
            layout &= clips[i].Last - clips[i].First + 1 == 256 && (i == 0 || clips[i].First == clips[i - 1].Last + 1) &&
                clips[i].Slot(1, 0) == clips[i].First && clips[i].Slot(32, 7) == clips[i].Last;
        Report(layout, "Relaxed idle: the Vanguard's clips fill whole 32-phase, 8-facing blocks from 2428: javelin spin " +
            "2428-2683, glance at the sword 2684-2939, practice swing 2940-3195");
        Report(UnitCatalog.Variants.Where(x => !ReferenceEquals(x, vanguard)).All(x => x.IdleClips == null &&
            x.MaxArtSlot == (x.Key == "byzantine:sentinel" ? SentinelSlots.MaxSlot :
                x.Key == "byzantine:fire_siphoner" ? FireSiphonerAnimation.MaxSlot : x.File.MaxSlot)),
            "Relaxed idle: Vanguard owns its optional clips; Sentinel and Fire Siphoner own their private animation banks");
        if (!layout) return;

        bool loopB = true;
        for (int slot = 0; slot <= 2427; slot++)
        {
            bool javelin = slot >= 984 && slot <= 1239, sword = slot >= 1240 && slot <= 1495;
            int phase = javelin ? (slot - 976) / 8 : sword ? (slot - 1232) / 8 : 0;
            bool got = RelaxedIdle.IsLoopB(slot, out IdleKit kit, out bool seam);
            loopB &= got == (phase >= 17) && (!got || (kit == (javelin ? IdleKit.Javelin : IdleKit.Sword) && seam == (phase == 17)));
        }
        Report(loopB, "Relaxed idle: loop B is phases 17-32 of both idle kits (1112-1239 with the javelin, 1368-1495 " +
            "without), and its seam is phase 17");

        IdleClip spin = clips[0];
        Func<int, Func<int, bool>> upTo = phases => s => s >= spin.First && s < spin.First + 8 * phases;
        bool measure = RelaxedIdle.MeasureLength(spin, upTo(32)) == 32 && RelaxedIdle.MeasureLength(spin, upTo(16)) == 16 &&
            RelaxedIdle.MeasureLength(spin, upTo(24)) == 0 && RelaxedIdle.MeasureLength(spin, upTo(20)) == 0 &&
            RelaxedIdle.MeasureLength(spin, upTo(15)) == 0 && RelaxedIdle.MeasureLength(spin, _ => false) == 0 &&
            RelaxedIdle.MeasureLength(spin, s => upTo(32)(s) && s != spin.Slot(9, 5)) == 0 &&
            RelaxedIdle.MeasureLength(spin, s => upTo(16)(s) || s == spin.Slot(30, 0)) == 0 &&
            RelaxedIdle.MeasureLength(clips[1], upTo(32)) == 0;
        Report(measure, "Relaxed idle: a clip plays only when it has exactly 16 or 32 phases (one or two whole passes of loop " +
            "B), complete in all 8 facings; other lengths, a gap or a stray later frame turn it off, and no clip counts another's frames");

        // A relaxed unit as the game drives it (SkirmisherUpdate case 11, DEC:213007-213041): loop B's
        // phases 17-32, one new image each, then one update of the end-of-pass frame (loop A's first
        // frame, here "phase 33"), pass after pass. Each image is drawn in the sprite hook's order: the
        // state-gated remap first, then a playing clip replaces it.
        static int Request(IdleKit kit, int phase, int facing) =>
            (kit == IdleKit.Javelin ? 976 : 1232) + 8 * (phase == 33 ? 1 : phase) + facing;
        int[] lengths = { 16, 32, 32 }; // the spin, the glance and the swing as hoplite-actions made them (abe580f)
        int Compose(RelaxedIdle.State s, int request, int state)
        {
            int remapped = SlotRemap.ArtSlot(SlotRemap.SkirmisherGm, request, state, request & 7, _ => true);
            int clipSlot = RelaxedIdle.ArtSlot(s, clips, lengths, request, state);
            return clipSlot != request ? clipSlot : remapped;
        }
        bool seams = true, order = true, timing = true, kits = true, recheck = true, endFrames = true, bothSword = false;
        var firstStarts = new HashSet<int>();
        int starts = 0;
        foreach (IdleKit kit in new[] { IdleKit.Javelin, IdleKit.Sword })
            for (int global = 1; global <= 40; global++)
            {
                var s = default(RelaxedIdle.State);
                int facing = global & 7, lastEnd = -1, clip = -1, shown = 0;
                var seen = new bool[clips.Length];
                for (int pass = 0; pass < 300; pass++)
                    for (int phase = 17; phase <= 33; phase++)
                    {
                        int request = Request(kit, phase, facing);
                        RelaxedIdle.Advance(ref s, clips, lengths, request, RelaxedIdle.RelaxedState, global);
                        int art = Compose(s, request, RelaxedIdle.RelaxedState);
                        recheck &= art == request || SlotRemap.MayRemap(SlotRemap.SkirmisherGm, request) || s.IsPlaying;
                        int c = Array.FindIndex(clips, x => art >= x.First && art <= x.Last);
                        if (phase == 33)
                        {
                            // Never loop A between passes: a clip's phase on show stays, else loop B's first pose.
                            endFrames &= clip >= 0 ? c == clip && (art - clips[c].First) / 8 + 1 == shown
                                                   : art == Request(kit, 17, facing);
                            continue;
                        }
                        if (c < 0)
                        {
                            kits &= art == request;
                            if (clip >= 0)
                            {
                                // Loop B's phase 17 comes straight after the clip's last phase: nothing held.
                                order &= phase == 17 && shown == lengths[clip];
                                clip = -1;
                                lastEnd = pass;
                            }
                            continue;
                        }
                        int p = (art - clips[c].First) / 8 + 1;
                        kits &= clips[c].Kit == kit && (art - clips[c].First) % 8 == facing;
                        if (clip < 0)
                        {
                            seams &= phase == 17 && p == 1;
                            int waited = pass - Math.Max(lastEnd, 0);
                            timing &= waited >= RelaxedIdle.MinWaitPasses && waited <= RelaxedIdle.MaxWaitPasses;
                            if (lastEnd < 0) firstStarts.Add(pass);
                            clip = c;
                            shown = 1;
                            starts++;
                            seen[c] = true;
                        }
                        else
                        {
                            // One phase per new image, on loop B's own phase counted round its 16.
                            order &= c == clip && p == shown + 1 && (p - 1) % 16 == phase - 17;
                            shown = p;
                        }
                    }
                if (kit == IdleKit.Sword) bothSword |= seen[1] && seen[2];
            }
        Report(seams && order && recheck, "Relaxed idle: a clip starts on loop B's seam with its phase 1, runs one phase per " +
            "native step on loop B's own phase, and loop B's phase 17 follows its last phase, so no frame is held or " +
            "doubled at either seam; every changed frame is re-checked each frame");
        Report(endFrames, "Relaxed idle: the end-of-pass frame between passes never shows loop A: it keeps a playing " +
            "clip's phase, and otherwise shows loop B's first pose, neither stepping nor ending a clip");
        Report(timing && starts > 1000, $"Relaxed idle: {starts} simulated clips each start after {RelaxedIdle.MinWaitPasses}-" +
            $"{RelaxedIdle.MaxWaitPasses} passes of loop B (6-16 s) since the last clip or since the unit relaxed");
        Report(kits && bothSword, "Relaxed idle: the javelin kit plays only the javelin spin and the sword kit both sword clips, " +
            "each in the facing the game requests");
        Report(firstStarts.Count >= 4, $"Relaxed idle: 80 units that relax together play their first clips on {firstStarts.Count} different passes");

        List<int> Trace(int global)
        {
            var s = default(RelaxedIdle.State);
            var drawn = new List<int>();
            for (int pass = 0; pass < 60; pass++)
                for (int phase = 17; phase <= 33; phase++)
                {
                    int request = Request(IdleKit.Sword, phase, 3);
                    RelaxedIdle.Advance(ref s, clips, lengths, request, RelaxedIdle.RelaxedState, global);
                    drawn.Add(Compose(s, request, RelaxedIdle.RelaxedState));
                }
            return drawn;
        }
        Report(Trace(77).SequenceEqual(Trace(77)) && !Trace(77).SequenceEqual(Trace(78)),
            "Relaxed idle: a unit's clips depend only on its global ID and its own requests");

        var t = default(RelaxedIdle.State);
        int request2 = 0;
        for (int step = 0; !t.IsPlaying && step < 16 * 20; step++)
        {
            request2 = Request(IdleKit.Javelin, 17 + step % 16, 2);
            RelaxedIdle.Advance(ref t, clips, lengths, request2, RelaxedIdle.RelaxedState, 5);
        }
        int swordRequest = Request(IdleKit.Sword, 18, 2);
        bool stops = t.IsPlaying && RelaxedIdle.ArtSlot(t, clips, lengths, request2, RelaxedIdle.RelaxedState) != request2 &&
            RelaxedIdle.ArtSlot(t, clips, lengths, request2, SlotRemap.EffectiveState(0, RelaxedIdle.RelaxedState)) != request2 &&
            RelaxedIdle.ArtSlot(t, clips, lengths, request2, 8) == request2 && RelaxedIdle.ArtSlot(t, clips, lengths, request2, 7) == request2 &&
            RelaxedIdle.ArtSlot(t, clips, lengths, swordRequest, RelaxedIdle.RelaxedState) == swordRequest;
        RelaxedIdle.State alert = t, kitChange = t, walk = t;
        RelaxedIdle.Advance(ref alert, clips, lengths, Request(IdleKit.Javelin, 18, 2), 8, 5);
        RelaxedIdle.Advance(ref kitChange, clips, lengths, swordRequest, RelaxedIdle.RelaxedState, 5);
        RelaxedIdle.Advance(ref walk, clips, lengths, 300, RelaxedIdle.RelaxedState, 5);
        stops &= !alert.IsPlaying && !kitChange.IsPlaying && !walk.IsPlaying;
        Report(stops, "Relaxed idle: alert (8), celebrate (7), a kit change or any other request stops a clip at once; " +
            "the update a unit spends deciding in state 0 keeps it");

        var still = default(RelaxedIdle.State);
        int loopBFrame = Request(IdleKit.Javelin, 21, 6), endFrame = Request(IdleKit.Javelin, 33, 6);
        bool transition = SlotRemap.MayRemap(SlotRemap.SkirmisherGm, loopBFrame) &&
            SlotRemap.MayRemap(SlotRemap.SkirmisherGm, endFrame) &&
            Compose(still, endFrame, RelaxedIdle.RelaxedState) == Request(IdleKit.Javelin, 17, 6) &&
            Compose(still, endFrame, 8) == endFrame &&
            Compose(t, Request(IdleKit.Javelin, 33, 2), RelaxedIdle.RelaxedState) == Compose(t, request2, RelaxedIdle.RelaxedState) &&
            SlotRemap.MayRemap(SlotRemap.SkirmisherGm, request2) &&
            Compose(still, loopBFrame, RelaxedIdle.RelaxedState) == loopBFrame &&
            Compose(still, loopBFrame, 8) == loopBFrame - 128 &&
            Compose(still, loopBFrame, SlotRemap.EffectiveState(0, 8)) == loopBFrame - 128 &&
            Compose(t, request2, RelaxedIdle.RelaxedState) == RelaxedIdle.ArtSlot(t, clips, lengths, request2, RelaxedIdle.RelaxedState) &&
            Compose(t, request2, RelaxedIdle.RelaxedState) > 2427 &&
            Compose(t, request2, 8) == request2 - 128 &&
            Compose(t, request2, SlotRemap.EffectiveState(0, RelaxedIdle.RelaxedState)) > 2427;
        Report(transition, "Vanguard relaxed to alert on the same image (an even-index unit keeps requesting loop B): the " +
            "drawn slot changes from loop B or a clip to loop A, and back again, and every such request (the end-of-pass " +
            "frame too) is one the per-frame re-check covers; state 0 keeps whichever was on show");

        bool off = true;
        foreach (int[] set in new[] { new[] { 0, 0, 0 }, new[] { 0, 16, 32 } })
            for (int global = 1; global <= 10; global++)
            {
                var s = default(RelaxedIdle.State);
                for (int pass = 0; pass < 100; pass++)
                    for (int phase = 17; phase <= 32; phase++)
                    {
                        int request = Request(IdleKit.Javelin, phase, 1);
                        RelaxedIdle.Advance(ref s, clips, set, request, RelaxedIdle.RelaxedState, global);
                        off &= RelaxedIdle.ArtSlot(s, clips, set, request, RelaxedIdle.RelaxedState) == request;
                    }
            }
        var bare = default(RelaxedIdle.State);
        RelaxedIdle.Advance(ref bare, null, null, 1112, RelaxedIdle.RelaxedState, 1);
        off &= !bare.IsPlaying && RelaxedIdle.ArtSlot(bare, null, null, 1112, RelaxedIdle.RelaxedState) == 1112;
        Report(off, "Relaxed idle: a kit whose clips are missing, or a unit without clips, keeps the native loop B");

        string line = RelaxedIdle.Describe("Vanguard", clips, new[] { 16, 0, 0 },
            s => (s >= spin.First && s < spin.First + 8 * 16) || s == clips[1].First + 20);
        Report(line.Contains("javelin spin 16 phases") &&
            line.Contains("glance at the sword off (not 16 or 32 whole phases in all 8 facings)") &&
            line.Contains("practice swing not in the atlas"),
            "Relaxed idle: the startup log line gives each clip's phases, or says it is off or not in the atlas");
    }

    // Vanguards dig and fill moats again (the author, 2026-09-29); 0.1.24-0.1.29 withheld it.
    private static void CheckMoatRule(string units)
    {
        bool numbers = MoatRule.DigCommand == 6 && MoatRule.FillCommand == 7 && MoatRule.NoMoatCommand == 3;
        for (int value = -1; value <= 200; value++)
            numbers &= MoatRule.IsMoatCommand(value) == (value == 6 || value == 7) &&
                       MoatRule.IsMoatState(value) == (value == 124 || value == 125 || value == 12 || value == 13);
        Report(numbers, "Moat numbers: dig and fill are commands 6 and 7, states 124 and 125 (aliases 12 and 13), move here is 3");

        string src = Path.Combine(units, "src");
        var sources = Directory.GetFiles(src, "*.cs").Select(File.ReadAllText).ToList();
        Report(!File.Exists(Path.Combine(src, "VanguardMoatGuard.cs")) &&
               File.Exists(Path.Combine(src, "VanguardMoatGuard.cs.bak.v0.1.29")) &&
               sources.All(s => !s.Contains("VanguardMoatGuard") || s.Contains("retired as VanguardMoatGuard.cs.bak.v0.1.29")) &&
               sources.All(s => !Regex.IsMatch(s, @"r_AI_LastIssuedTribeCommand\s*=[^=]") && !s.Contains("WithholdMoatOrders") &&
                                !s.Contains("StopVanguardMoatWork")),
            "Vanguards dig: the moat guard is out of the build (VanguardMoatGuard.cs.bak.v0.1.29) and no source writes a " +
            "unit's tribe command, so tagged Vanguards take dig and fill orders as their Skirmisher carrier does");
    }

    /// <summary>
    /// The separate ByzantineVanguardBalance plugin (and the live-slice probe) bind four private members
    /// of this plugin by name and signature; a change there turns their exact-ID work off.
    /// </summary>
    private static void CheckBalanceAbi(string built)
    {
        using var md = new Md(built);
        MetadataReader r = md.Reader;
        TypeDefinition plugin = md.FindType("ByzantineUnits", "UnitsPlugin");
        TypeDefinition placement = md.FindType("ByzantineUnits", "UnitPlacement");
        TypeDefinition variant = md.FindType("ByzantineUnits", "UnitVariant");
        bool field = plugin.GetFields().Select(h => r.GetFieldDefinition(h)).Any(f =>
            r.GetString(f.Name) == "placement" && (f.Attributes & System.Reflection.FieldAttributes.Static) != 0 &&
            f.DecodeSignature(new SignatureNames(md), null) == "ByzantineUnits.UnitPlacement");
        bool ready = placement.GetProperties().Select(h => r.GetPropertyDefinition(h)).Any(p =>
            r.GetString(p.Name) == "IsReady" && p.DecodeSignature(new SignatureNames(md), null).ReturnType == "bool");
        var readTags = placement.GetMethods().Select(h => r.GetMethodDefinition(h))
            .Where(m => r.GetString(m.Name) == "TryReadTag").ToList();
        bool readTag = readTags.Count == 1 && (readTags[0].Attributes & System.Reflection.MethodAttributes.Static) == 0 &&
            md.Signature(readTags[0]) == "bool(int,int&,ByzantineUnits.UnitVariant&,int&,int&)";
        bool key = variant.GetProperties().Select(h => r.GetPropertyDefinition(h)).Any(p =>
            r.GetString(p.Name) == "Key" && p.DecodeSignature(new SignatureNames(md), null).ReturnType == "string");
        Report(field && ready && readTag && key,
            "ByzantineVanguardBalance ABI kept: static UnitsPlugin.placement, UnitPlacement.IsReady, one " +
            "TryReadTag(int, out int, out UnitVariant, out int, out int) and UnitVariant.Key" +
            (readTags.Count == 1 ? "" : $" (TryReadTag overloads: {readTags.Count})") +
            (readTags.Count == 1 && !readTag ? " (found: " + md.Signature(readTags[0]) + ")" : ""));
    }

    /// <summary>Type names for field and property signatures, as Md's own provider gives them.</summary>
    private sealed class SignatureNames : ISignatureTypeProvider<string, object>
    {
        private readonly Md md;
        public SignatureNames(Md md) => this.md = md;
        public string GetPrimitiveType(PrimitiveTypeCode code) => code switch
        {
            PrimitiveTypeCode.Boolean => "bool", PrimitiveTypeCode.Int32 => "int", PrimitiveTypeCode.String => "string",
            PrimitiveTypeCode.Void => "void", _ => code.ToString(),
        };
        public string GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind) =>
            md.FullName(reader.GetTypeDefinition(handle));
        public string GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind) =>
            md.TypeReferenceName(handle);
        public string GetTypeFromSpecification(MetadataReader reader, object context, TypeSpecificationHandle handle, byte rawTypeKind) => "spec";
        public string GetSZArrayType(string element) => element + "[]";
        public string GetArrayType(string element, ArrayShape shape) => element + "[]";
        public string GetByReferenceType(string element) => element + "&";
        public string GetPointerType(string element) => element + "*";
        public string GetPinnedType(string element) => element;
        public string GetModifiedType(string modifier, string unmodified, bool isRequired) => unmodified;
        public string GetGenericInstantiation(string generic, System.Collections.Immutable.ImmutableArray<string> arguments) =>
            generic + "<" + string.Join(",", arguments) + ">";
        public string GetGenericTypeParameter(object context, int index) => "!" + index;
        public string GetGenericMethodParameter(object context, int index) => "!!" + index;
        public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr";
    }

    // The Icon Bearer's aura (AuraRule, IconBearerAura, FireDamageHook, AuraRing).
    private static void CheckAuraRule()
    {
        Report(AuraRule.RadiusTiles == 11 && AuraRule.FinePerTile == 8 && AuraRule.RadiusFine == 88 &&
               AuraRule.ArrowDamagePercent == 70 && AuraRule.FireDamagePercent == 70 && !AuraRule.CrossbowBolts,
            "Icon Bearer aura: 11 tiles (88 fine units, the Fire Thrower's attack range), arrows and fire 30% less, bolts unchanged");
        Report(AuraRule.InRange(88, 0) && AuraRule.InRange(0, -88) && !AuraRule.InRange(89, 0) &&
               AuraRule.InRange(62, 62) && !AuraRule.InRange(63, 63) && AuraRule.InRange(-52, 70) && !AuraRule.InRange(-53, 71),
            "Icon Bearer aura: a circle on fine positions (88 in, 89 out; 62,62 in, 63,63 out), as the native range check");
        Report(AuraRule.Scale(100, 70) == 70 && AuraRule.Scale(10, 70) == 7 && AuraRule.Scale(3, 70) == 2 &&
               AuraRule.Scale(1, 70) == 1 && AuraRule.Scale(0, 70) == 0 && AuraRule.Scale(-5, 70) == -5 &&
               AuraRule.Scale(int.MaxValue, 70) == (int)(((long)int.MaxValue * 70 + 50) / 100) &&
               AuraRule.Scale(50, 100) == 50,
            "Icon Bearer aura: a hit is rounded to nearest, never below 1, never above itself; 0 and negative hits stay");
        var expected = new Dictionary<int, AuraHit>
        {
            [0x01] = AuraHit.Arrow, [0x18] = AuraHit.Arrow, [0x07] = AuraHit.Bolt, [0x19] = AuraHit.Bolt,
            [0x08] = AuraHit.Fire, [0x09] = AuraHit.Fire, [0x20] = AuraHit.Fire, [0x24] = AuraHit.Fire, [0x25] = AuraHit.Fire,
        };
        bool classes = AuraRule.Classify(0x14, 1) == AuraHit.Fire && AuraRule.Classify(0x14, 0) == AuraHit.None;
        for (int type = 0; type <= 0x40; type++)
            if (type != 0x14)
                classes &= AuraRule.Classify(type, 0) == (expected.TryGetValue(type, out AuraHit hit) ? hit : AuraHit.None) &&
                           AuraRule.Classify(type, 1) == AuraRule.Classify(type, 0);
        Report(classes, "Icon Bearer aura: arrows are types 1 and 0x18, bolts 7 and 0x19, fire the fire ballista (0x14 with " +
            "+0xE4 = 1), oil, fire objects, embers and pots; a plain ballista, stones, rocks and lances are unchanged");
        Report(AuraRule.PercentFor(AuraHit.Arrow) == 70 && AuraRule.PercentFor(AuraHit.Fire) == 70 &&
               AuraRule.PercentFor(AuraHit.Bolt) == 100 && AuraRule.PercentFor(AuraHit.None) == 100,
            "Icon Bearer aura: arrows and fire take 70% of the hit, bolts and everything else 100%");
        var sources = new[] { new AuraSource(1, 1000, 1000), new AuraSource(1, 1060, 1000), new AuraSource(2, 2000, 2000) };
        Report(AuraRule.Covers(sources, 1, 1000 + 88, 1000) && AuraRule.Covers(sources, 1, 1060 + 88, 1000) &&
               !AuraRule.Covers(sources, 1, 1060 + 89, 1000) && !AuraRule.Covers(sources, 2, 1000, 1000) &&
               AuraRule.Covers(sources, 2, 2000, 2088) && !AuraRule.Covers(sources, 3, 2000, 2000) &&
               !AuraRule.Covers(null, 1, 1000, 1000) && !AuraRule.Covers(new AuraSource[0], 1, 1000, 1000),
            "Icon Bearer aura: only the Icon Bearer's own player's units, within any of his Icon Bearers, the bearer included");
        int twice = AuraRule.Covers(sources, 1, 1030, 1000) ? AuraRule.Scale(100, AuraRule.ArrowDamagePercent) : 100;
        Report(twice == 70, "Icon Bearer aura: in range of two Icon Bearers a unit still takes 70%, not 49% (no stacking)");
    }

    private static void CheckRingGeometry()
    {
        bool mapping = true;
        for (int x = -3; x <= 3; x++)
            for (int y = -3; y <= 3; y++)
            {
                // A cell centre is Grid.CellToWorld(x, y) + (0, 0.25) (MainControls.getCellCentre).
                mapping &= Near(RingGeometry.WorldX(x + 0.5, y + 0.5), (x - y) / 2.0) &&
                           Near(RingGeometry.WorldY(x + 0.5, y + 0.5), (x + y) / 4.0 + 0.25);
                RingGeometry.ToCell(RingGeometry.WorldX(x + 0.3, y + 0.8), RingGeometry.WorldY(x + 0.3, y + 0.8), out double u, out double v);
                mapping &= Near(u, x + 0.3) && Near(v, y + 0.8);
            }
        mapping &= Near(RingGeometry.WorldX(1, 0), 0.5) && Near(RingGeometry.WorldY(1, 0), 0.25) &&
                   Near(RingGeometry.WorldX(0, 1), -0.5) && Near(RingGeometry.WorldY(0, 1), 0.25);
        Report(mapping, "Aura circle: cell to world is ((u - v) / 2, (u + v) / 4), a cell centre is the game's cell centre, and back");

        var pieces = new List<RingGeometry.Piece>();
        double u0 = 150.37, v0 = 221.81, r = AuraRule.RadiusTiles;
        RingGeometry.Build(u0, v0, r, 256, pieces);
        bool inCells = pieces.Count > 256, joined = true, onCircle = true;
        double minX = double.MaxValue, maxX = double.MinValue, minY = double.MaxValue, maxY = double.MinValue;
        var cells = new HashSet<(int, int)>();
        for (int i = 0; i < pieces.Count; i++)
        {
            RingGeometry.Piece p = pieces[i];
            const double e = 1e-9;
            inCells &= p.U0 >= p.CellX - e && p.U0 <= p.CellX + 1 + e && p.U1 >= p.CellX - e && p.U1 <= p.CellX + 1 + e &&
                       p.V0 >= p.CellY - e && p.V0 <= p.CellY + 1 + e && p.V1 >= p.CellY - e && p.V1 <= p.CellY + 1 + e;
            RingGeometry.Piece next = pieces[(i + 1) % pieces.Count];
            joined &= Near(p.U1, next.U0) && Near(p.V1, next.V0);
            double d = Math.Sqrt((p.U0 - u0) * (p.U0 - u0) + (p.V0 - v0) * (p.V0 - v0));
            onCircle &= d <= r + 1e-9 && d >= r * Math.Cos(Math.PI / 256) - 1e-9;
            double x = RingGeometry.WorldX(p.U0, p.V0) - RingGeometry.WorldX(u0, v0);
            double y = RingGeometry.WorldY(p.U0, p.V0) - RingGeometry.WorldY(u0, v0);
            minX = Math.Min(minX, x); maxX = Math.Max(maxX, x); minY = Math.Min(minY, y); maxY = Math.Max(maxY, y);
            cells.Add((p.CellX, p.CellY));
        }
        Report(inCells && joined && onCircle,
            $"Aura circle: {pieces.Count} pieces, each inside one cell (cut at every tile edge), end to end, on the {r}-tile circle");
        double half = r * Math.Sqrt(2) / 2;
        Report(Math.Abs(maxX - half) < 0.01 && Math.Abs(minX + half) < 0.01 && Math.Abs(maxY - half / 2) < 0.01 && Math.Abs(minY + half / 2) < 0.01,
            $"Aura circle: on screen an ellipse {2 * half:0.00} x {half:0.00} world units for {r} tiles (x {minX:0.00}..{maxX:0.00}, y {minY:0.00}..{maxY:0.00})");
        Report(cells.Count >= 4 * (int)r && cells.Count <= 8 * ((int)r + 1),
            $"Aura circle: crosses {cells.Count} cells, the tiles along an {r}-tile circle");
    }

    private static bool Near(double a, double b) => Math.Abs(a - b) < 1e-9;

    private static void CheckAuraSources(string units)
    {
        string aura = File.ReadAllText(Path.Combine(units, "src", "IconBearerAura.cs"));
        string hook = File.ReadAllText(Path.Combine(units, "src", "FireDamageHook.cs"));
        string ring = File.ReadAllText(Path.Combine(units, "src", "AuraRing.cs"));
        string placement = File.ReadAllText(Path.Combine(units, "src", "UnitPlacement.cs"));
        string plugin = File.ReadAllText(Path.Combine(units, "src", "UnitsPlugin.cs"));
        string driver = File.ReadAllText(Path.Combine(units, "src", "UnitsDriver.cs"));
        Report(aura.Contains("UnitR3EventHooks.OnUnitTakeProjectileDamage.Observable.Subscribe(OnHitFrame)") &&
               aura.Contains("UnitR3EventHooks.OnUnitTakeProjectileDamageEx.Observable.Subscribe(OnHitDamage)") &&
               aura.Contains("frame = args.Phase == EventHookPhase.Pre ? args : null;") &&
               aura.Contains("int victim = current.AttackedUnitId, projectileId = current.ProjectileId;") &&
               aura.Contains("if (args.AttackedUnitId != victim || args.ProjectileId != projectileId) idMismatches++;") &&
               aura.Contains("args.Damage = AuraRule.Scale(args.Damage, percent);"),
            "Icon Bearer aura: a projectile hit is judged by the IDs the native function received (the plain Pre event), " +
            "and only the Ex event's Damage is scaled; disagreeing Ex IDs are counted");
        Report(aura.Contains("return !GameNetworkAPI.IsMultiplayerGame();") &&
               Regex.Matches(aura, @"!Enabled").Count >= 2 && aura.Contains("if (disposed || !placement.IsReady) return false;"),
            "Icon Bearer aura: off in multiplayer and until the exact-ID save route is ready");
        Report(Regex.Matches(aura, @"catch \(Exception ex\)").Count >= 3 &&
               aura.Contains("GameTimeManagerAPI.Instance.OnTick += tickHandler;") &&
               aura.Contains("GameTimeManagerAPI.Instance.OnTick -= tickHandler;"),
            "Icon Bearer aura: no exception reaches the native damage or tick code; the tick handler is removed on dispose");
        Report(placement.Contains("internal unsafe void CollectIconBearers(List<AuraSource> into)") &&
               placement.Contains("!identities.TryGet((int)unit.r_GlobalId, out UnitVariant variant) ||") &&
               placement.Contains("!ReferenceEquals(variant, IconBearer)) continue;") &&
               placement.Contains("(int)unit.r_UnitChimp != IconBearer.Chimp || unit.r_AliveState != AliveState.IsAlive ||"),
            "Icon Bearer aura: sources are live units whose exact global ID is tagged as an Icon Bearer and that are still his carrier");
        Report(hook.Contains("NativeGuard.RequirePinnedDll(imageBase);") &&
               hook.Contains("NativeGuard.RequireImageBytes(image, FunctionRva, 256, FunctionSha256,") &&
               hook.Contains("if (!Enumerable.SequenceEqual(live, SiteBytes))") &&
               hook.Contains("(ulong)unit != record + UnitArrayOffset) { aura?.CountBurnRejected(); return; }") &&
               hook.Contains("FailureMode = TransactionFailureMode.RollbackAndThrow,") &&
               hook.Contains("Registers = X64SmartCPUContextRegs.Volatile | X64SmartCPUContextRegs.RBX,") &&
               hook.Contains("HookTarget.FromRva(SiteRva)") && hook.Contains("registers->RCX = (uint)scaled;"),
            "Aura fire hook: the DLL's SHA-256, the fire routine's bytes and the unpatched site are checked first, each burn's " +
            "unit must resolve through TryGetUnitById to the hooked record, and only ECX, this burn, is changed");
        Report(hook.Contains("if (registers == null) return;") && hook.Contains("aura?.TryScaleBurn((int)id, ref scaled);") &&
               Regex.IsMatch(hook, @"catch \(Exception ex\)\s*\{\s*try\s*\{.*?\}\s*catch \{ /\* Nothing may reach the native routine\. \*/ \}",
                   RegexOptions.Singleline) &&
               aura.Contains("try { log.LogWarning(message + \" \" + ex); }"),
            "Shared fire hook: optional aura composes with exact Siphoner resistance; no exception, even from logging, reaches native code");
        Report(ring.Contains("RowBase + RowStride * tile.row + GroundSlot") && ring.Contains("RowBase = -20000, RowStride = 49, GroundSlot = 1") &&
               ring.Contains("tile == null || tile.buildingHeight > 0f") && ring.Contains("failed = true;"),
            "Aura circle: each piece in its tile row's ground slot (-20000 + 49 x row + 1, under that row's units), never on buildings; " +
            "any failure turns only the circle off");
        Report(plugin.Contains("if (auraEnabled) StartAura(logSource, libraryHandle, originalImage);") &&
               plugin.Contains("fireHook = new FireDamageHook(logSource, aura, placement, libraryHandle, originalImage);") &&
               Regex.Matches(plugin, @"StopAura\(\);").Count == 2 &&
               plugin.Contains("}, () => { auraRing?.LateTick(); siphonFlames?.LateTick(); });") &&
               driver.Contains("private void LateUpdate() => lateTick?.Invoke();"),
            "Icon Bearer aura: started with the identity route, removed on a failed start, the circle drawn after the game's Update");
    }

    /// <summary>The native guard values against the installed CrusaderDE.dll (NativeGuard, FireDamageHook, VanguardPitchScoop).</summary>
    private static void CheckFireSite(string game, string units)
    {
        string hook = File.ReadAllText(Path.Combine(units, "src", "FireDamageHook.cs"));
        string scoop = File.ReadAllText(Path.Combine(units, "src", "VanguardPitchScoop.cs"));
        Match hash = Regex.Match(hook, "FunctionSha256 = \"([0-9a-f]{64})\"");
        Match dllPin = Regex.Match(File.ReadAllText(Path.Combine(units, "src", "NativeGuard.cs")), "CrusaderDllSha256 = \"([0-9A-F]{64})\"");
        Match soundHash = Regex.Match(scoop, "SoundSha256 = \"([0-9a-f]{64})\"");
        Match redrawHash = Regex.Match(scoop, "RedrawSha256 = \"([0-9a-f]{64})\"");
        Match scoopRvas = Regex.Match(scoop, @"SoundRva = 0x([0-9A-F]+), RedrawRva = 0x([0-9A-F]+), RedrawContextRva = 0x([0-9A-F]+);");
        Match rvas = Regex.Match(hook, @"FunctionRva = 0x([0-9A-F]+), SiteRva = 0x([0-9A-F]+), UnitManagerRva = 0x([0-9A-F]+);");
        Match bytes = Regex.Match(hook, @"SiteBytes =\s*\{(.*?)\};", RegexOptions.Singleline);
        string dll = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
        if (!hash.Success || !dllPin.Success || !rvas.Success || !bytes.Success || !soundHash.Success || !redrawHash.Success ||
            !scoopRvas.Success || !File.Exists(dll))
        {
            Fail("Native guards: guard values or CrusaderDE.dll not found");
            return;
        }
        byte[] site = Regex.Matches(Regex.Replace(bytes.Groups[1].Value, @"//[^\n]*", ""), @"0x([0-9A-F]{2})")
            .Select(m => Convert.ToByte(m.Groups[1].Value, 16)).ToArray();
        int functionRva = Convert.ToInt32(rvas.Groups[1].Value, 16), siteRva = Convert.ToInt32(rvas.Groups[2].Value, 16);
        byte[] file = File.ReadAllBytes(dll);
        string dllHash = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(file));
        Console.WriteLine($"INFO CrusaderDE.dll SHA-256 {dllHash}");
        Report(dllHash == dllPin.Groups[1].Value,
            $"Aura fire hook: the installed CrusaderDE.dll is the build the hook is pinned to ({dllPin.Groups[1].Value[..12]}...)");
        int pe = BitConverter.ToInt32(file, 0x3C);
        int sections = BitConverter.ToUInt16(file, pe + 6), optional = BitConverter.ToUInt16(file, pe + 20);
        int text = -1, textVa = 0, textRaw = 0, textSize = 0;
        for (int i = 0; i < sections; i++)
        {
            int at = pe + 24 + optional + 40 * i;
            if (Encoding.ASCII.GetString(file, at, 8).TrimEnd('\0') != ".text") continue;
            text = i;
            textVa = BitConverter.ToInt32(file, at + 12);
            textSize = BitConverter.ToInt32(file, at + 16);
            textRaw = BitConverter.ToInt32(file, at + 20);
        }
        if (text < 0) { Fail("Aura fire hook: no .text section in CrusaderDE.dll"); return; }
        byte[] function = file.Skip(textRaw + functionRva - textVa).Take(256).ToArray();
        string functionHash = Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(function)).ToLowerInvariant();
        byte[] live = file.Skip(textRaw + siteRva - textVa).Take(site.Length).ToArray();
        byte[] body = file.Skip(textRaw).Take(textSize).ToArray();
        int Count(byte[] needle)
        {
            int n = 0;
            for (int i = 0; i + needle.Length <= body.Length; i++)
                if (body.AsSpan(i, needle.Length).SequenceEqual(needle)) n++;
            return n;
        }
        byte[] seSite = { 0x41, 0x8B, 0xC8, 0xD1, 0xE9 };
        int seRva = -1;
        for (int i = 0; i + seSite.Length <= body.Length; i++)
            if (body.AsSpan(i, seSite.Length).SequenceEqual(seSite)) { seRva = textVa + i; break; }
        Report(functionHash == hash.Groups[1].Value,
            $"Aura fire hook: the fire routine's first 256 bytes at RVA 0x{functionRva:X} hash as the hook expects ({functionHash[..12]}...)");
        Report(site.Length == 17 && live.SequenceEqual(site) && Count(site) == 1,
            $"Aura fire hook: RVA 0x{siteRva:X} holds the HP subtraction ({BitConverter.ToString(site)}), once in .text");
        Report(Count(seSite) == 1 && seRva >= functionRva && seRva + 14 <= siteRva,
            $"Aura fire hook: the Script Extender's fire hook pattern (41 8B C8 D1 E9) is at RVA 0x{seRva:X}, once, and its 14-byte " +
            "patch ends before our site");
        string HashAt(int rva, int length) => Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(
            file.Skip(textRaw + rva - textVa).Take(length).ToArray())).ToLowerInvariant();
        int soundRva = Convert.ToInt32(scoopRvas.Groups[1].Value, 16), redrawRva = Convert.ToInt32(scoopRvas.Groups[2].Value, 16);
        Report(soundRva == 0x2960 && redrawRva == 0xE3B90 && Convert.ToInt32(scoopRvas.Groups[3].Value, 16) == 0x60AD660 &&
               HashAt(soundRva, 48) == soundHash.Groups[1].Value && HashAt(redrawRva, 64) == redrawHash.Groups[1].Value,
            "Pitch scoop: the sound call FUN_180002960 (sound manager 0x1864C4490 ignored, DEC:1486-1490) and the tile redraw " +
            "FUN_1800E3B90 (context 0x1860AD660, DEC:215794) hash as the scoop expects");
    }

    // Vanguards scoop up enemy pitch as the Demolisher does (PitchScoopRule, VanguardPitchScoop).
    private static void CheckPitchScoopRule(string game)
    {
        Report(PitchScoopRule.ScoopState == 0x82 && PitchScoopRule.WalkState == 101 && PitchScoopRule.Delay == 3 &&
               PitchScoopRule.Dormant == 1 && PitchScoopRule.PartScooped == 10 && PitchScoopRule.Removed == -1 &&
               PitchScoopRule.HalfPass == 2 && PitchScoopRule.LastPass == 5 && PitchScoopRule.SoundCounter == 5 &&
               PitchScoopRule.Demolisher == 0x55 && PitchScoopRule.Skirmisher == 0x52,
            "Pitch scoop: state 0x82, delay 3, pitch 1 -> 10 at pass 2 and -> -1 at pass 5, the sound at counter 5, the " +
            "Demolisher's numbers (FUN_18017CF50)");
        bool idle = true;
        for (int state = -1; state <= 300; state++)
            idle &= PitchScoopRule.IsIdle(state) == (state == 0 || state == 8 || state == 11) &&
                    PitchScoopRule.IsScoopable(state) == (state == 1 || state == 10) &&
                    PitchScoopRule.IsMoatCommand(state) == (state == 6 || state == 7);
        Report(idle, "Pitch scoop: he starts from idle 0, 8 or 11 (not during moat work) or walking, on dormant or part-scooped pitch");

        bool slots = true, endFrames = true;
        for (int facing = 0; facing < 8; facing++)
            for (int counter = 0; counter < 16; counter++)
            {
                int slot = PitchScoopRule.Image(facing, counter, out int phase, out bool end) - 1;
                slots &= slot >= 768 && slot <= 887 && slot % 8 == facing;
                endFrames &= end == (counter == 15) && (end ? slot == 768 + facing : phase == 15 - counter);
            }
        Report(slots && endFrames, "Pitch scoop: every frame is in the Vanguard's installed dig and fill block, slots 768-887, " +
            "played 15 down to 1 as the fill table, with phase 1's frame at the end of a pass");

        bool passes = true;
        foreach (int state in new[] { 0, 1, 2, 3, 10, -1 })
            for (int pass = 1; pass <= 6; pass++)
            {
                bool keep = PitchScoopRule.AfterPass(pass, true, state, out int next, out bool changed);
                bool expectKeep = pass < 5;
                int expectNext = pass == 2 && state == 1 ? 10 : pass >= 5 && state == 10 ? -1 : state;
                passes &= keep == expectKeep && next == expectNext && changed == (expectNext != state);
                passes &= PitchScoopRule.AfterPass(pass, false, state, out _, out bool none) == (pass < 5 && pass != 2) && !none;
            }
        Report(passes, "Pitch scoop: pass 2 turns dormant pitch part-scooped, pass 5 removes part-scooped pitch and ends " +
            "the scoop, other passes change nothing, and a vanished pitch ends it at the next check");

        // One tile at the unit loop's pace: the counter steps every Delay + 1 updates.
        int pitch = 1, updates = 0, sounds = 0, partAt = -1, goneAt = -1, counter2 = 0, passNo = 0, wait = 0;
        bool sounded = false, scooping = true;
        while (scooping && updates < 1000)
        {
            updates++;
            if (counter2 == PitchScoopRule.SoundCounter) { if (!sounded) { sounded = true; sounds++; } } else sounded = false;
            PitchScoopRule.Image(0, counter2, out _, out bool end);
            if (end)
            {
                counter2 = 0;
                passNo++;
                scooping = PitchScoopRule.AfterPass(passNo, true, pitch, out int next, out bool changed);
                if (changed && next == 10) partAt = updates;
                if (changed && next == -1) goneAt = updates;
                if (changed) pitch = next;
                continue;
            }
            if (++wait > PitchScoopRule.Delay) { wait = 0; counter2++; }
        }
        Report(pitch == -1 && sounds == 5 && partAt > 100 && partAt < 140 && goneAt > 280 && goneAt < 320,
            $"Pitch scoop: at the loop's pace a tile turns part-scooped after {partAt} updates and is removed after {goneAt} " +
            $"(about 7.5 s at 40 a second), with {sounds} dig sounds, one a pass");

        string dll = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
        if (!File.Exists(dll)) { Fail("Pitch scoop: CrusaderDE.dll not found"); return; }
        byte[] file = File.ReadAllBytes(dll);
        int pe = BitConverter.ToInt32(file, 0x3C);
        int count = BitConverter.ToUInt16(file, pe + 6), optional = BitConverter.ToUInt16(file, pe + 20);
        byte[] At(int rva, int length)
        {
            for (int i = 0; i < count; i++)
            {
                int header = pe + 24 + optional + 40 * i;
                int va = BitConverter.ToInt32(file, header + 12), raw = BitConverter.ToInt32(file, header + 20);
                int size = BitConverter.ToInt32(file, header + 16);
                if (rva >= va && rva + length <= va + size) return file.Skip(raw + rva - va).Take(length).ToArray();
            }
            return null;
        }
        byte[] fill = At(0x32E360, 16), order = At(0x3124D0, 256);
        bool tables = fill != null && order != null && Enumerable.Range(0, 16).All(i => (sbyte)fill[i] == PitchScoopRule.Fill[i]);
        for (int direction = 0; tables && direction < 8; direction++)
            for (int k = 0; k < 8; k++)
                tables &= BitConverter.ToInt32(order, (direction * 8 + k) * 4) == PitchScoopRule.NeighbourDirection(direction, k);
        Report(tables, "Pitch scoop: the fill table (RVA 0x32E360) and the neighbour order (RVA 0x3124D0: ahead, then " +
            "fanning out, behind last) match the installed CrusaderDE.dll");
    }

    private static void CheckPitchScoopSources(string units)
    {
        string scoop = File.ReadAllText(Path.Combine(units, "src", "VanguardPitchScoop.cs"));
        string guard = File.ReadAllText(Path.Combine(units, "src", "NativeGuard.cs"));
        string fire = File.ReadAllText(Path.Combine(units, "src", "FireDamageHook.cs"));
        Report(guard.Contains("CrusaderDllSha256 = \"FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2\"") &&
               fire.Contains("NativeGuard.RequirePinnedDll(imageBase);") &&
               fire.Contains("NativeGuard.RequireImageBytes(image, FunctionRva, 256, FunctionSha256, \"the fire routine\");"),
            "Native guard: the aura's fire hook and the pitch scoop share one CrusaderDE.dll pin (FBCB9319...)");
        string plugin = File.ReadAllText(Path.Combine(units, "src", "UnitsPlugin.cs"));
        Report(scoop.Contains("if (!drive || !tagged || scoop == null || !scoop.Scooping)") &&
               scoop.Contains("Reset(id, unit, \"stranded\",") &&
               scoop.Contains("catch (Exception ex) { Recover(id, unit, \"step\", ex); }") &&
               scoop.Contains("unit->r_AIState = PitchScoopRule.DecideState;") &&
               scoop.Contains("subscriptions.Add(MapLoaderR3EventHooks.OnLoadSave.Observable.Subscribe(_ => clearRequested = true));"),
            "Pitch scoop: a unit in state 0x82 without a live scoop (a loaded game, the switch off, a lost tag, an error) " +
            "goes back to idle, state 0, with one log line");
        Report(scoop.Contains("if (GameNetworkAPI.IsMultiplayerGame())") && scoop.Contains("bool drive = enabled && placement.IsReady;") &&
               scoop.Contains("(int)units[index].r_UnitChimp != PitchScoopRule.Skirmisher") &&
               scoop.Contains("placement.IsTagged(unit->r_GlobalId, UnitPlacement.Vanguard)"),
            "Pitch scoop: singleplayer only, exact tagged Vanguards only, and nothing written in multiplayer");
        Report(scoop.Contains("NativeGuard.RequirePinnedDll(imageBase);") &&
               scoop.Contains("NativeGuard.RequireImageBytes(image, SoundRva, 48, SoundSha256,") &&
               scoop.Contains("NativeGuard.RequireImageBytes(image, RedrawRva, 64, RedrawSha256,"),
            "Pitch scoop: the native sound and redraw calls are made only on the pinned CrusaderDE.dll with their bytes checked");
        Report(plugin.Contains("scoopPitch = Config.Bind(\"Vanguard\", \"ScoopPitch\", true,") &&
               plugin.Contains("StartPitchScoop(logSource, libraryHandle, originalImage);") &&
               plugin.Contains("pitchScoop = new VanguardPitchScoop(logSource, placement, false, libraryHandle, originalImage);") &&
               plugin.Contains("pitchScoop?.Dispose();"),
            "Pitch scoop: config [Vanguard] ScoopPitch; with it off or the native calls unavailable, only the idle sweep runs");
    }

    /// <summary>
    /// The byte offset of each field of a Pack=1 sequential struct in the Script Extender, from its
    /// metadata: primitive sizes, enum underlying types and fixed buffers' declared sizes.
    /// </summary>
    private static Dictionary<string, int> StructOffsets(Md md, string ns, string name)
    {
        MetadataReader r = md.Reader;
        TypeDefinition type = md.FindType(ns, name);
        var offsets = new Dictionary<string, int>(StringComparer.Ordinal);
        int offset = 0;
        foreach (FieldDefinitionHandle h in type.GetFields())
        {
            FieldDefinition field = r.GetFieldDefinition(h);
            if ((field.Attributes & System.Reflection.FieldAttributes.Static) != 0) continue;
            offsets[r.GetString(field.Name)] = offset;
            offset += field.DecodeSignature(new SizeProvider(md), null);
        }
        offsets["<size>"] = offset;
        return offsets;
    }

    private sealed class SizeProvider : ISignatureTypeProvider<int, object>
    {
        private readonly Md md;
        public SizeProvider(Md md) => this.md = md;
        public int GetPrimitiveType(PrimitiveTypeCode code) => code switch
        {
            PrimitiveTypeCode.Boolean or PrimitiveTypeCode.Byte or PrimitiveTypeCode.SByte => 1,
            PrimitiveTypeCode.Char or PrimitiveTypeCode.Int16 or PrimitiveTypeCode.UInt16 => 2,
            PrimitiveTypeCode.Int32 or PrimitiveTypeCode.UInt32 or PrimitiveTypeCode.Single => 4,
            PrimitiveTypeCode.Int64 or PrimitiveTypeCode.UInt64 or PrimitiveTypeCode.Double or
                PrimitiveTypeCode.IntPtr or PrimitiveTypeCode.UIntPtr => 8,
            _ => throw new InvalidDataException("unsized field type " + code),
        };
        public int GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind)
        {
            TypeDefinition type = reader.GetTypeDefinition(handle);
            TypeLayout layout = type.GetLayout();
            if (!layout.IsDefault && layout.Size > 0) return layout.Size; // a fixed buffer
            foreach (FieldDefinitionHandle h in type.GetFields())
            {
                FieldDefinition field = reader.GetFieldDefinition(h);
                if (reader.GetString(field.Name) == "value__") return field.DecodeSignature(this, null); // an enum
            }
            throw new InvalidDataException("unsized value type " + md.FullName(type));
        }
        public int GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind) =>
            throw new InvalidDataException("field of another assembly's type: " + md.TypeReferenceName(handle));
        public int GetTypeFromSpecification(MetadataReader reader, object context, TypeSpecificationHandle handle, byte rawTypeKind) =>
            throw new InvalidDataException("generic field type");
        public int GetSZArrayType(int element) => 8;
        public int GetArrayType(int element, ArrayShape shape) => 8;
        public int GetByReferenceType(int element) => 8;
        public int GetPointerType(int element) => 8;
        public int GetPinnedType(int element) => element;
        public int GetModifiedType(int modifier, int unmodified, bool isRequired) => unmodified;
        public int GetGenericInstantiation(int generic, System.Collections.Immutable.ImmutableArray<int> arguments) =>
            throw new InvalidDataException("generic field type");
        public int GetGenericTypeParameter(object context, int index) => throw new InvalidDataException("generic field type");
        public int GetGenericMethodParameter(object context, int index) => throw new InvalidDataException("generic field type");
        public int GetFunctionPointerType(MethodSignature<int> signature) => 8;
    }

    private static bool Rejects(byte[] data)
    {
        try { new UnitIdentities().Load(data); return false; }
        catch (InvalidDataException) { return true; }
    }

    private static byte[] Payload(int version, int count, params (int Global, string Key, string Loadout)[] entries) =>
        Payload(version, count, 0x4E555A42, entries);

    private static byte[] Payload(int version, int count, (int Global, string Key, string Loadout) entry, int magic) =>
        Payload(version, count, magic, new[] { entry });

    private static byte[] Payload(int version, int count, int magic, (int Global, string Key, string Loadout)[] entries)
    {
        using var stream = new MemoryStream();
        using var writer = new BinaryWriter(stream);
        writer.Write(magic);
        writer.Write(version);
        writer.Write(count);
        foreach ((int global, string key, string loadout) in entries)
        {
            writer.Write(global);
            writer.Write((byte)key.Length);
            writer.Write(Encoding.ASCII.GetBytes(key));
            writer.Write((byte)loadout.Length);
            writer.Write(Encoding.ASCII.GetBytes(loadout));
        }
        writer.Flush();
        return stream.ToArray();
    }

    // 2. Separation ------------------------------------------------------------------------------------

    private static void CheckSeparation(string units)
    {
        Report(UnitCatalog.SaveKey == "ByzantineUnits.Identities" &&
               UnitCatalog.SaveKey.IndexOfAny(Path.GetInvalidFileNameChars()) < 0,
            $"Save key {UnitCatalog.SaveKey} is file-system safe (the Script Extender stores _SE_ModData_<key>.msgpack)");
        string preview = Path.GetFullPath(Path.Combine(units, "..", "preview", "src"));
        string expansion = Path.GetFullPath(Path.Combine(units, "..", "..", "..", "ranger-sprite-prototype"));
        var others = new List<(string Owner, string Literal)>();
        if (Directory.Exists(preview))
            foreach (string file in Directory.GetFiles(preview, "*.cs"))
                others.AddRange(Literals(file).Select(l => ("ByzantinePreview", l)));
        else Fail("ByzantinePreview sources not found at " + preview);
        foreach (string dir in new[] { "runtime", "runtime-research", "ui-research" })
        {
            string path = Path.Combine(expansion, dir);
            if (Directory.Exists(path))
                foreach (string file in Directory.GetFiles(path, "*.cs"))
                    others.AddRange(Literals(file).Select(l => ("RangerPrototype", l)));
        }
        Report(others.Any(o => o.Literal == "ByzantinePreview.Hoplite") && others.Any(o => o.Literal == "ByzantinePreview"),
            "ByzantinePreview sources scanned (its save key ByzantinePreview.Hoplite and GUID ByzantinePreview found)");
        // Preview intentionally reflects the public editor-menu bridge in this assembly. Its
        // assembly/type names are not save keys, plugin GUID declarations, or sprite prefixes.
        var bridgeNames = new HashSet<string>(StringComparer.Ordinal) {
            "ByzantineUnits", "ByzantineUnits.ByzantineEditorMenuApi",
            "ByzantineUnits.ByzantineCheerApi", "ByzantineUnits.ByzantineVoiceApi"
        };
        var clash = others.Where(o => (o.Literal.StartsWith("ByzantineUnits", StringComparison.Ordinal) ||
                                       o.Literal == UnitCatalog.SaveKey) &&
                                      !(o.Owner == "ByzantinePreview" && bridgeNames.Contains(o.Literal))).ToList();
        Report(clash.Count == 0, $"No string in ByzantinePreview or the Expansion mod ({others.Count} literals) " +
            "reuses our save key, GUID or sprite prefix outside the editor bridge" +
            (clash.Count == 0 ? "" : ": " + string.Join("; ", clash)));
        var theirKeys = others.Where(o => o.Literal.StartsWith("ByzantinePreview", StringComparison.Ordinal) ||
                                          o.Literal.StartsWith("RangerPrototype", StringComparison.Ordinal))
            .Select(o => o.Literal).Distinct().OrderBy(x => x, StringComparer.Ordinal).ToList();
        Console.WriteLine("INFO their identifiers: " + string.Join(", ", theirKeys));
    }

    private static IEnumerable<string> Literals(string file) =>
        Regex.Matches(File.ReadAllText(file), "\"((?:[^\"\\\\\\r\\n]|\\\\.)*)\"").Select(m => m.Groups[1].Value);

    // 3. Script Extender and game -----------------------------------------------------------------------

    private static void CheckExtender(Md se, string extenderDir)
    {
        string version = "?";
        try
        {
            using JsonDocument info = JsonDocument.Parse(File.ReadAllText(Path.Combine(extenderDir, "info.json")));
            version = info.RootElement.GetProperty("Version").GetString();
        }
        catch (Exception ex) { Fail("Script Extender info.json unreadable: " + ex.Message); }
        Console.WriteLine($"INFO Script Extender version {version}");

        var guids = new List<string>();
        foreach (TypeDefinitionHandle th in se.Reader.TypeDefinitions)
            foreach (CustomAttributeHandle ch in se.Reader.GetTypeDefinition(th).GetCustomAttributes())
            {
                string attribute = se.DescribeAttribute(se.Reader.GetCustomAttribute(ch));
                if (attribute.StartsWith("BepInEx.BepInPlugin(", StringComparison.Ordinal)) guids.Add(attribute);
            }
        Report(guids.Any(g => g.StartsWith("BepInEx.BepInPlugin(000shcdese|", StringComparison.Ordinal)),
            "SHCDESE: BepInPlugin GUID is 000shcdese");

        TypeDefinition library = se.FindType("SHCDESE.API.LowLevel", "CrusaderLibrary");
        Report(library.GetEvents().Any(h => se.Reader.GetString(se.Reader.GetEventDefinition(h).Name) == "LibraryLoaded"),
            "SHCDESE: CrusaderLibrary.LibraryLoaded event");
        TypeDefinition save = se.FindType("SHCDESE.API", "ModSaveDataAPI");
        var saveMethods = save.GetMethods().Select(h => se.Reader.GetString(se.Reader.GetMethodDefinition(h).Name)).ToHashSet();
        Report(saveMethods.Contains("RegisterModDataHandler") && saveMethods.Contains("UnregisterModDataHandler"),
            "SHCDESE: ModSaveDataAPI.RegisterModDataHandler and UnregisterModDataHandler");
        TypeDefinition hooks = se.FindType("SHCDESE.EventAPI", "UnitR3EventHooks");
        foreach (string name in new[] { "OnUnitCreate", "OnUnitDelete", "OnUnitUnityVisualSpawn",
                     "OnUnitUnityVisualInterpolate", "OnUnitUnityVisualRemove" })
            Report(se.HasField(hooks, name, true), $"SHCDESE: UnitR3EventHooks.{name}");
        TypeDefinition manager = se.FindType("SHCDESE.API", "GameUnitManagerAPI");
        Report(manager.GetMethods().Any(h => se.Reader.GetString(se.Reader.GetMethodDefinition(h).Name) == "TryGetUnitById"),
            "SHCDESE: GameUnitManagerAPI.TryGetUnitById");
        // The moat numbers (MoatRule), kept matched to the Script Extender's order codes.
        Dictionary<string, long> orders = se.EnumValues("SHCDESE.Interop.Enums", "TribeAICommand");
        Report(orders.TryGetValue("DigMoatTileId", out long dig) && dig == MoatRule.DigCommand &&
               orders.TryGetValue("MoveHerePosition", out long move) && move == MoatRule.NoMoatCommand,
            $"SHCDESE: TribeAICommand.DigMoatTileId = {MoatRule.DigCommand} and MoveHerePosition = {MoatRule.NoMoatCommand}");

        // The Icon Bearer's aura (IconBearerAura, FireDamageHook).
        foreach (string name in new[] { "OnUnitTakeProjectileDamage", "OnUnitTakeProjectileDamageEx" })
            Report(se.HasField(hooks, name, true), $"SHCDESE: UnitR3EventHooks.{name}");
        Report(Members(se, se.FindType("SHCDESE.EventAPI.Units", "UnitTakeDamageByProjectileEventArgs"))
                   .IsSupersetOf(new[] { "AttackedUnitId", "ProjectileId", "Phase" }) &&
               Members(se, se.FindType("SHCDESE.EventAPI.Units", "UnitTakeDamageByProjectileExEventArgs"))
                   .IsSupersetOf(new[] { "AttackedUnitId", "ProjectileId", "Damage", "Phase" }),
            "SHCDESE: the projectile damage args (AttackedUnitId, ProjectileId; Ex also Damage)");
        TypeDefinition loader = se.FindType("SHCDESE.EventAPI", "MapLoaderR3EventHooks");
        Report(new[] { "OnUnloadMap", "OnLoadMap", "OnLoadSave", "OnStartMap" }.All(n => se.HasField(loader, n, true)),
            "SHCDESE: MapLoaderR3EventHooks.OnUnloadMap, OnLoadMap, OnLoadSave and OnStartMap");
        Report(Members(se, se.FindType("SHCDESE.API", "GameTimeManagerAPI")).Contains("OnTick"),
            "SHCDESE: GameTimeManagerAPI.OnTick");
        Report(Members(se, se.FindType("SHCDESE.API", "GameProjectileManagerAPI")).IsSupersetOf(new[] { "TryGetProjectileById", "IsValidId" }),
            "SHCDESE: GameProjectileManagerAPI.TryGetProjectileById and IsValidId");
        TypeDefinition projectile = se.FindType("SHCDESE.Interop", "GameProjectile");
        Report(se.HasField(projectile, "r_ProjectileType", false) && se.HasField(projectile, "N0000545F", false),
            "SHCDESE: GameProjectile.r_ProjectileType and N0000545F (+0xE4, the fire ballista's word)");
        TypeDefinition unitType = se.FindType("SHCDESE.Interop", "GameUnit");
        Report(new[] { "r_CurrentWorldPositionX", "r_CurrentWorldPositionY", "r_ControllableForPlayerId", "r_IsKilledByProjectile", "r_AliveState" }
                .All(n => se.HasField(unitType, n, false)) &&
            unitType.GetFields().Select(h => se.Reader.GetFieldDefinition(h)).Single(f => se.Reader.GetString(f.Name) == "r_ControllableForPlayerId").DecodeSignature(new SignatureNames(se), null) == "UInt16" &&
            unitType.GetFields().Select(h => se.Reader.GetFieldDefinition(h)).Single(f => se.Reader.GetString(f.Name) == "r_IsKilledByProjectile").DecodeSignature(new SignatureNames(se), null) == "UInt16",
            "SHCDESE: GameUnit fine position, exact UInt16 owner/projectile words and alive state");
        Dictionary<string, long> slots = se.EnumValues("SHCDESE.Interop", "GameUnitManager");
        Report(slots.TryGetValue("FirstLiveUnitId", out long firstId) && firstId == 1 &&
               slots.TryGetValue("LastLiveUnitId", out long lastId) && lastId == 9999 &&
               slots.TryGetValue("UnitRecordByteSize", out long record) && record == 0x490,
            "SHCDESE: GameUnitManager unit IDs 1-9999, records of 0x490 bytes (the fire hook's unit arithmetic)");
        Dictionary<string, long> types = se.EnumValues("SHCDESE.Interop.Enums", "ProjectileType");
        var named = new Dictionary<string, int>
        {
            ["ArcherArrow"] = AuraRule.ArcherArrow, ["UnkMissile24"] = AuraRule.BowMissile,
            ["CrossbowBolt"] = AuraRule.CrossbowBolt, ["Brazier2"] = AuraRule.BoltMissile,
            ["BallistaBolt"] = AuraRule.BallistaBolt, ["EngineerLava"] = AuraRule.EngineerLava,
            ["StaticFire"] = AuraRule.StaticFire, ["RockChipsFire1"] = AuraRule.RockChipsFire,
            ["GrenadierGrenade"] = AuraRule.GrenadierGrenade, ["ArabBallistaBolt"] = AuraRule.ArabBallistaBolt,
        };
        Report(named.All(p => types.TryGetValue(p.Key, out long v) && v == p.Value),
            "SHCDESE: ProjectileType values the aura sorts (" + string.Join(", ", named.Select(p => $"{p.Key} {p.Value:X2}")) + ")");

        // The pitch scoop (VanguardPitchScoop) writes these fields as the Demolisher's handler does; each
        // must sit at the native offset the decompile shows (unit record base 0x1867E8A5C, 0x490 bytes).
        Dictionary<string, int> unitAt = StructOffsets(se, "SHCDESE.Interop", "GameUnit");
        var nativeOffsets = new Dictionary<string, int>
        {
            ["r_AnimationFrame"] = 0x00, ["r_SpriteAnimationGroup"] = 0x04, ["N000000FE"] = 0x2C, ["N0000005B"] = 0x40,
            ["r_CurrentSpriteAnimationFrame"] = 0x44, ["r_Direction"] = 0x50, ["r_AliveState"] = 0x88, ["r_UnitChimp"] = 0x8A,
            ["r_ControllableForPlayerId"] = 0x92, ["r_GlobalId"] = 0x94,
            ["r_CurrentWorldPositionX"] = 0xB2, ["r_CurrentWorldPositionY"] = 0xB4, ["r_CurrentTilePositionX"] = 0xC0,
            ["r_CurrentTilePositionY"] = 0xC2, ["r_CurrentPositionTileId"] = 0xD0, ["r_TargetTilePositionX2"] = 0xE8,
            ["r_TargetTilePositionY2"] = 0xEA, ["r_PathPlanStateBitFlags"] = 0xF2, ["r_CurrentPathPlanIndex"] = 0xF6,
            ["r_PathPlanLength"] = 0xF8, ["r_SelectedConnectionRecordId"] = 0x290, ["r_IsKilledByProjectile"] = 0x29C,
            ["r_AnimationTimer"] = 0x2AC, ["r_MovementDirection"] = 0x2B0, ["r_SpeedBonus"] = 0x2BA, ["r_AIState"] = 0x2BC,
            ["N000000AB"] = 0x2C0, ["r_TimeSinceDeathTicker"] = 0x2C4, ["r_AI_LastIssuedTribeCommand"] = 0x398,
            ["<size>"] = 0x490,
        };
        var misplaced = nativeOffsets.Where(p => !unitAt.TryGetValue(p.Key, out int o) || o != p.Value)
            .Select(p => $"{p.Key} at 0x{(unitAt.TryGetValue(p.Key, out int o) ? o : -1):X}, not 0x{p.Value:X}").ToList();
        Report(misplaced.Count == 0, $"SHCDESE: {nativeOffsets.Count - 1} GameUnit fields the scoop and the aura use sit at the " +
            "native offsets, in a 0x490-byte record" + (misplaced.Count == 0 ? "" : ": " + string.Join("; ", misplaced)));
        Dictionary<string, int> pitchAt = StructOffsets(se, "SHCDESE.Interop", "GamePitchDescriptor");
        Report(pitchAt.TryGetValue("OwnerId", out int ownerAt) && ownerAt == 4 && pitchAt["TileX"] == 6 && pitchAt["TileY"] == 8 &&
               pitchAt["State"] == 0xC && pitchAt["<size>"] == 20,
            "SHCDESE: GamePitchDescriptor owner +4, tile +6/+8, state +0xC, 20 bytes: the native record's +8, +0xA/+0xC and " +
            "+0x10 (DEC:215317, 215791, 215793), the Script Extender's view starting 4 bytes in");
        Report(Members(se, se.FindType("SHCDESE.API", "GameTileManagerAPI")).IsSupersetOf(new[] { "GetTileUnitId",
                   "GetPackedNeighborTileDeltas", "GetTileVectorFromId", "GetTileId", "IsValidTileId", "HasTilePropertyFlag" }) &&
               Members(se, se.FindType("SHCDESE.API", "GamePitchManagerAPI")).IsSupersetOf(new[] { "GetPitchArrayAsSpan", "TryGetPitchById" }) &&
               Members(se, se.FindType("SHCDESE.API", "GamePlayerManagerAPI")).Contains("IsPlayerAlliedTo") &&
               Members(se, se.FindType("SHCDESE.API", "GameUnitManagerAPI")).Contains("MoveToTile") &&
               se.EnumValues("SHCDESE.Interop.Enums", "TilePropertyFlag").TryGetValue("PitchTrap", out long trap) && trap == 8,
            "SHCDESE: the tile, pitch, team and move-order members the scoop uses, and TilePropertyFlag.PitchTrap = 8 " +
            "(the native tests logic flag 8, DEC:215300)");

        Dictionary<string, long> gm = se.EnumValues("SHCDESE.Interop", "GM");
        Dictionary<string, long> chimps = se.EnumValues("SHCDESE.Interop", "eChimps");
        foreach (UnitVariant v in UnitCatalog.Variants.Where(x => x.Loadout == null || x.Loadout == UnitCatalog.DanishAxe))
        {
            Report(gm.TryGetValue(v.File.GmName, out long g) && g == v.File.Gm, $"SHCDESE: GM.{v.File.GmName} = {v.File.Gm} ({v.Unit})");
            Report(chimps.TryGetValue(v.ChimpName, out long c) && c == v.Chimp, $"SHCDESE: eChimps.{v.ChimpName} = {v.Chimp} ({v.Unit})");
        }
    }

    private static void CheckGame(Md csharp)
    {
        ExpectMethod(csharp, "", "SpriteMapping", "SetBodySprite", true, "void(UnityEngine.SpriteRenderer,int,int,int,bool,int,int)");
        ExpectMethod(csharp, "", "spriteLoader", "GetGMSprite", false, "UnityEngine.Sprite(Enums/GM,int,bool)");
        ExpectMethod(csharp, "", "EngineInterface", "StartMapperItem", true, "int(int)");
        ExpectMethod(csharp, "", "EngineInterface", "PlaceMapperItem", true, "void(int,int,int,int,int,bool,bool,int)");
        ExpectMethod(csharp, "", "EditorDirector", "placeBuildingInteraction", false, "void(Enums/eMappers)");
        TypeDefinition engine = csharp.FindType("", "EngineInterface");
        Report(engine.GetFields().Select(h => csharp.Reader.GetFieldDefinition(h)).Any(f =>
                csharp.Reader.GetString(f.Name) == "threadLock" &&
                (f.Attributes & System.Reflection.FieldAttributes.Static) != 0 &&
                (f.Attributes & System.Reflection.FieldAttributes.FieldAccessMask) == System.Reflection.FieldAttributes.Private),
            "Assembly-CSharp: private static EngineInterface.threadLock (engine-locked identity reads)");
        Report(csharp.HasField(csharp.FindType("", "spriteLoader"), "instance", true), "Assembly-CSharp: static spriteLoader.instance");
        Report(csharp.HasField(csharp.FindType("CrusaderDE", "MainViewModel"), "instance", true),
            "Assembly-CSharp: static CrusaderDE.MainViewModel.instance (read by reflection)");
        TypeDefinition map = csharp.FindType("", "GameMap");
        Report(csharp.HasField(map, "mouseCursorGO", false) && csharp.HasField(map, "mouseCursorGO2", false),
            "Assembly-CSharp: GameMap.mouseCursorGO and mouseCursorGO2 (editor cursor renderers, read by reflection)");

        // The aura circle (AuraRing).
        Report(csharp.HasField(map, "chimps", false) && csharp.HasField(map, "instance", true) &&
               Members(csharp, map).IsSupersetOf(new[] { "getMapTile", "getPivotOffset" }),
            "Assembly-CSharp: GameMap.instance, chimps (read by reflection), getMapTile and getPivotOffset (read by reflection)");
        ExpectMethod(csharp, "", "GameMap", "getMapTile", false, "GameMapTile(int,int)");
        TypeDefinition tile = csharp.FindType("", "GameMapTile");
        Report(new[] { "row", "height", "buildingHeight" }.All(n => csharp.HasField(tile, n, false)),
            "Assembly-CSharp: GameMapTile.row, height and buildingHeight");
        Report(csharp.HasField(csharp.FindType("", "Chimp"), "position", false) &&
               csharp.HasField(csharp.FindType("", "Chimp"), "yOffset1", false) &&
               new[] { "sprRenderer", "mapX", "mapY" }.All(n => csharp.HasField(csharp.FindType("", "GameSprite"), n, false)),
            "Assembly-CSharp: Chimp.position and yOffset1, GameSprite.sprRenderer, mapX and mapY");
        TypeDefinition play = csharp.FindType("", "EngineInterface/PlayState");
        Report(new[] { "numSelectedChimps", "selectedChimps", "selectedChimpTypes" }.All(n => csharp.HasField(play, n, false)) &&
               Members(csharp, csharp.FindType("", "GameData")).IsSupersetOf(new[] { "Instance", "lastGameState" }),
            "Assembly-CSharp: GameData.Instance.lastGameState and the PlayState selection arrays");
        Report(csharp.EnumValues("", "Enums/eSFX").TryGetValue("FX_MOAT_DIG", out long dig) && dig == PitchScoopRule.DigSound,
            $"Assembly-CSharp: Enums.eSFX.FX_MOAT_DIG = 0x{PitchScoopRule.DigSound:X}, the sound the scoop plays once a pass");
        TypeDefinition zoom = csharp.FindType("", "PerfectPixelWithZoom");
        Report(csharp.HasField(zoom, "instance", true) && Members(csharp, zoom).Contains("getZoom") &&
               csharp.HasField(csharp.FindType("", "spriteLoader"), "plainMaterials", false),
            "Assembly-CSharp: PerfectPixelWithZoom.instance.getZoom and spriteLoader.plainMaterials");

        Dictionary<string, long> mappers = csharp.EnumValues("", "Enums/eMappers");
        Dictionary<string, long> chimps = csharp.EnumValues("", "Enums/eChimps");
        Dictionary<string, long> gm = csharp.EnumValues("", "Enums/GM");
        List<List<object>> registrations = csharp.CallArguments(csharp.FindType("", "spriteLoader"), "addGMFile");
        Report(registrations.Count > 100, $"Assembly-CSharp: {registrations.Count} spriteLoader.addGMFile registrations read from IL");
        foreach (UnitVariant v in UnitCatalog.Variants.Where(x => x.Loadout == null || x.Loadout == UnitCatalog.DanishAxe))
        {
            Report(mappers.TryGetValue(v.MapperName, out long m) && m == v.Mapper,
                $"Assembly-CSharp: Enums.eMappers.{v.MapperName} = {v.Mapper} ({v.Unit} button)");
            Report(chimps.TryGetValue(v.ChimpName, out long c) && c == v.Chimp, $"Assembly-CSharp: Enums.eChimps.{v.ChimpName} = {v.Chimp}");
            Report(gm.TryGetValue(v.File.GmName, out long g) && g == v.File.Gm, $"Assembly-CSharp: Enums.GM.{v.File.GmName} = {v.File.Gm}");
            List<object> call = registrations.FirstOrDefault(r => r.Contains(v.File.Name));
            int at = call?.IndexOf(v.File.Name) ?? -1;
            bool matches = at >= 1 && at + 1 < call.Count && call[at - 1] is int max && max == v.File.MaxSlot &&
                           call[at + 1] is int file && file == v.File.Gm;
            Report(matches, $"Assembly-CSharp: addGMFile({v.File.MaxSlot}, \"{v.File.Name}\", {v.File.Gm}) registers slots 0-{v.File.MaxSlot}" +
                (matches || call == null ? "" : " (found: " + string.Join(", ", call) + ")"));
        }
    }

    /// <summary>The names of a type's fields, properties, methods and events.</summary>
    private static HashSet<string> Members(Md md, TypeDefinition type)
    {
        MetadataReader r = md.Reader;
        var names = new HashSet<string>(StringComparer.Ordinal);
        foreach (FieldDefinitionHandle h in type.GetFields()) names.Add(r.GetString(r.GetFieldDefinition(h).Name));
        foreach (PropertyDefinitionHandle h in type.GetProperties()) names.Add(r.GetString(r.GetPropertyDefinition(h).Name));
        foreach (MethodDefinitionHandle h in type.GetMethods()) names.Add(r.GetString(r.GetMethodDefinition(h).Name));
        foreach (EventDefinitionHandle h in type.GetEvents()) names.Add(r.GetString(r.GetEventDefinition(h).Name));
        // Inherited members (EventHookBase.Phase) come from the base type in the same assembly.
        if (type.BaseType.Kind == HandleKind.TypeDefinition)
            names.UnionWith(Members(md, r.GetTypeDefinition((TypeDefinitionHandle)type.BaseType)));
        return names;
    }

    private static void ExpectMethod(Md md, string ns, string type, string name, bool isStatic, string signature)
    {
        TypeDefinition definition = md.FindType(ns, type);
        var matches = definition.GetMethods().Select(h => md.Reader.GetMethodDefinition(h))
            .Where(m => md.Reader.GetString(m.Name) == name).ToList();
        bool found = matches.Any(m => md.Signature(m) == signature &&
            ((m.Attributes & System.Reflection.MethodAttributes.Static) != 0) == isStatic &&
            (m.Attributes & System.Reflection.MethodAttributes.MemberAccessMask) == System.Reflection.MethodAttributes.Public);
        Report(found, $"{Path.GetFileName(md.Path)}: public {(isStatic ? "static " : "")}{type}.{name} {signature}" +
            (found ? "" : " (found: " + string.Join("; ", matches.Select(md.Signature)) + ")"));
    }

    // 4. Built assembly -------------------------------------------------------------------------------

    private static void CheckBuiltAssembly(string path, string[] searchDirs, string expectedVersion)
    {
        using var md = new Md(path);
        MetadataReader r = md.Reader;
        var resolved = new Dictionary<string, Md>(StringComparer.OrdinalIgnoreCase);
        try
        {
            foreach (AssemblyReferenceHandle h in r.AssemblyReferences)
            {
                AssemblyReference reference = r.GetAssemblyReference(h);
                string name = r.GetString(reference.Name);
                string file = searchDirs.Select(d => Path.Combine(d, name + ".dll")).FirstOrDefault(File.Exists);
                if (file == null) { Fail($"reference {name} {reference.Version}: not found in the game install"); continue; }
                var target = new Md(file);
                resolved[name] = target;
                Version actual = target.Reader.GetAssemblyDefinition().Version;
                Report(actual >= reference.Version,
                    $"reference {name} {reference.Version} -> {Path.GetRelativePath(Path.GetDirectoryName(searchDirs[0])!, file)} {actual}");
            }

            int members = 0, missing = 0;
            foreach (MemberReferenceHandle h in r.MemberReferences)
            {
                MemberReference member = r.GetMemberReference(h);
                if (member.Parent.Kind != HandleKind.TypeReference) continue;
                string memberName = r.GetString(member.Name);
                if (!TryTypeScope(r, (TypeReferenceHandle)member.Parent, out string asm, out string ns, out string type)) continue;
                if (!resolved.TryGetValue(asm, out Md target) || IsFramework(asm)) continue;
                members++;
                if (!target.TryFindTypeFollowingForwards(ns, type, resolved, out Md owner, out TypeDefinition definition))
                {
                    missing++;
                    Fail($"member {asm}:{ns}.{type}::{memberName}: type not found");
                    continue;
                }
                bool isMethod = member.GetKind() == MemberReferenceKind.Method;
                string signature = isMethod ? md.ReferenceSignature(member) : "(field)";
                bool exists = isMethod
                    ? definition.GetMethods().Any(m => owner.Reader.GetString(owner.Reader.GetMethodDefinition(m).Name) == memberName
                        && owner.Signature(owner.Reader.GetMethodDefinition(m)) == signature)
                    : definition.GetFields().Any(f => owner.Reader.GetString(owner.Reader.GetFieldDefinition(f).Name) == memberName);
                if (!exists)
                {
                    missing++;
                    Fail($"member {asm}:{ns}.{type}::{memberName} {signature}: not found");
                }
            }
            Report(missing == 0, $"{members} game/loader member references resolve by name and signature");

            var attributes = new List<string>();
            foreach (TypeDefinitionHandle th in r.TypeDefinitions)
                foreach (CustomAttributeHandle ch in r.GetTypeDefinition(th).GetCustomAttributes())
                    attributes.Add(md.DescribeAttribute(r.GetCustomAttribute(ch)));
            Report(attributes.Contains($"BepInEx.BepInPlugin(ByzantineUnits|Byzantine units|{expectedVersion})"),
                $"BepInPlugin(ByzantineUnits, {expectedVersion}), the version in info.json");
            Report(attributes.Any(a => a.StartsWith("BepInEx.BepInDependency(000shcdese", StringComparison.Ordinal)),
                "BepInDependency(000shcdese)");
        }
        finally
        {
            foreach (Md target in resolved.Values) target.Dispose();
        }
    }

    private static bool IsFramework(string assembly) =>
        assembly is "mscorlib" or "System" or "System.Core" or "netstandard";

    private static bool TryTypeScope(MetadataReader r, TypeReferenceHandle handle, out string assembly, out string ns, out string type)
    {
        TypeReference reference = r.GetTypeReference(handle);
        type = r.GetString(reference.Name);
        ns = r.GetString(reference.Namespace);
        assembly = null;
        if (reference.ResolutionScope.Kind == HandleKind.TypeReference)
        {
            if (!TryTypeScope(r, (TypeReferenceHandle)reference.ResolutionScope, out assembly, out string outerNs, out string outer))
                return false;
            ns = outerNs;
            type = outer + "/" + type;
            return true;
        }
        if (reference.ResolutionScope.Kind != HandleKind.AssemblyReference) return false;
        assembly = r.GetString(r.GetAssemblyReference((AssemblyReferenceHandle)reference.ResolutionScope).Name);
        return true;
    }

    /// <summary>The Unity-bound hooks cannot run offline; assert the lines that carry the safety rules.</summary>
    private static void CheckSourceGuards(string units)
    {
        string sprites = File.ReadAllText(Path.Combine(units, "src", "UnitSprites.cs"));
        string placement = File.ReadAllText(Path.Combine(units, "src", "UnitPlacement.cs"));
        string armor = File.ReadAllText(Path.Combine(units, "src", "ArmorOrderAudioRuntime.cs"));
        Report(armor.Contains("moveHook.Trampoline == null || targetHook.Trampoline == null ||") &&
               armor.Contains("buildingHook.Trampoline == null || wallHook.Trampoline == null ||") &&
               armor.Contains("!moveHook.IsHooked() || !targetHook.IsHooked() ||") &&
               armor.Contains("!buildingHook.IsHooked() || !wallHook.IsHooked()") &&
               armor.Contains("wallHook?.Dispose();") && armor.Contains("buildingHook?.Dispose();") &&
               armor.Contains("targetHook?.Dispose();") && armor.Contains("moveHook?.Dispose();"),
            "Armor order native detours require four installed hooks and trampolines; partial install disposes all");
        Report(Regex.IsMatch(armor,
                @"private void Prepare\([^)]*\)\s*\{.*?if \(disposed \|\| silent\) return;\s*try\s*\{.*?if \(GameNetworkAPI\.IsMultiplayerGame\(\)\)",
                RegexOptions.Singleline) &&
               armor.Contains("if (!ready || !playbackAvailable)") &&
               armor.Contains("if (!context.Active || disposed) return;") &&
               armor.Contains("if (!playbackAvailable)") &&
               armor.Contains("playbackAvailable = camera != null && GameMap.instance != null && audio != null;") &&
               armor.Contains("audio.playSFX(clips[order.Clip], ArmorOrderRecord.Volume(order.Count), pan);"),
            "Armor order detours catch multiplayer errors and silence native cues only after playback preflight");
        Report(armor.Contains("Guard(imageBase, image, RepresentativeRva,") &&
               armor.Contains("representative(unitManager, 1)") &&
               armor.Contains("TryArmorOrderGroup(tribeId, unitId,") &&
               placement.Contains("anchorId > units.Length") &&
               placement.Contains("TryGetTribeById(selectedTribeId, out GameTribe* tribe)") &&
               placement.Contains("tribe->r_AliveState != AliveState.IsAlive || tribe->r_GlobalId == 0") &&
               placement.Contains("tribe->r_PlayerIdOwner != local") &&
               placement.Contains("anchor->r_TribeId != selectedTribeId") &&
               placement.Contains("unit.r_TribeId != selectedTribeId") &&
               placement.Contains("anchor->r_UnitHover") && placement.Contains("unit.r_UnitHover"),
            "Armor orders resolve native representative and distinct selected tribe, then require owned hovered exact units");
        Report(armor.Contains("Guard(imageBase, image, BuildingOrderRva,") &&
               armor.Contains("Guard(imageBase, image, WallOrderRva,") &&
               armor.Contains("buildingHook.Trampoline(tribeManager, tribeId);") &&
               armor.Contains("wallHook.Trampoline(tribeManager, tribeId);"),
            "Building-target and wall/tile-target orders retain native speech and order work before exact-tag audio replacement");
        Report(Regex.IsMatch(sprites, @"SetBodySpriteHook\([^)]*\)\s*\{\s*original\(renderer, file, image, colour, alternateFrame, chopFeet, transparency\);"),
            "Sprite hook calls the chained original first");
        Report(sprites.Contains("GetGMSprite((GameGM)file, slot, alternateFrame)") && sprites.Contains("if (!ReferenceEquals(renderer.sprite, stock))"),
            "Sprite hook leaves a sprite alone when another mod already changed it");
        Report(sprites.Contains("!route.TryReadTag(binding.UnitId, out global, out variant, out aiState, out facing) ||") &&
               sprites.Contains("variant.File.Gm != file)") &&
               sprites.Contains("TryDrawStockCheer(renderer, binding, file, image - 1, alternateFrame)") &&
               !sprites.Contains("CHIMP_TYPE"),
            "Sprite hook draws only an exact tag of this file, never by carrier type");
        Report(sprites.Contains("ghost ? EditorGhostFrame.IdleSlot(variant, art.HasFrameAt) :") &&
               sprites.Contains("SlotRemap.ArtSlot(file, slot, aiState, facing, art.HasFrameAt)") &&
               sprites.Contains("(!ghost && !cheer && alternateFrame ? art.Alternate[artSlot] : null) ?? art.Normal[artSlot]"),
            "Sprite hook shows one private idle frame on an armed editor cursor and remaps only live tagged units");
        Report(sprites.Contains("binding.Drawn && (SlotRemap.MayRemap(binding.File, binding.Image - 1) || binding.Idle.IsPlaying ||") &&
               sprites.Contains("binding.DrawnVariant.Key == \"byzantine:sentinel\"") &&
               sprites.Contains("RemapChanged(binding))") &&
               sprites.Contains("binding.DrawnArtSlot = artSlot;"),
            "A shown remappable request or idle clip is repainted when the unit's AI state changes the choice (same image, no native repaint)");
        Report(sprites.Contains("newImage = !binding.HasFrame || binding.File != file || binding.Image != image;") &&
               sprites.Contains("if (newImage) RelaxedIdle.Advance(ref binding.Idle,") &&
               sprites.Contains("RelaxedIdle.ArtSlot(binding.Idle, live.IdleClips, art.IdleClipLengths, binding.Image - 1, owner)"),
            "Relaxed idle clips step only on a new native image (our repaints replay the same one), and the re-check asks without stepping");
        Report(sprites.Contains("TryDrawStockCheer(renderer, binding, file, image - 1, alternateFrame)") &&
               sprites.Contains("if (!ReferenceEquals(renderer.sprite, native)) return;") &&
               sprites.Contains("binding.CheerDrawn = cheer;"),
            "Developer Cheer also previews untagged stock troops without changing their saved identity");
        Report(Regex.Matches(sprites, @"SlotRemap\.EffectiveState\(aiState, binding\.LastState\)").Count == 2 &&
               Regex.Matches(sprites, @"if \(aiState > 0\) binding\.LastState = aiState;").Count == 2,
            "The sprite hook and the repaint check both judge a request by the state that owns the image");
        Report(Regex.IsMatch(placement, @"StartMapperDetour\(int item\)\s*\{[^}]*Disarm\(\);\s*int result = startOriginal\(item\);") &&
               placement.Contains("if (variant != null && item == variant.Mapper && result >= 0) armed = variant;"),
            "Any editor tool, including a stock tile, ends our session; only our button arms it");
        Report(placement.Contains("placementDepth <= 0 || variant == null || (int)args.UnitType != variant.Chimp"),
            "A unit is tagged only inside our PlaceMapperItem scope and only when it is the armed carrier type");
    }

    private static void CheckEditorCheer()
    {
        bool all = true;
        foreach (var (gm, idleFirst, idleLast, cheerFirst, cheerLast) in new[]
        {
            (18, 688, 703, 640, 687),
            (39, 544, 559, 480, 543), (39, 1688, 1719, 480, 543),
            (42, 128, 223, 448, 511),
            (43, 416, 431, 352, 415), (43, 432, 447, 352, 415),
            (44, 384, 479, 480, 575), (44, 1104, 1199, 1200, 1295)
        })
        {
            for (int facing = 0; facing < 8; facing++)
                for (int update = 0; update < EditorCheerSequence.TotalUpdates; update++)
                    all &= EditorCheerSequence.TrySlot(gm, idleFirst, update, facing, out int slot) &&
                        slot >= cheerFirst && slot <= cheerLast;
            if (gm == 39 && idleLast == 559) all &= !EditorCheerSequence.TrySlot(gm, 560, 0, 0, out _);
            else if (gm == 43 && idleLast == 431) all &= !EditorCheerSequence.TrySlot(gm, 448, 0, 0, out _);
            else all &= !EditorCheerSequence.TrySlot(gm, idleLast + 1, 0, 0, out _);
        }
        all &= EditorCheerSequence.TrySlot(39, 1688, 0, 0, out int spearBegin) && spearBegin == 480 &&
            EditorCheerSequence.TrySlot(39, 1688, 135, 7, out int spearEnd) && spearEnd == 543 &&
            EditorCheerSequence.TrySlot(43, 432, 0, 0, out int maceBegin) && maceBegin == 352 &&
            EditorCheerSequence.TrySlot(43, 432, 135, 7, out int maceEnd) && maceEnd == 355 &&
            !EditorCheerSequence.HasVictoryArt(41) && // Crossbowman has no victory state.
            !EditorCheerSequence.TrySlot(212, 984, 0, 0, out _) &&
            !EditorCheerSequence.TrySlot(196, 640, 0, 0, out _) &&
            !EditorCheerSequence.TrySlot(209, 640, 0, 0, out _) &&
            !EditorCheerSequence.TrySlot(18, 688, EditorCheerSequence.TotalUpdates, 0, out _);
        Report(all, "Developer Cheer maps only documented native victory blocks and stops after one audition");
        // Native GM 195 victory table RVA 0x330500 repeats this 32-pose motif.
        // The fixed audition removes only four redundant initial phase-1 holds.
        int[] arabianNativeMotif =
        {
            1, 1, 1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
            11, 10, 9, 8, 7, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16
        };
        int[] arabianAudition = arabianNativeMotif.Skip(4).ToArray();
        bool arabian = EditorCheerSequence.HasVictoryArt(195) &&
            EditorCheerSequence.UpdatesPerSecond == 40 &&
            arabianAudition.Length * 5 == EditorCheerSequence.TotalUpdates;
        for (int nativeSlot = 320; nativeSlot <= 335; nativeSlot++)
            for (int facing = 0; facing < 8; facing++)
                for (int update = 0; update < EditorCheerSequence.TotalUpdates; update++)
                    arabian &= EditorCheerSequence.TrySlot(195, nativeSlot, update, facing, out int slot) &&
                        slot == 303 + arabianAudition[update / 5];
        bool RefusesArabian(int nativeSlot, int update, int facing) =>
            !EditorCheerSequence.TrySlot(195, nativeSlot, update, facing, out int slot) && slot == -1;
        for (int nativeSlot = 0; nativeSlot <= 911; nativeSlot++)
            if (nativeSlot < 320 || nativeSlot > 335)
                foreach (int update in new[] { 0, 69, 139 })
                    for (int facing = 0; facing < 8; facing++)
                        arabian &= RefusesArabian(nativeSlot, update, facing);
        for (int nativeSlot = 320; nativeSlot <= 335; nativeSlot++)
        {
            for (int facing = 0; facing < 8; facing++)
                arabian &= RefusesArabian(nativeSlot, -1, facing) &&
                    RefusesArabian(nativeSlot, EditorCheerSequence.TotalUpdates, facing);
            for (int update = 0; update < EditorCheerSequence.TotalUpdates; update++)
                arabian &= RefusesArabian(nativeSlot, update, -1) && RefusesArabian(nativeSlot, update, 8);
        }
        arabian &= !EditorCheerSequence.HasVictoryArt(190) &&
            !EditorCheerSequence.TrySlot(190, 936, 0, 0, out _);
        Report(arabian, "Developer Cheer maps Arabian Swordsman idle to its exact native one-facing victory motif; " +
            "opening hold shortened only, non-idle slots and invalid time/facing boundaries refused, Arabian Archer remains unmapped");
        Report(NativeStockCheerChecks.Run(),
            "Native stock Cheer uses native coordinates across all six carrier idle domains and facing/time boundaries; private selectors remain separate");
    }

    // 5. Art -----------------------------------------------------------------------------------------

    private static void CheckArt(string artRoot, string layout, string units)
    {
        int found = 0;
        foreach (UnitVariant v in UnitCatalog.Variants)
        {
            // The first candidate holding the atlas folder is the source; the button picture comes
            // from the same folder, or from the other candidate when that folder has none.
            string[] candidates = v.Sources; // This path audits editable source PNG only.
            string[] present = candidates.Where(c => Directory.Exists(Path.Combine(ArtFolder(artRoot, c), v.File.Name))).ToArray();
            string source = present.FirstOrDefault();
            string buttonSource = new[] { source }.Concat(candidates).Where(c => c != null)
                .FirstOrDefault(c => File.Exists(Path.Combine(ArtFolder(artRoot, c), "button.png")));
            // install.ps1 plans its copies from these lines, so the catalog stays the only list of
            // units and what the checks verify is exactly what it copies.
            Console.WriteLine($"ART\t{v.Index}\t{v.DisplayName}\t{v.Folder}\t{source ?? "-"}\t{v.File.Name}\t" +
                $"{(buttonSource == null ? "-" : buttonSource + "/button.png")}\t{string.Join(",", present.Skip(1))}");
            if (source == null)
            {
                Console.WriteLine($"INFO {v.DisplayName}: no atlas in {string.Join(" or ", candidates.Select(c => c + "/" + v.File.Name))}; " +
                    "its button stays disabled.");
                Console.WriteLine($"COVER\t{v.Index}\t{v.DisplayName}\tnone\t0\t0\t-\t-");
                continue;
            }
            if (present.Length > 1)
                Console.WriteLine($"INFO {v.DisplayName}: using {source}/{v.File.Name}; {string.Join(", ", present.Skip(1))} is also present and not used.");
            string atlas = Path.Combine(ArtFolder(artRoot, source), v.File.Name);
            string button = buttonSource == null ? null : Path.Combine(ArtFolder(artRoot, buttonSource), "button.png");
            found++;
            try
            {
                VerifiedAtlas verified = SourcePngAtlas.ReadVerified(atlas, v);
                AtlasManifest m = verified.Manifest;
                CrossCheckJson(atlas, m, v);
                if (v.DisplayName == "Cataphract")
                {
                    CheckCataphractCoats(atlas, v, m);
                    CheckCataphractGold(atlas, v, m, Path.GetFullPath(Path.Combine(units, "..", "..")));
                }
                var normal = new SortedSet<int>(verified.Frames.Where(f => !f.Alternate).Select(f => f.Slot));
                int alternate = verified.Frames.Count(f => f.Alternate);
                int cursorIdle = EditorGhostFrame.IdleSlot(v, normal.Contains);
                Report(cursorIdle >= 0 && normal.Contains(cursorIdle),
                    $"{v.DisplayName}: editor ghost idle slot {cursorIdle} exists in the verified private atlas");
                Report(true, $"{v.DisplayName}/{v.File.Name}: {normal.Count} frames + {alternate} in-betweens on {m.Pages.Count} page(s), " +
                    $"slots {normal.Min}-{normal.Max} of 0-{v.MaxArtSlot}" +
                    (v.IdleClips == null ? "" : $" (carrier 0-{v.File.MaxSlot}, idle clips {v.IdleClips[0].First}-{v.MaxArtSlot})") +
                    "; manifest and SHA-256 verified");
                string ranges = Ranges(normal);
                string blocks = string.Join("; ", v.File.Blocks.Select(b =>
                {
                    int have = normal.Count(s => s >= b.First && s <= b.Last), size = b.Last - b.First + 1;
                    return b.Name + " " + (have == size ? "full" : have == 0 ? "native" : $"partial {have}/{size}");
                }));
                blocks += "; " + TeamMaskChecks.Check(atlas, v.DisplayName, Report);
                if (v.IdleClips != null)
                {
                    // IDLE_CLIPS.md: a clip may be absent, but one that is present must be whole.
                    Report(!verified.Frames.Any(f => f.Alternate && f.Slot > v.File.MaxSlot),
                        $"{v.DisplayName}: the relaxed idle clips have no in-between frames");
                    foreach (IdleClip clip in v.IdleClips)
                    {
                        int clipFrames = normal.Count(s => s >= clip.First && s <= clip.Last);
                        int length = RelaxedIdle.MeasureLength(clip, normal.Contains);
                        if (clipFrames > 0)
                            Report(length > 0, $"{v.DisplayName}: relaxed idle clip '{clip.Name}' ({clip.First}-{clip.Last}) " +
                                (length > 0 ? $"is complete, {length} phases x 8 facings" :
                                    $"is off ({clipFrames} frames): it needs phases 1-16 or 1-32 in all 8 facings, nothing more"));
                        blocks += $"; idle clip {clip.Name} " + (clipFrames == 0 ? "absent" : length > 0 ? $"{length} phases" : "off");
                    }
                }
                Console.WriteLine($"INFO {v.DisplayName}: team colour '{m.TeamColour ?? "not stated"}'; slots {ranges}");
                Console.WriteLine($"INFO {v.DisplayName} blocks: {blocks}");
                Console.WriteLine($"COVER\t{v.Index}\t{v.DisplayName}\tart\t{normal.Count}\t{alternate}\t{ranges}\t{blocks}");
                if (button != null)
                {
                    (int w, int h) = SourcePngAtlas.Size(File.ReadAllBytes(button), button);
                    Report(w > 0 && h > 0 && w <= 256 && h <= 256, $"{v.DisplayName}: button.png ({buttonSource}) is a {w}x{h} PNG");
                }
                else Console.WriteLine($"INFO {v.DisplayName}: no button.png; the button shows its name.");
            }
            catch (Exception ex)
            {
                Fail($"{v.DisplayName}/{v.File.Name}: {ex.Message}");
                Console.WriteLine($"COVER\t{v.Index}\t{v.DisplayName}\tfailed\t0\t0\t-\t-");
            }
        }
        Report(found > 0, $"{found} of {UnitCatalog.Variants.Length} atlases present");
    }

    private static void CheckCataphractCoats(string baseAtlas, UnitVariant variant, AtlasManifest original)
    {
        string coatRoot = Path.Combine(Path.GetDirectoryName(baseAtlas), "coats");
        if (!Directory.Exists(coatRoot))
        {
            Console.WriteLine("INFO Cataphract: no optional horse-coat atlases; legacy Bay art remains available.");
            return;
        }
        string[] names = { "Bay", "Black", "IronGrey", "Chestnut" };
        Report(Directory.GetDirectories(coatRoot).Length == names.Length,
            "Cataphract has exactly four horse-coat folders");
        string sourceHash = AtlasManifest.Sha256(File.ReadAllBytes(Path.Combine(baseAtlas, "manifest.json")));
        foreach (string name in names)
        {
            string folder = Path.Combine(coatRoot, name, "body_knight");
            try
            {
                VerifiedAtlas verified = SourcePngAtlas.ReadVerified(folder, variant);
                AtlasManifest m = verified.Manifest;
                using JsonDocument json = JsonDocument.Parse(File.ReadAllText(Path.Combine(folder, "manifest.json")));
                JsonElement coat = json.RootElement.GetProperty("horseCoat");
                bool same = coat.GetProperty("name").GetString() == name &&
                    coat.GetProperty("sourceAtlasSha256").GetString() == sourceHash &&
                    m.FramesSha256 == original.FramesSha256 &&
                    m.Normal == original.Normal && m.Alternate == original.Alternate &&
                    m.TeamColour == original.TeamColour && m.Pages.Count == original.Pages.Count;
                for (int i = 0; same && i < m.Pages.Count; i++)
                {
                    ManifestPage page = m.Pages[i], source = original.Pages[i];
                    same &= page.Name == source.Name && page.Mask == source.Mask &&
                        page.Width == source.Width && page.Height == source.Height &&
                        page.MaskSha256 == source.MaskSha256;
                }
                Report(same, $"Cataphract {name}: verified atlas with exact slot table and team masks");
            }
            catch (Exception ex) { Fail($"Cataphract {name}: {ex.Message}"); }
        }
    }

    private static readonly (string Field, string Path)[] GoldRecipes =
    {
        ("materialIdPass", "art/cataphract/lamellar/material_mask.py"),
        ("maskRenderer", "art/cataphract/lamellar/render_lamellar_masks.py"),
        ("compositor", "art/cataphract/lamellar/recolor_lamellar.py")
    };

    // Git archives use LF while Windows working trees can use CRLF. Hash the
    // recipe's bytes with only CRLF normalized so both layouts pin one recipe.
    private static string RecipeSha256(string path)
    {
        byte[] input = File.ReadAllBytes(path);
        using var normalized = new MemoryStream(input.Length);
        for (int i = 0; i < input.Length; i++)
            if (input[i] != 13 || i + 1 >= input.Length || input[i + 1] != 10)
                normalized.WriteByte(input[i]);
        return AtlasManifest.Sha256(normalized.ToArray());
    }

    private static bool ValidGoldMetadata(JsonElement manifest, string steelManifestHash, string recipeRoot)
    {
        try
        {
            JsonElement lamellar = manifest.GetProperty("lamellar");
            if (lamellar.GetProperty("finish").GetString() != "gold" ||
                lamellar.GetProperty("sourceAtlasSha256").GetString() != steelManifestHash ||
                lamellar.GetProperty("changedRgbPixels").GetInt32() <= 10000) return false;
            foreach ((string field, string path) in GoldRecipes)
            {
                string script = Path.Combine(recipeRoot, path.Replace('/', Path.DirectorySeparatorChar));
                if (lamellar.GetProperty(field).GetString() != path ||
                    lamellar.GetProperty(field + "Sha256").GetString() != RecipeSha256(script))
                    return false;
            }
            return true;
        }
        catch (Exception) { return false; }
    }

    private static void CheckCataphractGold(string baseAtlas, UnitVariant variant, AtlasManifest original, string recipeRoot)
    {
        string root = Path.GetDirectoryName(baseAtlas);
        string coatRoot = Path.Combine(root, "coats");
        string goldRoot = Path.Combine(root, "gold", "coats");
        string steelBay = Path.Combine(coatRoot, "Bay", "body_knight", "manifest.json");
        if (File.Exists(steelBay))
        {
            byte[] steelBytes = File.ReadAllBytes(steelBay);
            using JsonDocument steelJson = JsonDocument.Parse(steelBytes);
            Report(!ValidGoldMetadata(steelJson.RootElement, AtlasManifest.Sha256(steelBytes), recipeRoot),
                "Cataphract: a copied steel coat atlas is rejected as gold");
        }
        if (!Directory.Exists(goldRoot))
        {
            Console.WriteLine("INFO Cataphract: no optional gold lamellar atlases.");
            return;
        }
        if (!Directory.Exists(coatRoot)) { Fail("Cataphract gold atlases require all four steel coats."); return; }
        string[] names = { "Bay", "Black", "IronGrey", "Chestnut" };
        Report(Directory.GetDirectories(goldRoot).Length == names.Length,
            "Cataphract gold set has exactly four horse-coat folders");
        foreach (string name in names)
        {
            string steel = Path.Combine(coatRoot, name, "body_knight");
            string gold = Path.Combine(goldRoot, name, "body_knight");
            try
            {
                byte[] steelManifestBytes = File.ReadAllBytes(Path.Combine(steel, "manifest.json"));
                AtlasManifest steelManifest = SourcePngAtlas.ReadVerified(steel, variant).Manifest;
                VerifiedAtlas verified = SourcePngAtlas.ReadVerified(gold, variant);
                AtlasManifest m = verified.Manifest;
                using JsonDocument steelJson = JsonDocument.Parse(steelManifestBytes);
                using JsonDocument goldJson = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(gold, "manifest.json")));
                bool metadata = ValidGoldMetadata(goldJson.RootElement, AtlasManifest.Sha256(steelManifestBytes), recipeRoot);
                bool same = metadata && JsonElement.DeepEquals(
                    steelJson.RootElement.GetProperty("horseCoat"), goldJson.RootElement.GetProperty("horseCoat")) &&
                    m.FramesSha256 == steelManifest.FramesSha256 && m.FramesSha256 == original.FramesSha256 &&
                    m.Normal == steelManifest.Normal && m.Alternate == steelManifest.Alternate &&
                    m.TeamColour == steelManifest.TeamColour && m.Pages.Count == steelManifest.Pages.Count;
                bool changedPage = false;
                for (int i = 0; same && i < m.Pages.Count; i++)
                {
                    ManifestPage page = m.Pages[i], source = steelManifest.Pages[i];
                    same &= page.Name == source.Name && page.Mask == source.Mask &&
                        page.Width == source.Width && page.Height == source.Height &&
                        page.MaskSha256 == source.MaskSha256;
                    changedPage |= page.Sha256 != source.Sha256;
                }
                Report(same && changedPage,
                    $"Cataphract gold {name}: verified source hash, recipe hashes, changed art, slots and team masks");
            }
            catch (Exception ex) { Fail($"Cataphract gold {name}: {ex.Message}"); }
        }
    }

    /// <summary>The plugin's own JSON reader must agree with System.Text.Json on every real manifest.</summary>
    private static string ArtFolder(string artRoot, string relative) =>
        Path.Combine(artRoot, relative.Replace('/', Path.DirectorySeparatorChar));

    private static void CrossCheckJson(string atlas, AtlasManifest m, UnitVariant v)
    {
        using JsonDocument doc = JsonDocument.Parse(File.ReadAllText(Path.Combine(atlas, "manifest.json")));
        JsonElement root = doc.RootElement;
        JsonElement[] pages = root.GetProperty("pages").EnumerateArray().ToArray();
        bool same = root.GetProperty("unit").GetString() == m.Unit && root.GetProperty("file").GetString() == m.File &&
            root.GetProperty("normal").GetInt32() == m.Normal && root.GetProperty("alternate").GetInt32() == m.Alternate &&
            root.GetProperty("framesSha256").GetString() == m.FramesSha256 && pages.Length == m.Pages.Count;
        for (int i = 0; same && i < pages.Length; i++)
            same = pages[i].GetProperty("sha256").GetString() == m.Pages[i].Sha256 &&
                   pages[i].GetProperty("maskSha256").GetString() == m.Pages[i].MaskSha256;
        Report(same, $"{v.DisplayName}: the plugin's manifest reader agrees with System.Text.Json");
    }

    private static string Ranges(SortedSet<int> slots)
    {
        var parts = new List<string>();
        int start = -1, previous = -2;
        foreach (int slot in slots)
        {
            if (slot != previous + 1)
            {
                if (start >= 0) parts.Add(start == previous ? $"{start}" : $"{start}-{previous}");
                start = slot;
            }
            previous = slot;
        }
        if (start >= 0) parts.Add(start == previous ? $"{start}" : $"{start}-{previous}");
        return string.Join(", ", parts);
    }

    private static void Report(bool ok, string message)
    {
        if (ok) Console.WriteLine("PASS " + message);
        else Fail(message);
    }

    private static void Fail(string message)
    {
        failures++;
        Console.WriteLine("FAIL " + message);
    }
}
