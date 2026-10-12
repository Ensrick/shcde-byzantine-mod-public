using System.Collections;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Mono.Cecil;

// NONDEPLOYABLE test boundary. Input provider loader, FrameArt getter, manifest/
// table parser and explicit preview release bodies execute in a collectible context.
// Only Unity art types and the heraldry capture boundary bind to this host.
internal static class FixtureHost
{
    private const BindingFlags Members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    private static readonly HashSet<string> BoundaryTypes = new(StringComparer.Ordinal)
    {
        "UnityEngine.Object", "UnityEngine.Texture", "UnityEngine.Texture2D", "UnityEngine.Material",
        "UnityEngine.Sprite", "UnityEngine.Shader", "UnityEngine.Rect", "UnityEngine.Vector2",
        "UnityEngine.TextureFormat", "UnityEngine.FilterMode", "UnityEngine.TextureWrapMode",
        "UnityEngine.HideFlags", "UnityEngine.SpriteMeshType", "UnityEngine.SystemInfo", "UnityEngine.ImageConversion",
        "ByzantineTeamHeraldry.StandingPreview", "ByzantineTeamHeraldry.SpriteArtwork"
    };

    // Exit 1 is the required eager-loading RED for an unchanged installed input.
    // Unexpected CLR/behavior errors also return 1 and are recorded separately.
    internal static int Run(string inputModule, string outputDirectory, string dependencyRoot)
    {
        string input = Path.GetFullPath(inputModule), output = Path.TrimEndingDirectorySeparator(Path.GetFullPath(outputDirectory));
        string dependencies = Path.TrimEndingDirectorySeparator(Path.GetFullPath(dependencyRoot));
        if (string.Equals(Path.GetDirectoryName(input), output, StringComparison.OrdinalIgnoreCase) ||
            string.Equals(output, dependencies, StringComparison.OrdinalIgnoreCase) ||
            output.StartsWith(dependencies + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Fixture output must be isolated from its source module and preserved dependency root.");
        Directory.CreateDirectory(output);
        var checks = new List<object>();
        var stages = new Dictionary<string, FixtureSnapshot>();
        var helperStages = new Dictionary<string, Dictionary<string, long>>();
        string failure = null, provider = null;
        bool candidate = false, demandLoaded = false;
        string fixturePath = Path.Combine(output, "NONDEPLOYABLE-" + Path.GetFileName(input));
        var retargeted = new List<string>();
        using (var module = ModuleDefinition.ReadModule(input, new ReaderParameters { InMemory = true }))
        {
            provider = module.Assembly.Name.Name;
            candidate = module.Types.Any(t => t.FullName == "ByzantineStartupArt.DeferredArt");
            if (provider != "ByzantineUnits" && provider != "ByzantinePreview") throw new ArgumentException("Only the two art providers are supported.");
            var host = (AssemblyNameReference)module.ImportReference(typeof(FixtureHost)).Scope;
            foreach (TypeReference reference in module.GetTypeReferences())
            {
                if (!BoundaryTypes.Contains(reference.FullName)) continue;
                if (!reference.Scope.Name.StartsWith("UnityEngine", StringComparison.Ordinal) &&
                    reference.Scope.Name != "ByzantineTeamHeraldry") continue;
                retargeted.Add(reference.FullName);
                reference.Scope = host;
            }
            module.Write(fixturePath);
        }

        var context = new FixtureContext(dependencies);
        try
        {
            Assembly assembly = context.LoadFromAssemblyPath(fixturePath);
            string ns = provider;
            Type loader = assembly.GetType(ns + (provider == "ByzantineUnits" ? ".UnitArtLoader" : ".PreviewArtLoader"), true);
            Type frameType = assembly.GetType(ns + ".FrameArt", true);
            Type helper = assembly.GetType("ByzantineStartupArt.DeferredArt");
            string atlasPath = Path.Combine(output, "atlas");
            WriteAtlas(atlasPath);
            UnityEngine.FixtureUnity.Reset();
            object art = Load(assembly, loader, atlasPath, provider);
            Array normal = (Array)Get(art, "Normal"), alternate = (Array)Get(art, "Alternate");
            object first = normal.GetValue(0), otherPage = normal.GetValue(2), samePage = alternate.GetValue(0);
            stages.Add("afterLoad", UnityEngine.FixtureUnity.Snapshot());
            if (candidate) helperStages.Add("afterLoad", Statistics(helper));
            demandLoaded = stages["afterLoad"].Textures == 0 && stages["afterLoad"].Materials == 0 &&
                stages["afterLoad"].Sprites == 0 && stages["afterLoad"].Decodes == 0;
            Record("startup/load_has_zero_Unity_art_allocations_and_decodes", demandLoaded);
            Check(normal.Length == 5 && alternate.Length == 5 && first != null && otherPage != null && samePage != null &&
                normal.GetValue(1) == null && alternate.GetValue(1) == null,
                "startup/production_loader_preserves_stable_sparse_normal_and_alternate_arrays");
            Check((int)Get(art, "NormalCount") == 2 && (int)Get(art, "AlternateCount") == 1,
                "startup/production_counts_match_table_without_requesting_art");
            Check(stages["afterLoad"] == UnityEngine.FixtureUnity.Snapshot(), "startup/coverage_queries_allocate_no_Unity_art");
            if (candidate) Check(demandLoaded, "startup/candidate_is_metadata_only");
            else Check(stages["afterLoad"].Textures == 4 && stages["afterLoad"].Materials == 14 && stages["afterLoad"].Sprites == 3 &&
                stages["afterLoad"].Decodes == 4, "startup/installed_baseline_reproduces_four_decodes_four_textures_fourteen_materials_three_sprites");

            var sprite = (UnityEngine.Sprite)Get(first, "Sprite");
            var materials = (UnityEngine.Material[])Get(first, "ChopMaterials");
            stages.Add("firstRequest", UnityEngine.FixtureUnity.Snapshot());
            if (candidate) helperStages.Add("firstRequest", Statistics(helper));
            if (candidate) Check(stages["firstRequest"].Textures == 2 && stages["firstRequest"].Materials == 7 && stages["firstRequest"].Sprites == 1 &&
                stages["firstRequest"].Decodes == 2, "demand/first_getter_realizes_only_its_page_and_frame");
            if (candidate) Check(UnityEngine.FixtureUnity.Captures.Count == 2 && UnityEngine.FixtureUnity.Captures.All(c =>
                c.Context == atlasPath && c.Sha256 == Hash(Path.Combine(atlasPath, c.TextureName.EndsWith("_m", StringComparison.Ordinal) ? "page0_m.png" : "page0.png"))),
                "heraldry/actual_helper_restores_page_context_and_passes_exact_colour_and_mask_bytes");
            if (candidate) Check(helperStages["afterLoad"]["MetadataPages"] == 2 && helperStages["afterLoad"]["MetadataFrames"] == 3 &&
                helperStages["afterLoad"]["DecodeAttempts"] == 0 && helperStages["firstRequest"]["ResidentPages"] == 1 &&
                helperStages["firstRequest"]["ResidentSprites"] == 1 && helperStages["firstRequest"]["ResidentRgbaBytes"] == 2048,
                "diagnostics/actual_helper_counters_observe_metadata_and_first_page_residency");
            ExactFrame(sprite, materials, ns, 0, false, 2, 3, 4, 5, .25f, .75f, 24f, 0);
            Check(ReferenceEquals(sprite, Get(first, "Sprite")) && ReferenceEquals(materials, Get(first, "ChopMaterials")) &&
                stages["firstRequest"] == UnityEngine.FixtureUnity.Snapshot(), "demand/repeated_getters_reuse_same_sprite_and_material_array_without_allocation");
            var alternateSprite = (UnityEngine.Sprite)Get(samePage, "Sprite");
            Check(ReferenceEquals(materials, Get(samePage, "ChopMaterials")), "demand/normal_and_alternate_frames_share_page_materials");
            ExactFrame(alternateSprite, materials, ns, 0, true, 6, 7, 2, 3, .5f, .5f, 20f, 0);
            stages.Add("samePageRequest", UnityEngine.FixtureUnity.Snapshot());
            if (candidate) Check(stages["samePageRequest"].Textures == 2 && stages["samePageRequest"].Materials == 7 && stages["samePageRequest"].Sprites == 2,
                "demand/another_frame_on_resident_page_allocates_only_its_sprite");
            var secondSprite = (UnityEngine.Sprite)Get(otherPage, "Sprite");
            var secondMaterials = (UnityEngine.Material[])Get(otherPage, "ChopMaterials");
            ExactFrame(secondSprite, secondMaterials, ns, 2, false, 1, 2, 3, 4, 0f, .5f, 32f, 1);
            stages.Add("secondPageRequest", UnityEngine.FixtureUnity.Snapshot());
            Check(stages["secondPageRequest"].Textures == 4 && stages["secondPageRequest"].Materials == 14 && stages["secondPageRequest"].Sprites == 3 &&
                !ReferenceEquals(materials, secondMaterials) && !ReferenceEquals(sprite.texture, secondSprite.texture),
                "demand/different_page_retains_distinct_texture_and_material_identity");
            Check(normal.GetValue(0) == first && alternate.GetValue(0) == samePage, "demand/frame_wrappers_remain_identical_after_realization");
            object legacyFrame = frameType.GetConstructors(Members).Single(c => c.GetParameters().Length == 2).Invoke(new object[] { sprite, materials });
            Check(ReferenceEquals(sprite, Get(legacyFrame, "Sprite")) && ReferenceEquals(materials, Get(legacyFrame, "ChopMaterials")) &&
                stages["secondPageRequest"] == UnityEngine.FixtureUnity.Snapshot(), "demand/legacy_FrameArt_getters_preserve_original_backing_objects");
            if (provider == "ByzantinePreview" || candidate)
            {
                Release(assembly, art, helper, frameType, provider);
                stages.Add("released", UnityEngine.FixtureUnity.Snapshot());
                if (candidate) helperStages.Add("released", Statistics(helper));
                Check(stages["released"].Live == 0 && stages["released"].Destroys == 21, "cleanup/actual_release_API_destroys_each_realized_resource_once");
                if (candidate)
                {
                    Check(helperStages["released"]["ResidentPages"] == 0 && helperStages["released"]["ResidentSprites"] == 0 &&
                        helperStages["released"]["ResidentRgbaBytes"] == 0, "diagnostics/release_returns_actual_helper_residency_to_zero");
                    Check(Rejects(() => Get(first, "Sprite"), typeof(ObjectDisposedException)), "cleanup/surviving_frame_alias_cannot_realize_released_art");
                    Check(stages["released"] == UnityEngine.FixtureUnity.Snapshot(), "cleanup/disposed_getter_has_no_new_allocations");
                }
            }

            if (provider == "ByzantineUnits")
            {
                UnityEngine.FixtureUnity.Reset();
                object fireArt = Load(assembly, loader, atlasPath, provider, "byzantine:fire_siphoner");
                object fireFrame = ((Array)Get(fireArt, "Normal")).GetValue(0);
                var fireSprite = (UnityEngine.Sprite)Get(fireFrame, "Sprite");
                Check(fireSprite.PixelsPerUnit == 24f / .9f, "render/actual_installed_Fire_Siphoner_scale_is_preserved");
                if (candidate) Release(assembly, fireArt, helper, frameType, provider);
            }

            if (candidate)
            {
                UnityEngine.FixtureUnity.Reset();
                object untouched = Load(assembly, loader, atlasPath, provider);
                object untouchedFrame = ((Array)Get(untouched, "Normal")).GetValue(0);
                Release(assembly, untouched, helper, frameType, provider);
                Check(UnityEngine.FixtureUnity.Snapshot() == new FixtureSnapshot(0, 0, 0, 0, 0, 0),
                    "cleanup/release_before_first_draw_performs_no_Unity_work");
                Check(Rejects(() => Get(untouchedFrame, "ChopMaterials"), typeof(ObjectDisposedException)),
                    "cleanup/released_unrealized_frame_is_terminal");

                UnityEngine.FixtureUnity.Reset();
                object broken = Load(assembly, loader, atlasPath, provider);
                object brokenFrame = ((Array)Get(broken, "Normal")).GetValue(0);
                UnityEngine.FixtureUnity.FailDecodeOrdinal = 2;
                Check(Rejects(() => Get(brokenFrame, "Sprite"), typeof(InvalidDataException)), "failure/mask_decode_failure_propagates_through_original_getter");
                var failed = UnityEngine.FixtureUnity.Snapshot();
                Check(failed.Textures == 2 && failed.Decodes == 2 && failed.Materials == 0 && failed.Sprites == 0 && failed.Live == 0 && failed.Destroys == 2,
                    "failure/partial_colour_and_mask_are_destroyed_before_publication");
                Check(!(bool)helper.GetMethod("IsUsable", Members).Invoke(null, new[] { brokenFrame }), "failure/terminal_page_is_unusable_to_production_guard");
                Check(Rejects(() => Get(brokenFrame, "Sprite"), typeof(InvalidDataException)) && failed == UnityEngine.FixtureUnity.Snapshot(),
                    "failure/terminal_decode_failure_never_retries_or_allocates");
                Release(assembly, broken, helper, frameType, provider);

                UnityEngine.FixtureUnity.Reset();
                object changed = Load(assembly, loader, atlasPath, provider);
                object changedFrame = ((Array)Get(changed, "Normal")).GetValue(0);
                File.AppendAllText(Path.Combine(atlasPath, "page0.png"), "changed");
                Check(Rejects(() => Get(changedFrame, "Sprite"), typeof(InvalidDataException)), "failure/changed_asset_hash_is_rejected_on_first_demand");
                Check(UnityEngine.FixtureUnity.Snapshot() == new FixtureSnapshot(0, 0, 0, 0, 0, 0),
                    "failure/hash_refusal_happens_before_Unity_allocation");
                Release(assembly, changed, helper, frameType, provider);
                WriteAtlas(atlasPath);

                UnityEngine.FixtureUnity.Reset();
                File.WriteAllText(Path.Combine(atlasPath, "frames.tsv"), "bad table\n");
                if (provider == "ByzantineUnits") UpdateManifest(atlasPath);
                Check(Rejects(() => Load(assembly, loader, atlasPath, provider), typeof(FormatException)), "failure/original_parser_rejects_malformed_frame_table");
                Check(UnityEngine.FixtureUnity.Snapshot() == new FixtureSnapshot(0, 0, 0, 0, 0, 0),
                    "failure/table_preflight_refusal_happens_before_Unity_allocation");
                WriteAtlas(atlasPath);
            }

            void Record(string name, bool passed) { checks.Add(new { name, passed }); Console.WriteLine((passed ? "PASS " : "RED ") + name); }
            void Check(bool passed, string name) { Record(name, passed); if (!passed) throw new InvalidOperationException(name); }
            void ExactFrame(UnityEngine.Sprite value, UnityEngine.Material[] chop, string prefix, int slot, bool alt,
                int x, int y, int w, int h, float px, float py, float ppu, int page)
            {
                string label = prefix + "_Fixture_body_fixture_page" + page;
                Check(value != null && value.Rect == new UnityEngine.Rect(x, y, w, h) && value.Pivot == new UnityEngine.Vector2(px, py) &&
                    value.PixelsPerUnit == ppu && value.Extrude == 0 && value.MeshType == UnityEngine.SpriteMeshType.FullRect &&
                    value.name == prefix + "_body_fixture-" + slot + (alt ? "x" : "") && value.texture.name == label &&
                    value.hideFlags == UnityEngine.HideFlags.HideAndDontSave && value.Persistent,
                    "render/exact_sprite_arguments_and_keep_flags_slot_" + slot + (alt ? "x" : ""));
                Check(chop.Length == 7 && chop.Select((m, level) => m.name == label + "_chop" + level &&
                    m.shader.name == "Unlit/TeamColour" && m.GetFloat("_SpriteCutoff") == (level == 0 ? 0f : (level + 4f) / 20f) &&
                    m.GetTexture("_TeamMask") is UnityEngine.Texture2D mask && mask.name == label + "_m" &&
                    mask.width == 16 && mask.height == 16 && mask.filterMode == UnityEngine.FilterMode.Point && mask.wrapMode == UnityEngine.TextureWrapMode.Clamp &&
                    mask.hideFlags == UnityEngine.HideFlags.HideAndDontSave && mask.Persistent && m.hideFlags == UnityEngine.HideFlags.HideAndDontSave && m.Persistent).All(v => v) &&
                    value.texture.width == 16 && value.texture.height == 16 && value.texture.filterMode == UnityEngine.FilterMode.Point && value.texture.wrapMode == UnityEngine.TextureWrapMode.Clamp,
                    "render/exact_seven_cutoffs_mask_shader_and_texture_arguments_page_" + page);
                Check(value.texture.InitialWidth == 2 && value.texture.InitialHeight == 2 && value.texture.Format == UnityEngine.TextureFormat.RGBA32 &&
                    !value.texture.MipChain && value.texture.hideFlags == UnityEngine.HideFlags.HideAndDontSave && value.texture.Persistent,
                    "render/exact_colour_texture_constructor_and_keep_flags_page_" + page);
            }
        }
        catch (Exception error) { failure = Unwrap(error).ToString(); Console.Error.WriteLine("FAIL " + failure); }
        finally { context.Unload(); }
        bool passed = failure == null && demandLoaded;
        File.WriteAllText(Path.Combine(output, "report.json"), JsonSerializer.Serialize(new
        {
            schema = "startup_art_installed_clr_fixture/1", provider, candidate, passed, demandLoaded, behaviorPassed = failure == null, failure,
            inputSha256 = Hash(input), fixtureSha256 = Hash(fixturePath), retargeted = retargeted.Distinct().Order().ToArray(), stages, helperStages, checks,
            loaderBodyReplacedByFixture = false, parserBodyReplacedByFixture = false, getterBodyReplacedByFixture = false, previewReleaseBodyReplacedByFixture = false,
            limits = "Nondeployable CLR fixture. Unity art allocation, PNG decoding, native null/destruction, and heraldry SetContext/CaptureBytes use declared tracked stubs. Valid synthetic 16x16 PNG files and manifest/table parsing use installed/candidate production code from the input module. The transform replaces candidate loader/getter/release bodies; this fixture does not further replace them. Unity GPU upload, actual pixel drawing, hooks/renderer callbacks, live startup timing/memory, heraldry rendering, and in-game acceptance are unverified. Units baseline has no explicit art-release owner; candidate Units release invokes its actual helper directly. Preview invokes the input provider's explicit owner Release."
        }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        return passed ? 0 : 1;
    }

    private static object Load(Assembly assembly, Type loader, string directory, string provider, string key = "fixture")
    {
        Type fileType = assembly.GetType(provider + ".CarrierFile", true);
        object file;
        if (provider == "ByzantineUnits")
        {
            Type blocks = assembly.GetType(provider + ".SlotBlock", true);
            file = Activator.CreateInstance(fileType, new object[] { "body_fixture", "GM_FIXTURE", 1, 4, Array.CreateInstance(blocks, 0) });
            Type variant = assembly.GetType(provider + ".UnitVariant", true);
            object instance = variant.GetConstructors(Members).Single().Invoke(new object[]
                { 0, key, null, "Fixture", "Fixture", "Fixture", "Fixture", "Fixture", 1, "MAPPER_FIXTURE", 1, file, "fixture", null });
            return loader.GetMethod("Load", Members).Invoke(null, new[] { (object)directory, instance, UnityEngine.Shader.Find("Unlit/TeamColour") });
        }
        file = Activator.CreateInstance(fileType, new object[] { "body_fixture", "GM_FIXTURE", 1, 4 });
        Array files = Array.CreateInstance(fileType, 1); files.SetValue(file, 0);
        object unit = Activator.CreateInstance(assembly.GetType(provider + ".PreviewUnit", true), new object[] { "Fixture", "Fixture", "MAPPER_FIXTURE", 1, files });
        MethodInfo method = loader.GetMethod("Load", Members);
        object[] arguments = new object[method.GetParameters().Length];
        arguments[0] = directory; arguments[1] = unit; arguments[2] = file; arguments[3] = UnityEngine.Shader.Find("Unlit/TeamColour");
        for (int i = 4; i < arguments.Length; i++) arguments[i] = false;
        return method.Invoke(null, arguments);
    }

    private static void Release(Assembly assembly, object art, Type helper, Type frameType, string provider)
    {
        if (provider == "ByzantinePreview")
        {
            Type listType = typeof(List<>).MakeGenericType(art.GetType());
            var files = (IList)Activator.CreateInstance(listType); files.Add(art);
            assembly.GetType("ByzantinePreview.HopliteAppearanceArt", true).GetMethod("Release", Members).Invoke(null, new object[] { files });
            return;
        }
        var frames = ((Array)Get(art, "Normal")).Cast<object>().Concat(((Array)Get(art, "Alternate")).Cast<object>()).Where(f => f != null).ToArray();
        Array owned = Array.CreateInstance(frameType, frames.Length);
        for (int i = 0; i < frames.Length; i++) owned.SetValue(frames[i], i);
        helper.GetMethod("ReleaseFrames", Members).Invoke(null, new object[] { owned });
    }

    private static object Get(object host, string name) => host.GetType().GetProperty(name, Members).GetValue(host);
    private static Dictionary<string, long> Statistics(Type helper)
    {
        object value = helper.GetMethod("GetStatistics", Members).Invoke(null, null);
        return value.GetType().GetFields(BindingFlags.Public | BindingFlags.Instance).ToDictionary(f => f.Name, f => (long)f.GetValue(value));
    }
    private static Exception Unwrap(Exception error) { while (error is TargetInvocationException && error.InnerException != null) error = error.InnerException; return error; }
    private static bool Rejects(Action action, Type expected) { try { action(); return false; } catch (Exception error) { return expected.IsAssignableFrom(Unwrap(error).GetType()); } }
    private static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
    private static void WriteAtlas(string directory)
    {
        Directory.CreateDirectory(directory);
        for (int i = 0; i < 2; i++)
        {
            File.WriteAllBytes(Path.Combine(directory, "page" + i + ".png"), Png(16, 16, (byte)(i + 1)));
            File.WriteAllBytes(Path.Combine(directory, "page" + i + "_m.png"), Png(16, 16, (byte)(i + 8)));
        }
        File.WriteAllText(Path.Combine(directory, "frames.tsv"),
            "slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t2\t3\t4\t5\t0.25\t0.75\t24\n2\t0\t1\t1\t2\t3\t4\t0\t0.5\t32\n0\t1\t0\t6\t7\t2\t3\t0.5\t0.5\t20\n", new UTF8Encoding(false));
        UpdateManifest(directory);
    }
    private static void UpdateManifest(string directory) => File.WriteAllText(Path.Combine(directory, "manifest.json"), JsonSerializer.Serialize(new
    {
        schema = "byzantine_preview_assets/1", unit = "Fixture", file = "body_fixture", normal = 2, alternate = 1,
        framesSha256 = Hash(Path.Combine(directory, "frames.tsv")), teamColour = "fixture",
        pages = Enumerable.Range(0, 2).Select(i => new { name = "page" + i + ".png", mask = "page" + i + "_m.png", width = 16, height = 16,
            sha256 = Hash(Path.Combine(directory, "page" + i + ".png")), maskSha256 = Hash(Path.Combine(directory, "page" + i + "_m.png")) }).ToArray()
    }));
    private static byte[] Png(int width, int height, byte value)
    {
        using var png = new MemoryStream(); png.Write(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 });
        byte[] header = new byte[13]; Network(header, 0, (uint)width); Network(header, 4, (uint)height); header[8] = 8; header[9] = 6; Chunk("IHDR", header);
        using var data = new MemoryStream();
        using (var zlib = new ZLibStream(data, CompressionLevel.Optimal, true))
            for (int y = 0; y < height; y++) { zlib.WriteByte(0); for (int x = 0; x < width; x++) zlib.Write(new byte[] { value, (byte)x, (byte)y, 255 }); }
        Chunk("IDAT", data.ToArray()); Chunk("IEND", Array.Empty<byte>()); return png.ToArray();
        void Chunk(string name, byte[] bytes)
        {
            byte[] size = new byte[4]; Network(size, 0, (uint)bytes.Length); png.Write(size);
            byte[] payload = Encoding.ASCII.GetBytes(name).Concat(bytes).ToArray(); png.Write(payload);
            uint crc = 0xffffffff;
            foreach (byte b in payload) { crc ^= b; for (int n = 0; n < 8; n++) crc = (crc >> 1) ^ ((crc & 1) != 0 ? 0xedb88320u : 0u); }
            Network(size, 0, crc ^ 0xffffffff); png.Write(size);
        }
    }
    private static void Network(byte[] bytes, int offset, uint value) { for (int i = 0; i < 4; i++) bytes[offset + i] = (byte)(value >> (24 - 8 * i)); }

    private sealed class FixtureContext : AssemblyLoadContext
    {
        private readonly Dictionary<string, string> paths;
        internal FixtureContext(string root) : base(isCollectible: true) => paths = Directory.EnumerateFiles(root, "*.dll", SearchOption.AllDirectories)
            .GroupBy(p => Path.GetFileNameWithoutExtension(p), StringComparer.OrdinalIgnoreCase).ToDictionary(g => g.Key, g => g.First(), StringComparer.OrdinalIgnoreCase);
        protected override Assembly Load(AssemblyName name)
        {
            if (name.Name == typeof(FixtureHost).Assembly.GetName().Name) return typeof(FixtureHost).Assembly;
            if (name.Name.StartsWith("UnityEngine", StringComparison.Ordinal)) throw new InvalidOperationException("Undeclared Unity fixture dependency: " + name.Name);
            if (paths.TryGetValue(name.Name, out string path) && !name.Name.StartsWith("System", StringComparison.Ordinal) && name.Name != "netstandard") return LoadFromAssemblyPath(Path.GetFullPath(path));
            return null;
        }
    }
}

internal sealed record FixtureSnapshot(int Textures, int Materials, int Sprites, int Decodes, int Destroys, int Live);

namespace UnityEngine
{
    public enum TextureFormat { RGBA32 = 4 }
    public enum FilterMode { Point = 0, Bilinear = 1 }
    public enum TextureWrapMode { Repeat = 0, Clamp = 1 }
    public enum SpriteMeshType { FullRect = 0, Tight = 1 }
    [Flags] public enum HideFlags { None = 0, HideAndDontSave = 61 }
    public readonly record struct Rect(float x, float y, float width, float height);
    public readonly record struct Vector2(float x, float y);
    public static class SystemInfo { public static int maxTextureSize { get; set; } = 4096; }
    public class Object
    {
        public string name { get; set; }
        public HideFlags hideFlags { get; set; }
        public bool Destroyed { get; private set; }
        public bool Persistent { get; private set; }
        public static void DontDestroyOnLoad(Object value) { if (!ReferenceEquals(value, null)) value.Persistent = true; }
        public static void Destroy(Object value)
        {
            if (ReferenceEquals(value, null)) return;
            if (value.Destroyed) throw new InvalidOperationException("Duplicate Unity destruction: " + value.name);
            value.Destroyed = true; FixtureUnity.Destroys++;
        }
        public static bool operator ==(Object a, Object b) => IsNull(a) ? IsNull(b) : !IsNull(b) && ReferenceEquals(a, b);
        public static bool operator !=(Object a, Object b) => !(a == b);
        public static implicit operator bool(Object value) => !IsNull(value);
        private static bool IsNull(Object value) => ReferenceEquals(value, null) || value.Destroyed;
        public override bool Equals(object value) => ReferenceEquals(this, value);
        public override int GetHashCode() => System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(this);
    }
    public class Texture : Object
    {
        public FilterMode filterMode { get; set; }
        public TextureWrapMode wrapMode { get; set; }
        public int width { get; internal set; }
        public int height { get; internal set; }
    }
    public sealed class Texture2D : Texture
    {
        public TextureFormat Format { get; }
        public bool MipChain { get; }
        public int InitialWidth { get; }
        public int InitialHeight { get; }
        public Texture2D(int width, int height, TextureFormat format, bool mipChain)
        { this.width = InitialWidth = width; this.height = InitialHeight = height; Format = format; MipChain = mipChain; FixtureUnity.Objects.Add(this); }
    }
    public sealed class Shader : Object { public static Shader Find(string name) => new() { name = name }; }
    public sealed class Material : Object
    {
        private readonly Dictionary<string, Texture> textures = new();
        private readonly Dictionary<string, float> floats = new();
        public Shader shader { get; }
        public Material(Shader shader) { this.shader = shader; FixtureUnity.Objects.Add(this); }
        public void SetTexture(string name, Texture texture) => textures[name] = texture;
        public Texture GetTexture(string name) => textures.TryGetValue(name, out var value) ? value : null;
        public void SetFloat(string name, float value) => floats[name] = value;
        public float GetFloat(string name) => floats.TryGetValue(name, out var value) ? value : 0;
    }
    public sealed class Sprite : Object
    {
        public Texture2D texture { get; private set; }
        public Rect Rect { get; private set; }
        public Vector2 Pivot { get; private set; }
        public float PixelsPerUnit { get; private set; }
        public uint Extrude { get; private set; }
        public SpriteMeshType MeshType { get; private set; }
        public static Sprite Create(Texture2D texture, Rect rect, Vector2 pivot, float pixelsPerUnit, uint extrude, SpriteMeshType meshType)
        {
            var sprite = new Sprite { texture = texture, Rect = rect, Pivot = pivot, PixelsPerUnit = pixelsPerUnit, Extrude = extrude, MeshType = meshType };
            FixtureUnity.Objects.Add(sprite); return sprite;
        }
    }
    public static class ImageConversion
    {
        public static bool LoadImage(this Texture2D texture, byte[] bytes, bool markNonReadable)
        {
            FixtureUnity.Decodes++;
            if (!markNonReadable) throw new InvalidOperationException("Expected markNonReadable=true.");
            if (FixtureUnity.FailDecodeOrdinal == FixtureUnity.Decodes) return false;
            if (bytes.Length < 24 || bytes[0] != 137 || bytes[1] != 80) return false;
            texture.width = bytes[16] << 24 | bytes[17] << 16 | bytes[18] << 8 | bytes[19];
            texture.height = bytes[20] << 24 | bytes[21] << 16 | bytes[22] << 8 | bytes[23];
            return true;
        }
    }
    internal static class FixtureUnity
    {
        internal static readonly List<Object> Objects = new();
        internal static readonly List<FixtureHeraldryCapture> Captures = new();
        internal static int Decodes, Destroys, FailDecodeOrdinal;
        internal static void Reset() { Objects.Clear(); Captures.Clear(); Decodes = 0; Destroys = 0; FailDecodeOrdinal = 0; SystemInfo.maxTextureSize = 4096; ByzantineTeamHeraldry.StandingPreview.SetContext(null); }
        internal static FixtureSnapshot Snapshot() => new(Objects.OfType<Texture2D>().Count(), Objects.OfType<Material>().Count(), Objects.OfType<Sprite>().Count(), Decodes, Destroys, Objects.Count(o => !o.Destroyed));
    }
}

namespace ByzantineTeamHeraldry
{
    public static class StandingPreview { public static string Context { get; private set; } public static void SetContext(string folder) => Context = folder; }
    public static class SpriteArtwork
    {
        public static UnityEngine.Texture2D CaptureBytes(UnityEngine.Texture2D texture, byte[] png)
        {
            UnityEngine.FixtureUnity.Captures.Add(new FixtureHeraldryCapture(texture.name, StandingPreview.Context, Convert.ToHexString(SHA256.HashData(png))));
            return texture;
        }
        public static UnityEngine.Texture2D CaptureFile(UnityEngine.Texture2D texture, string path) => CaptureBytes(texture, File.ReadAllBytes(path));
    }
}

internal sealed record FixtureHeraldryCapture(string TextureName, string Context, string Sha256);
