using System.Collections;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using UnityEngine;

// Actual input constructors, parsers, hash checks, factories, cache and registry
// methods execute. Unity/SE boundaries are declared in EntryHost, never native.
internal static class AncillaryAudit
{
    private const BindingFlags Members=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
    internal static void Run(Assembly assembly,string provider,string output,Action<bool,string> check,bool materialGapRed=false,bool owningSource=false,bool owningOriginal=false)
    {
        if(provider=="ByzantineBorderRiderActions")Border(assembly,output,check,materialGapRed,owningSource,owningOriginal);
        else if(provider=="ByzantineIconBearerController")Icon(assembly,output,check);
        else Heraldry(assembly,output,check);
    }
    private static string Hash(string path)=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
    private static string Digest(byte[] bytes)=>Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
    private static object Field(object instance,string name)=>instance.GetType().GetField(name,Members).GetValue(instance);
    private static void Set(object instance,string name,object value)=>instance.GetType().GetField(name,Members).SetValue(instance,value);
    private static Exception Error(Action action)
    {
        try { action();return null; } catch(Exception error) { while(error is TargetInvocationException&&error.InnerException!=null)error=error.InnerException;return error; }
    }
    private static string Table(int count)=>"slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n"+
        string.Concat(Enumerable.Range(0,count).Select(slot=>$"{slot}\t0\t0\t2\t3\t4\t5\t0.25\t0.75\t64\n"));

    private static void Border(Assembly assembly,string output,Action<bool,string> check,bool materialGapRed,bool owningSource=false,bool owningOriginal=false)
    {
        string root=Path.Combine(output,"border-art");Directory.CreateDirectory(root);
        string[] actions=Enumerable.Range(0,29).Select(index=>index==0?"idle":"fixture"+index).ToArray();
        File.WriteAllText(Path.Combine(root,"catalog.tsv"),string.Concat(actions.Select(name=>name+"\t2\t0.2\n")));
        File.WriteAllText(Path.Combine(root,"anchors.tsv"),"");
        foreach(string action in actions)
            foreach(string layer in new[]{"lower","upper"})
            {
                string folder=Path.Combine(root,action,layer);Directory.CreateDirectory(folder);
                string extension=materialGapRed||owningOriginal?".png":".dds";
                File.WriteAllBytes(Path.Combine(folder,"page0"+extension),materialGapRed||owningOriginal?PngHeader():FixtureHost.Dds(16,16,7,false));
                File.WriteAllBytes(Path.Combine(folder,"page0_m"+extension),materialGapRed||owningOriginal?PngHeader():FixtureHost.Dds(16,16,8,true));
                File.WriteAllText(Path.Combine(folder,"frames.tsv"),Table(16),new UTF8Encoding(false));
            }
        void Inventory()=>File.WriteAllLines(Path.Combine(root,"sha256.tsv"),Directory.EnumerateFiles(root,"*",SearchOption.AllDirectories)
            .Where(path=>Path.GetFileName(path)!="sha256.tsv").Select(path=>Hash(path)+"\t"+Path.GetRelativePath(root,path)));
        Inventory();Type owner=assembly.GetType("ByzantineBorderRiderActions.ArtBank",true);
        object New()=>owner.GetConstructor(Members,null,new[]{typeof(string)},null).Invoke(new object[]{root});
        object Load(object bank,string action)=>owner.GetMethod("Get",Members).Invoke(bank,new object[]{action});
        FixtureUnity.Reset();FixtureUnity.AllowPngDecode=materialGapRed;object bank=New();
        check(FixtureUnity.Snapshot()==new FixtureSnapshot(0,0,0,0,0,0),"border/actual_ctor_verifies_complete_29_action_metadata_without_art_allocations");
        if(owningSource)
        {
            IDictionary declared=(IDictionary)Field(bank,"tracks");
            check(declared.Count==29&&declared.Values.Cast<object>().All(track=>(int)Field(track,"Phases")==2&&((Array)Field(track,"Rows")).Cast<object>().All(layer=>((ICollection)layer).Count==16)),"border/installed3f_29_base_actions_two_phases_16_rows_each_no_future_variants");
        }
        if(materialGapRed)
        {
            FixtureUnity.FailMaterialLevel=3;
            check(Error(()=>Load(bank,"idle"))!=null&&FixtureUnity.Snapshot().Live==1,"border/baseline_actual_Get_material_failure_reproduces_unowned_material");
            throw new InvalidDataException("Expected baseline material ownership RED");
        }
        object loaded=Load(bank,"idle");
        check((long)Field(loaded,"Bytes")==1024,"border/actual_Loaded_Bytes_sum_compressed_colour_mask_payloads_per_layer");
        check(FixtureUnity.Snapshot()==new FixtureSnapshot(4,14,32,4,0,50),"border/actual_Get_uploads_requested_layers_and_materials_only");
        Sprite[][] sprites=(Sprite[][])Field(loaded,"Sprites");Material[][][] materials=(Material[][][])Field(loaded,"Materials");
        check(sprites[0][0].Rect==new Rect(2,3,4,5)&&sprites[0][0].Pivot==new Vector2(.25f,.75f)&&sprites[0][0].PixelsPerUnit==64&&
            sprites[0][0].texture.Format==TextureFormat.BC7,"border/actual_sprite_rect_pivot_ppu_colour_format_unchanged");
        check(materials.SelectMany(layer=>layer).All(page=>page.Length==7&&page.Select((material,index)=>
            material.GetFloat("_SpriteCutoff")==(index==0?0:(index+4f)/20f)&&material.GetTexture("_TeamMask") is Texture2D mask&&mask.Format==TextureFormat.DXT5).All(value=>value)),
            "border/actual_all_seven_mask_material_cutoffs");
        FixtureSnapshot before=FixtureUnity.Snapshot();
        check(ReferenceEquals(loaded,Load(bank,"idle"))&&before==FixtureUnity.Snapshot(),"border/actual_cache_hit_preserves_identity_without_upload");
        object other=Load(bank,"fixture1"),third=Load(bank,"fixture2");
        Set(loaded,"Bytes",500L*1024*1024);Set(other,"Bytes",500L*1024*1024);Set(third,"Bytes",10L*1024*1024);
        Set(loaded,"Used",1d);Set(other,"Used",2d);Set(third,"Used",3d);
        owner.GetMethod("Trim",Members).Invoke(bank,new object[]{new HashSet<string>{"idle"}});
        IDictionary cache=(IDictionary)Field(bank,"cache");
        check(cache.Contains("idle")&&!cache.Contains("fixture1")&&cache.Contains("fixture2"),"border/actual_768MiB_LRU_preserves_inUse_and_removes_oldest_unprotected_entry");
        owner.GetMethod("Dispose",Members).Invoke(bank,null);
        check(FixtureUnity.Snapshot().Live==0,"border/actual_Dispose_releases_all_cached_resources");
        FixtureUnity.Reset();bank=New();FixtureUnity.FailDecodeOrdinal=2;
        check(Error(()=>Load(bank,"idle")) is InvalidDataException&&FixtureUnity.Snapshot().Live==0,"border/failed_mask_upload_rolls_back_owned_colour");
        FixtureUnity.FailDecodeOrdinal=0;loaded=Load(bank,"idle");
        check(loaded!=null,"border/existing_Get_retry_after_transient_upload_failure_preserved");
        owner.GetMethod("Dispose",Members).Invoke(bank,null);
        FixtureUnity.Reset();bank=New();FixtureUnity.FailMaterialLevel=3;
        check(Error(()=>Load(bank,"idle"))!=null&&FixtureUnity.Snapshot().Live==0,"border/material_setup_failure_has_no_unowned_native_resource");
        FixtureUnity.FailMaterialLevel=-1;owner.GetMethod("Dispose",Members).Invoke(bank,null);
        string maskPath=Path.Combine(root,"idle","lower","page0_m.dds");byte[] maskData=File.ReadAllBytes(maskPath);
        maskData[112]=1;File.WriteAllBytes(maskPath,maskData);Inventory();
        check(Error(()=>New()) is InvalidDataException,"border/actual_metadata_rejects_invalid_DDS_header_with_matching_hash");
        File.WriteAllBytes(maskPath,FixtureHost.Dds(16,16,8,true));Inventory();File.AppendAllText(maskPath,"changed");
        check(Error(()=>New()) is InvalidDataException,"border/actual_manifest_hash_rejects_changed_payload");

        static byte[] PngHeader()
        {
            // Declared structural PNG decode boundary, only for the exact original
            // material-order regression; no PNG native pixels are executed/claimed.
            var bytes=new byte[24];byte[] signature={137,80,78,71,13,10,26,10};Array.Copy(signature,bytes,8);
            bytes[12]=73;bytes[13]=72;bytes[14]=68;bytes[15]=82;bytes[19]=16;bytes[23]=16;return bytes;
        }
    }

    private static void Icon(Assembly assembly,string output,Action<bool,string> check)
    {
        string root=Path.Combine(output,"icon-art");Directory.CreateDirectory(root);
        void Write()
        {
            File.WriteAllBytes(Path.Combine(root,"page0.dds"),FixtureHost.Dds(16,16,7,false));
            File.WriteAllBytes(Path.Combine(root,"page0_m.dds"),FixtureHost.Dds(16,16,8,true));
            File.WriteAllText(Path.Combine(root,"frames.tsv"),Table(1024),new UTF8Encoding(false));
            Manifest();
        }
        void Manifest()=>File.WriteAllText(Path.Combine(root,"manifest.json"),JsonSerializer.Serialize(new{unit="IconBearerAttacks",framesSha256=Hash(Path.Combine(root,"frames.tsv")),
            pages=new[]{new{name="page0.dds",mask="page0_m.dds",width=16,height=16,sha256=Hash(Path.Combine(root,"page0.dds")),maskSha256=Hash(Path.Combine(root,"page0_m.dds"))}}}));
        Write();Type owner=assembly.GetType("ByzantineIconBearer.AttackArt",true);
        object New()=>owner.GetConstructors(Members).Single().Invoke(new object[]{root,"IconBearerAttacks",1024});
        FixtureUnity.Reset();object art=New();
        check(FixtureUnity.Snapshot()==new FixtureSnapshot(2,7,1024,2,0,1033),"icon/actual_complete_constructor_has_two_DDS_uploads_seven_materials_1024_source_frames");
        object[] frameArgs={0,null,null};owner.GetMethod("FrameAt",Members).Invoke(art,frameArgs);
        Sprite sprite=(Sprite)frameArgs[1];Material[] chop=(Material[])frameArgs[2];
        check(sprite.Rect==new Rect(2,3,4,5)&&sprite.Pivot==new Vector2(.25f,.75f)&&sprite.PixelsPerUnit==64&&sprite.texture.Format==TextureFormat.BC7,
            "icon/actual_FrameAt_preserves_rect_pivot_ppu_and_BC7_colour");
        check(chop.Length==7&&chop.Select((material,index)=>material.GetFloat("_SpriteCutoff")==(index==0?0:(index+4f)/20f)&&
            material.GetTexture("_TeamMask") is Texture2D mask&&mask.Format==TextureFormat.DXT5).All(value=>value),"icon/actual_material_alpha_mask_and_seven_cutoffs");
        check(FixtureUnity.Captures.Count==2&&FixtureUnity.Captures[0].Sha256.Equals(Hash(Path.Combine(root,"page0.dds")),StringComparison.OrdinalIgnoreCase)&&
            FixtureUnity.Captures[1].Sha256.Equals(Hash(Path.Combine(root,"page0_m.dds")),StringComparison.OrdinalIgnoreCase),"icon/actual_factory_captures_migrated_DDS_registry_identities");
        object[] selected={1,3,true,null,null};owner.GetMethod("Frame",Members).Invoke(art,selected);
        check(((Sprite)selected[3]).name=="IconBearerAttack_11","icon/actual_phase_facing_thrust_slot_selection_preserved");
        owner.GetMethod("Dispose",Members).Invoke(art,null);
        check(FixtureUnity.Snapshot().Live==0,"icon/actual_Dispose_releases_owned_art");
        foreach(string fault in new[]{"mask-upload","capture","material","sprite","bad-header","bad-hash","missing-pair"})
        {
            Write();FixtureUnity.Reset();
            if(fault=="mask-upload")FixtureUnity.FailDecodeOrdinal=2;
            if(fault=="capture")FixtureUnity.FailCaptureOrdinal=2;
            if(fault=="material")FixtureUnity.FailMaterialLevel=3;
            if(fault=="sprite")FixtureUnity.FailSprite=true;
            if(fault=="bad-header") { byte[] bytes=File.ReadAllBytes(Path.Combine(root,"page0_m.dds"));bytes[112]=1;File.WriteAllBytes(Path.Combine(root,"page0_m.dds"),bytes);Manifest(); }
            if(fault=="bad-hash")File.AppendAllText(Path.Combine(root,"page0_m.dds"),"changed");
            if(fault=="missing-pair")File.Move(Path.Combine(root,"page0_m.dds"),Path.Combine(root,"missing.dds"),true);
            Exception error=Error(()=>New());
            check(error!=null&&FixtureUnity.Snapshot().Live==0,"icon/actual_failed_constructor_rolls_back_"+fault);
        }
    }

    private static void Heraldry(Assembly assembly,string output,Action<bool,string> check)
    {
        byte[] normalData=FixtureHost.Dds(16,16,3,false),whiteData=FixtureHost.Dds(16,16,4,false);
        File.WriteAllBytes(Path.Combine(output,"yellow.dds"),whiteData);
        string pairRow=Digest(normalData)+"\tyellow.dds\t"+Digest(whiteData)+"\t16\t16\n";
        // A compressed identity can occur on more than one source row. The real
        // registry intentionally keeps the first equivalent companion declaration.
        File.WriteAllText(Path.Combine(output,"pairs.tsv"),pairRow+Digest(normalData)+"\tmissing-equivalent.dds\t"+Digest(whiteData)+"\t16\t16\n");
        Type artwork=assembly.GetType("ByzantineTeamHeraldry.SpriteArtwork",true),standing=assembly.GetType("ByzantineTeamHeraldry.StandingPreview",true);
        FixtureUnity.Reset();Texture2D normal=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);normal.name="normal";
        MethodInfo capture=artwork.GetMethod("CaptureBytes",Members),resolve=artwork.GetMethod("Resolve",Members),prune=artwork.GetMethod("Prune",Members);
        capture.Invoke(null,new object[]{normal,normalData});
        check(((System.Collections.IDictionary)artwork.GetField("pairs",Members).GetValue(null)).Count==1,
            "heraldry/actual_equivalent_DDS_hash_rows_collapse_to_first_companion_identity");
        Sprite source=Sprite.Create(normal,new Rect(2,3,4,5),new Vector2(.25f,.75f),64,0,SpriteMeshType.FullRect);source.name="fixture-0";
        Sprite yellow=(Sprite)resolve.Invoke(null,new object[]{new Color(1,.823f,.137f),source});
        check(!ReferenceEquals(yellow,source)&&yellow.texture.Format==TextureFormat.BC7&&yellow.Rect==source.Rect&&yellow.Pivot==source.Pivot&&yellow.PixelsPerUnit==source.PixelsPerUnit,
            "heraldry/actual_DDS_pair_registry_yellow_factory_preserves_frame_arguments");
        FixtureSnapshot snapshot=FixtureUnity.Snapshot();
        check(ReferenceEquals(yellow,resolve.Invoke(null,new object[]{new Color(1,.823f,.137f),source}))&&snapshot==FixtureUnity.Snapshot(),"heraldry/actual_yellow_cache_preserves_identity_without_reupload");
        check(ReferenceEquals(source,resolve.Invoke(null,new object[]{new Color(1,0,0),yellow})),"heraldry/actual_nonyellow_restore_returns_original_sprite");
        UnityEngine.Object.Destroy(source);UnityEngine.Object.Destroy(normal);prune.Invoke(null,null);
        check(FixtureUnity.Snapshot().Live==0,"heraldry/actual_pair_prune_releases_owned_companions");
        foreach(string incompatible in new[]{Digest(FixtureHost.Dds(16,16,5,false))+"\t16\t16",""+Digest(whiteData)+"\t20\t16"})
        {
            artwork.GetField("pairs",Members).SetValue(null,null);
            File.WriteAllText(Path.Combine(output,"pairs.tsv"),pairRow+Digest(normalData)+"\tother.dds\t"+incompatible+"\n");
            check(Error(()=>artwork.GetMethod("LoadRegistry",Members).Invoke(null,null)) is InvalidDataException,
                "heraldry/actual_collapsed_hash_rejects_conflicting_companion_"+(incompatible.EndsWith("20\t16")?"dimensions":"hash"));
        }
        artwork.GetField("pairs",Members).SetValue(null,null);
        File.WriteAllText(Path.Combine(output,"pairs.tsv"),Digest(normalData)+"\tmissing-yellow.dds\t"+Digest(whiteData)+"\t16\t16\n");
        FixtureUnity.Reset();normal=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);normal.name="missing-pair";
        capture.Invoke(null,new object[]{normal,normalData});
        source=Sprite.Create(normal,new Rect(2,3,4,5),new Vector2(.25f,.75f),64,0,SpriteMeshType.FullRect);source.name="fixture-0";
        Exception pairFailure=Error(()=>resolve.Invoke(null,new object[]{new Color(1,.823f,.137f),source}));
        snapshot=FixtureUnity.Snapshot();long reads=ReadCount();
        check(pairFailure is FileNotFoundException&&ReferenceEquals(pairFailure,Error(()=>resolve.Invoke(null,new object[]{new Color(1,.823f,.137f),source})))&&
            snapshot==FixtureUnity.Snapshot()&&ReadCount()==reads,"heraldry/actual_missing_yellow_pair_failure_is_memoized_without_IO_upload_or_fallback");
        UnityEngine.Object.Destroy(source);UnityEngine.Object.Destroy(normal);prune.Invoke(null,null);
        artwork.GetField("pairs",Members).SetValue(null,null);
        File.WriteAllText(Path.Combine(output,"pairs.tsv"),Digest(normalData)+"\tyellow.dds\t"+Digest(whiteData)+"\t16\t16\n");

        File.WriteAllBytes(Path.Combine(output,"standing.dds"),FixtureHost.Dds(16,16,11,false));
        File.WriteAllBytes(Path.Combine(output,"standing_m.dds"),FixtureHost.Dds(16,16,12,true));
        File.WriteAllText(Path.Combine(output,"standing-pages.tsv"),"standing\tstanding.dds\t"+Hash(Path.Combine(output,"standing.dds"))+"\tstanding_m.dds\t"+Hash(Path.Combine(output,"standing_m.dds"))+"\n");
        File.WriteAllText(Path.Combine(output,"standing-frames.tsv"),string.Concat(Enumerable.Range(0,8).Select(facing=>$"standing\t{facing}\t2\t3\t4\t5\t0.25\t0.75\n")));
        File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),Digest(normalData)+"\tfixture-\t0\t7\tstanding\tunits/fixture\n");
        // Load happened with absent standing registry in the pair test above. Reset
        // only fixture-owned registry initialization state so its real Load runs again.
        standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);
        FixtureUnity.Reset();normal=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);normal.name="normal";
        standing.GetMethod("SetContext",Members).Invoke(null,new object[]{Path.Combine(output,"units","fixture")});
        capture.Invoke(null,new object[]{normal,normalData});
        source=Sprite.Create(normal,new Rect(2,3,4,5),new Vector2(.25f,.75f),64,0,SpriteMeshType.FullRect);source.name="fixture-0";
        var material=new Material(Shader.Find("Unlit/TeamColour"));material.name="original_chop3";material.SetFloat("_SpriteCutoff",.35f);
        var renderer=new SpriteRenderer{sprite=source,sharedMaterial=material,color=new Color(1,0,0)};
        standing.GetMethod("Apply",Members).Invoke(null,new object[]{renderer});
        check(!ReferenceEquals(renderer.sprite,source)&&renderer.sprite.texture.Format==TextureFormat.BC7&&renderer.sprite.Rect==source.Rect&&renderer.sprite.Pivot==source.Pivot&&
            renderer.sharedMaterial.GetTexture("_TeamMask") is Texture2D mask&&mask.Format==TextureFormat.DXT5&&renderer.sharedMaterial.GetFloat("_SpriteCutoff")==.35f,
            "heraldry/actual_standing_DDS_registry_assignment_preserves_frame_and_mask_cutoff");
        snapshot=FixtureUnity.Snapshot();standing.GetMethod("Apply",Members).Invoke(null,new object[]{renderer});
        check(snapshot==FixtureUnity.Snapshot(),"heraldry/actual_standing_repeat_reuses_companion_sprite_materials");
        UnityEngine.Object.Destroy(source);UnityEngine.Object.Destroy(normal);UnityEngine.Object.Destroy(material);prune.Invoke(null,null);
        check(FixtureUnity.Snapshot().Live==0,"heraldry/actual_standing_prune_releases_page_frames_and_materials");

        string pageRows=File.ReadAllText(Path.Combine(output,"standing-pages.tsv"));
        string frameRows=File.ReadAllText(Path.Combine(output,"standing-frames.tsv"));
        string ruleRows=File.ReadAllText(Path.Combine(output,"standing-rules.tsv"));
        File.WriteAllBytes(Path.Combine(output,"standing-other.dds"),FixtureHost.Dds(16,16,13,false));
        File.WriteAllText(Path.Combine(output,"standing-pages.tsv"),pageRows+"other\tstanding-other.dds\t"+Hash(Path.Combine(output,"standing-other.dds"))+"\tstanding_m.dds\t"+Hash(Path.Combine(output,"standing_m.dds"))+"\n");
        File.WriteAllText(Path.Combine(output,"standing-frames.tsv"),frameRows+frameRows.Replace("standing\t","other\t"));
        File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),ruleRows+ruleRows+Digest(normalData)+"\tfixture-\t0\t7\tother\tunits/other\n");
        standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);
        FixtureUnity.Reset();
        var originals=new List<UnityEngine.Object>();
        foreach(string context in new[]{"fixture","other"})
        {
            normal=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);
            standing.GetMethod("SetContext",Members).Invoke(null,new object[]{Path.Combine(output,"units",context)});
            capture.Invoke(null,new object[]{normal,normalData});
            source=Sprite.Create(normal,new Rect(2,3,4,5),new Vector2(.25f,.75f),64,0,SpriteMeshType.FullRect);source.name="fixture-0";
            material=new Material(Shader.Find("Unlit/TeamColour"));
            renderer=new SpriteRenderer{sprite=source,sharedMaterial=material,color=new Color(1,0,0)};
            standing.GetMethod("Apply",Members).Invoke(null,new object[]{renderer});
            check(!ReferenceEquals(renderer.sprite,source)&&renderer.sprite.texture.name.EndsWith(context=="other"?"standing-other.dds":"standing.dds",StringComparison.Ordinal),
                "heraldry/actual_shared_DDS_hash_preserves_context_selector_"+context);
            originals.AddRange(new UnityEngine.Object[]{source,normal,material});
        }
        foreach(UnityEngine.Object original in originals)UnityEngine.Object.Destroy(original);
        prune.Invoke(null,null);check(FixtureUnity.Snapshot().Live==0,"heraldry/actual_duplicate_rule_and_distinct_context_cleanup");
        File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),ruleRows+Digest(normalData)+"\tfixture-\t0\t7\tother\tunits/fixture\n");
        standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);
        check(Error(()=>standing.GetMethod("Load",Members).Invoke(null,null)) is InvalidDataException,
            "heraldry/actual_collapsed_hash_rejects_overlapping_conflicting_page_in_same_context");
        File.WriteAllText(Path.Combine(output,"standing-pages.tsv"),pageRows);File.WriteAllText(Path.Combine(output,"standing-frames.tsv"),frameRows);File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),ruleRows);

        // PERF-01: the same mutable buffer must be identified afresh on each call.
        // Only fixture-owned initialization state is reset; no production reset API is added.
        byte[] mutableCapture=(byte[])normalData.Clone();string firstIdentity=Digest(mutableCapture);
        mutableCapture[^1]^=1;string secondIdentity=Digest(mutableCapture);mutableCapture[^1]^=1;
        byte[] secondYellow=FixtureHost.Dds(16,16,14,false);File.WriteAllBytes(Path.Combine(output,"yellow-mutated.dds"),secondYellow);
        File.WriteAllText(Path.Combine(output,"pairs.tsv"),pairRow+secondIdentity+"\tyellow-mutated.dds\t"+Digest(secondYellow)+"\t16\t16\n");
        artwork.GetField("pairs",Members).SetValue(null,null);
        File.WriteAllText(Path.Combine(output,"standing-pages.tsv"),pageRows+"other\tstanding-other.dds\t"+Hash(Path.Combine(output,"standing-other.dds"))+"\tstanding_m.dds\t"+Hash(Path.Combine(output,"standing_m.dds"))+"\n");
        File.WriteAllText(Path.Combine(output,"standing-frames.tsv"),frameRows+frameRows.Replace("standing\t","other\t"));
        File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),ruleRows+secondIdentity+"\tfixture-\t0\t7\tother\tunits/fixture\n");
        standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);standing.GetField("failure",Members).SetValue(null,null);
        FixtureUnity.Reset();standing.GetMethod("SetContext",Members).Invoke(null,new object[]{Path.Combine(output,"units","fixture")});
        var captureTextures=new Texture2D[4];
        captureTextures[0]=SHCDESE.Extensions.TextureExtensions.LoadDds((byte[])mutableCapture.Clone());capture.Invoke(null,new object[]{captureTextures[0],mutableCapture});
        mutableCapture[^1]^=1;
        captureTextures[1]=SHCDESE.Extensions.TextureExtensions.LoadDds((byte[])mutableCapture.Clone());capture.Invoke(null,new object[]{captureTextures[1],mutableCapture});
        captureTextures[2]=SHCDESE.Extensions.TextureExtensions.LoadDds((byte[])mutableCapture.Clone());standing.GetMethod("Capture",Members).Invoke(null,new object[]{captureTextures[2],mutableCapture});
        mutableCapture[^1]^=1;
        captureTextures[3]=SHCDESE.Extensions.TextureExtensions.LoadDds((byte[])mutableCapture.Clone());standing.GetMethod("Capture",Members).Invoke(null,new object[]{captureTextures[3],mutableCapture});
        IDictionary capturedSources=(IDictionary)standing.GetField("sources",Members).GetValue(null),capturedPairs=(IDictionary)artwork.GetField("declared",Members).GetValue(null);
        check((string)Field(capturedSources[captureTextures[0]],"Hash")==firstIdentity&&(string)Field(capturedSources[captureTextures[1]],"Hash")==secondIdentity&&
            (string)Field(capturedPairs[captureTextures[0]],"Path")==Path.Combine(output,"yellow.dds")&&(string)Field(capturedPairs[captureTextures[1]],"Path")==Path.Combine(output,"yellow-mutated.dds"),
            "perf01/heraldry_same_buffer_mutation_between_captures_changes_both_identity_lookups");
        check((string)Field(capturedSources[captureTextures[2]],"Hash")==secondIdentity&&(string)Field(capturedSources[captureTextures[3]],"Hash")==firstIdentity,
            "perf01/heraldry_public_standalone_capture_still_hashes_current_buffer_each_call");
        foreach(Texture2D owned in captureTextures)UnityEngine.Object.Destroy(owned);prune.Invoke(null,null);
        check(FixtureUnity.Snapshot().Live==0,"perf01/heraldry_mutation_fixture_prunes_all_owned_sources");
        File.WriteAllText(Path.Combine(output,"pairs.tsv"),pairRow);artwork.GetField("pairs",Members).SetValue(null,null);
        File.WriteAllText(Path.Combine(output,"standing-pages.tsv"),pageRows);File.WriteAllText(Path.Combine(output,"standing-frames.tsv"),frameRows);
        foreach(bool absent in new[]{true,false})
        {
            if(absent)File.Delete(Path.Combine(output,"standing-rules.tsv"));else File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),"malformed\n");
            standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);standing.GetField("failure",Members).SetValue(null,null);
            FixtureUnity.Reset();normal=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);
            capture.Invoke(null,new object[]{normal,normalData});
            object standingFailure=standing.GetField("failure",Members).GetValue(null);
            check(((IDictionary)artwork.GetField("declared",Members).GetValue(null)).Contains(normal)&&
                (absent?standingFailure==null:standingFailure is InvalidDataException),
                "perf01/heraldry_"+(absent?"absent":"failed")+"_standing_registry_preserves_pair_capture");
            // Publishing a corrected file must not bypass either memoized absent rules or terminal failure.
            File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),ruleRows);
            Texture2D retry=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData),standalone=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);
            capture.Invoke(null,new object[]{retry,normalData});standing.GetMethod("Capture",Members).Invoke(null,new object[]{standalone,normalData});
            check(((IDictionary)artwork.GetField("declared",Members).GetValue(null)).Contains(retry)&&
                ReferenceEquals(standingFailure,standing.GetField("failure",Members).GetValue(null))&&((IDictionary)standing.GetField("sources",Members).GetValue(null)).Count==0,
                "perf01/heraldry_"+(absent?"absent":"terminal_failed")+"_standing_state_keeps_shield_fallback_and_standalone_semantics");
            UnityEngine.Object.Destroy(normal);UnityEngine.Object.Destroy(retry);UnityEngine.Object.Destroy(standalone);prune.Invoke(null,null);
            check(FixtureUnity.Snapshot().Live==0,"perf01/heraldry_standing_registry_fixture_cleanup_"+(absent?"absent":"failed"));
        }
        File.WriteAllText(Path.Combine(output,"standing-rules.tsv"),ruleRows);
        standing.GetField("failure",Members).SetValue(null,null);

        standing.GetField("rules",Members).SetValue(null,null);standing.GetField("pages",Members).SetValue(null,null);
        FixtureUnity.Reset();byte[] invalidMask=File.ReadAllBytes(Path.Combine(output,"standing_m.dds"));invalidMask[^1]^=1;
        File.WriteAllBytes(Path.Combine(output,"standing_m.dds"),invalidMask);
        normal=SHCDESE.Extensions.TextureExtensions.LoadDds(normalData);normal.name="standing-failure-source";
        standing.GetMethod("SetContext",Members).Invoke(null,new object[]{Path.Combine(output,"units","fixture")});
        capture.Invoke(null,new object[]{normal,normalData});
        source=Sprite.Create(normal,new Rect(2,3,4,5),new Vector2(.25f,.75f),64,0,SpriteMeshType.FullRect);source.name="fixture-0";
        material=new Material(Shader.Find("Unlit/TeamColour"));material.name="protected-material";
        renderer=new SpriteRenderer{sprite=source,sharedMaterial=material,color=new Color(1,0,0)};
        standing.GetMethod("Apply",Members).Invoke(null,new object[]{renderer});
        check(ReferenceEquals(renderer.sprite,source)&&ReferenceEquals(renderer.sharedMaterial,material)&&FixtureUnity.Snapshot().Live==3&&
            standing.GetField("failure",Members).GetValue(null) is InvalidDataException,"heraldry/actual_standing_changed_mask_preserves_original_assignment_and_rolls_back_colour");
        snapshot=FixtureUnity.Snapshot();reads=ReadCount();standing.GetMethod("Apply",Members).Invoke(null,new object[]{renderer});
        check(snapshot==FixtureUnity.Snapshot()&&ReadCount()==reads,"heraldry/actual_standing_terminal_failure_skips_all_retry_IO_upload");
        UnityEngine.Object.Destroy(source);UnityEngine.Object.Destroy(normal);UnityEngine.Object.Destroy(material);prune.Invoke(null,null);
        check(FixtureUnity.Snapshot().Live==0,"heraldry/actual_failed_standing_cleanup_releases_only_own_resources");

        long ReadCount()
        {
            object stats=assembly.GetType("ByzantineTroopDds.DdsTexture",true).GetMethod("GetStatistics",Members).Invoke(null,null);
            return (long)stats.GetType().GetField("FileReads").GetValue(stats);
        }
    }
}
