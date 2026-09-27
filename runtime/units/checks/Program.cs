using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using ByzantineUnits;

/// <summary>
/// Offline checks for the Byzantine units plugin, from assembly metadata, sources and art files. It
/// never starts the game and never writes anywhere.
///  1. The catalog and the saved identity format (round trip, and rejection of bad data).
///  2. Separation from ByzantinePreview and the Expansion mod: no shared save key, GUID or name prefix.
///  3. The Script Extender and the game provide every enum value, member and slot count the plugin uses.
///  4. Every member the built DLL references resolves in the installed game.
///  5. Every atlas that exists passes the same manifest and SHA-256 verification the plugin runs,
///     fits its carrier's slots, and its block coverage is reported (COVER lines).
/// Usage: UnitsChecks [gameDir] [unitsDir] [artRoot] [source|installed]
///   source: artRoot is runtime\preview\out (atlas at artRoot\&lt;variant source&gt;\&lt;file&gt;)
///   installed: artRoot is the plugin's units folder (atlas at artRoot\&lt;variant folder&gt;\&lt;file&gt;)
/// </summary>
internal static class Program
{
    private static int failures;

    private static int Main(string[] args)
    {
        string game = args.Length > 0 ? args[0]
            : @"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition";
        string units = Path.GetFullPath(args.Length > 1 ? args[1]
            : Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));
        string artRoot = Path.GetFullPath(args.Length > 2 ? args[2] : Path.Combine(units, "..", "preview", "out"));
        string layout = args.Length > 3 ? args[3] : "source";
        string managed = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed");
        string extender = Path.Combine(game, "BepInEx", "plugins", "000shcdese");
        string core = Path.Combine(game, "BepInEx", "core");
        string built = Path.Combine(units, "bin", "Release", "net481", "ByzantineUnits.dll");
        Console.WriteLine($"game: {game}\nunits: {units}\nart: {artRoot} ({layout})");
        if (layout != "source" && layout != "installed") { Fail("layout must be 'source' or 'installed'"); return 1; }

        CheckCatalog();
        CheckIdentities();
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
        if (File.Exists(built)) CheckBuiltAssembly(built, new[] { managed, extender, core }, version);
        else Fail("built plugin not found: " + built);
        CheckSourceGuards(units);
        CheckArt(artRoot, layout);

        Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
        return failures == 0 ? 0 : 1;
    }

    // 1. Catalog and identities ----------------------------------------------------------------------

    private static void CheckCatalog()
    {
        UnitVariant[] v = UnitCatalog.Variants;
        Report(v.Length == 8 && v.Select((x, i) => x.Index == i).All(b => b), "Catalog: eight buttons, indexed in order");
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
               v.Select(x => x.Source).Distinct().Count() == v.Length, "Catalog: folders, sources and button labels are unique");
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
        var clash = others.Where(o => o.Literal.StartsWith("ByzantineUnits", StringComparison.Ordinal) ||
                                      o.Literal == UnitCatalog.SaveKey).ToList();
        Report(clash.Count == 0, $"No string in ByzantinePreview or the Expansion mod ({others.Count} literals) uses our " +
            "save key, GUID or name prefix ByzantineUnits" + (clash.Count == 0 ? "" : ": " + string.Join("; ", clash)));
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
        Report(Regex.IsMatch(sprites, @"SetBodySpriteHook\([^)]*\)\s*\{\s*original\(renderer, file, image, colour, alternateFrame, chopFeet, transparency\);"),
            "Sprite hook calls the chained original first");
        Report(sprites.Contains("GetGMSprite((GameGM)file, slot, alternateFrame)") && sprites.Contains("if (!ReferenceEquals(renderer.sprite, stock))"),
            "Sprite hook leaves a sprite alone when another mod already changed it");
        Report(sprites.Contains("!route.TryReadTag(binding.UnitId, out _, out variant) || variant.File.Gm != file") &&
               !sprites.Contains("CHIMP_TYPE"),
            "Sprite hook draws only an exact tag of this file, never by carrier type");
        Report(Regex.IsMatch(placement, @"StartMapperDetour\(int item\)\s*\{[^}]*Disarm\(\);\s*int result = startOriginal\(item\);") &&
               placement.Contains("if (variant != null && item == variant.Mapper && result >= 0) armed = variant;"),
            "Any editor tool, including a stock tile, ends our session; only our button arms it");
        Report(placement.Contains("placementDepth <= 0 || variant == null || (int)args.UnitType != variant.Chimp"),
            "A unit is tagged only inside our PlaceMapperItem scope and only when it is the armed carrier type");
    }

    // 5. Art -----------------------------------------------------------------------------------------

    private static void CheckArt(string artRoot, string layout)
    {
        int found = 0;
        foreach (UnitVariant v in UnitCatalog.Variants)
        {
            // install.ps1 plans its copies from these lines, so the catalog stays the only list of units.
            Console.WriteLine($"ART\t{v.Index}\t{v.DisplayName}\t{v.Folder}\t{v.Source}\t{v.File.Name}");
            string folder = Path.Combine(artRoot, (layout == "source" ? v.Source : v.Folder).Replace('/', Path.DirectorySeparatorChar));
            string atlas = Path.Combine(folder, v.File.Name);
            string button = Path.Combine(folder, "button.png");
            if (!Directory.Exists(atlas))
            {
                Console.WriteLine($"INFO {v.DisplayName}: no atlas at {atlas}; its button stays disabled.");
                Console.WriteLine($"COVER\t{v.Index}\t{v.DisplayName}\tnone\t0\t0\t-\t-");
                continue;
            }
            found++;
            try
            {
                VerifiedAtlas verified = AtlasManifest.ReadVerified(atlas, v);
                AtlasManifest m = verified.Manifest;
                CrossCheckJson(atlas, m, v);
                var normal = new SortedSet<int>(verified.Frames.Where(f => !f.Alternate).Select(f => f.Slot));
                int alternate = verified.Frames.Count(f => f.Alternate);
                Report(true, $"{v.DisplayName}/{v.File.Name}: {normal.Count} frames + {alternate} in-betweens on {m.Pages.Count} page(s), " +
                    $"slots {normal.Min}-{normal.Max} of 0-{v.File.MaxSlot}; manifest and SHA-256 verified");
                string ranges = Ranges(normal);
                string blocks = string.Join("; ", v.File.Blocks.Select(b =>
                {
                    int have = normal.Count(s => s >= b.First && s <= b.Last), size = b.Last - b.First + 1;
                    return b.Name + " " + (have == size ? "full" : have == 0 ? "native" : $"partial {have}/{size}");
                }));
                Console.WriteLine($"INFO {v.DisplayName}: team colour '{m.TeamColour ?? "not stated"}'; slots {ranges}");
                Console.WriteLine($"INFO {v.DisplayName} blocks: {blocks}");
                Console.WriteLine($"COVER\t{v.Index}\t{v.DisplayName}\tart\t{normal.Count}\t{alternate}\t{ranges}\t{blocks}");
                if (File.Exists(button))
                {
                    (int w, int h) = AtlasManifest.PngSize(File.ReadAllBytes(button), button);
                    Report(w > 0 && h > 0 && w <= 256 && h <= 256, $"{v.DisplayName}: button.png is a {w}x{h} PNG");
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

    /// <summary>The plugin's own JSON reader must agree with System.Text.Json on every real manifest.</summary>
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
