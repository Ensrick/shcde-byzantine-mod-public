// tools/selftest/BindingCheck/Program.cs
//
// PURPOSE: Offline proof, against the INSTALLED bytes (read-only, Mono.Cecil), of every member the self-test
//          plugin reaches by name: the reflection strings of runtime/selftest/src/InstalledBindings.cs and
//          SelfTestRun.cs (EngineInterface.threadLock), plus the SE GameUnit offsets S1 reads (computed from
//          the installed SHCDESE.dll struct layout, sequential with its declared packing), the author's editor-button
//          route (EditorPanel.OnByzantineClick / OnTile / tiles), the DeferredArt counters of Units and Preview, the
//          batch-mode bypass line of ByzantineCombatAudio, the S2 speed writers' counters and records (RosterBalance
//          runtimes/MovementAdjustments/records, HopliteBalance movement/SpeedApplications) and the GameUnit position,
//          path and tribe offsets S2 samples, and the harness's own metadata (exactly one dependency).
//          Compile-time references (SE API, game types) are covered by AbiCheck --plugin on the harness DLL.
//
// USAGE:   BindingCheck <game folder>          exit 0 all found, 2 something missing, 1 usage / I/O
//
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Mono.Cecil;

internal static class Program
{
    private static int _pass, _fail;
    private static string _game;

    private static int Main(string[] args)
    {
        if ((args.Length != 1 && !(args.Length == 3 && args[1] == "--harness")) || !Directory.Exists(args[0]))
        {
            Console.Error.WriteLine("usage: BindingCheck <Stronghold Crusader Definitive Edition folder> [--harness <ByzantineSelfTest.dll>]");
            return 1;
        }
        _game = Path.GetFullPath(args[0]);
        if (args.Length == 3)
        {
            try { CheckHarness(Path.GetFullPath(args[2]), Path.Combine(_game, "BepInEx", "plugins")); }
            catch (Exception ex) { Console.WriteLine("ERROR " + ex); return 1; }
        }
        string plugins = Path.Combine(_game, "BepInEx", "plugins");
        string managed = Path.Combine(_game, "Stronghold Crusader Definitive Edition_Data", "Managed");
        try
        {
            CheckUnits(Find(plugins, "ByzantineUnits.dll"));
            CheckPreview(Find(plugins, "ByzantinePreview.dll"));
            CheckRoster(Find(plugins, "ByzantineRosterBalance.dll"));
            CheckHoplite(Find(plugins, "ByzantineHopliteBalance.dll"));
            CheckCombatAudio(Find(plugins, "ByzantineCombatAudio.dll"));
            CheckGame(Path.Combine(managed, "Assembly-CSharp.dll"));
            CheckUnityLogEvent(Path.Combine(managed, "UnityEngine.CoreModule.dll"));
            CheckLayout(Path.Combine(plugins, "000shcdese", "SHCDESE.dll"));
        }
        catch (Exception ex)
        {
            Console.WriteLine("ERROR " + ex);
            return 1;
        }
        Console.WriteLine(_fail == 0 ? $"BINDINGS PASS: {_pass} targets found in the installed bytes" : $"BINDINGS FAIL: {_fail} of {_pass + _fail} targets missing or different");
        return _fail == 0 ? 0 : 2;
    }

    // ---------------------------------------------------------------- targets

    private static void CheckUnits(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        const string V = "ByzantineUnits.UnitVariant";
        var plugin = Type(asm, "ByzantineUnits.UnitsPlugin");
        Field(plugin, "placement", true, "ByzantineUnits.UnitPlacement");
        Field(plugin, "panel", true, "ByzantineUnits.EditorPanel");
        Field(Type(asm, "ByzantineUnits.UnitCatalog"), "Variants", true, V + "[]");
        var variant = Type(asm, V);
        Prop(variant, "Index", "System.Int32");
        Prop(variant, "Key", "System.String");
        Prop(variant, "Loadout", "System.String");
        Prop(variant, "DisplayName", "System.String");
        Prop(variant, "Chimp", "System.Int32");
        Prop(variant, "Mapper", "System.Int32");
        Method(Type(asm, "ByzantineUnits.UnitSprites"), "Covers", true, "System.Boolean", V);
        var placement = Type(asm, "ByzantineUnits.UnitPlacement");
        Method(placement, "Arm", false, "System.Void", V, "System.Action");
        Prop(placement, "ArmedVariant", V);
        Prop(placement, "IsReady", "System.Boolean");
        Method(placement, "TryReadTag", false, "System.Boolean", "System.Int32", "System.Int32&", V + "&", "System.Int32&", "System.Int32&");
        Method(placement, "VanguardShieldFor", false, "System.Int32", "System.Int32");
        Method(Type(asm, "ByzantineUnits.EditorPanel"), "Place", false, "System.Boolean", V);
        var menu = Type(asm, "ByzantineUnits.ByzantineEditorMenuApi");
        Prop(menu, "IsActive", "System.Boolean");
        Method(menu, "GetExternal", true, "ByzantineUnits.ByzantineEditorMenuApi/ExternalAction", "System.String");
        Field(menu, "external", true, "System.Collections.Generic.Dictionary`2<System.String,ByzantineUnits.ByzantineEditorMenuApi/ExternalAction>");
        Field(Type(asm, "ByzantineUnits.ByzantineEditorMenuApi/ExternalAction"), "TryArm", false, "System.Func`1<System.Boolean>");
        Field(Type(asm, "ByzantineUnits.ByzantineEditorMenuApi/ExternalAction"), "Ready", false, "System.Func`1<System.Boolean>");
        Prop(menu, "IsAvailable", "System.Boolean");
        // The author's button route: the tab's Click handler, the tiles' Click handler and the tiles (S1 arming).
        var panel = Type(asm, "ByzantineUnits.EditorPanel");
        Method(panel, "OnByzantineClick", false, "System.Void", "System.Object", "Noesis.RoutedEventArgs");
        Method(panel, "OnTile", false, "System.Void", "ByzantineUnits.EditorPanel/Tile");
        Field(panel, "tiles", false, "System.Collections.Generic.List`1<ByzantineUnits.EditorPanel/Tile>");
        var tile = Type(asm, "ByzantineUnits.EditorPanel/Tile");
        Field(tile, "Key", false, "System.String");
        Field(tile, "Label", false, "System.String");
        Field(tile, "Variant", false, V);
        ArtStatistics(asm);
        Text(asm, "placed in the editor: unit ");
    }

    private static void CheckPreview(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        var plugin = Type(asm, "ByzantinePreview.PreviewPlugin");
        Field(plugin, "hoplites", true, "ByzantinePreview.HoplitePlacement");
        Field(plugin, "borderRiders", true, "ByzantinePreview.BorderRiderPlacement");
        foreach (var (name, mapper) in new[] { ("ByzantinePreview.HoplitePlacement", 272), ("ByzantinePreview.BorderRiderPlacement", 354) })
        {
            var t = Type(asm, name);
            Method(t, "Arm", false, "System.Void", "System.Action");
            Prop(t, "IsArmed", "System.Boolean");
            Method(t, "ReadIdentity", false, "System.Void", "System.Int32", "System.Int32&", "System.Boolean&");
            Const(t, "Mapper", mapper);
        }
        ArtStatistics(asm);
        Text(asm, "Hoplite editor unit placed id=");
        Text(asm, "Border Rider editor unit placed id=");
    }

    private static void CheckRoster(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        var p = Type(asm, "ByzantineStats.StatProfile");
        Field(p, "Profiles", true, "System.Collections.Generic.Dictionary`2<System.String,ByzantineStats.StatProfile>");
        Field(p, "Key", false, "System.String");
        Field(p, "Carrier", false, "SHCDESE.Interop.eChimps");
        foreach (string f in new[] { "NativeHp", "Hp", "NativeSpeed", "Speed" }) Field(p, f, false, "System.Int32");
        // S2: the roster speed writer's runtimes, counter and per-unit record (InstalledBindings.ResolveWriters).
        const string R = "ByzantineStats.ExactUnitStatsRuntime";
        Field(Type(asm, "ByzantineStats.RosterBalancePlugin"), "runtimes", true, "System.Collections.Generic.List`1<System.IDisposable>");
        var runtime = Type(asm, R);
        Field(runtime, "speed", false, "System.Boolean");
        Field(runtime, "saveKey", false, "System.String");
        Field(runtime, "records", false, "System.Collections.Generic.Dictionary`2<System.UInt32," + R + "/Record>");
        Prop(runtime, "MovementAdjustments", "System.Int64");
        var record = Type(asm, R + "/Record");
        Field(record, "SpeedActive", false, "System.Boolean");
        Field(record, "AppliedSpeed", false, "System.UInt16");
        Field(record, "LastMarker", false, "System.UInt32");
    }

    /// <summary>S2: the Hoplite speed writer's runtime and counter (InstalledBindings.ResolveWriters).</summary>
    private static void CheckHoplite(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        Field(Type(asm, "ByzantineStats.HopliteBalancePlugin"), "movement", true, "ByzantineStats.HopliteMovementRuntime");
        Prop(Type(asm, "ByzantineStats.HopliteMovementRuntime"), "SpeedApplications", "System.Int64");
    }

    /// <summary>ByzantineStartupArt.DeferredArt.GetStatistics() and the ArtStatistics counters S1 reads (each assembly has its own copy).</summary>
    private static void ArtStatistics(AssemblyDefinition asm)
    {
        Method(Type(asm, "ByzantineStartupArt.DeferredArt"), "GetStatistics", true, "ByzantineStartupArt.ArtStatistics");
        var stats = Type(asm, "ByzantineStartupArt.ArtStatistics");
        foreach (string f in new[] { "PagesRealized", "SpritesRealized", "DecodeAttempts", "FileReads", "ResidentRgbaBytes", "Failures" }) Field(stats, f, false, "System.Int64");
    }

    /// <summary>The batch-mode bypass line S0 reports as scope evidence (SelfTestRun.BatchScope).</summary>
    private static void CheckCombatAudio(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        Text(asm, "Combat audio swaps bypassed in batch mode.");
    }

    private static void CheckUnityLogEvent(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        var app = asm.MainModule.GetType("UnityEngine.Application");
        var callback = asm.MainModule.GetType("UnityEngine.Application/LogCallback");
        var e = app?.Events.SingleOrDefault(x => x.Name == "logMessageReceived");
        var invoke = callback?.Methods.SingleOrDefault(x => x.Name == "Invoke");
        bool Accessor(MethodDefinition m) => m != null && m.DeclaringType == app && m.IsPublic && m.IsStatic &&
            m.ReturnType.FullName == "System.Void" && m.Parameters.Count == 1 &&
            m.Parameters[0].ParameterType.FullName == "UnityEngine.Application/LogCallback" &&
            m.Parameters[0].ParameterType.Scope == asm.MainModule;
        bool ok = app != null && callback != null && e != null && e.DeclaringType == app &&
            e.EventType.FullName == callback.FullName && e.EventType.Scope == asm.MainModule &&
            Accessor(e.AddMethod) && Accessor(e.RemoveMethod) && invoke != null && !invoke.IsStatic && invoke.IsPublic &&
            invoke.ReturnType.FullName == "System.Void" && invoke.Parameters.Count == 3 &&
            invoke.Parameters[0].ParameterType.FullName == "System.String" && invoke.Parameters[1].ParameterType.FullName == "System.String" &&
            invoke.Parameters[2].ParameterType.FullName == "UnityEngine.LogType" && invoke.Parameters[2].ParameterType.Scope == asm.MainModule;
        string what = "declared public static UnityEngine.Application.logMessageReceived : LogCallback(string,string,LogType)";
        if (ok) Pass(what); else Fail(what, "G0 preconversion event contract missing or different");
    }

    private static void CheckGame(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        Field(Type(asm, "EngineInterface"), "threadLock", true, "System.Object");
        var viewModel = Type(asm, "CrusaderDE.MainViewModel");
        Field(viewModel, "viewModelLoaded", true, "System.Boolean");
        PublishedViewModelField(viewModel);
        RolloverField(viewModel, "HUDmain", false, "CrusaderDE.HUD_Main");
        RolloverField(viewModel, "_show_HUD_Troops", true, "System.Boolean");
        RolloverField(viewModel, "xThreadStruct", true, "System.Int32");
        RolloverField(viewModel, "xThreadSiegeStruct", true, "System.Int32");
        RolloverField(viewModel, "xThreadString", true, "System.String");

        // S1's placement-preview probe (runtime/selftest/src/EditorGhostProbe.cs, GitHub #2)
        var ed = Type(asm, "EditorDirector");
        Field(ed, "mouseTileX", false, "System.Single");
        Field(ed, "mouseTileY", false, "System.Single");
        Field(ed, "overNoesisUI", false, "System.Boolean");
        Field(ed, "leftMouseStateForEngine", false, "System.Int32");
        Field(ed, "upPending", false, "System.Boolean");
        Method(ed, "preDLLCallActions", false, "System.Void", "System.Int32&", "System.Int32&");
        var map = Type(asm, "GameMap");
        Field(map, "instance", true, "GameMap");
        Field(map, "mouseCursorGO", false, "UnityEngine.GameObject");
        Field(map, "mouseCursorGO2", false, "UnityEngine.GameObject");
        Field(map, "flies", false, "System.Collections.Generic.Dictionary`2<System.Int32,Fly>");
        Field(map, "chimps", false, "System.Collections.Generic.Dictionary`2<System.Int32,Chimp>");
        Field(map, "pixies", false, "System.Collections.Generic.Dictionary`2<System.Int32,Pixie>");
        Method(map, "addUpdatePixie", false, "System.Void", "System.Int32", "System.Int32", "System.Int32", "System.Int32", "System.Int32",
            "System.Single", "System.Int32", "System.Int32", "System.Boolean", "System.Int32", "System.Int32", "System.Int32");
        var pixie = Type(asm, "Pixie");
        Field(pixie, "type", false, "System.Int32");
        Field(pixie, "state", false, "System.Int32");
        Field(Type(asm, "GameSprite"), "sprRenderer", false, "UnityEngine.SpriteRenderer");
        // The staged #2 fix (runtime/units/pending/editor-ghost-2, EditorPixie): a pixie is a pool-0 sprite under
        // ObjectPool.ContainerUsedObjs[0] when SetBodySprite paints it.
        var pool = Type(asm, "ObjectPool");
        Field(pool, "instance", true, "ObjectPool");
        Field(pool, "ContainerUsedObjs", false, "UnityEngine.GameObject[]");
        Method(map, "addUpdateFly", false, "System.Void", "System.Int32", "System.Int32", "System.Int32", "System.Int32", "System.Int32",
            "System.Single", "System.Int32", "System.Int32", "System.Int32", "System.Int32", "System.Int32", "System.Int32", "System.Int32", "System.Int32");
        Method(map, "mapGameTileToTilemapCoord", false, "System.Void", "System.Int32", "System.Int32", "System.Int32&", "System.Int32&");
        Method(map, "getMapTile", false, "GameMapTile", "System.Int32", "System.Int32");
        Method(map, "processTestMap", false, "System.Void", "System.Int16[]", "System.Int32", "EngineInterface/PlayState", "System.Byte[]");
        Method(Type(asm, "EngineInterface"), "PlaceMapperItem", true, "System.Void", "System.Int32", "System.Int32", "System.Int32", "System.Int32",
            "System.Int32", "System.Boolean", "System.Boolean", "System.Int32");
        var sm = Type(asm, "SpriteMapping");
        Method(sm, "SetBodySprite", true, "System.Void", "UnityEngine.SpriteRenderer", "System.Int32", "System.Int32", "System.Int32",
            "System.Boolean", "System.Int32", "System.Int32");
        Method(sm, "getBodyImage", true, "UnityEngine.Sprite", "System.Int32", "System.Int32", "System.Boolean");
    }

    private static void CheckLayout(string path)
    {
        var asm = Load(path);
        if (asm == null) return;
        var unit = Type(asm, "SHCDESE.Interop.GameUnit");
        if (unit == null) return;
        var offsets = Layout(unit, out int size);
        Expect("SHCDESE.Interop.GameUnit size", size, 1168);
        foreach (var (field, offset, type) in new[]
        {
            ("r_CurrentSpeed2", 0x346, "System.UInt16"), ("r_CurrentSpeed", 0x348, "System.UInt16"), ("r_SpeedBonus", 0x2BA, "System.UInt16"),
            ("r_AIState", 0x2BC, "System.UInt16"), ("N000000AA", 0x2B8, "System.UInt16"), ("N000000D4", 0x408, "System.UInt32"),
            ("r_ContextCurrentPositionTileId", 0x400, "System.UInt32"), ("r_CurrentHealth", 0x3C4, "System.UInt32"), ("r_MaxHealth", 0x3C8, "System.UInt32"),
            ("r_GlobalId", 0x94, "System.UInt32"), ("r_ControllableForPlayerId", 0x92, "System.UInt16"),
            // S2 samples (named SE fields; offsets as the SE source comments them, v2.14.1 Interop/GameUnit.cs)
            ("r_AliveState", 0x88, "SHCDESE.Interop.Enums.AliveState"), ("r_UnitChimp", 0x8A, "SHCDESE.Interop.eChimps"),
            ("r_CurrentWorldPositionX", 0xB2, "System.UInt16"), ("r_CurrentWorldPositionY", 0xB4, "System.UInt16"),
            ("r_CurrentTilePositionX", 0xC0, "System.UInt16"), ("r_CurrentTilePositionY", 0xC2, "System.UInt16"),
            ("r_TargetTilePositionX2", 0xE8, "System.UInt16"), ("r_TargetTilePositionY2", 0xEA, "System.UInt16"),
            ("r_PathPlanRelated1", 0xF0, "System.UInt16"), ("r_PathPlanStateBitFlags", 0xF2, "System.UInt16"), ("r_MovementSubstep", 0xF4, "System.UInt16"),
            ("r_CurrentPathPlanIndex", 0xF6, "System.UInt16"), ("r_PathPlanLength", 0xF8, "System.UInt16"),
            ("r_TribeId", 0x2D4, "System.UInt16"), ("r_AliveTicks1", 0x34C, "System.UInt32"), ("r_AI_LastIssuedTribeCommand", 0x398, "System.UInt16"),
        })
        {
            if (!offsets.TryGetValue(field, out var info)) { Fail($"GameUnit.{field}", "field not found"); continue; }
            if (info.Offset != offset || info.Type != type) Fail($"GameUnit.{field}", $"at 0x{info.Offset:X} {info.Type}, expected 0x{offset:X} {type}");
            else Pass($"GameUnit.{field} at 0x{offset:X} ({type})");
        }
    }

    /// <summary>
    /// The harness DLL's own BepInEx metadata: GUID byzantine.selftest and exactly ONE dependency, hard, on the Script
    /// Extender (present in the install). A soft dependency is a FAIL: BepInEx's depth-first topological sort pulls
    /// every named plugin forward, so the run would boot a different plugin order than the author's (review 2026-10-12).
    /// </summary>
    private static void CheckHarness(string dll, string plugins)
    {
        var installed = new Dictionary<string, string>(StringComparer.Ordinal);
        foreach (string f in Directory.GetFiles(plugins, "*.dll", SearchOption.AllDirectories))
        {
            try
            {
                using var a = AssemblyDefinition.ReadAssembly(f, new ReaderParameters { ReadingMode = ReadingMode.Deferred, InMemory = true });
                foreach (var t in a.MainModule.Types)
                    foreach (var ca in t.CustomAttributes.Where(c => c.AttributeType.Name == "BepInPlugin"))
                        installed[(string)ca.ConstructorArguments[0].Value] = Path.GetRelativePath(_game, f).Replace('\\', '/');
            }
            catch (BadImageFormatException) { }   // native DLLs in the SE folder
        }
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.Combine(_game, "BepInEx", "core"));   // BepInDependency.DependencyFlags lives in BepInEx.dll
        var asm = AssemblyDefinition.ReadAssembly(dll, new ReaderParameters { ReadingMode = ReadingMode.Deferred, InMemory = true, AssemblyResolver = resolver });
        var plugin = asm.MainModule.Types.FirstOrDefault(t => t.CustomAttributes.Any(c => c.AttributeType.Name == "BepInPlugin"));
        if (plugin == null) { Fail("harness BepInPlugin attribute", "not found in " + dll); return; }
        var meta = plugin.CustomAttributes.First(c => c.AttributeType.Name == "BepInPlugin");
        string guid = (string)meta.ConstructorArguments[0].Value;
        if (guid == "byzantine.selftest") Pass($"harness BepInPlugin GUID {guid} ({plugin.FullName})"); else Fail("harness BepInPlugin GUID", guid);
        if (installed.ContainsKey(guid)) Fail("harness not installed", "a plugin with GUID " + guid + " is installed at " + installed[guid]);
        else Pass("harness GUID not installed in the game (it is only ever installed for one run)");
        int hard = 0;
        foreach (var dep in plugin.CustomAttributes.Where(c => c.AttributeType.Name == "BepInDependency"))
        {
            string depGuid = (string)dep.ConstructorArguments[0].Value;
            int flags = dep.ConstructorArguments.Count > 1 ? Convert.ToInt32(dep.ConstructorArguments[1].Value) : 1;
            bool isHard = (flags & 1) != 0;
            if (isHard)
            {
                hard++;
                if (depGuid == "000shcdese" && installed.ContainsKey(depGuid)) Pass($"hard dependency {depGuid} installed at {installed[depGuid]}");
                else Fail($"hard dependency {depGuid}", installed.ContainsKey(depGuid) ? "only the Script Extender may be a hard dependency" : "not installed: BepInEx would skip the harness");
            }
            else Fail($"soft dependency {depGuid}", "the harness must declare no soft dependency: it would reorder the author's plugins (BepInEx topological sort)");
        }
        if (hard != 1) Fail("harness hard dependencies", hard + " (expected exactly one: 000shcdese)");
    }

    // ---------------------------------------------------------------- helpers

    private static string Find(string root, string fileName)
    {
        var hits = Directory.GetFiles(root, fileName, SearchOption.AllDirectories);
        if (hits.Length == 1) return hits[0];
        Fail("installed " + fileName, hits.Length == 0 ? "not found under BepInEx/plugins" : "found " + hits.Length + " times: " + string.Join(", ", hits));
        return null;
    }

    private static AssemblyDefinition Load(string path)
    {
        if (path == null) return null;
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.GetDirectoryName(path));
        var asm = AssemblyDefinition.ReadAssembly(path, new ReaderParameters { ReadingMode = ReadingMode.Deferred, AssemblyResolver = resolver, InMemory = true });
        string sha;
        using (var s = File.OpenRead(path)) sha = Convert.ToHexString(SHA256.HashData(s)).ToLowerInvariant();
        string version = asm.CustomAttributes.FirstOrDefault(a => a.AttributeType.Name == "AssemblyInformationalVersionAttribute")?.ConstructorArguments[0].Value as string;
        Console.WriteLine($"DLL {Path.GetRelativePath(_game, path).Replace('\\', '/')} {asm.Name.Name} {version ?? asm.Name.Version.ToString()} sha256 {sha}");
        return asm;
    }

    private static TypeDefinition Type(AssemblyDefinition asm, string fullName)
    {
        string[] parts = fullName.Split('/');
        TypeDefinition t = asm.MainModule.GetType(parts[0]);
        for (int i = 1; t != null && i < parts.Length; i++) t = t.NestedTypes.FirstOrDefault(n => n.Name == parts[i]);
        if (t == null) Fail("type " + fullName + " in " + asm.Name.Name, "not found");
        else Pass("type " + fullName + " in " + asm.Name.Name);
        return t;
    }

    private static void Field(TypeDefinition t, string name, bool isStatic, string type)
    {
        if (t == null) { Fail($"field ?.{name}", "declaring type missing"); return; }
        var f = t.Fields.FirstOrDefault(x => x.Name == name);
        string what = $"{(isStatic ? "static " : "")}field {t.FullName}.{name} : {type}";
        if (f == null) Fail(what, "not found");
        else if (f.IsStatic != isStatic || f.FieldType.FullName != type) Fail(what, $"found {(f.IsStatic ? "static " : "")}{f.FieldType.FullName}");
        else Pass(what);
    }

    private static void PublishedViewModelField(TypeDefinition t)
    {
        const string type = "CrusaderDE.MainViewModel";
        var f = t?.Fields.FirstOrDefault(x => x.Name == "instance");
        const string what = "declared private static field CrusaderDE.MainViewModel.instance : CrusaderDE.MainViewModel";
        if (t == null || t.FullName != type || f == null || f.DeclaringType != t ||
            !f.IsPrivate || !f.IsStatic || f.FieldType.FullName != type)
            Fail(what, "observer contract missing or different");
        else Pass(what);
    }

    private static void RolloverField(TypeDefinition t, string name, bool isPrivate, string type)
    {
        var f = t?.Fields.FirstOrDefault(x => x.Name == name);
        string what = $"declared {(isPrivate ? "private" : "public")} instance field CrusaderDE.MainViewModel.{name} : {type}";
        if (t == null || t.FullName != "CrusaderDE.MainViewModel" || f == null || f.DeclaringType != t || f.IsStatic ||
            f.FieldType.FullName != type || (isPrivate ? !f.IsPrivate : !f.IsPublic))
            Fail(what, "rollover witness contract missing or different");
        else Pass(what);
    }

    private static void Prop(TypeDefinition t, string name, string type)
    {
        if (t == null) { Fail($"property ?.{name}", "declaring type missing"); return; }
        var p = t.Properties.FirstOrDefault(x => x.Name == name);
        string what = $"property {t.FullName}.{name} : {type}";
        if (p == null || p.GetMethod == null) Fail(what, "not found or no getter");
        else if (p.PropertyType.FullName != type) Fail(what, "found " + p.PropertyType.FullName);
        else Pass(what + (p.GetMethod.IsStatic ? " (static)" : ""));
    }

    private static void Method(TypeDefinition t, string name, bool isStatic, string returns, params string[] parameters)
    {
        if (t == null) { Fail($"method ?.{name}", "declaring type missing"); return; }
        string what = $"{(isStatic ? "static " : "")}method {t.FullName}.{name}({string.Join(", ", parameters)}) : {returns}";
        var m = t.Methods.FirstOrDefault(x => x.Name == name && x.IsStatic == isStatic && x.ReturnType.FullName == returns
            && x.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(parameters));
        if (m != null) { Pass(what); return; }
        var others = t.Methods.Where(x => x.Name == name).Select(x => $"{(x.IsStatic ? "static " : "")}{x.ReturnType.FullName} {name}({string.Join(", ", x.Parameters.Select(p => p.ParameterType.FullName))})").ToList();
        Fail(what, others.Count == 0 ? "not found" : "found only " + string.Join(" | ", others));
    }

    private static void Const(TypeDefinition t, string name, int value)
    {
        if (t == null) { Fail($"const ?.{name}", "declaring type missing"); return; }
        var f = t.Fields.FirstOrDefault(x => x.Name == name);
        string what = $"const {t.FullName}.{name} = {value}";
        if (f == null || !f.HasConstant) Fail(what, "not found");
        else if (Convert.ToInt32(f.Constant) != value) Fail(what, "found " + f.Constant);
        else Pass(what);
    }

    /// <summary>A user-string literal the S1 checks match in the plugin's log lines.</summary>
    private static void Text(AssemblyDefinition asm, string text)
    {
        bool found = asm.MainModule.Types.SelectMany(AllTypes).SelectMany(t => t.Methods).Where(m => m.HasBody)
            .SelectMany(m => m.Body.Instructions).Any(i => i.Operand is string s && s.Contains(text, StringComparison.Ordinal));
        if (found) Pass($"log text \"{text}\" in {asm.Name.Name}");
        else Fail($"log text \"{text}\" in {asm.Name.Name}", "no string literal contains it (the S1 'logged by its plugin' check would fail)");
    }

    private static IEnumerable<TypeDefinition> AllTypes(TypeDefinition t) => new[] { t }.Concat(t.NestedTypes.SelectMany(AllTypes));

    private static void Expect(string what, int actual, int expected)
    {
        if (actual == expected) Pass($"{what} = {expected}");
        else Fail(what, $"{actual}, expected {expected}");
    }

    private static void Pass(string what) { _pass++; Console.WriteLine("PASS " + what); }
    private static void Fail(string what, string why) { _fail++; Console.WriteLine($"FAIL {what}: {why}"); }

    // ---------------------------------------------------------------- struct layout (sequential/explicit, declared packing)

    private static Dictionary<string, (int Offset, string Type)> Layout(TypeDefinition t, out int size)
    {
        var result = new Dictionary<string, (int, string)>(StringComparer.Ordinal);
        int pack = t.PackingSize > 0 ? t.PackingSize : 8;
        int offset = 0, maxAlign = 1;
        foreach (var f in t.Fields.Where(x => !x.IsStatic))
        {
            var (sz, al) = SizeAlign(f.FieldType);
            int a = Math.Min(al, pack);
            int at = t.IsExplicitLayout ? f.Offset : Align(offset, a);
            result[f.Name] = (at, f.FieldType.FullName);
            offset = Math.Max(offset, at + sz);
            maxAlign = Math.Max(maxAlign, a);
        }
        size = Align(offset, maxAlign);
        if (t.ClassSize > size) size = t.ClassSize;
        return result;
    }

    private static int Align(int value, int alignment) => alignment <= 1 ? value : (value + alignment - 1) / alignment * alignment;

    private static (int Size, int Align) SizeAlign(TypeReference r)
    {
        if (r.IsPointer || r.IsByReference || r.IsFunctionPointer) return (8, 8);
        switch (r.MetadataType)
        {
            case MetadataType.Boolean: case MetadataType.Byte: case MetadataType.SByte: return (1, 1);
            case MetadataType.Char: case MetadataType.Int16: case MetadataType.UInt16: return (2, 2);
            case MetadataType.Int32: case MetadataType.UInt32: case MetadataType.Single: return (4, 4);
            case MetadataType.Int64: case MetadataType.UInt64: case MetadataType.Double: case MetadataType.IntPtr: case MetadataType.UIntPtr: return (8, 8);
        }
        TypeDefinition d = r.Resolve() ?? throw new InvalidOperationException("cannot resolve " + r.FullName);
        if (d.IsEnum) return SizeAlign(d.Fields.First(f => !f.IsStatic).FieldType);
        if (!d.IsValueType) return (8, 8);
        var fields = Layout(d, out int size);
        int align = 1;
        int pack = d.PackingSize > 0 ? d.PackingSize : 8;
        foreach (var f in d.Fields.Where(x => !x.IsStatic)) align = Math.Max(align, Math.Min(SizeAlign(f.FieldType).Align, pack));
        return (size, align);
    }
}
