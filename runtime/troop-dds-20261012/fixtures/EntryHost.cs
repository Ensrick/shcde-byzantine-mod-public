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
    internal static readonly HashSet<string> BoundaryTypes = new(StringComparer.Ordinal)
    {
        "UnityEngine.Object", "UnityEngine.Texture", "UnityEngine.Texture2D", "UnityEngine.Material",
        "UnityEngine.Sprite", "UnityEngine.Shader", "UnityEngine.Rect", "UnityEngine.Vector2",
        "UnityEngine.TextureFormat", "UnityEngine.FilterMode", "UnityEngine.TextureWrapMode",
        "UnityEngine.HideFlags", "UnityEngine.SpriteMeshType", "UnityEngine.SystemInfo", "UnityEngine.ImageConversion",
        "UnityEngine.Time","UnityEngine.Color","UnityEngine.Vector4","UnityEngine.Renderer","UnityEngine.SpriteRenderer",
        "ByzantineTeamHeraldry.StandingPreview", "ByzantineTeamHeraldry.SpriteArtwork",
        "SHCDESE.Extensions.TextureExtensions"
    };

    // Exit 1 is the required eager-loading RED for an unchanged installed input.
    // Unexpected CLR/behavior errors also return 1 and are recorded separately.
    internal static int Run(string inputModule, string outputDirectory, string dependencyRoot,bool materialGapRed=false,bool artEvidenceMode=false,bool guardUnaccountedRed=false,string sourceRole=null)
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
        bool candidate = false, demandLoaded = false, diagnosticHelperPresent = false;
        ArtEvidenceIntegration diagnostics = null;
        string fixturePath = Path.Combine(output, "NONDEPLOYABLE-" + Path.GetFileName(input));
        var retargeted = new List<string>();
        Dictionary<string,string> originalBodies;
        using (var module = ModuleDefinition.ReadModule(input, new ReaderParameters { InMemory = true }))
        {
            originalBodies=ArtEvidenceIntegration.BodyInventory(module);
            provider = module.Assembly.Name.Name;
            candidate = module.Types.Any(t => t.FullName == "ByzantineTroopDds.DdsHeader");
            if(sourceRole!=null&&candidate!=(sourceRole=="owning-source-candidate"||sourceRole=="owning-source-current-dds"||sourceRole=="owning-source-candidate-dds"))
                throw new InvalidDataException("Explicit owning-source role disagrees with the input DDS helper presence.");
            diagnosticHelperPresent = module.Types.Any(t => t.FullName == "ByzantineTroopDds.ArtEvidence");
            if (provider != "ByzantineUnits" && provider != "ByzantinePreview"&&provider!="ByzantineBorderRiderActions"&&provider!="ByzantineIconBearerController"&&provider!="ByzantineTeamHeraldry") throw new ArgumentException("Unsupported troop art provider.");
            var host = (AssemblyNameReference)module.ImportReference(typeof(FixtureHost)).Scope;
            foreach (TypeReference reference in module.GetTypeReferences())
            {
                bool diagnosticBoundary=ArtEvidenceIntegration.BoundaryTypes.Contains(reference.FullName);
                if (!BoundaryTypes.Contains(reference.FullName) && !diagnosticBoundary) continue;
                if (!reference.Scope.Name.StartsWith("UnityEngine", StringComparison.Ordinal) &&
                    reference.Scope.Name != "ByzantineTeamHeraldry" && reference.Scope.Name != "SHCDESE" &&
                    !(diagnosticBoundary && reference.Scope.Name.StartsWith("BepInEx",StringComparison.Ordinal))) continue;
                retargeted.Add(reference.FullName);
                reference.Scope = host;
            }
            if(artEvidenceMode && diagnosticHelperPresent) ArtEvidenceIntegration.AddNondeployableClock(module);
            BindConstructedTrustedPageData(module,output);
            module.Write(fixturePath);
        }
        using(var copied=ModuleDefinition.ReadModule(fixturePath,new ReaderParameters { InMemory=true }))
        {
            Dictionary<string,string> copiedBodies=ArtEvidenceIntegration.BodyInventory(copied);
            foreach(var pair in originalBodies)
                if(!copiedBodies.TryGetValue(pair.Key,out string shape)||shape!=pair.Value&&!TrustedDataBody(pair.Key))throw new InvalidDataException("Fixture changed original method body: "+pair.Key);
            int expectedAdded=artEvidenceMode&&diagnosticHelperPresent?4:0;
            if(copiedBodies.Count!=originalBodies.Count+expectedAdded)throw new InvalidDataException("Undeclared fixture method body addition.");
            File.WriteAllText(Path.Combine(output,"fixture-body-preservation.json"),JsonSerializer.Serialize(new { schema="troop_dds_fixture_original_body_preservation/1",passed=true,originalMethods=originalBodies.Count,addedNondeployableClockMethods=expectedAdded,originalBodyHashes=originalBodies,constructedTrustedDataBoundaryMethods=originalBodies.Keys.Where(TrustedDataBody).ToArray(),trustedIndexLogicBodiesPreserved=true },new JsonSerializerOptions {WriteIndented=true})+"\n");
        }

        var context = new FixtureContext(dependencies);
        try
        {
            AuditProductionTrustedIndex(input,dependencies,Check);
            Assembly assembly = context.LoadFromAssemblyPath(fixturePath);
            if(artEvidenceMode && diagnosticHelperPresent) diagnostics=ArtEvidenceIntegration.Start(assembly,provider,output,Check,guardUnaccountedRed);
            if(provider!="ByzantineUnits"&&provider!="ByzantinePreview")
            {
                AncillaryAudit.Run(assembly,provider,output,Check,materialGapRed,sourceRole!=null,sourceRole=="owning-source-original"||sourceRole=="owning-source-historical-png");
                demandLoaded=true;
                goto Audited;
            }
            string ns = provider;
            Type loader = assembly.GetType(ns + (provider == "ByzantineUnits" ? ".UnitArtLoader" : ".PreviewArtLoader"), true);
            Type frameType = assembly.GetType(ns + ".FrameArt", true);
            Type helper = assembly.GetType("ByzantineStartupArt.DeferredArt");
            string atlasPath = Path.Combine(output, "units", "atlas");
            WriteAtlas(atlasPath);
            UnityEngine.FixtureUnity.Reset();
            object art = Load(assembly, loader, atlasPath, provider);
            if (candidate) AuditMetadataEntryPoints(assembly, atlasPath, provider, Check,sourceRole);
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
                c.Context == atlasPath && c.Sha256 == Hash(Path.Combine(atlasPath, c.TextureName.EndsWith("_m", StringComparison.Ordinal) ? "page0_m.dds" : "page0.dds"))),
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
                Check(failed.Textures == 1 && failed.Decodes == 2 && failed.Materials == 0 && failed.Sprites == 0 && failed.Live == 0 && failed.Destroys == 1,
                    "failure/partial_colour_and_mask_are_destroyed_before_publication");
                Check(!(bool)helper.GetMethod("IsUsable", Members).Invoke(null, new[] { brokenFrame }), "failure/terminal_page_is_unusable_to_production_guard");
                Check(Rejects(() => Get(brokenFrame, "Sprite"), typeof(InvalidDataException)) && failed == UnityEngine.FixtureUnity.Snapshot(),
                    "failure/terminal_decode_failure_never_retries_or_allocates");
                Release(assembly, broken, helper, frameType, provider);

                UnityEngine.FixtureUnity.Reset();
                object changed = Load(assembly, loader, atlasPath, provider);
                object changedFrame = ((Array)Get(changed, "Normal")).GetValue(0);
                byte[] changedData=File.ReadAllBytes(Path.Combine(atlasPath,"page0.dds"));changedData[^1]^=1;
                File.WriteAllBytes(Path.Combine(atlasPath,"page0.dds"),changedData);
                Check(Rejects(() => Get(changedFrame, "Sprite"), typeof(InvalidDataException)), "failure/changed_asset_hash_is_rejected_on_first_demand");
                Check(UnityEngine.FixtureUnity.Snapshot() == new FixtureSnapshot(0, 0, 0, 0, 0, 0),
                    "failure/hash_refusal_happens_before_Unity_allocation");
                Release(assembly, changed, helper, frameType, provider);
                WriteAtlas(atlasPath);

                foreach(string fault in new[]{"missing-mask","invalid-mask","material","sprite","capture"})
                {
                    UnityEngine.FixtureUnity.Reset();
                    object partial=Load(assembly,loader,atlasPath,provider);
                    object partialFrame=((Array)Get(partial,"Normal")).GetValue(0);
                    if(fault=="missing-mask")File.Move(Path.Combine(atlasPath,"page0_m.dds"),Path.Combine(atlasPath,"missing-mask.dds"),true);
                    if(fault=="invalid-mask") { byte[] bytes=File.ReadAllBytes(Path.Combine(atlasPath,"page0_m.dds"));bytes[112]=1;File.WriteAllBytes(Path.Combine(atlasPath,"page0_m.dds"),bytes); }
                    if(fault=="material")UnityEngine.FixtureUnity.FailMaterialLevel=3;
                    if(fault=="sprite")UnityEngine.FixtureUnity.FailSprite=true;
                    if(fault=="capture")UnityEngine.FixtureUnity.FailCaptureOrdinal=2;
                    Exception failedError=Observe(()=>Get(partialFrame,"Sprite"));
                    Check(failedError!=null,"failure/actual_getter_refuses_"+fault);
                    FixtureSnapshot snapshot=UnityEngine.FixtureUnity.Snapshot();
                    Check(snapshot.Live==0,"failure/actual_transaction_rolls_back_"+fault);
                    Check(ReferenceEquals(failedError,Observe(()=>Get(partialFrame,"Sprite")))&&
                        ReferenceEquals(failedError,Observe(()=>Get(partialFrame,"ChopMaterials")))&&
                        snapshot==UnityEngine.FixtureUnity.Snapshot(),"failure/memoized_no_retry_"+fault);
                    Release(assembly,partial,helper,frameType,provider);
                    WriteAtlas(atlasPath);
                }

                UnityEngine.FixtureUnity.Reset();
                File.WriteAllText(Path.Combine(atlasPath, "frames.tsv"), "bad table\n");
                if (provider == "ByzantineUnits") UpdateManifest(atlasPath);
                Check(Rejects(() => Load(assembly, loader, atlasPath, provider), typeof(FormatException)), "failure/original_parser_rejects_malformed_frame_table");
                Check(UnityEngine.FixtureUnity.Snapshot() == new FixtureSnapshot(0, 0, 0, 0, 0, 0),
                    "failure/table_preflight_refusal_happens_before_Unity_allocation");
                WriteAtlas(atlasPath);
            }

            if(candidate&&provider=="ByzantinePreview"&&sourceRole!="owning-source-current-dds") AuditAppearanceFirstUse(assembly,output,Check);

            Audited:
            if(diagnostics!=null) diagnostics.Finish(Check);
            if(guardUnaccountedRed && diagnostics!=null) Record("art-evidence/actual_guard_silent_measurement_fallback_is_unaccounted_RED",false);
            if(artEvidenceMode && !diagnosticHelperPresent) Record("art-evidence/baseline_actual_art_entry_has_no_merged_diagnostic_records",false);
            if(context.CapturedPlatformAssembliesLoaded)throw new InvalidOperationException("Captured framework assembly escaped the host platform boundary.");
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
                Check(value.texture.InitialWidth == 16 && value.texture.InitialHeight == 16 && value.texture.Format == UnityEngine.TextureFormat.BC7 &&
                    !value.texture.MipChain && value.texture.hideFlags == UnityEngine.HideFlags.HideAndDontSave && value.texture.Persistent,
                    "render/exact_colour_texture_constructor_and_keep_flags_page_" + page);
            }
        }
        catch (Exception error) { failure = Unwrap(error).ToString(); Console.Error.WriteLine("FAIL " + failure); }
        finally { context.Unload(); }
        bool expectedRed=!candidate&&failure!=null&&(failure.Contains("expected page",StringComparison.Ordinal)||failure.Contains("no pages",StringComparison.Ordinal)||failure.Contains("No page0.png",StringComparison.Ordinal)||failure.Contains("PNG decoding is forbidden",StringComparison.Ordinal)||failure.Contains("Incomplete/invalid Border Rider table",StringComparison.Ordinal)||failure.Contains("Expected baseline material ownership RED",StringComparison.Ordinal));
        if(sourceRole!=null)
            expectedRed=!candidate&&failure!=null&&(failure.Contains("expected page",StringComparison.Ordinal)||failure.Contains("no pages",StringComparison.Ordinal)||failure.Contains("No page0.png",StringComparison.Ordinal)||failure.Contains("PNG decoding is forbidden",StringComparison.Ordinal)||materialGapRed&&failure.Contains("Expected baseline material ownership RED",StringComparison.Ordinal));
        bool expectedArtEvidenceRed=artEvidenceMode&&!diagnosticHelperPresent&&failure==null;
        bool expectedGuardUnaccountedRed=guardUnaccountedRed&&diagnostics!=null&&failure==null;
        expectedRed|=expectedArtEvidenceRed||expectedGuardUnaccountedRed;
        bool passed = candidate ? failure == null && demandLoaded && !expectedArtEvidenceRed && !expectedGuardUnaccountedRed : expectedRed;
        File.WriteAllText(Path.Combine(output, "report.json"), JsonSerializer.Serialize(new
        {
            schema = "troop_dds_actual_entrypoint_clr_fixture/1", provider, candidate, passed, expectedRed,materialGapRed, artEvidenceMode,diagnosticHelperPresent,expectedArtEvidenceRed,guardUnaccountedRed,expectedGuardUnaccountedRed,demandLoaded, behaviorPassed = failure == null, failure,
            inputSha256 = Hash(input), fixtureSha256 = Hash(fixturePath), retargeted = retargeted.Distinct().Order().ToArray(), stages, helperStages, checks,
            finalBoundarySnapshot=UnityEngine.FixtureUnity.Snapshot(),duplicateDestroyRequests=UnityEngine.FixtureUnity.DuplicateDestroyRequests,
            loaderBodyReplacedByFixture = false, parserBodyReplacedByFixture = false, getterBodyReplacedByFixture = false, previewReleaseBodyReplacedByFixture = false,
            fixtureHostPlatform=new { hostCoreLibrary=typeof(object).Assembly.FullName, context.PlatformAssemblyNames,context.PlatformSubstitutions,context.CapturedPlatformAssembliesLoaded },
            limits = "Nondeployable .NET CLR fixture. Declared Unity art types, SE TextureExtensions.LoadDds, Heraldry capture types and named managed BepInEx/SE diagnostic identity/time types retarget to host stubs. Art evidence mode appends one nondeployable IArtClock implementation and installs an explicit controlled session through a listed private scalar-field boundary; actual merged helper and transformed provider method bodies are retained. Synthetic DDS-only files and original input manifest/table/parser/preflight/hash/metadata/getter/cleanup bodies execute. Full hashes use the actual merged FastHash real Windows BCrypt path, not a digest stub. Captured Mono BCL is never executed inside this .NET host. Actual Awake/native replay, real production time-capability success, Pfim parsing, GPU upload/pixels/native destruction timing, complete original asset/map identity, hooks/native forwarding, live startup/memory, Heraldry rendering and author acceptance are unproven. Units has no explicit runtime release owner: tests call the existing helper directly; Preview exercises actual owner Release. ResidentRgbaBytes is a historical theoretical RGBA estimate, not DDS residency; stub Decodes denotes compressed upload attempts."
        }, new JsonSerializerOptions { WriteIndented = true }) + "\n");
        if(sourceRole!=null)
        {
            string reportPath=Path.Combine(output,"report.json");
            var report=System.Text.Json.Nodes.JsonNode.Parse(File.ReadAllText(reportPath)).AsObject();
            bool roles2=sourceRole=="owning-source-historical-png"||sourceRole=="owning-source-current-dds"||sourceRole=="owning-source-candidate-dds"||sourceRole=="owning-source-historical-material-red";
            report["schema"]=roles2?"troop_dds_owning_source_entrypoint_clr_fixture/2":"troop_dds_owning_source_entrypoint_clr_fixture/1";report["inputKind"]=sourceRole;
            if(roles2)
            {
                report["moduleRole"]=sourceRole=="owning-source-current-dds"?"currentDds":sourceRole=="owning-source-candidate-dds"?"candidateDds":"historicalPng";
                report["timeCapabilityEvidence"]="unproven; managed art fixture, no production owner/start/native time session";
            }
            report["providerTokenPreservationClaimed"]=false;
            File.WriteAllText(reportPath,report.ToJsonString(new JsonSerializerOptions{WriteIndented=true})+"\n");
        }
        return passed ? 0 : 1;
    }

    internal static object Load(Assembly assembly, Type loader, string directory, string provider, string key = "fixture")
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

    internal static void Release(Assembly assembly, object art, Type helper, Type frameType, string provider)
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

    internal static object Get(object host, string name) => host.GetType().GetProperty(name, Members).GetValue(host);
    private static Exception Observe(Action action) { try { action();return null; } catch(Exception error) { return Unwrap(error); } }
    private static Dictionary<string, long> Statistics(Type helper)
    {
        object value = helper.GetMethod("GetStatistics", Members).Invoke(null, null);
        return value.GetType().GetFields(BindingFlags.Public | BindingFlags.Instance).ToDictionary(f => f.Name, f => (long)f.GetValue(value));
    }
    private static Exception Unwrap(Exception error) { while (error is TargetInvocationException && error.InnerException != null) error = error.InnerException; return error; }
    private static bool Rejects(Action action, Type expected) { try { action(); return false; } catch (Exception error) { return expected.IsAssignableFrom(Unwrap(error).GetType()); } }
    private static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path)));
    // Only the generated data factory is constructed for tiny fixture bytes.
    // The actual immutable index, ReadPage, ReadVerified and lifecycle bodies stay unchanged.
    private static bool TrustedDataBody(string name) => name is
        "System.String ByzantineTroopDds.TrustedPageIndexData::OwnerRoot()" or
        "System.String[] ByzantineTroopDds.TrustedPageIndexData::Rows()";
    private static void BindConstructedTrustedPageData(ModuleDefinition module,string output)
    {
        var data=module.Types.SingleOrDefault(t=>t.FullName=="ByzantineTroopDds.TrustedPageIndexData");
        if(data==null)return;
        var owner=data.Methods.Single(m=>m.Name=="OwnerRoot");
        owner.Body=new Mono.Cecil.Cil.MethodBody(owner);
        var il=owner.Body.GetILProcessor();il.Emit(Mono.Cecil.Cil.OpCodes.Ldstr,output);il.Emit(Mono.Cecil.Cil.OpCodes.Ret);
        var rows=new List<string>();
        foreach(string folder in new[]{"atlas","diagnostic-deferred","inventory/variants/fixture"})for(int page=0;page<2;page++)foreach(bool mask in new[]{false,true})
        {
            string path="units/"+folder+"/page"+page+(mask?"_m":"")+".dds";
            string hash=HashBytes(Dds(16,16,(byte)(page+(mask?8:1)),mask));
            rows.Add(path+"\t"+(mask?"mask":"colour")+"\t"+hash+"\t16\t16");
        }
        var factory=data.Methods.Single(m=>m.Name=="Rows");factory.Body=new Mono.Cecil.Cil.MethodBody(factory);il=factory.Body.GetILProcessor();
        il.Emit(Mono.Cecil.Cil.OpCodes.Ldc_I4,rows.Count);il.Emit(Mono.Cecil.Cil.OpCodes.Newarr,module.TypeSystem.String);
        for(int i=0;i<rows.Count;i++){il.Emit(Mono.Cecil.Cil.OpCodes.Dup);il.Emit(Mono.Cecil.Cil.OpCodes.Ldc_I4,i);il.Emit(Mono.Cecil.Cil.OpCodes.Ldstr,rows[i]);il.Emit(Mono.Cecil.Cil.OpCodes.Stelem_Ref);}
        il.Emit(Mono.Cecil.Cil.OpCodes.Ret);
    }
    private static void AuditProductionTrustedIndex(string input,string dependencies,Action<bool,string> check)
    {
        using(var module=ModuleDefinition.ReadModule(input))if(!module.Types.Any(t=>t.FullName=="ByzantineTroopDds.TrustedPageIndex"))return;
        string contractPath=Environment.GetEnvironmentVariable("PREVIEW_TRUSTED_PAGE_CONTRACT")??throw new InvalidDataException("Exact trusted page contract required by fixture.");
        check(Hash(contractPath).Equals("a9faac75f7bcd9c5c90c58708043ad4ef9d25e016e3e6e84b14db661dd323a57",StringComparison.OrdinalIgnoreCase),"perf01/preview_real_frozen_contract_pin");
        var context=new FixtureContext(dependencies);
        try
        {
            var assembly=context.LoadFromAssemblyPath(Path.GetFullPath(input));
            var type=assembly.GetType("ByzantineTroopDds.TrustedPageIndex",true);
            var data=assembly.GetType("ByzantineTroopDds.TrustedPageIndexData",true);
            var resolve=type.GetMethod("Resolve",Members);var dimensions=type.GetMethod("Dimensions",Members);
            string root=Path.GetDirectoryName(Path.GetFullPath(input));
            string[] actualRows=(string[])data.GetMethod("Rows",Members).Invoke(null,null);
            using var contract=JsonDocument.Parse(File.ReadAllBytes(contractPath));int count=0;
            foreach(var row in contract.RootElement.GetProperty("files").EnumerateArray())
            {
                const string prefix="BepInEx/plugins/ByzantinePreview/";string target=row.GetProperty("target").GetString();if(!target.StartsWith(prefix,StringComparison.Ordinal))continue;
                string relative=target[prefix.Length..];var page=resolve.Invoke(null,new object[]{Path.Combine(root,relative.Replace('/',Path.DirectorySeparatorChar))});
                var shape=page.GetType();object Field(string name)=>shape.GetField(name,Members).GetValue(page);
                if((string)Field("RelativePath")!=relative||(string)Field("Role")!=row.GetProperty("role").GetString()||
                    !((string)Field("Hash")).Equals(row.GetProperty("newSHA256").GetString(),StringComparison.OrdinalIgnoreCase)||
                    (int)Field("Width")!=row.GetProperty("width").GetInt32()||(int)Field("Height")!=row.GetProperty("height").GetInt32())
                    throw new Exception("Actual production trusted identity differs: "+relative);
                check(shape.GetFields(Members).All(f=>f.IsInitOnly),"perf01/preview_immutable_identity_"+count);count++;
            }
            check(count==324&&actualRows.Length==324,"perf01/preview_all324_actual_generated_identities_join_frozen_contract_without_payload_reads");
            var ctor=type.GetConstructor(Members,null,new[]{typeof(string),typeof(string[])},null);
            string valid="units/Fixture/page0.dds\tcolour\t"+new string('a',64)+"\t16\t16";
            foreach(var fault in new Dictionary<string,string[]>{
                ["duplicate"]=new[]{valid,valid},["case_duplicate"]=new[]{valid,valid.Replace("Fixture","fixture")},
                ["wrong_role"]=new[]{valid.Replace("\tcolour\t","\tmask\t")},["invalid_hash"]=new[]{valid.Replace(new string('a',64),new string('g',64))},
                ["zero_dimension"]=new[]{valid.Replace("\t16\t16","\t0\t16")},["traversal"]=new[]{valid.Replace("units/Fixture/","units/../")},
                ["absolute"]=new[]{valid.Replace("units/Fixture/","C:/units/Fixture/")},["missing_rows"]=Array.Empty<string>()})
                check(Rejects(()=>ctor.Invoke(new object[]{root,fault.Value}),typeof(InvalidDataException)),"perf01/preview_trusted_index_refuses_"+fault.Key);
            check(Rejects(()=>resolve.Invoke(null,new object[]{Path.Combine(root,"units/unknown/page0.dds")}),typeof(InvalidDataException)),"perf01/preview_unknown_identity_never_relearns_current_bytes");
            check(Rejects(()=>resolve.Invoke(null,new object[]{Path.GetFullPath(Path.Combine(root,"../units/Fixture/page0.dds"))}),typeof(InvalidDataException)),"perf01/preview_outside_owner_path_refused");
            object known=resolve.Invoke(null,new object[]{Path.Combine(root,actualRows[0].Split('\t')[0].Replace('/',Path.DirectorySeparatorChar))});
            check(Rejects(()=>dimensions.Invoke(null,new object[]{known,1,1}),typeof(InvalidDataException)),"perf01/preview_frozen_dimensions_refuse_header_substitution");
        }
        finally{context.Unload();}
    }

    internal static void WriteAtlas(string directory)
    {
        Directory.CreateDirectory(directory);
        for (int i = 0; i < 2; i++)
        {
            File.WriteAllBytes(Path.Combine(directory, "page" + i + ".dds"), Dds(16, 16, (byte)(i + 1), false));
            File.WriteAllBytes(Path.Combine(directory, "page" + i + "_m.dds"), Dds(16, 16, (byte)(i + 8), true));
        }
        File.WriteAllText(Path.Combine(directory, "frames.tsv"),
            "slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n0\t0\t0\t2\t3\t4\t5\t0.25\t0.75\t24\n2\t0\t1\t1\t2\t3\t4\t0\t0.5\t32\n0\t1\t0\t6\t7\t2\t3\t0.5\t0.5\t20\n", new UTF8Encoding(false));
        UpdateManifest(directory);
    }
    private static void UpdateManifest(string directory) => File.WriteAllText(Path.Combine(directory, "manifest.json"), JsonSerializer.Serialize(new
    {
        schema = "byzantine_preview_assets/1", unit = "Fixture", file = "body_fixture", normal = 2, alternate = 1,
        framesSha256 = Hash(Path.Combine(directory, "frames.tsv")), teamColour = "fixture",
        pages = Enumerable.Range(0, 2).Select(i => new { name = "page" + i + ".dds", mask = "page" + i + "_m.dds", width = 16, height = 16,
            sha256 = Hash(Path.Combine(directory, "page" + i + ".dds")), maskSha256 = Hash(Path.Combine(directory, "page" + i + "_m.dds")) }).ToArray()
    }));
    internal static byte[] Dds(int width, int height, byte value, bool mask)
    {
        int header=mask?128:148,payload=width/4*(height/4)*16;var bytes=new byte[header+payload];
        Little(bytes,0,0x20534444);Little(bytes,4,124);Little(bytes,8,0x81007);Little(bytes,12,(uint)height);
        Little(bytes,16,(uint)width);Little(bytes,20,(uint)payload);Little(bytes,28,1);Little(bytes,76,32);
        Little(bytes,80,4);Little(bytes,84,mask?0x35545844u:0x30315844u);Little(bytes,108,0x1000);
        if(!mask) { Little(bytes,128,98);Little(bytes,132,3);Little(bytes,140,1);Little(bytes,144,1); }
        for(int i=header;i<bytes.Length;i++)bytes[i]=(byte)(i*17+value);
        return bytes;
    }
    private static void Little(byte[] bytes, int offset, uint value) { for (int i = 0; i < 4; i++) bytes[offset + i] = (byte)(value >> (8 * i)); }

    private static void AuditMetadataEntryPoints(Assembly assembly,string atlas,string provider,Action<bool,string> check,string sourceRole=null)
    {
        bool owningSource=sourceRole!=null,currentDds=sourceRole=="owning-source-current-dds";
        if(provider=="ByzantineUnits")
        {
            Type fileType=assembly.GetType(provider+".CarrierFile",true),blocks=assembly.GetType(provider+".SlotBlock",true);
            object file=Activator.CreateInstance(fileType,new object[]{"body_fixture","GM_FIXTURE",1,4,Array.CreateInstance(blocks,0)});
            Type variant=assembly.GetType(provider+".UnitVariant",true);
            object unit=variant.GetConstructors(Members).Single().Invoke(new object[]{0,"fixture",null,"Fixture","Fixture","Fixture","Fixture","Fixture",1,"MAPPER_FIXTURE",1,file,"fixture",null});
            if(owningSource&&!currentDds)
            {
                Type manifest=assembly.GetType(provider+".AtlasManifest",true);
                MethodInfo parseDds=manifest.GetMethod("ParseDds",Members),parse=manifest.GetMethod("Parse",Members),verified=manifest.GetMethod("ReadVerified",Members),size=manifest.GetMethod("PngSize",Members);
                string manifestPath=Path.Combine(atlas,"manifest.json"),json=File.ReadAllText(manifestPath),framePath=Path.Combine(atlas,"frames.tsv");
                byte[] frameBytes=File.ReadAllBytes(framePath),colourBytes=File.ReadAllBytes(Path.Combine(atlas,"page0.dds")),maskBytes=File.ReadAllBytes(Path.Combine(atlas,"page0_m.dds"));
                var apiControls=new List<Dictionary<string,object>>();
                object Attempt(Func<object> call,out Exception error)
                {
                    try {error=null;return call();}
                    catch(Exception caught){error=Unwrap(caught);if(error is not InvalidDataException)throw;return null;}
                }
                void ApiControl(string name,bool passed,Exception error=null)=>apiControls.Add(new Dictionary<string,object>{{"name",name},{"passed",passed},{"errorType",error?.GetType().FullName},{"error",error?.Message}});
                object parsedInternal=parseDds.Invoke(null,new object[]{json,unit});
                check(((IEnumerable)Get(parsedInternal,"Pages")).Cast<object>().Count()==2,"metadata/internal_DDS_manifest_real_pages");
                object parsed=Attempt(()=>parse.Invoke(null,new object[]{json,unit}),out Exception parseError);
                string PageKey(object page)=>string.Join("|",new[]{"Name","Mask","Sha256","MaskSha256","Width","Height"}.Select(name=>Convert.ToString(Get(page,name),System.Globalization.CultureInfo.InvariantCulture)));
                ApiControl("public-DDS-Parse",parsed!=null&&((IEnumerable)Get(parsed,"Pages")).Cast<object>().Select(PageKey).SequenceEqual(((IEnumerable)Get(parsedInternal,"Pages")).Cast<object>().Select(PageKey)),parseError);
                object colourSize=Attempt(()=>size.Invoke(null,new object[]{colourBytes,"page0.dds"}),out Exception sizeError);
                ApiControl("public-DDS-size",colourSize is ValueTuple<int,int> cs&&cs==(16,16),sizeError);
                object verifiedDds=Attempt(()=>verified.Invoke(null,new[]{(object)atlas,unit}),out Exception verifiedError);
                ApiControl("public-DDS-ReadVerified",verifiedDds!=null&&((IEnumerable)Get(verifiedDds,"Frames")).Cast<object>().Count()==3,verifiedError);
                // A valid structural PNG bank proves explicit format refusal without any PNG decoder.
                string pngRoot=Path.Combine(Path.GetDirectoryName(atlas),"public-png-refusal");Directory.CreateDirectory(pngRoot);
                byte[] png=new byte[24];png[0]=137;png[1]=80;png[2]=78;png[3]=71;png[12]=73;png[13]=72;png[14]=68;png[15]=82;png[19]=16;png[23]=16;
                var pngManifest=System.Text.Json.Nodes.JsonNode.Parse(json).AsObject();
                foreach(var page in pngManifest["pages"].AsArray())
                {
                    string colour=page["name"].GetValue<string>().Replace(".dds",".png"),mask=page["mask"].GetValue<string>().Replace(".dds",".png");
                    File.WriteAllBytes(Path.Combine(pngRoot,colour),png);File.WriteAllBytes(Path.Combine(pngRoot,mask),png);
                    page["name"]=colour;page["mask"]=mask;page["sha256"]=Hash(Path.Combine(pngRoot,colour));page["maskSha256"]=Hash(Path.Combine(pngRoot,mask));
                }
                File.WriteAllBytes(Path.Combine(pngRoot,"frames.tsv"),frameBytes);File.WriteAllText(Path.Combine(pngRoot,"manifest.json"),pngManifest.ToJsonString());
                ApiControl("public-PNG-Parse-refused",Rejects(()=>parse.Invoke(null,new object[]{pngManifest.ToJsonString(),unit}),typeof(InvalidDataException)));
                ApiControl("public-PNG-ReadVerified-refused",Rejects(()=>verified.Invoke(null,new[]{(object)pngRoot,unit}),typeof(InvalidDataException)));
                File.WriteAllText(Path.Combine(Path.GetDirectoryName(Path.GetDirectoryName(atlas)),"public-api-controls.json"),JsonSerializer.Serialize(apiControls,new JsonSerializerOptions{WriteIndented=true})+"\n");
                check(apiControls.All(row=>(bool)row["passed"]),"metadata/public_DDS_API_preserves_installed_format_contract");
                var beforeApi=UnityEngine.FixtureUnity.Snapshot();
                check(size.Invoke(null,new object[]{maskBytes,"page0_m.dds"}) is ValueTuple<int,int> ms&&ms==(16,16),"metadata/public_DDS_size_accepts_native_mask");
                check(Rejects(()=>size.Invoke(null,new object[]{png,"not-dds.png"}),typeof(InvalidDataException)),"metadata/public_DDS_size_rejects_PNG");
                foreach(var data in new[]{colourBytes,maskBytes})
                {
                    check(Rejects(()=>size.Invoke(null,new object[]{data[..^1],"truncated.dds"}),typeof(InvalidDataException)),"metadata/public_DDS_size_rejects_truncated_payload_"+data.Length);
                    byte[] malformed=(byte[])data.Clone();malformed[0]=0;
                    check(Rejects(()=>size.Invoke(null,new object[]{malformed,"bad-header.dds"}),typeof(InvalidDataException)),"metadata/public_DDS_size_rejects_bad_header_"+data.Length);
                }
                string extra=Path.Combine(atlas,"page2.dds");
                try {File.WriteAllBytes(extra,colourBytes);check(Rejects(()=>verified.Invoke(null,new[]{(object)atlas,unit}),typeof(InvalidDataException)),"metadata/public_DDS_ReadVerified_rejects_unlisted_DDS_page");}
                finally {File.Delete(extra);}
                foreach(var pair in new[]{("page0.dds",colourBytes),("page0_m.dds",maskBytes)})
                {
                    string path=Path.Combine(atlas,pair.Item1);byte[] changed=(byte[])pair.Item2.Clone();changed[^1]^=1;
                    try {File.WriteAllBytes(path,changed);check(Rejects(()=>verified.Invoke(null,new[]{(object)atlas,unit}),typeof(InvalidDataException)),"metadata/public_DDS_ReadVerified_rejects_changed_payload_"+pair.Item1);}
                    finally {File.WriteAllBytes(path,pair.Item2);}
                }
                try
                {
                    var wrong=System.Text.Json.Nodes.JsonNode.Parse(json).AsObject();wrong["pages"].AsArray()[0]["width"]=32;File.WriteAllText(manifestPath,wrong.ToJsonString());
                    check(Rejects(()=>verified.Invoke(null,new[]{(object)atlas,unit}),typeof(InvalidDataException)),"metadata/public_DDS_ReadVerified_rejects_metadata_dimensions");
                }
                finally {File.WriteAllText(manifestPath,json);}
                try
                {
                    File.AppendAllText(framePath,"bad-row\n");
                    check(Rejects(()=>verified.Invoke(null,new[]{(object)atlas,unit}),typeof(InvalidDataException)),"metadata/public_DDS_ReadVerified_rejects_changed_frames_hash");
                    var wrong=System.Text.Json.Nodes.JsonNode.Parse(json).AsObject();wrong["framesSha256"]=Hash(framePath);File.WriteAllText(manifestPath,wrong.ToJsonString());
                    check(Rejects(()=>verified.Invoke(null,new[]{(object)atlas,unit}),typeof(FormatException)),"metadata/public_DDS_ReadVerified_rejects_hashed_malformed_FrameTable");
                }
                finally {File.WriteAllBytes(framePath,frameBytes);File.WriteAllText(manifestPath,json);}
                check(UnityEngine.FixtureUnity.Snapshot()==beforeApi,"metadata/public_DDS_API_uses_no_Unity_art_allocations");
                Type table=assembly.GetType(provider+".FrameTable",true);
                object frames=table.GetMethod("Parse",Members).Invoke(null,new object[]{File.ReadAllText(framePath),new List<(int Width,int Height)>{(16,16),(16,16)},4});
                check(((IEnumerable)frames).Cast<object>().Count()==3,"metadata/actual_source_FrameTable_preserves_all_three_frames");
                MethodInfo readPage=assembly.GetType("ByzantineStartupArt.DemandLoader",true).GetMethod("ReadPage",Members);
                string maskPath=Path.Combine(atlas,"page0_m.dds");object[] args={maskPath,"page0_m.dds",Hash(maskPath),0,0,0L};readPage.Invoke(null,args);
                check((int)args[3]==16&&(int)args[4]==16&&(long)args[5]==new FileInfo(maskPath).Length,"metadata/actual_DDS_ReadPage_validates_full_pair_identity");
                try {File.WriteAllBytes(maskPath,maskBytes[..^1]);check(Rejects(()=>readPage.Invoke(null,args),typeof(InvalidDataException)),"metadata/actual_DDS_ReadPage_rejects_corrupt_pair");}
                finally {File.WriteAllBytes(maskPath,maskBytes);}
            }
            else
            {
            Type manifest=assembly.GetType(provider+".AtlasManifest",true);
            MethodInfo verified=manifest.GetMethod("ReadVerified",Members);
            if(currentDds)
            {
                // Installed DDS exposes the public contract but predates the private source alias.
                MethodInfo parse=manifest.GetMethod("Parse",Members),size=manifest.GetMethod("PngSize",Members);
                object parsed=parse.Invoke(null,new object[]{File.ReadAllText(Path.Combine(atlas,"manifest.json")),unit});
                check(((IEnumerable)Get(parsed,"Pages")).Cast<object>().Count()==2,"metadata/current_public_DDS_Parse_preserves_both_pages");
                foreach(string name in new[]{"page0.dds","page0_m.dds"})
                    check(size.Invoke(null,new object[]{File.ReadAllBytes(Path.Combine(atlas,name)),name}) is ValueTuple<int,int> dimensions&&dimensions==(16,16),"metadata/current_public_DDS_size_preserves_"+name);
                byte[] png=new byte[24];png[0]=137;png[1]=80;png[2]=78;png[3]=71;png[12]=73;png[13]=72;png[14]=68;png[15]=82;png[19]=16;png[23]=16;
                check(Rejects(()=>size.Invoke(null,new object[]{png,"not-dds.png"}),typeof(InvalidDataException)),"metadata/current_public_DDS_size_refuses_PNG");
            }
            object result=verified.Invoke(null,new[]{(object)atlas,unit});
            byte[][] colours=((IEnumerable)Get(result,"Colours")).Cast<byte[]>().ToArray();
            byte[][] masks=((IEnumerable)Get(result,"Masks")).Cast<byte[]>().ToArray();
            check(colours.Length==2&&masks.Length==2&&HashBytes(colours[0])==Hash(Path.Combine(atlas,"page0.dds"))&&
                HashBytes(masks[0])==Hash(Path.Combine(atlas,"page0_m.dds")),"metadata/actual_AtlasManifest_ReadVerified_preserves_full_DDS_hash_identity");
            check(((IEnumerable)Get(result,"Frames")).Cast<object>().Count()==3,"metadata/actual_verified_frame_parser_preserves_source_table");
            byte[] original=File.ReadAllBytes(Path.Combine(atlas,"page0_m.dds"));
            File.WriteAllBytes(Path.Combine(atlas,"page0_m.dds"),original[..^1]);
            check(Rejects(()=>verified.Invoke(null,new[]{(object)atlas,unit}),typeof(InvalidDataException)),"metadata/ReadVerified_rejects_corrupt_pair_hash");
            File.WriteAllBytes(Path.Combine(atlas,"page0_m.dds"),original);
            }
        }
        else
        {
            string folder=Path.Combine(Path.GetDirectoryName(atlas),"preflight");Directory.CreateDirectory(folder);
            File.WriteAllBytes(Path.Combine(folder,"page0.dds"),Dds(16,16,7,false));
            File.WriteAllBytes(Path.Combine(folder,"page0_m.dds"),Dds(16,16,8,true));
            string table="slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n"+
                string.Concat(Enumerable.Range(0,128).Select(slot=>$"{slot}\t0\t0\t2\t3\t4\t5\t0.25\t0.75\t24\n"));
            File.WriteAllText(Path.Combine(folder,"frames.tsv"),table,new UTF8Encoding(false));
            Type owner=assembly.GetType(provider+".HopliteAppearanceArt",true),carrier=assembly.GetType(provider+".CarrierFile",true);
            object file=Activator.CreateInstance(carrier,new object[]{"body_pikeman_run","GM_FIXTURE",1,127});
            MethodInfo preflight=owner.GetMethod("Preflight",Members);
            preflight.Invoke(null,new[]{(object)folder,file});
            check(true,"metadata/actual_Preflight_accepts_DDS_only_complete_run_track");
            File.WriteAllText(Path.Combine(folder,"frames.tsv"),table[..table.LastIndexOf("127\t",StringComparison.Ordinal)]);
            check(Rejects(()=>preflight.Invoke(null,new[]{(object)folder,file}),typeof(InvalidDataException)),"metadata/actual_Preflight_rejects_incomplete_track");
            File.WriteAllText(Path.Combine(folder,"frames.tsv"),table);
            byte[] mask=File.ReadAllBytes(Path.Combine(folder,"page0_m.dds"));mask[112]=1;File.WriteAllBytes(Path.Combine(folder,"page0_m.dds"),mask);
            check(Rejects(()=>preflight.Invoke(null,new[]{(object)folder,file}),typeof(InvalidDataException)),"metadata/actual_Preflight_rejects_invalid_DDS_header");
            File.WriteAllBytes(Path.Combine(folder,"page0_m.dds"),Dds(16,16,8,true));
            File.Move(Path.Combine(folder,"page0_m.dds"),Path.Combine(folder,"missing.dds"),true);
            check(Rejects(()=>preflight.Invoke(null,new[]{(object)folder,file}),typeof(FileNotFoundException)),"metadata/actual_Preflight_rejects_missing_pair");
            File.Move(Path.Combine(folder,"missing.dds"),Path.Combine(folder,"page0_m.dds"),true);
            string inventory=Path.Combine(Path.GetDirectoryName(atlas),"inventory"),variants=Path.Combine(inventory,"variants","fixture");
            WriteAtlas(variants);
            File.WriteAllBytes(Path.Combine(variants,"reference.png"),new byte[]{137,80,78,71,1,2,3,4});
            string inventoryPath=Path.Combine(inventory,"assets.sha256");
            string originalInventory=string.Concat(Directory.GetFiles(variants).OrderBy(p=>p,StringComparer.Ordinal)
                .Select(p=>Hash(p)+"\t"+Path.GetRelativePath(inventory,p)+"\n"));
            File.WriteAllText(inventoryPath,originalInventory);
            Dictionary<string,long> AppearanceDdsCounts()
            {
                object value=assembly.GetType("ByzantineTroopDds.DdsTexture",true).GetMethod("GetStatistics",Members).Invoke(null,null);
                return new[]{"FileReads","FileBytes","HashAttempts","UploadAttempts"}.ToDictionary(name=>name,name=>(long)value.GetType().GetField(name,Members).GetValue(value));
            }
            MethodInfo hashes=owner.GetMethod("VerifyHashes",Members);
            var beforeInventory=AppearanceDdsCounts();hashes.Invoke(null,new object[]{inventory});
            check(AppearanceDdsCounts().All(pair=>pair.Value==beforeInventory[pair.Key]),currentDds?"metadata/current_inventory_keeps_DdsTexture_counters_unchanged":"perf01/appearance_inventory_never_calls_full_ReadVerified");
            check(true,currentDds?"metadata/current_inventory_accepts_complete_hash_listing":"perf01/appearance_actual_inventory_accepts_frozen_DDS_metadata_and_fully_verified_nonDDS");
            foreach(string name in new[]{"frames.tsv","manifest.json","reference.png"})
            {
                string path=Path.Combine(variants,name);byte[] original=File.ReadAllBytes(path);
                try
                {
                    File.WriteAllBytes(path,original.Concat(new byte[]{1}).ToArray());
                    check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"perf01/appearance_nonDDS_still_full_hash_"+name);
                }
                finally{File.WriteAllBytes(path,original);}
            }
            string colourPath=Path.Combine(variants,"page0.dds");byte[] colour=File.ReadAllBytes(colourPath);
            foreach(string fault in new[]{"header","length","dimensions"})
            {
                byte[] changed=(byte[])colour.Clone();
                if(fault=="header")changed[0]^=1;
                else if(fault=="length")Array.Resize(ref changed,changed.Length-1);
                else changed=Dds(32,16,1,false);
                try
                {
                    File.WriteAllBytes(colourPath,changed);
                    check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"perf01/appearance_metadata_rejects_"+fault);
                }
                finally{File.WriteAllBytes(colourPath,colour);}
            }
            string missing=Path.Combine(variants,"page1_m.dds");byte[] inventoryMask=File.ReadAllBytes(missing);
            try
            {
                File.Delete(missing);
                check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(FileNotFoundException)),"perf01/appearance_missing_inventory_DDS_is_not_silently_deferred");
            }
            finally{File.WriteAllBytes(missing,inventoryMask);}
            byte[] payload=(byte[])colour.Clone();payload[^1]^=1;
            try
            {
                File.WriteAllBytes(colourPath,payload);
                if(currentDds)
                    check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"metadata/current_inventory_full_hash_refuses_changed_DDS_payload_immediately");
                else
                {
                    hashes.Invoke(null,new object[]{inventory});
                    check(true,"perf01/appearance_same_length_payload_validation_is_deferred_until_first_use");
                }
                File.WriteAllText(inventoryPath,originalInventory.Replace(HashBytes(colour),HashBytes(payload),StringComparison.OrdinalIgnoreCase));
                if(currentDds)
                {
                    hashes.Invoke(null,new object[]{inventory});
                    check(true,"metadata/current_inventory_accepts_explicit_matching_updated_full_hash");
                }
                else check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"perf01/appearance_editable_inventory_cannot_relearn_changed_DDS_payload");
                File.WriteAllText(inventoryPath,originalInventory);

            }
            finally{File.WriteAllBytes(colourPath,colour);File.WriteAllText(inventoryPath,originalInventory);}
            string unknown=Path.Combine(variants,"page99.dds");
            try
            {
                File.WriteAllBytes(unknown,Dds(16,16,9,false));
                File.WriteAllText(inventoryPath,originalInventory+Hash(unknown)+"\t"+Path.GetRelativePath(inventory,unknown)+"\n");
                if(currentDds)
                {
                    hashes.Invoke(null,new object[]{inventory});
                    check(true,"metadata/current_inventory_accepts_explicit_matching_new_full_hash_entry");
                }
                else check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"perf01/appearance_unknown_DDS_identity_is_never_learned");
            }
            finally{File.Delete(unknown);File.WriteAllText(inventoryPath,originalInventory);}
            string extra=Path.Combine(variants,"unrecorded.txt");
            try
            {
                File.WriteAllText(extra,"unrecorded");
                check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"perf01/appearance_unrecorded_variant_file_sweep_is_preserved");
            }
            finally{File.Delete(extra);}
            try
            {
                File.WriteAllText(inventoryPath,originalInventory+originalInventory.Split('\n')[0]+"\n");
                check(Rejects(()=>hashes.Invoke(null,new object[]{inventory}),typeof(InvalidDataException)),"perf01/appearance_duplicate_inventory_entry_is_preserved");
            }
            finally{File.WriteAllText(inventoryPath,originalInventory);}

        }
        check(UnityEngine.FixtureUnity.Snapshot()==new FixtureSnapshot(0,0,0,0,0,0),"metadata/preflight_verified_helpers_do_not_allocate_Unity_art");
    }
    private static void AuditAppearanceFirstUse(Assembly assembly,string output,Action<bool,string> check)
    {
        // Run after the existing cumulative metadata counter assertions; never reset provider counters.
        const string provider="ByzantinePreview";
        string inventory=Path.Combine(output,"units","inventory"),variants=Path.Combine(inventory,"variants","fixture");
        string inventoryPath=Path.Combine(inventory,"assets.sha256"),originalInventory=File.ReadAllText(inventoryPath);
        Type loader=assembly.GetType(provider+".PreviewArtLoader",true),deferred=assembly.GetType("ByzantineStartupArt.DeferredArt",true),frame=assembly.GetType(provider+".FrameArt",true);
        MethodInfo hashes=assembly.GetType(provider+".HopliteAppearanceArt",true).GetMethod("VerifyHashes",Members);
        Dictionary<string,long> Counts()
        {
            object value=assembly.GetType("ByzantineTroopDds.DdsTexture",true).GetMethod("GetStatistics",Members).Invoke(null,null);
            return new[]{"FileReads","FileBytes","HashAttempts","UploadAttempts"}.ToDictionary(name=>name,name=>(long)value.GetType().GetField(name,Members).GetValue(value));
        }
        foreach(bool mask in new[]{false,true})
        {
            WriteAtlas(variants);
            string path=Path.Combine(variants,mask?"page0_m.dds":"page0.dds");byte[] original=File.ReadAllBytes(path),changed=(byte[])original.Clone();changed[^1]^=1;
            object art=null;
            try
            {
                File.WriteAllBytes(path,changed);hashes.Invoke(null,new object[]{inventory});
                UnityEngine.FixtureUnity.Reset();art=Load(assembly,loader,variants,provider);
                object first=((Array)Get(art,"Normal")).GetValue(0);var before=Counts();
                check(Rejects(()=>Get(first,"Sprite"),typeof(InvalidDataException)),"perf01/appearance_real_first_frame_ReadVerified_refuses_changed_payload_mask_"+mask);
                var after=Counts();long bytes=original.Length+(mask?new FileInfo(Path.Combine(variants,"page0.dds")).Length:0);
                check(after["FileReads"]-before["FileReads"]==(mask?2:1)&&after["FileBytes"]-before["FileBytes"]==bytes&&
                    after["HashAttempts"]-before["HashAttempts"]==(mask?2:1)&&after["UploadAttempts"]-before["UploadAttempts"]==(mask?1:0),
                    "perf01/appearance_first_failure_full_read_hash_counts_mask_"+mask);
                var unity=UnityEngine.FixtureUnity.Snapshot();
                check(unity.Sprites==0&&unity.Materials==0&&unity.Live==0&&unity.Textures==(mask?1:0)&&unity.Destroys==(mask?1:0),
                    "perf01/appearance_hash_refusal_precedes_publication_and_rolls_back_mask_"+mask);
            }
            finally
            {
                if(art!=null)Release(assembly,art,deferred,frame,provider);
                File.WriteAllBytes(path,original);File.WriteAllText(inventoryPath,originalInventory);
            }
        }
    }

    private static string HashBytes(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes));

    internal sealed class FixtureContext : AssemblyLoadContext
    {
        private readonly Dictionary<string, string> paths;
        private readonly Dictionary<string,string> platformPaths;
        private readonly SortedDictionary<string,object> substitutions=new(StringComparer.Ordinal);
        internal string[] PlatformAssemblyNames=>platformPaths.Keys.OrderBy(name=>name,StringComparer.Ordinal).ToArray();
        internal object[] PlatformSubstitutions=>substitutions.Values.ToArray();
        internal bool CapturedPlatformAssembliesLoaded=>Assemblies.Any(assembly=>platformPaths.ContainsKey(assembly.GetName().Name));
        internal FixtureContext(string root) : base(isCollectible: true)
        {
            paths=Directory.EnumerateFiles(root,"*.dll",SearchOption.AllDirectories)
                .GroupBy(p=>Path.GetFileNameWithoutExtension(p),StringComparer.OrdinalIgnoreCase).ToDictionary(g=>g.Key,g=>g.First(),StringComparer.OrdinalIgnoreCase);
            string directory=Path.GetDirectoryName(typeof(object).Assembly.Location);
            string trusted=(string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES")??throw new InvalidOperationException("Host platform inventory unavailable.");
            platformPaths=trusted.Split(Path.PathSeparator).Where(path=>string.Equals(Path.GetDirectoryName(path),directory,StringComparison.OrdinalIgnoreCase))
                .Select(Path.GetFullPath).Distinct(StringComparer.OrdinalIgnoreCase).ToDictionary(path=>Path.GetFileNameWithoutExtension(path),path=>path,StringComparer.OrdinalIgnoreCase);
            foreach(string required in new[]{"mscorlib","System","System.Core","System.Security","netstandard","System.Private.CoreLib"})
                if(!platformPaths.ContainsKey(required))throw new InvalidOperationException("Missing host platform assembly "+required);
        }
        protected override Assembly Load(AssemblyName name)
        {
            if (name.Name == typeof(FixtureHost).Assembly.GetName().Name) return typeof(FixtureHost).Assembly;
            if (name.Name.StartsWith("UnityEngine", StringComparison.Ordinal)) throw new InvalidOperationException("Undeclared Unity fixture dependency: " + name.Name);
            if(platformPaths.TryGetValue(name.Name,out string platformPath))
            {
                Assembly host=Default.LoadFromAssemblyName(new AssemblyName(name.Name));
                if(!string.Equals(Path.GetFullPath(host.Location),platformPath,StringComparison.OrdinalIgnoreCase))throw new InvalidOperationException("Framework resolution escaped host platform inventory.");
                substitutions[name.FullName]=new{requested=name.FullName,selected=host.FullName,capturedBypassed=paths.ContainsKey(name.Name)};
                return host;
            }
            if(name.Name=="SHCDESE"||name.Name=="Assembly-CSharp")throw new InvalidOperationException("Undeclared game or Script Extender executable dependency: "+name.Name);
            if(name.Name.StartsWith("BepInEx",StringComparison.Ordinal))throw new InvalidOperationException("Undeclared captured BepInEx executable dependency: "+name.Name);
            if (paths.TryGetValue(name.Name, out string path)) return LoadFromAssemblyPath(Path.GetFullPath(path));
            return null;
        }
    }
}

internal sealed record FixtureSnapshot(int Textures, int Materials, int Sprites, int Decodes, int Destroys, int Live);

namespace UnityEngine
{
    public class Component:Object { }
    public class Behaviour:Component { }
    public class MonoBehaviour:Behaviour { }
    public enum TextureFormat { RGBA32 = 4, DXT1=10,DXT5=12,BC7=25 }
    public enum FilterMode { Point = 0, Bilinear = 1 }
    public enum TextureWrapMode { Repeat = 0, Clamp = 1 }
    public enum SpriteMeshType { FullRect = 0, Tight = 1 }
    [Flags] public enum HideFlags { None = 0, HideAndDontSave = 61 }
    public readonly record struct Rect(float x, float y, float width, float height);
    public readonly record struct Vector2
    {
        public readonly float x,y;
        public Vector2(float a,float b) { x=a;y=b; }
        public static Vector2 zero=>new(0,0);
        public static Vector2 operator -(Vector2 a,Vector2 b)=>new(a.x-b.x,a.y-b.y);
    }
    public readonly record struct Vector4(float x,float y,float z,float w);
    public struct Color { public float r,g,b,a; public Color(float red,float green,float blue,float alpha=1) {r=red;g=green;b=blue;a=alpha;} }
    public static class Time { public static float realtimeSinceStartup=>++tick;private static float tick; }
    public static class SystemInfo { public static int maxTextureSize { get; set; } = 4096; public static bool SupportsTextureFormat(TextureFormat format)=>true; }
    public class Object
    {
        public string name { get; set; }
        private HideFlags storedHideFlags;
        public HideFlags hideFlags
        {
            get=>storedHideFlags;
            set
            {
                int ordinal=++FixtureUnity.KeepOrdinal;
                if(FixtureUnity.FailKeepOrdinal==ordinal)throw new InvalidOperationException("injected Keep failure");
                storedHideFlags=value;
            }
        }
        public bool Destroyed { get; private set; }
        public bool Persistent { get; private set; }
        public static void DontDestroyOnLoad(Object value) { if (!ReferenceEquals(value, null)) value.Persistent = true; }
        public static void Destroy(Object value)
        {
            if (ReferenceEquals(value, null)) return;
            if (value.Destroyed) { FixtureUnity.DuplicateDestroyRequests++;return; }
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
        public int mipmapCount { get; internal set; }=1;
        public bool isReadable=>false;
    }
    public sealed class Texture2D : Texture
    {
        public TextureFormat Format { get; }
        public bool MipChain { get; }
        public TextureFormat format=>Format;
        public int InitialWidth { get; }
        public int InitialHeight { get; }
        public Texture2D(int width, int height, TextureFormat format, bool mipChain)
        { this.width = InitialWidth = width; this.height = InitialHeight = height; Format = format; MipChain = mipChain;mipmapCount=mipChain?2:1; FixtureUnity.Objects.Add(this); }
    }
    public sealed class Shader : Object { public static Shader Find(string name) => new() { name = name }; }
    public sealed class Material : Object
    {
        private readonly Dictionary<string, Texture> textures = new();
        private readonly Dictionary<string, float> floats = new();
        public Shader shader { get; }
        public Material(Shader shader) { this.shader = shader; FixtureUnity.Objects.Add(this); }
        public Material(Material original)
        { shader=original.shader;foreach(var pair in original.textures)textures.Add(pair.Key,pair.Value);foreach(var pair in original.floats)floats.Add(pair.Key,pair.Value);FixtureUnity.Objects.Add(this); }
        public void SetTexture(string name, Texture texture) => textures[name] = texture;
        public Texture GetTexture(string name) => textures.TryGetValue(name, out var value) ? value : null;
        public void SetFloat(string name, float value)
        {
            int ordinal=FixtureUnity.MaterialSetOrdinal++;
            if(FixtureUnity.FailMaterialLevel>=0&&(this.name==null?ordinal%7==FixtureUnity.FailMaterialLevel:this.name.EndsWith("_chop"+FixtureUnity.FailMaterialLevel,StringComparison.Ordinal)))throw new InvalidOperationException("injected material failure");
            floats[name]=value;
        }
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
        public Rect rect=>Rect;
        public Vector2 pivot=>new(Pivot.x*Rect.width,Pivot.y*Rect.height);
        public float pixelsPerUnit=>PixelsPerUnit;
        public Vector4 border=>new(0,0,0,0);
        public static Sprite Create(Texture2D texture,Rect rect,Vector2 pivot,float ppu,uint extrude,SpriteMeshType mesh,Vector4 border)
        { return Create(texture,rect,pivot,ppu,extrude,mesh); }
        public static Sprite Create(Texture2D texture, Rect rect, Vector2 pivot, float pixelsPerUnit, uint extrude, SpriteMeshType meshType)
        {
            if(FixtureUnity.FailSprite)throw new InvalidOperationException("injected sprite failure");
            var sprite = new Sprite { texture = texture, Rect = rect, Pivot = pivot, PixelsPerUnit = pixelsPerUnit, Extrude = extrude, MeshType = meshType };
            FixtureUnity.Objects.Add(sprite); return sprite;
        }
    }
    public class Renderer : Object { public Material sharedMaterial {get;set;} }
    public sealed class SpriteRenderer : Renderer { public Sprite sprite {get;set;}public Color color {get;set;} }
    public static class ImageConversion
    {
        public static bool LoadImage(this Texture2D texture, byte[] bytes, bool markNonReadable)
        {
            if(!FixtureUnity.AllowPngDecode)throw new InvalidOperationException("PNG decoding is forbidden by the DDS-only fixture boundary.");
            if(bytes.Length<24||bytes[0]!=137)throw new InvalidDataException("Expected structural PNG fixture boundary.");
            texture.width=bytes[16]<<24|bytes[17]<<16|bytes[18]<<8|bytes[19];
            texture.height=bytes[20]<<24|bytes[21]<<16|bytes[22]<<8|bytes[23];return true;
        }
    }
    internal static class FixtureUnity
    {
        internal static readonly List<Object> Objects = new();
        internal static readonly List<FixtureHeraldryCapture> Captures = new();
        internal static int Decodes, Destroys, FailDecodeOrdinal,FailMaterialLevel=-1,FailCaptureOrdinal,DuplicateDestroyRequests,MaterialSetOrdinal,KeepOrdinal,FailKeepOrdinal;
        internal static bool FailSprite,AllowPngDecode;
        internal static void Reset() { Objects.Clear(); Captures.Clear(); Decodes = 0; Destroys = 0; FailDecodeOrdinal = 0;FailMaterialLevel=-1;FailSprite=false;FailCaptureOrdinal=0;MaterialSetOrdinal=0;KeepOrdinal=FailKeepOrdinal=0;AllowPngDecode=false; SystemInfo.maxTextureSize = 4096; ByzantineTeamHeraldry.StandingPreview.SetContext(null); }
        internal static FixtureSnapshot Snapshot() => new(Objects.OfType<Texture2D>().Count(), Objects.OfType<Material>().Count(), Objects.OfType<Sprite>().Count(), Decodes, Destroys, Objects.Count(o => !o.Destroyed));
    }
}

namespace ByzantineTeamHeraldry
{
    public static class StandingPreview { public static string Context { get; private set; } public static void SetContext(string folder) => Context = folder; }
    public static class SpriteArtwork
    {
        public static void Prune() { }
        public static UnityEngine.Texture2D CaptureBytes(UnityEngine.Texture2D texture, byte[] png)
        {
            UnityEngine.FixtureUnity.Captures.Add(new FixtureHeraldryCapture(texture.name, StandingPreview.Context, Convert.ToHexString(SHA256.HashData(png))));
            if(UnityEngine.FixtureUnity.FailCaptureOrdinal==UnityEngine.FixtureUnity.Captures.Count)throw new InvalidOperationException("injected capture failure");
            return texture;
        }
        public static UnityEngine.Texture2D CaptureFile(UnityEngine.Texture2D texture, string path) => CaptureBytes(texture, File.ReadAllBytes(path));
    }
}

internal sealed record FixtureHeraldryCapture(string TextureName, string Context, string Sha256);

namespace SHCDESE.Extensions
{
    // Declared boundary: this records exact compressed bytes and models SE's return
    // contract. It does not load SE, Pfim, Unity native code or game entry points.
    public static class TextureExtensions
    {
        public static UnityEngine.Texture2D LoadDds(byte[] bytes)
        {
            UnityEngine.FixtureUnity.Decodes++;
            FixtureArtClock.AdvanceUpload();
            if(UnityEngine.FixtureUnity.FailDecodeOrdinal==UnityEngine.FixtureUnity.Decodes)return null;
            uint code=BitConverter.ToUInt32(bytes,84);
            UnityEngine.TextureFormat format=code==0x31545844?UnityEngine.TextureFormat.DXT1:code==0x35545844?UnityEngine.TextureFormat.DXT5:
                BitConverter.ToUInt32(bytes,128)==98?UnityEngine.TextureFormat.BC7:BitConverter.ToUInt32(bytes,128)==71?UnityEngine.TextureFormat.DXT1:UnityEngine.TextureFormat.DXT5;
            return new UnityEngine.Texture2D((int)BitConverter.ToUInt32(bytes,16),(int)BitConverter.ToUInt32(bytes,12),format,false);
        }
    }
}
