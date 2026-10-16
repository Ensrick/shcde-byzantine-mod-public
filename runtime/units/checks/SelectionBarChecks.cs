using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.Metadata.Ecma335;
using ByzantineUnits;

/// <summary>
/// #64, the troop selection bar split (SelectionBar.cs). Offline: the pure policy (kind and carrier
/// tables, group order, paging, what each group click deselects), and the game facts the tables
/// name, read from the installed Assembly-CSharp, crusader.txt and ByzantinePreview.
/// </summary>
internal static class SelectionBarChecks
{
    internal static void Check(string game, string units, Action<bool, string> report)
    {
        CheckTables(units, report);
        // The runtime loads the icons from the installed plugin's assets folder (EditorPanel's).
        string installed = Path.Combine(game, "BepInEx", "plugins", "ByzantineUnits", "assets");
        report(SelectionBarPolicy.Kinds.All(k => File.Exists(Path.Combine(installed, "menu_" + k.ArtKey + ".png"))),
            "SelectionBar: all " + SelectionBarPolicy.Kinds.Length + " kind icons are installed in BepInEx/plugins/ByzantineUnits/assets");
        CheckClicks(report);
        CheckLayout(report);
        CheckTooltip(report);
        CheckGame(game, report);
        CheckPreview(game, units, report);
        CheckSources(units, report);
    }

    private static int Kind(string key, string loadout = null) =>
        SelectionBarPolicy.Kinds.Single(k => k.Key == key && k.Loadout == loadout).Index;

    private static void CheckTables(string units, Action<bool, string> report)
    {
        SelectionKind[] kinds = SelectionBarPolicy.Kinds;
        report(kinds.Length == UnitCatalog.Variants.Length + 2 && kinds.Select((k, i) => k.Index == i).All(x => x),
            $"SelectionBar: {kinds.Length} kinds, one per catalog variant plus the Hoplite and Border Rider, indexed in order");
        report(UnitCatalog.Variants.All(v => SelectionBarPolicy.KindOf(v) >= 0 &&
                kinds[SelectionBarPolicy.KindOf(v)].Carrier == v.Chimp && !kinds[SelectionBarPolicy.KindOf(v)].External),
            "SelectionBar: every catalog variant has its own kind on its own carrier type");
        int[] varangians = UnitCatalog.Variants.Where(v => v.Key == "byzantine:varangian").Select(SelectionBarPolicy.KindOf).ToArray();
        report(varangians.Length == 3 && varangians.Distinct().Count() == 3 &&
                varangians.All(k => kinds[k].Carrier == SelectionBarPolicy.Swordsman),
            "SelectionBar: the three Varangian loadouts are three separate Swordsman-carrier groups");
        report(kinds[SelectionBarPolicy.KindOf(SelectionBarPolicy.HopliteKey)].Carrier == SelectionBarPolicy.Pikeman &&
                kinds[SelectionBarPolicy.KindOf(SelectionBarPolicy.BorderRiderKey)].Carrier == SelectionBarPolicy.ArabHorseman &&
                kinds.Count(k => k.External) == 2,
            "SelectionBar: Hoplite on the Pikeman, Border Rider on the Arabian horse archer, both external");
        report(kinds.All(k => SelectionBarPolicy.CarrierOf(k.Carrier) != null && k.Carrier > 0 &&
                k.Carrier < SelectionBarPolicy.MaxTypes && k.Carrier != SelectionBarPolicy.SkippedType),
            "SelectionBar: every kind's carrier has a native bar button and is a shown type (< 89, not 55)");
        report(SelectionBarPolicy.Carriers.Select(c => c.Chimp).Distinct().Count() == SelectionBarPolicy.Carriers.Length &&
                SelectionBarPolicy.Carriers.All(c => kinds.Any(k => k.Carrier == c.Chimp)),
            "SelectionBar: one carrier row per carrier type, each used by a kind");
        report(kinds.Select(k => k.Plural).Distinct().Count() == kinds.Length && kinds.All(k => !string.IsNullOrWhiteSpace(k.Plural)),
            "SelectionBar: every kind has its own tooltip name");
        string assets = Path.Combine(units, "assets");
        foreach (SelectionKind kind in kinds)
            report(File.Exists(Path.Combine(assets, "menu_" + kind.ArtKey + ".png")),
                $"SelectionBar: {kind.DisplayName} button art assets/menu_{kind.ArtKey}.png exists");
    }

    // A mixed selection: plain Swordsmen, Varangians of two loadouts, an Archer, a Sentinel, a Hoplite.
    private static void Selection(out int[] ids, out int[] types, out int[] kinds)
    {
        int da = Kind("byzantine:varangian", UnitCatalog.DanishAxe), ss = Kind("byzantine:varangian", UnitCatalog.SwordShield);
        int sentinel = Kind("byzantine:sentinel"), hoplite = SelectionBarPolicy.KindOf(SelectionBarPolicy.HopliteKey);
        ids = new[] { 101, 102, 103, 104, 105, 106, 107, 108 };
        types = new[] { 27, 27, 27, 27, 27, 22, 22, 25 };
        kinds = new[] { -1, -1, da, da, ss, -1, sentinel, hoplite };
    }

    private static int[] Kept(int[] ids, int[] drop) => ids.Where(id => !drop.Contains(id)).ToArray();

    private static void CheckClicks(Action<bool, string> report)
    {
        Selection(out int[] ids, out int[] types, out int[] kinds);
        int da = Kind("byzantine:varangian", UnitCatalog.DanishAxe);
        int[] drop = SelectionBarPolicy.IdsToDeselect(ids, SelectionBarPolicy.KindClick(kinds, da, true));
        report(Kept(ids, drop).SequenceEqual(new[] { 103, 104 }) && drop.SequenceEqual(new[] { 101, 102, 105, 106, 107, 108 }),
            "SelectionBar: left-click on a kind keeps only that kind (deselects the other 6 IDs, the other loadout included)");
        drop = SelectionBarPolicy.IdsToDeselect(ids, SelectionBarPolicy.KindClick(kinds, da, false));
        report(drop.SequenceEqual(new[] { 103, 104 }), "SelectionBar: right-click on a kind drops only that kind");
        drop = SelectionBarPolicy.IdsToDeselect(ids, SelectionBarPolicy.CarrierClick(types, kinds, 27, true));
        report(Kept(ids, drop).SequenceEqual(new[] { 101, 102 }),
            "SelectionBar: left-click on the Swordsman group while Varangians are split keeps only the plain Swordsmen");
        drop = SelectionBarPolicy.IdsToDeselect(ids, SelectionBarPolicy.CarrierClick(types, kinds, 27, false));
        report(drop.SequenceEqual(new[] { 101, 102 }),
            "SelectionBar: right-click on the Swordsman group while Varangians are split drops only the plain Swordsmen");
        drop = SelectionBarPolicy.IdsToDeselect(ids, SelectionBarPolicy.CarrierClick(types, kinds, 22, true));
        report(Kept(ids, drop).SequenceEqual(new[] { 106 }),
            "SelectionBar: left-click on the Archer group with a Sentinel split keeps only the plain Archer");
        report(SelectionBarPolicy.CarrierClickByIds(types, kinds, 27) && SelectionBarPolicy.CarrierClickByIds(types, kinds, 22) &&
                SelectionBarPolicy.CarrierClickByIds(types, kinds, 25) && !SelectionBarPolicy.CarrierClickByIds(types, kinds, 28) &&
                !SelectionBarPolicy.CarrierClickByIds(new[] { 27, 27 }, new[] { -1, -1 }, 27),
            "SelectionBar: a carrier click goes by ID only while a kind of that carrier is selected; otherwise native runs");

        // Nothing kept: right-click on the only kind selected deselects every ID (the runtime then
        // deselects by type, native's own path); left-click on it has nothing to deselect.
        int[] onlyIds = { 201, 202 }, onlyKinds = { da, da };
        report(SelectionBarPolicy.IdsToDeselect(onlyIds, SelectionBarPolicy.KindClick(onlyKinds, da, false)).Length == onlyIds.Length,
            "SelectionBar: right-click on the only selected kind keeps nothing (deselect-by-type path)");
        report(SelectionBarPolicy.IdsToDeselect(onlyIds, SelectionBarPolicy.KindClick(onlyKinds, da, true)).Length == 0,
            "SelectionBar: left-click on the only selected kind deselects nothing");
        report(SelectionBarPolicy.IdsToDeselect(Array.Empty<int>(), i => false).Length == 0,
            "SelectionBar: an empty selection deselects nothing");
        bool threw = false;
        try { SelectionBarPolicy.IdsToDeselect(null, i => true); } catch (ArgumentNullException) { threw = true; }
        report(threw, "SelectionBar: IdsToDeselect rejects a missing selection");
    }

    private static void CheckLayout(Action<bool, string> report)
    {
        int da = Kind("byzantine:varangian", UnitCatalog.DanishAxe), ss = Kind("byzantine:varangian", UnitCatalog.SwordShield);
        int oha = Kind("byzantine:varangian", UnitCatalog.OneHandAxe), sentinel = Kind("byzantine:sentinel");
        int hoplite = SelectionBarPolicy.KindOf(SelectionBarPolicy.HopliteKey);
        var native = new int[SelectionBarPolicy.MaxTypes];
        var kind = new int[SelectionBarPolicy.Kinds.Length];
        native[22] = 1; native[27] = 2; native[24] = 3; native[55] = 5;
        kind[sentinel] = 1; kind[da] = 2; kind[ss] = 1; kind[oha] = 0; kind[hoplite] = 4;
        string order = string.Join(" ", SelectionBarPolicy.Entries(native, kind));
        string expected = $"22:1 22/{sentinel}:1 24:3 25/{hoplite}:4 27:2 27/{da}:2 27/{ss}:1";
        report(order == expected, "SelectionBar: groups in native type order, each kind right after its carrier, " +
            "kinds of one carrier in catalog order, type 55 and empty groups left out (" + order + ")");

        var many = new int[SelectionBarPolicy.MaxTypes];
        int[] shown = Enumerable.Range(1, 30).Where(t => t != SelectionBarPolicy.SkippedType).Take(20).ToArray();
        foreach (int t in shown) many[t] = 1;
        List<BarEntry> entries = SelectionBarPolicy.Entries(many, new int[SelectionBarPolicy.Kinds.Length]);
        int pages = SelectionBarPolicy.Pages(entries.Count);
        var seen = new List<int>();
        for (int page = 0; page < pages; page++)
            for (int slot = 0, i = page * SelectionBarPolicy.PageSize; slot < SelectionBarPolicy.PageSize && i < entries.Count; slot++, i++)
                seen.Add(entries[i].Type);
        report(pages == 3 && seen.SequenceEqual(shown),
            "SelectionBar: 20 groups on 3 pages of 8, every group on exactly one page (native skips its 17th)");
        report(SelectionBarPolicy.Pages(0) == 1 && SelectionBarPolicy.Pages(8) == 1 && SelectionBarPolicy.Pages(9) == 2 &&
                SelectionBarPolicy.Pages(16) == 2 && SelectionBarPolicy.Pages(17) == 3,
            "SelectionBar: page count is eight groups a page, at least one");
        report(SelectionBarPolicy.ClampPage(5, 2) == 1 && SelectionBarPolicy.ClampPage(-1, 2) == 0 && SelectionBarPolicy.ClampPage(1, 1) == 0,
            "SelectionBar: the current page is clamped to the pages there are");
        bool Buttons(int p, int pg, bool one, bool two)
        {
            SelectionBarPolicy.PageButtons(p, pg, out bool a, out bool b);
            return a == one && b == two;
        }
        report(Buttons(1, 0, false, false) && Buttons(2, 0, true, false) && Buttons(2, 1, false, true) &&
                Buttons(3, 0, true, false) && Buttons(3, 1, true, true) && Buttons(3, 2, false, true),
            "SelectionBar: page buttons follow native's rule (first page: Page1 only; last: Page2 only; between: both)");
    }

    private static void CheckTooltip(Action<bool, string> report)
    {
        report(SelectionBarPolicy.Tooltip("Select / Deselect Swordsmen", "Swordsmen", "Varangians (Danish axe)") ==
                "Select / Deselect Varangians (Danish axe)" &&
            SelectionBarPolicy.Tooltip("Select / Deselect Horse Archer", "Horse Archer", "Border Riders") == "Select / Deselect Border Riders",
            "SelectionBar: tooltip is native's carrier phrase with the carrier's word replaced");
        report(SelectionBarPolicy.Tooltip("Schwertkaempfer waehlen", "Swordsmen", "Hoplites") == "Select / Deselect Hoplites" &&
                SelectionBarPolicy.Tooltip(null, "Archers", "Sentinels") == "Select / Deselect Sentinels",
            "SelectionBar: tooltip falls back to 'Select / Deselect <name>' when native's text lacks the word");
    }

    private static void CheckGame(string game, Action<bool, string> report)
    {
        string assembly = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed", "Assembly-CSharp.dll");
        using var md = new Md(assembly);
        Dictionary<string, long> chimps = md.EnumValues("", "Enums/eChimps");
        foreach (CarrierButton carrier in SelectionBarPolicy.Carriers)
            report(chimps.TryGetValue(carrier.ChimpName, out long value) && value == carrier.Chimp,
                $"SelectionBar game: Enums.eChimps.{carrier.ChimpName} = {carrier.Chimp}");
        var strings = UserStrings(md.Reader);
        foreach (CarrierButton carrier in SelectionBarPolicy.Carriers)
            report(strings.Contains(carrier.Button), $"SelectionBar game: native names a bar button \"{carrier.Button}\"");
        Dictionary<string, long> sections = md.EnumValues("", "Enums/eTextSections");
        Dictionary<string, long> texts = md.EnumValues("", "Enums/eTextValues");
        foreach (CarrierButton carrier in SelectionBarPolicy.Carriers.Where(c => c.TextSection == "TEXT_BUBBLE_HELP_TEXT"))
        {
            string name = "BHELP_TEXT_SELECT_" + carrier.NativeWord.ToUpperInvariant();
            report(texts.TryGetValue(name, out long index) && index == carrier.TextIndex,
                $"SelectionBar game: Enums.eTextValues.{name} = {carrier.TextIndex}");
        }
        Dictionary<string, long> actions = md.EnumValues("", "Enums/GameActionCommand");
        report(actions.TryGetValue("Troops_DeSelectType", out long deselect) && deselect == 1021,
            "SelectionBar game: Enums.GameActionCommand.Troops_DeSelectType = 1021");

        TypeDefinition hud = md.FindType("CrusaderDE", "HUD_Troops");
        report(new[] { "SelTroopPositions", "pages", "currentPage", "RefButtonTroopPanelPage1", "RefButtonTroopPanelPage2",
                "RefTroopsPanelRollover", "RefTroopsPanelRollover2" }.All(f => md.HasField(hud, f, false)),
            "SelectionBar game: HUD_Troops fields SelTroopPositions, pages, currentPage, page buttons and rollovers");
        report(Methods(md, hud, "SetupSelectedTroops", "void()") && Methods(md, hud, "HideAllSelectedTroops", "void()") &&
                Methods(md, hud, "HideAllSelectedTroopsNumbers", "void()") && Methods(md, hud, "SetSelectedTroopVisible", "int(int)") &&
                Methods(md, hud, "SetSelectedTroopPosition", "void(int,int)") && Methods(md, hud, "ShowSelectedTroopsNumber", "void(int,int)") &&
                Methods(md, hud, "SelectedTroops", "void(bool)"),
            "SelectionBar game: HUD_Troops layout methods with the signatures the bar calls");
        TypeDefinition vm = md.FindType("CrusaderDE", "MainViewModel");
        report(md.HasField(vm, "instance", true) && Methods(md, vm, "TroopsLeftClickCommand", "void(object)") &&
                Methods(md, vm, "TroopsRightClickCommand", "void(object)") && Methods(md, vm, "getChimpEnum", "Enums/eChimps(string)"),
            "SelectionBar game: MainViewModel.instance, Troops{Left,Right}ClickCommand(object), getChimpEnum(string)");
        TypeDefinition engine = md.FindType("", "EngineInterface");
        report(md.HasField(engine, "threadLock", true) && Methods(md, engine, "TroopSelectionChanged", "void(int[])", isStatic: true),
            "SelectionBar game: EngineInterface.threadLock and TroopSelectionChanged(int[])");

        // MainViewModel.ButtonTroopPanelMouseEnter's text for each carrier, from the English text file.
        // Translate names sections by ordinal (SectionNames[8] = TEXT_BUBBLE_HELP_TEXT, [228] = TEXT_NEW_CTEXT
        // in the decompile, as their enum values) and keys entries <section>_<index + 1>.
        string textFile = Path.Combine(game, "Assets", "Text", "crusader.txt");
        Dictionary<long, List<string>> bySection = ReadText(textFile);
        foreach (CarrierButton carrier in SelectionBarPolicy.Carriers)
        {
            string text = sections.TryGetValue(carrier.TextSection, out long section) && bySection.TryGetValue(section, out List<string> rows) &&
                carrier.TextIndex < rows.Count ? rows[carrier.TextIndex] : null;
            report(text != null && text.StartsWith("Select / Deselect ", StringComparison.Ordinal) && text.EndsWith(carrier.NativeWord, StringComparison.Ordinal),
                $"SelectionBar game: {carrier.Button} tooltip reads \"{text}\" and ends with \"{carrier.NativeWord}\"");
        }
    }

    private static void CheckPreview(string game, string units, Action<bool, string> report)
    {
        string dll = Path.Combine(game, "BepInEx", "plugins", "ByzantinePreview", "ByzantinePreview.dll");
        report(File.Exists(dll), "SelectionBar preview: installed ByzantinePreview.dll present");
        if (File.Exists(dll))
        {
            using var md = new Md(dll);
            TypeDefinition plugin = md.FindType("ByzantinePreview", "PreviewPlugin");
            report(md.HasField(plugin, "hoplites", true) && md.HasField(plugin, "borderRiders", true),
                "SelectionBar preview: installed PreviewPlugin has static hoplites and borderRiders");
            foreach (string owner in new[] { "HoplitePlacement", "BorderRiderPlacement" })
                report(Methods(md, md.FindType("ByzantinePreview", owner), "ReadIdentity", "void(int,int&,bool&)", publicOnly: false, isStatic: false),
                    $"SelectionBar preview: installed {owner}.ReadIdentity(int, out int, out bool)");
        }
        string source = Path.Combine(units, "..", "preview", "src");
        if (Directory.Exists(source))
        {
            report(File.ReadAllText(Path.Combine(source, "HoplitePlacement.cs")).Contains("tagged = unit->r_UnitChimp == eChimps.CHIMP_TYPE_PIKEMAN && identities.Contains(global)") &&
                    File.ReadAllText(Path.Combine(source, "BorderRiderPlacement.cs")).Contains("tagged = unit->r_UnitChimp == eChimps.CHIMP_TYPE_ARAB_HORSEMAN && identities.Contains(global)"),
                "SelectionBar preview: source ReadIdentity tags Pikeman (Hoplite) and Arabian horse archer (Border Rider) carriers");
        }
    }

    private static void CheckSources(string units, Action<bool, string> report)
    {
        string plugin = File.ReadAllText(Path.Combine(units, "src", "UnitsPlugin.cs"));
        int at = plugin.IndexOf("new SelectionBar(", StringComparison.Ordinal);
        int tryAt = at < 0 ? -1 : plugin.LastIndexOf("try", at, StringComparison.Ordinal);
        int catchAt = at < 0 ? -1 : plugin.IndexOf("catch (Exception", at, StringComparison.Ordinal);
        report(at > 0 && tryAt > 0 && at - tryAt < 40 && catchAt > at && catchAt - at < 200,
            "SelectionBar: UnitsPlugin constructs the bar inside its own try/catch");
        string bar = File.ReadAllText(Path.Combine(units, "src", "SelectionBar.cs"));
        report(!bar.Contains("LogDebug") && !bar.Contains("Console.Write"),
            "SelectionBar: evidence goes through the plugin's log at Info/Warning only");
    }

    private static bool Methods(Md md, TypeDefinition type, string name, string signature, bool publicOnly = true, bool isStatic = false)
    {
        foreach (MethodDefinitionHandle h in type.GetMethods())
        {
            MethodDefinition m = md.Reader.GetMethodDefinition(h);
            if (md.Reader.GetString(m.Name) != name || md.Signature(m) != signature) continue;
            bool isPublic = (m.Attributes & System.Reflection.MethodAttributes.MemberAccessMask) == System.Reflection.MethodAttributes.Public;
            bool staticMethod = (m.Attributes & System.Reflection.MethodAttributes.Static) != 0;
            if ((!publicOnly || isPublic) && staticMethod == isStatic) return true;
        }
        return false;
    }

    private static HashSet<string> UserStrings(MetadataReader reader)
    {
        var result = new HashSet<string>(StringComparer.Ordinal);
        int size = reader.GetHeapSize(HeapIndex.UserString);
        UserStringHandle handle = MetadataTokens.UserStringHandle(1);
        while (!handle.IsNil && MetadataTokens.GetHeapOffset(handle) < size)
        {
            result.Add(reader.GetUserString(handle));
            handle = reader.GetNextHandle(handle);
        }
        return result;
    }

    /// <summary>crusader.txt as Translate.LoadTextFileNew reads it: after ">>textstart", every ">>" line opens
    /// the next section (ordinal from 0), every other non-empty line is the next entry.</summary>
    private static Dictionary<long, List<string>> ReadText(string path)
    {
        var sections = new Dictionary<long, List<string>>();
        if (!File.Exists(path)) return sections;
        string[] lines = File.ReadAllLines(path);
        int i = 0;
        while (i < lines.Length && !lines[i].Equals(">>textstart", StringComparison.OrdinalIgnoreCase)) i++;
        long section = -1;
        for (i++; i < lines.Length; i++)
        {
            string line = lines[i];
            if (line.Length == 0) continue;
            if (line.Length >= 3 && line[0] == '>' && line[1] == '>') { section++; sections[section] = new List<string>(); continue; }
            if (section >= 0) sections[section].Add(line.Replace("\\n", "\n"));
        }
        return sections;
    }
}
