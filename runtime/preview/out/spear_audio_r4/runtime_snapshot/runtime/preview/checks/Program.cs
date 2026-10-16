using System;
using System.Collections.Generic;
using System.Collections.Immutable;
using System.IO;
using System.Linq;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;
using ByzantinePreview;

/// <summary>
/// Offline checks for the preview plugin, read from assembly metadata and the asset files. It never
/// starts the game and never writes to the game folder.
///  1. The game members the plugin calls exist with the signatures it expects.
///  2. The Script Extender provides the load event and the GM numbers the catalog uses.
///  3. Every assembly and member the built DLL references resolves in the installed game.
///  4. Every unit asset folder parses, fits its carrier's slots and matches its manifest hashes.
/// Usage: PreviewChecks [gameDir] [previewDir]
/// </summary>
internal static class Program
{
    private static int failures;

    private static int Main(string[] args)
    {
        if (args.Length == 5 && args[0] == "--voices-only")
        {
            string bank = args[4] == "installed" ? Path.Combine(args[3], "..", "HopliteAudio", "HopliteVoices.dat")
                : Path.Combine(args[3], "audio", "HopliteVoices.dat");
            CheckHopliteVoiceNames(args[2], bank);
            BorderRiderVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        if (args.Length > 0 && args[0] == "--border-voice-only")
        {
            if (args.Length != 5)
            {
                Console.Error.WriteLine("Usage: --border-voice-only <gameDir> <previewDir> <artRoot> source|installed");
                return 2;
            }
            BorderRiderVoiceChecks.Check(args[1], args[2], args[3], args[4], Report);
            Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
            return failures == 0 ? 0 : 1;
        }
        string game = args.Length > 0 ? args[0]
            : @"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition";
        string preview = args.Length > 1 ? args[1]
            : Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));
        string managed = Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed");
        string extender = Path.Combine(game, "BepInEx", "plugins", "000shcdese");
        string core = Path.Combine(game, "BepInEx", "core");
        string built = Path.Combine(preview, "bin", "Release", "net481", "ByzantinePreview.dll");
        Console.WriteLine($"game: {game}\npreview: {preview}");
        if (File.Exists(built)) Console.WriteLine("runtime SHA256: " + Sha(built));

        CheckHopliteIdentities();
        CheckHopliteAppearanceAndRun();
        HopliteAttackChecks.Check(Report);
        HopliteCombatChecks.Check(Report);
        CheckBorderRiderIdentities();
        CheckBorderRiderSlots();
        CheckEditorGhostFrame();
        CheckSpriteSlotSelection(preview);
        CheckHopliteCelebrateSequence();
        CheckHopliteAlertSequence(preview);
        CheckHopliteRestSequence(preview);
        CheckHopliteDigSequence(preview);
        CheckHopliteLadderSequence(preview);
        CheckHopliteVoiceNames(preview);
        BorderRiderVoiceChecks.Check(game, preview, args.Length > 2 ? args[2] : Path.Combine(preview, "out"),
            args.Length > 3 ? args[3] : "source", Report);

        using (var csharp = new Md(Path.Combine(managed, "Assembly-CSharp.dll")))
        using (var se = new Md(Path.Combine(extender, "SHCDESE.dll")))
        {
            CheckGameMembers(csharp);
            CheckExtender(se, extender);
        }
        string version = "?";
        try
        {
            using JsonDocument info = JsonDocument.Parse(File.ReadAllText(Path.Combine(preview, "info.json")));
            version = info.RootElement.GetProperty("Version").GetString();
        }
        catch (Exception ex) { Fail("preview info.json unreadable: " + ex.Message); }
        if (File.Exists(built)) CheckBuiltAssembly(built, new[] { managed, extender, core }, version);
        else Fail("built plugin not found: " + built);
        CheckGarrisonReceiptAbi(game);
        CheckAssets(Path.Combine(preview, "out", "units"));

        Console.WriteLine(failures == 0 ? "ALL CHECKS PASSED" : $"{failures} CHECK(S) FAILED");
        return failures == 0 ? 0 : 1;
    }

    // 1. Game members -------------------------------------------------------------------------------

    private static void CheckHopliteVoiceNames(string preview, string datPath = null)
    {
        bool mapped = HopliteVoiceNames.Required.Length == 27 &&
            HopliteVoiceNames.TryMapNative(@"EnglishSpeech\Troops\Pike_M5.wav", out string longMove) &&
            longMove == "Hoplite_M5.wav" &&
            HopliteVoiceNames.TryMapNative(@"EnglishSpeech\Troops\Spear_Ladder2.wav", out string ladder) &&
            ladder == "Hoplite_Ladder2.wav" &&
            !HopliteVoiceNames.TryMapNative("Pike_Victory1.wav", out _) &&
            !HopliteVoiceNames.TryMapNative("Arch_M5.wav", out _);
        Report(mapped, "Exact Hoplite speech maps native events one-to-one, with no victory slot");

        string dat = datPath ?? Path.Combine(preview, "out", "audio", "HopliteVoices.dat");
        bool pack = false;
        if (File.Exists(dat))
        {
            try
            {
                using var input = new BinaryReader(File.OpenRead(dat));
                var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                pack = System.Text.Encoding.ASCII.GetString(input.ReadBytes(8)) == "HPLTVOX1" &&
                    input.ReadInt32() == 27;
                if (pack)
                    for (int i = 0; i < 27; i++)
                    {
                        int length = input.ReadUInt16();
                        string name = System.Text.Encoding.UTF8.GetString(input.ReadBytes(length));
                        int rate = input.ReadInt32(), channels = input.ReadUInt16(), samples = input.ReadInt32();
                        byte[] nonce = input.ReadBytes(16);
                        int payload = input.ReadInt32();
                        pack &= names.Add(name) && HopliteVoiceNames.IsExpected(name) &&
                            rate == 44100 && channels == 1 && samples > 0 &&
                            payload == samples * 2 && nonce.Length == 16;
                        input.BaseStream.Seek(payload, SeekOrigin.Current);
                    }
                pack &= names.Count == 27 && HopliteVoiceNames.AllPresent(names.Contains) &&
                    input.BaseStream.Position == input.BaseStream.Length;
            }
            catch { pack = false; }
        }
        Report(pack, "Hoplite voice DAT has 27 entries and no victory recording");

        string plugin = File.ReadAllText(Path.Combine(preview, "src", "PreviewPlugin.cs"));
        string runtime = File.ReadAllText(Path.Combine(preview, "src", "HopliteAudioRuntime.cs"));
        Report(plugin.Contains("if (entry.Value && (exactHoplite || exactBorderRider))") &&
            plugin.Contains("bool exactHoplite = unit.Name == \"Hoplite\"") &&
            plugin.Contains("bool exactBorderRider = unit.Name == \"BorderRider\""),
            "Only exact-tagged Hoplite and Border Rider art can be enabled; other carrier-wide swaps stay withheld");
        Report(runtime.Contains("placement.ReadIdentity(unitId, out int global, out bool tagged)") &&
            runtime.Contains("if (!tagged) return false;") &&
            runtime.Contains("ResolveSpeaker() > 0") &&
            runtime.Contains("queueHook.Trampoline(manager, replacement == IntPtr.Zero ? filename : replacement)"),
            "Voice redirect is exact-Hoplite gated and ordinary Pike queues retain native filenames");
        string bridge = File.ReadAllText(Path.Combine(preview, "src", "ByzantineVoiceBridge.cs"));
        Report(Regex.IsMatch(runtime, @"exactSpeech\.Value = true;\s*//[^\r\n]*\s*else if \(!disposed && !GameNetworkAPI\.IsMultiplayerGame\(\)\)\s*sharedChimp\.Value = chimpType;") &&
            runtime.Contains("else if (!disposed && sharedChimp.Value != 0 && filename != IntPtr.Zero)") &&
            bridge.Contains("int speaker = clickedUnit > 0 ? clickedUnit : FirstSelectedLocal(chimpType);"),
            "ByzantineUnits voice families are asked only for single-player lines that are not an exact Hoplite's");
    }

    private static void CheckHopliteAppearanceAndRun()
    {
        var ids = new HopliteIdentities();
        var counts = new int[HopliteAppearance.Count];
        for (int global = 1; global <= 100000; global++)
        {
            int choice = HopliteAppearance.ForGlobal(global);
            if (choice < 0 || choice >= counts.Length) { Fail("Appearance selector is outside its asset range."); return; }
            counts[choice]++;
            if (global <= 100) ids.Add(global);
        }
        var choices = Enumerable.Range(1, 100).ToDictionary(g => g, HopliteAppearance.ForGlobal);
        byte[] saved = ids.Save(); var restored = new HopliteIdentities(); restored.Load(saved);
        Report(Enumerable.Range(1, 100).All(g => restored.Contains(g) &&
            HopliteAppearance.ForGlobal(g) == choices[g]), "Hoplite shield/beard choices use saved global identities.");
        Report(counts.All(n => n > 6000 && n < 8500), "All fourteen independent appearance combinations occur without severe bias.");
        Report(Enumerable.Range(0, 14).Select(HopliteAppearance.DirectoryName).Distinct().Count() == 14,
            "Appearance indices resolve to fourteen unique stable asset directories.");
        bool invalid = false; try { HopliteAppearance.ForGlobal(0); } catch (ArgumentOutOfRangeException) { invalid = true; }
        Report(invalid, "Invalid or unbound identity cannot acquire appearance art.");
        CheckHoplitePlayback();
        var frames = new List<FrameEntry>();
        for (int slot = 0; slot < 128; slot++) frames.Add(new FrameEntry(slot, false, 0, 0, 0, 1, 1, 0, 0, 64));
        Report(HopliteRunSequence.IsCompleteAtlas(frames), "Run requires the complete 128 normal slots.");
        frames[127] = frames[0]; Report(!HopliteRunSequence.IsCompleteAtlas(frames), "Run rejects duplicated/missing slots.");
    }

    private static void CheckHoplitePlayback()
    {
        bool good = true, sawRun = false;
        var gait = new HopliteTravelSequence();
        int last = -1;
        for (uint t = 0; t <= 144; t++)
        {
            good &= gait.TrySlot(3, true, new HopliteTravelSample(t, (int)t / 3, 0, 3), out int slot, out bool run);
            good &= slot / 8 == (t / 3) % 16 && slot % 8 == 3;
            sawRun |= run; last = slot;
        }
        Report(good && sawRun, "Run follows displacement: sixteen substeps per cycle, nominal 1.2 s rather than 0.9 s.");
        for (uint t = 145; t <= 180; t++)
        {
            gait.TrySlot(3, true, new HopliteTravelSample(t, 48, 0, 3), out int slot, out _);
            good &= slot == last;
        }
        Report(good, "A stalled path cannot keep cycling run legs.");
        gait.Reset(); good = true;
        for (uint t = 0; t <= 144; t++)
        {
            gait.TrySlot(3, true, new HopliteTravelSample(t, (int)t / 4, (int)t / 4, 3), out int slot, out bool run);
            good &= !run && slot / 8 == (t / 4) % 16;
        }
        Report(good, "Slow formation travel stays on the walk; diagonal travel counts each substep once.");
        gait.Reset(); good = true;
        for (uint t = 0; t <= 196; t++)
        {
            int x = ((int)t / 7) * 2 + (((int)t % 7) >= 3 ? 1 : 0);
            gait.TrySlot(3, true, new HopliteTravelSample(t, x, 0, 3), out _, out bool run);
            good &= !run;
        }
        Report(good, "A modest 3/4-tick formation slowdown also selects walk instead of alternating gait spuriously.");
        gait.Reset(); good = true;
        for (uint t = 0; t <= 240; t++)
        {
            int x = t <= 96 ? (int)t / 3 : 32 + ((int)t - 96) / 5;
            gait.TrySlot(3, true, new HopliteTravelSample(t, x, 0, 3), out int slot, out bool run);
            if (t == 240) good &= !run;
            good &= slot / 8 == x % 16;
        }
        Report(good, "Fast-to-slow gait transition preserves distance phase and returns to walk.");
        good = !gait.TrySlot(3, false, default, out _, out _) &&
            !gait.TrySlot(192, true, default, out _, out _) &&
            !gait.TrySlot(3, true, new HopliteTravelSample(0, 0, 0, 8), out _, out _);
        Report(good, "Travel rejects invalid identity/state, idle/death sprites and directions.");
        good = true;
        for (int pitch = 0; pitch < 3; pitch++) for (int facing = 0; facing < 8; facing++)
        {
            int source = 290 + pitch * 64 + facing;
            good &= HopliteMeleeSequence.TrySlot(source, 0, 3, out int jab) && jab == source + 24;
            good &= HopliteMeleeSequence.TrySlot(source, 3, 3, out int overhead) && overhead == source + 48;
            good &= HopliteMeleeSequence.TrySlot(source + 56, 3, 9, out int recovery) && recovery == source;
        }
        Report(good, "Both melee contacts retain native pitch/facing/timing; overhead recovers before the old held tail.");
        var shuffle = new SpearHitShuffle(1234); good = true;
        for (uint id = 1; id <= 20; id++)
        {
            int previous = -1;
            for (int bank = 0; bank < 5; bank++)
            {
                var seen = new HashSet<int>();
                for (int n = 0; n < 16; n++)
                { int clip = shuffle.Next(id, 16); good &= clip != previous && seen.Add(clip); previous = clip; }
                good &= seen.Count == 16;
            }
        }
        Report(good, "Every attacker visits all sixteen spear clips, with no adjacent repeats across shuffled-bank boundaries.");
    }

    private static void CheckHopliteIdentities()
    {
        var placed = new HopliteIdentities();
        placed.Add(111);
        placed.Add(333);
        placed.Add(111);
        Report(placed.Count == 2 && placed.Contains(111) && !placed.Contains(222),
            "Hoplite identity marks exact global IDs, not neighboring native slots");

        var loaded = new HopliteIdentities();
        loaded.Add(999);
        loaded.Load(placed.Save());
        Report(loaded.Count == 2 && loaded.Contains(111) && loaded.Contains(333) && !loaded.Contains(999),
            "Hoplite identities replace stale map tags on load");

        byte[] truncated = placed.Save().Take(15).ToArray();
        bool rejected = false;
        try { loaded.Load(truncated); }
        catch (InvalidDataException) { rejected = true; }
        Report(rejected && loaded.Contains(111) && loaded.Contains(333),
            "Truncated identity data is rejected without changing live tags");

        loaded.Remove(111);
        loaded.Clear();
        Report(loaded.Count == 0 && !loaded.Contains(333), "Deleted and reset Hoplite tags are removed");
    }

    private static void CheckBorderRiderIdentities()
    {
        var riders = new BorderRiderIdentities();
        riders.Add(501);
        riders.Add(503);
        riders.Add(501);
        var loaded = new BorderRiderIdentities();
        loaded.Add(999);
        loaded.Load(riders.Save());
        bool separate = loaded.Count == 2 && loaded.Contains(501) && loaded.Contains(503) &&
            !loaded.Contains(999) && !loaded.Contains(502);
        bool rejectsHoplite = false;
        try
        {
            var hoplites = new HopliteIdentities();
            hoplites.Add(501);
            loaded.Load(hoplites.Save());
        }
        catch (InvalidDataException) { rejectsHoplite = true; }
        Report(separate && rejectsHoplite && loaded.Contains(501) && loaded.Contains(503),
            "Border Rider IDs persist separately and reject Hoplite save data without changing live tags");
    }

    private static void CheckGarrisonReceiptAbi(string game)
    {
        string plugins = Path.Combine(game, "BepInEx", "plugins");
        string[] matches = Directory.Exists(plugins)
            ? Directory.GetFiles(plugins, "StrongholdStaticPreview.dll", SearchOption.AllDirectories)
            : Array.Empty<string>();
        if (matches.Length == 0)
        {
            Console.WriteLine("INFO Imperial Garrison add-on is absent; exact paid-receipt bridge remains optional");
            return;
        }
        try
        {
            using var addon = new Md(matches[0]);
            TypeDefinition events = addon.FindType("StrongholdStaticPreview", "GarrisonRecruitmentEvents");
            TypeDefinition receipt = addon.FindType("StrongholdStaticPreview", "GarrisonRecruitmentReceipt");
            TypeDefinition providers = addon.FindType("StrongholdStaticPreview", "GarrisonRecruitmentProviderApi");
            bool published = events.GetEvents().Any(h =>
                addon.Reader.GetString(addon.Reader.GetEventDefinition(h).Name) == "NativePurchaseReserved");
            var properties = receipt.GetProperties().Select(h =>
                addon.Reader.GetString(addon.Reader.GetPropertyDefinition(h).Name)).ToHashSet();
            bool shape = new[] { "UnitKey", "NativeCarrier", "UnitId", "UnitGlobalId",
                "OwnerPlayerId", "GarrisonId", "GarrisonGlobalId", "GoldPaid" }
                .All(properties.Contains);
            var methods = providers.GetMethods().Select(h =>
                addon.Reader.GetString(addon.Reader.GetMethodDefinition(h).Name)).ToHashSet();
            Report(published && shape && methods.Contains("TryRegister") &&
                methods.Contains("IsReady") && methods.Contains("Unregister"),
                "Installed Imperial Garrison exposes the verified purchase and provider ABI");
        }
        catch (Exception ex) { Fail("Imperial Garrison receipt ABI unreadable: " + ex.Message); }
    }

    private static void CheckBorderRiderSlots()
    {
        static IEnumerable<FrameEntry> Range(int first, int last, bool alternate) =>
            Enumerable.Range(first, last - first + 1)
                .Select(slot => new FrameEntry(slot, alternate, 0, 0, 0, 1, 1, 0, 0, 64));
        var horse = Range(0, 399, false).Concat(Range(560, 1455, false))
            .Concat(Range(0, 127, true)).Concat(Range(272, 399, true)).ToList();
        var rider = Range(0, 527, false).Concat(Range(560, 943, false))
            .Concat(Range(1200, 1455, false)).Concat(Range(0, 127, true)).ToList();
        bool complete = BorderRiderSlots.IsCompleteHorseAtlas(horse) &&
            BorderRiderSlots.IsCompleteRiderAtlas(rider);
        var broken = horse.ToArray();
        broken[0] = broken[1];
        bool rejectsDuplicate = !BorderRiderSlots.IsCompleteHorseAtlas(broken);
        bool rejectsWrongLayer = !BorderRiderSlots.IsCompleteHorseAtlas(rider) &&
            !BorderRiderSlots.IsCompleteRiderAtlas(horse);
        Report(complete && rejectsDuplicate && rejectsWrongLayer,
            "Border Rider private horse/rider atlases require every sparse native slot exactly once");
    }

    private static void CheckSpriteSlotSelection(string preview)
    {
        bool distinct = true;
        for (int image = 193; image <= 254; image++)
            for (int facing = 0; facing < 8; facing++)
            {
                var native = new SpriteSlotSelection(image);
                if (!HopliteCelebrateSequence.TrySlot(0, facing, out int celebration))
                { distinct = false; continue; }
                var overridden = native.WithArtSlot(celebration);
                distinct &= native.NativeSlot == image - 1 && native.ArtSlot == image - 1 &&
                            overridden.NativeSlot == image - 1 && overridden.ArtSlot == celebration &&
                            overridden.NativeSlot != overridden.ArtSlot;
            }
        Report(distinct,
            "Victory art substitution preserves the idle native slot for the stock-sprite conflict guard");

        // This hook is Unity-bound and cannot run in the offline checks. Assert that its actual
        // conflict call consumes the stock half of the selection, not the preview art half.
        string source = File.ReadAllText(Path.Combine(preview, "src", "SpriteSwap.cs"));
        Report(Regex.IsMatch(source,
                @"GetGMSprite\s*\(\s*\(GameGM\)file\s*,\s*slots\.NativeSlot\s*,\s*alternateFrame\s*\)"),
            "Sprite hook compares the game-rendered native sprite before applying preview art");
        Report(source.Contains("if (!binding.WasHoplite)") &&
               source.Contains("GetGMSprite((GameGM)file,") &&
               source.Contains("binding.PreviewingCelebrate = true;") &&
               source.Contains("stockEligible = celebratePreviewActive"),
            "Developer Cheer repaints idle stock Pikemen beside exact-tagged Hoplites without tagging them");
    }

    private static void CheckEditorGhostFrame()
    {
        bool exact = EditorGhostFrame.TryIdleSlot("Hoplite", 40, out int hoplite) && hoplite == 192 &&
            EditorGhostFrame.TryIdleSlot("BorderRider", 199, out int horse) && horse == 1200 &&
            EditorGhostFrame.TryIdleSlot("BorderRider", 194, out int rider) && rider == horse &&
            !EditorGhostFrame.TryIdleSlot("Hoplite", 18, out _) &&
            !EditorGhostFrame.TryIdleSlot("BorderRider", 40, out _);
        Report(exact, "Editor ghost selects one real idle frame for Hoplite and both Border Rider layers only");
    }

    private static void CheckHopliteCelebrateSequence()
    {
        var expected = new[] { 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 2,
                               5, 5, 6, 6, 7, 7, 8, 8, 5, 5, 6, 6, 7, 7, 8, 8 };
        bool exact = HopliteCelebrateSequence.TotalUpdates == expected.Length * 5;
        for (int update = 0; update < HopliteCelebrateSequence.TotalUpdates; update++)
            for (int facing = 0; facing < 8; facing++)
                exact &= HopliteCelebrateSequence.TrySlot(update, facing, out int slot) &&
                         slot == 120 + 8 * expected[update / 5] + facing;
        exact &= !HopliteCelebrateSequence.TrySlot(-1, 0, out _) &&
                 !HopliteCelebrateSequence.TrySlot(HopliteCelebrateSequence.TotalUpdates, 0, out _) &&
                 !HopliteCelebrateSequence.TrySlot(0, -1, out _) &&
                 !HopliteCelebrateSequence.TrySlot(0, 8, out _);
        Report(exact, "Hoplite visual victory preview follows the exact carrier tables and eight facings");
    }

    private static void CheckHopliteAlertSequence(string preview)
    {
        bool exact = HopliteAlertSequence.TotalSlots == 240 && HopliteAlertSequence.CycleUpdates == 89;
        for (int update = 0; update < HopliteAlertSequence.CycleUpdates; update++)
            for (int facing = 0; facing < 8; facing++)
                exact &= HopliteAlertSequence.TrySlot(update, facing, out int slot) &&
                         slot == (update / HopliteAlertSequence.UpdatesPerPhase) * 8 + facing;
        exact &= HopliteAlertSequence.TrySlot(88, 7, out int last) && last == 239 &&
                 HopliteAlertSequence.TrySlot(89, 7, out int wrapped) && wrapped == 7 &&
                 !HopliteAlertSequence.TrySlot(-1, 0, out _) &&
                 !HopliteAlertSequence.TrySlot(0, -1, out _) &&
                 !HopliteAlertSequence.TrySlot(0, 8, out _);
        for (int slot = 0; slot <= 253; slot++)
            exact &= HopliteAlertSequence.IsNativeIdleSlot(slot) == (slot >= 192 && slot <= 221);
        Report(exact, "Hoplite private alert clock covers all eight facings and 30 poses within 89 updates");

        var complete = Enumerable.Range(0, HopliteAlertSequence.TotalSlots)
            .Select(slot => new FrameEntry(slot, false, 0, 0, 0, 1, 1, 0, 0, 64)).ToArray();
        var duplicate = complete.ToArray();
        duplicate[239] = new FrameEntry(238, false, 0, 0, 0, 1, 1, 0, 0, 64);
        var alternate = complete.ToArray();
        alternate[17] = new FrameEntry(17, true, 0, 0, 0, 1, 1, 0, 0, 64);
        Report(HopliteAlertSequence.IsCompleteAtlas(complete) &&
               !HopliteAlertSequence.IsCompleteAtlas(complete.Take(239).ToArray()) &&
               !HopliteAlertSequence.IsCompleteAtlas(duplicate) &&
               !HopliteAlertSequence.IsCompleteAtlas(alternate),
            "Hoplite private alert atlas rejects missing, duplicate and alternate slots before loading");

        string artPath = Path.GetFullPath(Path.Combine(preview, "..", "..", "art", "hoplite", "actions", "b4", "alert.json"));
        using JsonDocument art = JsonDocument.Parse(File.ReadAllText(artPath));
        JsonElement glance = art.RootElement.GetProperty("meta").GetProperty("glance_deg");
        bool pauses = art.RootElement.GetProperty("actions").GetProperty("Hoplite_B4_Alert_Phases")
                          .GetProperty("frames").GetArrayLength() == HopliteAlertSequence.Phases &&
                      glance.GetProperty("8").GetDouble() == glance.GetProperty("11").GetDouble() &&
                      glance.GetProperty("23").GetDouble() == glance.GetProperty("26").GetDouble() &&
                      glance.GetProperty("8").GetDouble() < 0 && glance.GetProperty("23").GetDouble() > 0;
        Report(pauses, "B4 authored alert retains right and left pauses in the 89-update track");
    }

    private static void CheckHopliteRestSequence(string preview)
    {
        bool mapping = HopliteRestSequence.Phases == 32 &&
                       HopliteRestSequence.Facings == 8 &&
                       HopliteRestSequence.TotalSlots == 256 &&
                       HopliteRestSequence.LastNativeSlot == 253;
        for (int nativeSlot = 0; nativeSlot <= 300; nativeSlot++)
        {
            for (int facing = 0; facing < 8; facing++)
            {
                bool selected = HopliteRestSequence.TrySlot(nativeSlot, facing, true, false, out int privateSlot);
                mapping &= selected == (nativeSlot >= 222 && nativeSlot <= 253);
                if (selected) mapping &= privateSlot == 8 * (nativeSlot - 222) + facing;
                mapping &= !HopliteRestSequence.TrySlot(nativeSlot, facing, false, false, out _) &&
                           !HopliteRestSequence.TrySlot(nativeSlot, facing, true, true, out _);
            }
        }
        mapping &= !HopliteRestSequence.TrySlot(222, -1, true, false, out _) &&
                   !HopliteRestSequence.TrySlot(253, 8, true, false, out _);
        Report(mapping,
            "Hoplite private rest maps 32 native sit phases to eight live directions and yields to Cheer or failed eligibility");

        var complete = Enumerable.Range(0, HopliteRestSequence.TotalSlots)
            .Select(slot => new FrameEntry(slot, false, 0, 0, 0, 1, 1, 0, 0, 64)).ToArray();
        var duplicate = complete.ToArray();
        duplicate[255] = new FrameEntry(254, false, 0, 0, 0, 1, 1, 0, 0, 64);
        var alternate = complete.ToArray();
        alternate[177] = new FrameEntry(177, true, 0, 0, 0, 1, 1, 0, 0, 64);
        Report(HopliteRestSequence.IsCompleteAtlas(complete) &&
               !HopliteRestSequence.IsCompleteAtlas(complete.Take(255).ToArray()) &&
               !HopliteRestSequence.IsCompleteAtlas(duplicate) &&
               !HopliteRestSequence.IsCompleteAtlas(alternate),
            "Hoplite private rest atlas rejects missing, duplicate and alternate slots before loading");

        string artPath = Path.GetFullPath(Path.Combine(preview, "..", "..", "art", "hoplite",
            "actions", "b4_rest_shield", "rest.json"));
        using JsonDocument art = JsonDocument.Parse(File.ReadAllText(artPath));
        JsonElement phases = art.RootElement.GetProperty("actions")
            .GetProperty("Hoplite_B4_Rest_Shield_Phases").GetProperty("frames");
        bool authored = phases.GetArrayLength() == HopliteRestSequence.Phases &&
                        phases[0].GetInt32() == 1 && phases[31].GetInt32() == 32;
        Report(authored, "B4 shield-clearance rest has one authored phase for every native sit slot");
    }

    private static void CheckHopliteDigSequence(string preview)
    {
        bool mapping = HopliteDigSequence.TotalSlots == 120 &&
                       HopliteDigSequence.LastNativeSlot == 601;
        for (int nativeSlot = 0; nativeSlot <= 700; nativeSlot++)
        {
            bool selected = HopliteDigSequence.TrySlot(nativeSlot, true, false, out int privateSlot);
            mapping &= selected == (nativeSlot >= 482 && nativeSlot <= 601);
            if (selected)
            {
                int phase = (nativeSlot - 482) / HopliteDigSequence.Facings + 1;
                int facing = (nativeSlot - 482) % HopliteDigSequence.Facings;
                mapping &= privateSlot == 8 * (phase - 1) + facing;
            }
            mapping &= !HopliteDigSequence.TrySlot(nativeSlot, false, false, out _) &&
                       !HopliteDigSequence.TrySlot(nativeSlot, true, true, out _);
        }
        Report(mapping,
            "Hoplite private dig maps only native 482â€“601 to 0â€“119 for exact tags, with no alternate frames");

        var complete = Enumerable.Range(0, HopliteDigSequence.TotalSlots)
            .Select(slot => new FrameEntry(slot, false, 0, 0, 0, 1, 1, 0, 0, 64)).ToArray();
        var duplicate = complete.ToArray();
        duplicate[119] = new FrameEntry(118, false, 0, 0, 0, 1, 1, 0, 0, 64);
        var alternate = complete.ToArray();
        alternate[17] = new FrameEntry(17, true, 0, 0, 0, 1, 1, 0, 0, 64);
        var outside = complete.ToArray();
        outside[119] = new FrameEntry(120, false, 0, 0, 0, 1, 1, 0, 0, 64);
        Report(HopliteDigSequence.IsCompleteAtlas(complete) &&
               !HopliteDigSequence.IsCompleteAtlas(complete.Take(119).ToArray()) &&
               !HopliteDigSequence.IsCompleteAtlas(duplicate) &&
               !HopliteDigSequence.IsCompleteAtlas(alternate) &&
               !HopliteDigSequence.IsCompleteAtlas(outside),
            "Hoplite private dig atlas rejects missing, duplicate, alternate and out-of-range slots");

        string artPath = Path.GetFullPath(Path.Combine(preview, "..", "..", "art", "hoplite",
            "actions", "b4_dig", "dig.json"));
        using JsonDocument art = JsonDocument.Parse(File.ReadAllText(artPath));
        JsonElement phases = art.RootElement.GetProperty("actions")
            .GetProperty("Hoplite_B4_Dig_Phases").GetProperty("frames");
        bool authored = phases.GetArrayLength() == HopliteDigSequence.Phases &&
                        phases[0].GetInt32() == 1 && phases[14].GetInt32() == 15;
        Report(authored, "B4 dig has one authored phase for every native dig/fill phase");
    }

    private static void CheckHopliteLadderSequence(string preview)
    {
        bool mapping = HopliteLadderSequence.Phases == 12 &&
                       HopliteLadderSequence.Facings == 8 &&
                       HopliteLadderSequence.TotalSlots == 96 &&
                       HopliteLadderSequence.LastNativeSlot == 983;
        for (int nativeSlot = 0; nativeSlot <= 1177; nativeSlot++)
        {
            bool selected = HopliteLadderSequence.TrySlot(nativeSlot, true, false, out int privateSlot);
            mapping &= selected == (nativeSlot >= 888 && nativeSlot <= 983);
            if (selected)
            {
                int phase = (nativeSlot - 888) / 8 + 1;
                int facing = (nativeSlot - 888) % 8;
                mapping &= privateSlot == 8 * (phase - 1) + facing;
            }
            mapping &= !HopliteLadderSequence.TrySlot(nativeSlot, false, false, out _) &&
                       !HopliteLadderSequence.TrySlot(nativeSlot, true, true, out _);
        }
        Report(mapping,
            "Hoplite private ladder maps only native 888â€“983 to 0â€“95 for exact state-104 tags; arrow death stays native");

        var complete = Enumerable.Range(0, HopliteLadderSequence.TotalSlots)
            .Select(slot => new FrameEntry(slot, false, 0, 0, 0, 1, 1, 0, 0, 64)).ToArray();
        var duplicate = complete.ToArray();
        duplicate[95] = new FrameEntry(94, false, 0, 0, 0, 1, 1, 0, 0, 64);
        var alternate = complete.ToArray();
        alternate[19] = new FrameEntry(19, true, 0, 0, 0, 1, 1, 0, 0, 64);
        Report(HopliteLadderSequence.IsCompleteAtlas(complete) &&
               !HopliteLadderSequence.IsCompleteAtlas(complete.Take(95).ToArray()) &&
               !HopliteLadderSequence.IsCompleteAtlas(duplicate) &&
               !HopliteLadderSequence.IsCompleteAtlas(alternate),
            "Hoplite private climb atlas rejects missing, duplicate and alternate slots");

        string artPath = Path.GetFullPath(Path.Combine(preview, "..", "..", "art",
            "shared_motions", "data", "ladder.json"));
        using JsonDocument art = JsonDocument.Parse(File.ReadAllText(artPath));
        JsonElement phases = art.RootElement.GetProperty("actions")
            .GetProperty("Shared_Ladder_Climb").GetProperty("frames");
        Report(phases.GetArrayLength() == HopliteLadderSequence.Phases &&
               phases[0].GetInt32() == 1 && phases[11].GetInt32() == 12,
            "Shared climb motion has exactly 12 authored phases for the native ladder table");
    }

    private static void CheckGameMembers(Md csharp)
    {
        ExpectMethod(csharp, "", "SpriteMapping", "SetBodySprite", true,
            "void(UnityEngine.SpriteRenderer,int,int,int,bool,int,int)");
        ExpectMethod(csharp, "", "spriteLoader", "GetGMSprite", false, "UnityEngine.Sprite(Enums/GM,int,bool)");
        ExpectMethod(csharp, "", "EngineInterface", "StartMapperItem", true, "int(int)");
        ExpectMethod(csharp, "", "EngineInterface", "PlaceMapperItem", true,
            "void(int,int,int,int,int,bool,bool,int)");
        TypeDefinition engine = csharp.FindType("", "EngineInterface");
        bool engineLock = engine.GetFields().Select(h => csharp.Reader.GetFieldDefinition(h))
            .Any(f => csharp.Reader.GetString(f.Name) == "threadLock" &&
                      (f.Attributes & System.Reflection.FieldAttributes.Static) != 0 &&
                      (f.Attributes & System.Reflection.FieldAttributes.FieldAccessMask) == System.Reflection.FieldAttributes.Private);
        Report(engineLock, "Assembly-CSharp: private static EngineInterface.threadLock for coherent unit identity reads");
        TypeDefinition loader = csharp.FindType("", "spriteLoader");
        bool instance = loader.GetFields().Select(h => csharp.Reader.GetFieldDefinition(h))
            .Any(f => csharp.Reader.GetString(f.Name) == "instance" &&
                      (f.Attributes & System.Reflection.FieldAttributes.Static) != 0);
        Report(instance, "Assembly-CSharp: static field spriteLoader.instance");

        // The Map Editor buttons read the game's view model through its backing field (by reflection,
        // so no member reference covers it): a static field named "instance" in CrusaderDE.MainViewModel.
        TypeDefinition viewModel = csharp.FindType("CrusaderDE", "MainViewModel");
        bool backing = viewModel.GetFields().Select(h => csharp.Reader.GetFieldDefinition(h))
            .Any(f => csharp.Reader.GetString(f.Name) == "instance" &&
                      (f.Attributes & System.Reflection.FieldAttributes.Static) != 0);
        Report(backing, "Assembly-CSharp: static field CrusaderDE.MainViewModel.instance (read by reflection)");

        TypeDefinition map = csharp.FindType("", "GameMap");
        var mapFields = map.GetFields().Select(h => csharp.Reader.GetString(csharp.Reader.GetFieldDefinition(h).Name)).ToHashSet();
        Report(mapFields.Contains("mouseCursorGO") && mapFields.Contains("mouseCursorGO2"),
            "Assembly-CSharp: editor cursor renderer fields for exact Hoplite ghost binding");

        // The Map Editor buttons parse each unit's editor tool by name and compare its number.
        TypeDefinition enums = csharp.FindType("", "Enums");
        var mappers = new Dictionary<string, long>();
        foreach (TypeDefinitionHandle nested in enums.GetNestedTypes())
        {
            TypeDefinition type = csharp.Reader.GetTypeDefinition(nested);
            if (csharp.Reader.GetString(type.Name) != "eMappers") continue;
            foreach (FieldDefinitionHandle h in type.GetFields())
            {
                FieldDefinition field = csharp.Reader.GetFieldDefinition(h);
                ConstantHandle constant = field.GetDefaultValue();
                if (!constant.IsNil) mappers[csharp.Reader.GetString(field.Name)] = csharp.ConstantValue(constant);
            }
        }
        foreach (PreviewUnit unit in PreviewCatalog.Units)
            if (unit.EditorMapper != null)
                Report(mappers.TryGetValue(unit.EditorMapper, out long value) && value == unit.EditorMapperValue,
                    $"Assembly-CSharp: Enums.eMappers.{unit.EditorMapper} = {unit.EditorMapperValue} ({unit.Name} editor button)");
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

    // 2. Script Extender ----------------------------------------------------------------------------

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

        // The plugin's hard dependency must name the Script Extender's actual BepInPlugin GUID.
        var guids = new List<string>();
        foreach (TypeDefinitionHandle th in se.Reader.TypeDefinitions)
            foreach (CustomAttributeHandle ch in se.Reader.GetTypeDefinition(th).GetCustomAttributes())
            {
                string attribute = se.DescribeAttribute(se.Reader.GetCustomAttribute(ch));
                if (attribute.StartsWith("BepInEx.BepInPlugin(", StringComparison.Ordinal)) guids.Add(attribute);
            }
        Report(guids.Any(g => g.StartsWith("BepInEx.BepInPlugin(000shcdese|", StringComparison.Ordinal)),
            "SHCDESE: BepInPlugin GUID is 000shcdese (" + string.Join("; ", guids) + ")");

        TypeDefinition library = se.FindType("SHCDESE.API.LowLevel", "CrusaderLibrary");
        Report(library.GetEvents().Any(h => se.Reader.GetString(se.Reader.GetEventDefinition(h).Name) == "LibraryLoaded"),
            "SHCDESE: CrusaderLibrary.LibraryLoaded event");
        Report(library.GetProperties().Any(h => se.Reader.GetString(se.Reader.GetPropertyDefinition(h).Name) == "Instance"),
            "SHCDESE: CrusaderLibrary.Instance property");

        TypeDefinition gm = se.FindType("SHCDESE.Interop", "GM");
        var values = new Dictionary<string, long>();
        foreach (FieldDefinitionHandle h in gm.GetFields())
        {
            FieldDefinition field = se.Reader.GetFieldDefinition(h);
            ConstantHandle constant = field.GetDefaultValue();
            if (constant.IsNil) continue;
            values[se.Reader.GetString(field.Name)] = se.ConstantValue(constant);
        }
        foreach (PreviewUnit unit in PreviewCatalog.Units)
            foreach (CarrierFile file in unit.Files)
                Report(values.TryGetValue(file.GmName, out long value) && value == file.Gm,
                    $"SHCDESE: GM.{file.GmName} = {file.Gm} ({unit.Name})");
    }

    // 3. Built assembly -----------------------------------------------------------------------------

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

            // Every member reference whose type lives in a game or loader assembly must exist there.
            int members = 0, missing = 0;
            foreach (MemberReferenceHandle h in r.MemberReferences)
            {
                MemberReference member = r.GetMemberReference(h);
                if (member.Parent.Kind != HandleKind.TypeReference) continue;
                string memberName = r.GetString(member.Name);
                if (!TryTypeScope(r, (TypeReferenceHandle)member.Parent, out string asm, out string ns, out string type))
                    continue;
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

            // The plugin attribute and its Script Extender dependency.
            var attributes = new List<string>();
            foreach (TypeDefinitionHandle th in r.TypeDefinitions)
                foreach (CustomAttributeHandle ch in r.GetTypeDefinition(th).GetCustomAttributes())
                    attributes.Add(md.DescribeAttribute(r.GetCustomAttribute(ch)));
            Report(attributes.Contains($"BepInEx.BepInPlugin(ByzantinePreview|Byzantine animation preview|{expectedVersion})"),
                $"BepInPlugin(ByzantinePreview, {expectedVersion}), the version in info.json");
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

    // 4. Assets -------------------------------------------------------------------------------------

    private static void CheckAssets(string unitsDir)
    {
        if (!Directory.Exists(unitsDir)) { Fail("no preview assets at " + unitsDir); return; }
        int folders = 0;
        foreach (string unitDir in Directory.GetDirectories(unitsDir))
        {
            PreviewUnit unit = PreviewCatalog.Units.FirstOrDefault(u => u.Name == Path.GetFileName(unitDir));
            if (unit == null) { Fail("asset folder for an unknown unit: " + unitDir); continue; }
            foreach (string fileDir in Directory.GetDirectories(unitDir))
            {
                if (unit.Name == "BorderRider" && Path.GetFileName(fileDir) == "coats")
                {
                    CheckBorderCoats(unitDir, fileDir);
                    continue;
                }
                if (unit.Name == "Hoplite" && Path.GetFileName(fileDir) == "variants")
                {
                    CheckHopliteVariants(unitDir, fileDir); continue;
                }
                CarrierFile file = unit.Files.FirstOrDefault(f => f.Name == Path.GetFileName(fileDir));
                bool privateAlert = unit.Name == "Hoplite" &&
                    Path.GetFileName(fileDir) == PreviewCatalog.HopliteAlertFile.Name;
                if (privateAlert) file = PreviewCatalog.HopliteAlertFile;
                bool privateRest = unit.Name == "Hoplite" &&
                    Path.GetFileName(fileDir) == PreviewCatalog.HopliteRestFile.Name;
                if (privateRest) file = PreviewCatalog.HopliteRestFile;
                bool privateDig = unit.Name == "Hoplite" &&
                    Path.GetFileName(fileDir) == PreviewCatalog.HopliteDigFile.Name;
                if (privateDig) file = PreviewCatalog.HopliteDigFile;
                bool privateLadder = unit.Name == "Hoplite" &&
                    Path.GetFileName(fileDir) == PreviewCatalog.HopliteLadderFile.Name;
                if (privateLadder) file = PreviewCatalog.HopliteLadderFile;
                bool privateRun = unit.Name == "Hoplite" && Path.GetFileName(fileDir) == "body_pikeman_run";
                if (privateRun) file = new CarrierFile("body_pikeman_run", "GM_BODY_PIKEMAN", 40, 127);
                bool privateAttack = unit.Name == "Hoplite" && Path.GetFileName(fileDir) == "body_pikeman_attack";
                if (privateAttack) file = new CarrierFile("body_pikeman_attack", "GM_BODY_PIKEMAN", 40, HopliteAttackSequence.TotalSlots - 1);
                bool privateCombat = unit.Name == "Hoplite" && Path.GetFileName(fileDir) == "body_pikeman_combat";
                if (privateCombat) file = new CarrierFile("body_pikeman_combat", "GM_BODY_PIKEMAN", 40, HopliteCombatSequence.TotalSlots - 1);
                if (file == null) { Fail($"{unit.Name}: asset folder for a file the unit does not use: {fileDir}"); continue; }
                folders++;
                try
                {
                    var sizes = new List<(int Width, int Height)>();
                    for (int page = 0; File.Exists(Path.Combine(fileDir, $"page{page}.png")); page++)
                    {
                        (int w, int h) = PngSize(Path.Combine(fileDir, $"page{page}.png"));
                        if (PngSize(Path.Combine(fileDir, $"page{page}_m.png")) != (w, h))
                            throw new InvalidDataException($"page{page} and its mask differ in size");
                        if (w > 4096 || h > 4096) throw new InvalidDataException($"page{page} is {w}x{h}, over 4096");
                        sizes.Add((w, h));
                    }
                    List<FrameEntry> frames = FrameTable.Parse(File.ReadAllText(Path.Combine(fileDir, "frames.tsv")), sizes, file.MaxSlot);
                    if (!privateAlert && !privateRest && !privateDig && !privateLadder && !privateRun && !privateAttack && !privateCombat &&
                        EditorGhostFrame.TryIdleSlot(unit.Name, file.Gm, out int ghostSlot))
                        Report(frames.Any(f => f.Slot == ghostSlot && !f.Alternate),
                            $"{unit.Name}/{file.Name}: editor ghost idle slot {ghostSlot} exists in private art");
                    int normal = frames.Count(f => !f.Alternate), alternate = frames.Count - normal;
                    if (privateAlert)
                        Report(HopliteAlertSequence.IsCompleteAtlas(frames),
                            "Hoplite private alert atlas has exactly 240 normal frames and no alternates");
                    if (privateRest)
                        Report(HopliteRestSequence.IsCompleteAtlas(frames),
                            "Hoplite private rest atlas has exactly 256 normal frames and no alternates");
                    if (privateDig)
                        Report(HopliteDigSequence.IsCompleteAtlas(frames),
                            "Hoplite private dig atlas has exactly 120 normal frames and no alternates");
                    if (privateLadder)
                        Report(HopliteLadderSequence.IsCompleteAtlas(frames),
                            "Hoplite private ladder atlas has exactly 96 normal frames and no alternates");
                    if (privateRun) Report(HopliteRunSequence.IsCompleteAtlas(frames),
                        "Hoplite private run atlas has exactly 128 normal frames and no alternates");
                    if (privateAttack) Report(HopliteAttackSequence.IsCompleteAtlas(frames),
                        "Hoplite private attack atlas has exactly 2304 normal frames and no alternates");
                    if (privateCombat) Report(HopliteCombatSequence.IsCompleteAtlas(frames),
                        "Hoplite private combat atlas has exactly 2304 normal frames and no alternates");
                    if (unit.Name == "Lord")
                        Report(LordAppearanceData.IsCompleteAtlas(
                            frames.Select(f => (f.Slot, f.Alternate))),
                            "Lord private atlas has exactly 1680 normal and 256 alternate frames");
                    Report(true, $"{unit.Name}/{file.Name}: {normal} frames + {alternate} in-betweens on {sizes.Count} page(s) " +
                        string.Join(", ", sizes.Select(s => $"{s.Width}x{s.Height}")) + $", slots 0-{frames.Max(f => f.Slot)} of 0-{file.MaxSlot}");
                    using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.Combine(fileDir, "manifest.json")));
                    bool hashes = Sha(Path.Combine(fileDir, "frames.tsv")) == manifest.RootElement.GetProperty("framesSha256").GetString();
                    foreach (JsonElement page in manifest.RootElement.GetProperty("pages").EnumerateArray())
                        hashes &= Sha(Path.Combine(fileDir, page.GetProperty("name").GetString())) == page.GetProperty("sha256").GetString()
                            && Sha(Path.Combine(fileDir, page.GetProperty("mask").GetString())) == page.GetProperty("maskSha256").GetString();
                    Report(hashes, $"{unit.Name}/{file.Name}: page and table hashes match manifest.json");
                }
                catch (Exception ex) { Fail($"{unit.Name}/{file.Name}: {ex.Message}"); }
            }
        }
        Report(folders > 0, $"{folders} unit asset folder(s) found");
    }

    private static void CheckHopliteVariants(string unitDir, string root)
    {
        try
        {
            string[] expected = Enumerable.Range(0, HopliteAppearance.Count).Select(HopliteAppearance.DirectoryName).ToArray();
            Report(Directory.GetDirectories(root).Select(Path.GetFileName).OrderBy(x => x).SequenceEqual(expected.OrderBy(x => x)),
                "Hoplite has exactly 14 approved shield/beard appearances");
            string marker = "hoplite_appearances/1\n" + string.Concat(expected.Select((x, i) => i + "\t" + x + "\n"));
            Report(File.ReadAllText(Path.Combine(unitDir, "appearances.txt")).Replace("\r\n", "\n") == marker,
                "Hoplite appearance index matches the saved identity selector");
            var inventory = File.ReadAllLines(Path.Combine(unitDir, "assets.sha256"))
                .Select(x => x.Split('\t')).ToDictionary(x => x[1], x => x[0], StringComparer.OrdinalIgnoreCase);
            var actual = Directory.GetFiles(unitDir, "*", SearchOption.AllDirectories)
                .Where(x => Path.GetFileName(x) != "assets.sha256")
                .ToDictionary(x => Path.GetRelativePath(unitDir, x), Sha, StringComparer.OrdinalIgnoreCase);
            Report(actual.Count == inventory.Count && actual.All(x => inventory.TryGetValue(x.Key, out string h) &&
                h.Equals(x.Value, StringComparison.OrdinalIgnoreCase)), "Hoplite complete asset inventory matches SHA-256");
            Console.WriteLine("Hoplite assets SHA256: " + Sha(Path.Combine(unitDir, "assets.sha256")));
            string[] names = { "body_pikeman", "body_pikeman_alert", "body_pikeman_rest", "body_pikeman_dig", "body_pikeman_run", "body_pikeman_ladder" };
            if (Directory.Exists(Path.Combine(root, expected[0], "body_pikeman_attack"))) names = names.Append("body_pikeman_attack").ToArray();
            if (Directory.Exists(Path.Combine(root, expected[0], "body_pikeman_combat"))) names = names.Append("body_pikeman_combat").ToArray();
            foreach (string appearance in expected)
            {
                string folder = Path.Combine(root, appearance);
                if (!Directory.GetDirectories(folder).Select(Path.GetFileName).OrderBy(x => x).SequenceEqual(names.OrderBy(x => x)))
                    throw new InvalidDataException("Unexpected appearance tracks: " + appearance);
                foreach (string name in names)
                {
                    string track = Path.Combine(folder, name);
                    var sizes = new List<(int Width, int Height)>();
                    using JsonDocument manifest = JsonDocument.Parse(File.ReadAllText(Path.Combine(track, "manifest.json")));
                    bool hashes = Sha(Path.Combine(track, "frames.tsv")).Equals(manifest.RootElement.GetProperty("framesSha256").GetString(), StringComparison.OrdinalIgnoreCase);
                    foreach (JsonElement page in manifest.RootElement.GetProperty("pages").EnumerateArray())
                    {
                        string colour = Path.Combine(track, page.GetProperty("name").GetString());
                        string mask = Path.Combine(track, page.GetProperty("mask").GetString());
                        var size = PngSize(colour);
                        if (size != PngSize(mask) || size.Item1 > 4096 || size.Item2 > 4096) throw new InvalidDataException("Invalid page dimensions");
                        sizes.Add(size);
                        hashes &= Sha(colour).Equals(page.GetProperty("sha256").GetString(), StringComparison.OrdinalIgnoreCase) &&
                            Sha(mask).Equals(page.GetProperty("maskSha256").GetString(), StringComparison.OrdinalIgnoreCase);
                    }
                    int max = name == "body_pikeman" ? 1177 : name.EndsWith("alert") ? 239 : name.EndsWith("rest") ? 255 : name.EndsWith("dig") ? 119 : name.EndsWith("run") ? 127 : name.EndsWith("attack") ? HopliteAttackSequence.TotalSlots - 1 : name.EndsWith("combat") ? HopliteCombatSequence.TotalSlots - 1 : 95;
                    List<FrameEntry> frames = FrameTable.Parse(File.ReadAllText(Path.Combine(track, "frames.tsv")), sizes, max);
                    bool complete = name == "body_pikeman" ? frames.Count == 1270 &&
                        frames.Select(f => (f.Slot, f.Alternate)).Distinct().Count() == 1270 &&
                        frames.All(f => f.Alternate ? f.Slot <= 127 : f.Slot <= 253 || f.Slot >= 290)
                        : name.EndsWith("alert") ? HopliteAlertSequence.IsCompleteAtlas(frames)
                        : name.EndsWith("rest") ? HopliteRestSequence.IsCompleteAtlas(frames)
                        : name.EndsWith("dig") ? HopliteDigSequence.IsCompleteAtlas(frames)
                        : name.EndsWith("run") ? HopliteRunSequence.IsCompleteAtlas(frames)
                        : name.EndsWith("combat") ? HopliteCombatSequence.IsCompleteAtlas(frames)
                        : name.EndsWith("attack") ? HopliteAttackSequence.IsCompleteAtlas(frames)
                        : HopliteLadderSequence.IsCompleteAtlas(frames);
                    Report(hashes && complete, "Hoplite/" + appearance + "/" + name + ": complete slots and verified assets");
                    if (appearance == "plain_clean")
                        Report(Directory.GetFiles(track).All(x => Sha(x) == Sha(Path.Combine(unitDir, name, Path.GetFileName(x)))),
                            "Hoplite default " + name + " matches plain clean appearance");
                }
            }
        }
        catch (Exception ex) { Fail("Hoplite variants: " + ex.Message); }
    }

    private static void CheckBorderCoats(string unitDir, string coatRoot)
    {
        string baseAtlas = Path.Combine(unitDir, "body_horse_archer");
        using JsonDocument baseJson = JsonDocument.Parse(File.ReadAllText(Path.Combine(baseAtlas, "manifest.json")));
        JsonElement baseMeta = baseJson.RootElement;
        string baseManifestHash = Sha(Path.Combine(baseAtlas, "manifest.json"));
        string baseTable = Sha(Path.Combine(baseAtlas, "frames.tsv"));
        string[] names = { "Bay", "Black", "IronGrey", "Chestnut" };
        Report(Directory.GetDirectories(coatRoot).Length == 4, "Border Rider has exactly four horse-coat folders");
        foreach (string name in names)
        {
            string folder = Path.Combine(coatRoot, name, "body_horse_archer");
            try
            {
                using JsonDocument json = JsonDocument.Parse(File.ReadAllText(Path.Combine(folder, "manifest.json")));
                JsonElement meta = json.RootElement;
                bool okay = meta.GetProperty("unit").GetString() == "BorderRider" &&
                    meta.GetProperty("file").GetString() == "body_horse_archer" &&
                    meta.GetProperty("horseCoat").GetProperty("name").GetString() == name &&
                    meta.GetProperty("horseCoat").GetProperty("sourceAtlasSha256").GetString() == baseManifestHash &&
                    meta.GetProperty("frames").GetInt32() == baseMeta.GetProperty("frames").GetInt32() &&
                    meta.GetProperty("framesSha256").GetString() == baseTable &&
                    Sha(Path.Combine(folder, "frames.tsv")) == baseTable;
                JsonElement.ArrayEnumerator pages = meta.GetProperty("pages").EnumerateArray();
                JsonElement.ArrayEnumerator sourcePages = baseMeta.GetProperty("pages").EnumerateArray();
                while (pages.MoveNext())
                {
                    if (!sourcePages.MoveNext()) { okay = false; break; }
                    JsonElement page = pages.Current, source = sourcePages.Current;
                    okay &= page.GetProperty("name").GetString() == source.GetProperty("name").GetString() &&
                        page.GetProperty("mask").GetString() == source.GetProperty("mask").GetString() &&
                        page.GetProperty("width").GetInt32() == source.GetProperty("width").GetInt32() &&
                        page.GetProperty("height").GetInt32() == source.GetProperty("height").GetInt32() &&
                        page.GetProperty("maskSha256").GetString() == source.GetProperty("maskSha256").GetString() &&
                        Sha(Path.Combine(folder, page.GetProperty("name").GetString())) == page.GetProperty("sha256").GetString() &&
                        Sha(Path.Combine(folder, page.GetProperty("mask").GetString())) == page.GetProperty("maskSha256").GetString();
                }
                okay &= !sourcePages.MoveNext();
                Report(okay, $"Border Rider {name}: current source atlas, exact table and team mask, verified colour page hashes");
            }
            catch (Exception ex) { Fail("Border Rider " + name + ": " + ex.Message); }
        }
    }

    private static (int, int) PngSize(string path)
    {
        byte[] b = new byte[24];
        using (FileStream s = File.OpenRead(path))
            if (s.Read(b, 0, 24) != 24 || b[1] != (byte)'P' || b[12] != (byte)'I') throw new InvalidDataException("not a PNG: " + path);
        return (b[16] << 24 | b[17] << 16 | b[18] << 8 | b[19], b[20] << 24 | b[21] << 16 | b[22] << 8 | b[23]);
    }

    private static string Sha(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));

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

/// <summary>A metadata reader over one assembly file, with type lookup and readable signatures.</summary>
internal sealed class Md : IDisposable
{
    private readonly FileStream stream;
    private readonly PEReader pe;

    public Md(string path)
    {
        Path = path;
        stream = File.OpenRead(path);
        pe = new PEReader(stream);
        Reader = pe.GetMetadataReader();
    }

    public string Path { get; }
    public MetadataReader Reader { get; }

    public TypeDefinition FindType(string ns, string name)
    {
        if (TryFindType(ns, name, out TypeDefinition type)) return type;
        throw new InvalidOperationException($"{System.IO.Path.GetFileName(Path)}: type {ns}.{name} not found");
    }

    /// <summary>Finds ns.Name, or a nested "Outer/Inner" name.</summary>
    public bool TryFindType(string ns, string name, out TypeDefinition type)
    {
        foreach (TypeDefinitionHandle h in Reader.TypeDefinitions)
        {
            TypeDefinition candidate = Reader.GetTypeDefinition(h);
            if (FullName(candidate) == (ns.Length == 0 ? name : ns + "." + name))
            {
                type = candidate;
                return true;
            }
        }
        type = default;
        return false;
    }

    /// <summary>Follows [TypeForwardedTo] entries (UnityEngine.dll forwards to its modules).</summary>
    public bool TryFindTypeFollowingForwards(string ns, string name, Dictionary<string, Md> loaded,
        out Md owner, out TypeDefinition type)
    {
        owner = this;
        if (TryFindType(ns, name, out type)) return true;
        foreach (ExportedTypeHandle h in Reader.ExportedTypes)
        {
            ExportedType exported = Reader.GetExportedType(h);
            if (Reader.GetString(exported.Name) != name || Reader.GetString(exported.Namespace) != ns) continue;
            if (exported.Implementation.Kind != HandleKind.AssemblyReference) continue;
            string target = Reader.GetString(Reader.GetAssemblyReference((AssemblyReferenceHandle)exported.Implementation).Name);
            string file = System.IO.Path.Combine(System.IO.Path.GetDirectoryName(Path)!, target + ".dll");
            if (!loaded.TryGetValue(target, out Md next))
            {
                if (!File.Exists(file)) return false;
                next = new Md(file);
                loaded[target] = next;
            }
            return next.TryFindTypeFollowingForwards(ns, name, loaded, out owner, out type);
        }
        return false;
    }

    public string FullName(TypeDefinition type)
    {
        string name = Reader.GetString(type.Name);
        if (!type.GetDeclaringType().IsNil) return FullName(Reader.GetTypeDefinition(type.GetDeclaringType())) + "/" + name;
        string ns = Reader.GetString(type.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }

    public string Signature(MethodDefinition method)
    {
        MethodSignature<string> s = method.DecodeSignature(new Names(this), null);
        return $"{s.ReturnType}({string.Join(",", s.ParameterTypes)})";
    }

    public string ReferenceSignature(MemberReference member)
    {
        MethodSignature<string> s = member.DecodeMethodSignature(new Names(this), null);
        return $"{s.ReturnType}({string.Join(",", s.ParameterTypes)})";
    }

    public long ConstantValue(ConstantHandle handle)
    {
        Constant constant = Reader.GetConstant(handle);
        BlobReader blob = Reader.GetBlobReader(constant.Value);
        return constant.TypeCode switch
        {
            ConstantTypeCode.Byte => blob.ReadByte(),
            ConstantTypeCode.SByte => blob.ReadSByte(),
            ConstantTypeCode.Int16 => blob.ReadInt16(),
            ConstantTypeCode.UInt16 => blob.ReadUInt16(),
            ConstantTypeCode.Int32 => blob.ReadInt32(),
            ConstantTypeCode.UInt32 => blob.ReadUInt32(),
            ConstantTypeCode.Int64 => blob.ReadInt64(),
            _ => long.MinValue,
        };
    }

    public string DescribeAttribute(CustomAttribute attribute)
    {
        string type = attribute.Constructor.Kind switch
        {
            HandleKind.MemberReference => TypeName(Reader.GetMemberReference((MemberReferenceHandle)attribute.Constructor).Parent),
            HandleKind.MethodDefinition => FullName(Reader.GetTypeDefinition(Reader.GetMethodDefinition((MethodDefinitionHandle)attribute.Constructor).GetDeclaringType())),
            _ => "?",
        };
        try
        {
            CustomAttributeValue<string> value = attribute.DecodeValue(new Names(this));
            return $"{(type.EndsWith("Attribute", StringComparison.Ordinal) ? type[..^9] : type)}({string.Join("|", value.FixedArguments.Select(a => a.Value?.ToString()))})";
        }
        catch (Exception)
        {
            return type;
        }
    }

    private string TypeName(EntityHandle handle) => handle.Kind switch
    {
        HandleKind.TypeReference => TypeReferenceName((TypeReferenceHandle)handle),
        HandleKind.TypeDefinition => FullName(Reader.GetTypeDefinition((TypeDefinitionHandle)handle)),
        _ => "?",
    };

    internal string TypeReferenceName(TypeReferenceHandle handle)
    {
        TypeReference reference = Reader.GetTypeReference(handle);
        string name = Reader.GetString(reference.Name);
        if (reference.ResolutionScope.Kind == HandleKind.TypeReference)
            return TypeReferenceName((TypeReferenceHandle)reference.ResolutionScope) + "/" + name;
        string ns = Reader.GetString(reference.Namespace);
        return ns.Length == 0 ? name : ns + "." + name;
    }

    public void Dispose()
    {
        pe.Dispose();
        stream.Dispose();
    }

    /// <summary>Readable type names for signature and attribute decoding.</summary>
    private sealed class Names : ISignatureTypeProvider<string, object>, ICustomAttributeTypeProvider<string>
    {
        private readonly Md md;
        public Names(Md md) => this.md = md;

        public string GetPrimitiveType(PrimitiveTypeCode code) => code switch
        {
            PrimitiveTypeCode.Void => "void",
            PrimitiveTypeCode.Boolean => "bool",
            PrimitiveTypeCode.Int32 => "int",
            PrimitiveTypeCode.Int64 => "long",
            PrimitiveTypeCode.Single => "float",
            PrimitiveTypeCode.Double => "double",
            PrimitiveTypeCode.String => "string",
            PrimitiveTypeCode.Object => "object",
            _ => code.ToString(),
        };
        public string GetTypeFromDefinition(MetadataReader reader, TypeDefinitionHandle handle, byte rawTypeKind) =>
            md.FullName(reader.GetTypeDefinition(handle));
        public string GetTypeFromReference(MetadataReader reader, TypeReferenceHandle handle, byte rawTypeKind) =>
            md.TypeReferenceName(handle);
        public string GetTypeFromSpecification(MetadataReader reader, object context, TypeSpecificationHandle handle, byte rawTypeKind) =>
            reader.GetTypeSpecification(handle).DecodeSignature(this, context);
        public string GetSZArrayType(string element) => element + "[]";
        public string GetArrayType(string element, ArrayShape shape) => element + "[" + new string(',', shape.Rank - 1) + "]";
        public string GetByReferenceType(string element) => element + "&";
        public string GetPointerType(string element) => element + "*";
        public string GetPinnedType(string element) => element;
        public string GetModifiedType(string modifier, string unmodified, bool isRequired) => unmodified;
        public string GetGenericInstantiation(string generic, ImmutableArray<string> arguments) =>
            generic + "<" + string.Join(",", arguments) + ">";
        public string GetGenericTypeParameter(object context, int index) => "!" + index;
        public string GetGenericMethodParameter(object context, int index) => "!!" + index;
        public string GetFunctionPointerType(MethodSignature<string> signature) => "fnptr";
        public string GetSystemType() => "System.Type";
        public bool IsSystemType(string type) => type == "System.Type";
        public string GetTypeFromSerializedName(string name) => name;
        public PrimitiveTypeCode GetUnderlyingEnumType(string type) => PrimitiveTypeCode.Int32;
    }
}
