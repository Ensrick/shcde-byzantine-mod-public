// Exact reviewed-cohort, declared-member and live-owner admission for S4 only.
// Preserve installed Garrison b770/SDK ed3 and SE 2.14.6. Also admit the exact
// official SE 2.15.0 tuple after signatures and normalized IL were compared.
// Cohort admission is diagnostic availability, not installed/live placement proof.
using System;
using System.IO;
using System.Linq;
using System.Linq.Expressions;
using Path = System.IO.Path;
using Expression = System.Linq.Expressions.Expression;
using System.Reflection;
using System.Threading;
using Noesis;
using R3;
using SHCDESE.EventAPI;

namespace ByzantineSelfTest
{
    internal sealed class S4GarrisonBindings
    {
        private const BindingFlags Declared=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static|BindingFlags.DeclaredOnly;
        private readonly SelfTestRun run;
        private readonly int thread=Thread.CurrentThread.ManagedThreadId;
        private readonly Module garrison, sdk, managed, se;
        private readonly S4GarrisonCohort cohort;
        private int memberObservations;
        private readonly Type closure, buttonType, actionType, nativeType;
        private readonly FieldInfo tick, capturedButton, capturedAction, buttonPlacement, actionPlacement, hud, menu, custom, stone, failed;
        private readonly MethodInfo callback, place, crusader, visible, four, isCustom, ordinary, mapperAvailable, barracksAvailable;
        private readonly object startedHook, placementHook;
        private readonly Type startedArgs, placementArgs;
        internal readonly Func<object,S4Event> CopyStarted, CopyPlacement;
        private Delegate driver;
        private object owner, action, native;
        private CrusaderDE.HUD_Main actualHud;
        private Grid actualMenu;
        private Button actualCustom, actualStone;
        internal int Player { get; private set; }

        internal S4GarrisonBindings(SelfTestRun run)
        {
            this.run=run;
            cohort=SelectCohort();
            garrison=Pin("StrongholdStaticPreview","b7704ffa9c96582ffc2f733d9a2a3f15850056c1c9e2e8cf96424a7585f4470b","5f07fb85-9ad3-40b5-9ca9-0ffa2fc3b80f");
            sdk=Pin("ByzantineSdk","ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0","6fb29b13-3cf1-4fec-967a-f43968157a45");
            managed=PinManagedGameAssembly();
            se=Pin("SHCDESE",cohort.SeSha,cohort.SeMvid.ToString());
            Require(ReferenceEquals(typeof(EventHookBase).Module,se),"Typed Script Extender module differs from the admitted owner");
            Pin("R3","8d77d5e9b30f6bdc2aa60055a5950ea75d259c9d1c9667a04a7d598e1da9d609","b58e2dc8-2e7f-419e-bf7d-bc9786b1bf15");
            Pin("RedBird.Core",cohort.RedBirdSha,cohort.RedBirdMvid.ToString());
            Pin("Noesis.NoesisGUI","98476d3ca84ae0f2dcfbaddcc64b01a1f65474bd44402673fd6856d1b5347648","7383317c-d471-469f-ac85-2aafde4cb013");
            string nativePath=Path.Combine(run.GameRoot,"Stronghold Crusader Definitive Edition_Data","Plugins","x86_64","CrusaderDE.dll");
            Require(Evidence.Sha256File(nativePath)=="fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2","Native image differs");
            run.Ev.Json("type","s4-native-contract","path",nativePath,"sha256","fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2");
            closure=garrison.ResolveType(0x02000035);
            Require(closure.FullName=="StrongholdStaticPreview.StonePreviewPlugin+<>c__DisplayClass4_0" && closure.IsNestedPrivate && closure.IsSealed,"Closure type differs");
            buttonType=garrison.GetType("StrongholdStaticPreview.GarrisonBuildButton",true);
            actionType=garrison.GetType("StrongholdStaticPreview.GarrisonPlacementAction",true);
            nativeType=garrison.GetType("RangerPrototype.NativeRangerPlacement",true);
            tick=Field(garrison,0x040000ad,"StrongholdStaticPreview.StoneDriver","tick",typeof(Action),true,false);
            capturedButton=Field(garrison,0x0400010d,closure.FullName,"garrisonButton",buttonType,false,false);
            capturedAction=Field(garrison,0x0400010e,closure.FullName,"placementAction",actionType,false,false);
            buttonPlacement=Field(garrison,0x0400003a,buttonType.FullName,"placement",actionType,false,true);
            actionPlacement=Field(garrison,0x04000056,actionType.FullName,"placement",nativeType,false,true);
            hud=Field(garrison,0x0400003b,buttonType.FullName,"hud",typeof(CrusaderDE.HUD_Main),false,false);
            menu=Field(garrison,0x0400003c,buttonType.FullName,"menu",typeof(Grid),false,false);
            custom=Field(garrison,0x0400003d,buttonType.FullName,"garrison",typeof(Button),false,false);
            stone=Field(garrison,0x0400003e,buttonType.FullName,"nativeStone",typeof(Button),false,false);
            failed=Field(garrison,0x04000048,buttonType.FullName,"failed",typeof(bool),false,false);
            callback=Method(garrison,0x0600010d,closure.FullName,"<Start>b__9",typeof(void),false);
            place=Method(garrison,0x0600003f,buttonType.FullName,"PlaceForAudit",typeof(bool),false);
            crusader=Method(garrison,0x06000040,buttonType.FullName,"CrusaderForAudit",typeof(bool),false);
            visible=Method(garrison,0x06000035,buttonType.FullName,"get_Visible",typeof(bool),false);
            four=Method(garrison,0x06000036,buttonType.FullName,"get_AllFourVisible",typeof(bool),false);
            isCustom=Method(garrison,0x0600000c,nativeType.FullName,"IsLiveCustomOrigin",typeof(bool),false,typeof(int),typeof(int));
            ordinary=Method(garrison,0x0600000a,nativeType.FullName,"GetOrdinaryBarracksId",typeof(int),false,typeof(int));
            mapperAvailable=Method(sdk,0x06000096,"ByzantineSdk.GameMapperAPI","get_IsAvailable",typeof(bool),true);
            Type mapperApi=mapperAvailable.DeclaringType, barracksApi=sdk.GetType("ByzantineSdk.GameBarracksVariantAPI",true);
            Require((int)mapperApi.GetField("CapabilityVersion",Declared).GetRawConstantValue()==1 &&
                (int)barracksApi.GetField("CapabilityVersion",Declared).GetRawConstantValue()==1,"SDK capability differs");
            barracksAvailable=Method(sdk,0x0600003e,barracksApi.FullName,"get_IsAvailable",typeof(bool),true);
            MethodInfo sync=Method(sdk,0x060000cd,"ByzantineSdk.GameSimulationAPI","get_SyncRoot",typeof(object),true);
            Require(ReferenceEquals(sync.Invoke(null,null),run.EngineLock),"SDK/engine synchronization owners differ");
            startedArgs=sdk.GetType("ByzantineSdk.MapperStartedEventArgs",true);
            placementArgs=sdk.GetType("ByzantineSdk.MapperPlacementEventArgs",true);
            startedHook=Hook(0x04000070,"OnStarted",startedArgs);
            placementHook=Hook(0x04000071,"OnPlacement",placementArgs);
            CopyStarted=Sampler(startedArgs,false); CopyPlacement=Sampler(placementArgs,true);
            QualifyManagedBodies(); QualifyNamedReadbackSurface(); QualifyEventsAndNoesis();
        }
        private Module PinManagedGameAssembly()
        {
            const string name="Assembly-CSharp";
            const string fullName="Assembly-CSharp, Version=0.0.0.0, Culture=neutral, PublicKeyToken=null";
            const string sha="bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789";
            Guid mvid=Guid.Parse("29ade4ef-f587-422f-a1eb-f81dff066e0a");
            Assembly typed=typeof(CrusaderDE.MainViewModel).Assembly;
            Assembly[] candidates=AppDomain.CurrentDomain.GetAssemblies().Where(x=>x.GetName().Name==name).ToArray();
            bool dynamic=typed.IsDynamic;
            string location=dynamic?null:typed.Location;
            Guid loadedMvid=typed.ManifestModule.ModuleVersionId;
            string diskPath=Path.GetFullPath(Path.Combine(run.GameRoot,"Stronghold Crusader Definitive Edition_Data","Managed","Assembly-CSharp.dll"));
            string diskSha=Evidence.Sha256File(diskPath);
            Guid diskMvid;
            string diskFullName;
            using(var disk=Mono.Cecil.ModuleDefinition.ReadModule(diskPath))
            { diskMvid=disk.Mvid; diskFullName=disk.Assembly.Name.FullName; }
            // BepInEx may load the selected managed assembly from bytes. Disk
            // identity and runtime MVID/type ownership do not hash that image.
            run.Ev.Json("type","s4-managed-assembly-observation","assembly",name,"candidateCount",candidates.Length,
                "typedOwnerIsSoleCandidate",candidates.Length==1 && ReferenceEquals(candidates[0],typed),
                "location",location,"isDynamic",dynamic,"loadedFullName",typed.FullName,"loadedMvid",loadedMvid.ToString(),
                "diskPath",diskPath,"diskSha256",diskSha,"diskMvid",diskMvid.ToString(),"diskFullName",diskFullName,
                "loadedImageHashed",false,"scope","Typed runtime owner/MVID and canonical disk metadata; no in-memory image hash or IL-change claim.");
            string detail="; candidates="+candidates.Length+"; dynamic="+dynamic+"; location="+(location??"<null>")+"; loadedMvid="+loadedMvid;
            Require(candidates.Length==1 && ReferenceEquals(candidates[0],typed) && !dynamic,"Managed game assembly owner is not unique/static"+detail);
            Require(ReferenceEquals(typeof(global::MainControls).Assembly,typed) && ReferenceEquals(typeof(CrusaderDE.HUD_Main).Assembly,typed),"Managed game type owners differ"+detail);
            Require(typed.FullName==fullName && diskFullName==fullName && loadedMvid==mvid && diskMvid==mvid && diskSha==sha,"Managed runtime/disk metadata differs"+detail);
            Require(string.IsNullOrEmpty(location) || string.Equals(Path.GetFullPath(location),diskPath,StringComparison.OrdinalIgnoreCase),"Managed game assembly has a noncanonical location"+detail);

            string cecilPath=Path.Combine(run.GameRoot,"BepInEx","core","Mono.Cecil.dll");
            string cecilSha=Evidence.Sha256File(cecilPath);
            Assembly loadedCecil=typeof(Mono.Cecil.ModuleDefinition).Assembly;
            using(var cecilDisk=Mono.Cecil.ModuleDefinition.ReadModule(cecilPath))
            {
                run.Ev.Json("type","s4-serialization-authority","diskPath",cecilPath,"diskSha256",cecilSha,
                    "diskFullName",cecilDisk.Assembly.Name.FullName,"diskMvid",cecilDisk.Mvid.ToString(),
                    "loadedFullName",loadedCecil.FullName,"loadedMvid",loadedCecil.ManifestModule.ModuleVersionId.ToString(),
                    "loadedLocation",loadedCecil.Location,"loadedImageHashed",false,
                    "scope","Exact offline-qualified Cecil serializer authority and typed metadata-reader identity; no runtime serialization or loaded-image hash.");
                Require(cecilSha=="7ae470288fff4a402899c254d0a76cefef55877f5c54f96e83c797cc5bb6e2f6" &&
                    cecilDisk.Assembly.Name.FullName=="Mono.Cecil, Version=0.10.4.0, Culture=neutral, PublicKeyToken=50cebf1cceb9d05e" &&
                    cecilDisk.Mvid==Guid.Parse("6034b380-a22b-41a5-96c9-dc29d282c0a9") && !loadedCecil.IsDynamic &&
                    loadedCecil.FullName==cecilDisk.Assembly.Name.FullName && loadedCecil.ManifestModule.ModuleVersionId==cecilDisk.Mvid,
                    "Qualified managed serializer/metadata-reader identity differs");
            }

            string preloaderPath=Path.Combine(run.GameRoot,"BepInEx","patchers","SHCDESE.KillSwitch","SHCDESE.KillSwitch.Preloader.dll");
            string preloaderSha=Evidence.Sha256File(preloaderPath);
            using(var preloader=Mono.Cecil.ModuleDefinition.ReadModule(preloaderPath))
            {
                var patcher=preloader.GetType("SHCDESE.KillSwitch.Preloader.KillSwitchPatcher");
                var patch=patcher?.Methods.SingleOrDefault(x=>x.MetadataToken.ToInt32()==S4GarrisonCohort.PatchToken);
                run.Ev.Json("type","s4-memory-load-authority","path",preloaderPath,"diskSha256",preloaderSha,
                    "diskMvid",preloader.Mvid.ToString(),"patchToken",S4GarrisonCohort.PatchToken,"loadedImageHashed",false,
                    "scope","Pinned official preloader metadata; its Patch body is empty. This does not establish an IL mutation or hash the loaded game image.");
                Require(preloaderSha==cohort.PreloaderSha &&
                    preloader.Assembly.Name.Name=="SHCDESE.KillSwitch.Preloader" && preloader.Mvid==cohort.PreloaderMvid,"Official managed-load preloader disk identity differs");
                Require(patch!=null && patch.IsPublic && patch.IsStatic && patch.Name=="Patch" && patch.ReturnType.FullName=="System.Void" &&
                    patch.Parameters.Count==1 && patch.Parameters[0].ParameterType.FullName=="Mono.Cecil.AssemblyDefinition" &&
                    patch.HasBody && patch.Body.Instructions.Count==1 && patch.Body.Instructions[0].OpCode.Code==Mono.Cecil.Cil.Code.Ret,
                    "Pinned official Patch metadata is not the qualified empty method");
            }
            run.Ev.Json("type","s4-loaded-contract","assembly",name,"location",location,"diskPath",diskPath,
                "diskSha256",diskSha,"loadedMvid",loadedMvid.ToString(),"diskMvidMatched",true,"loadedImageHashed",false,
                "memoryLoadedLocationAllowance",string.IsNullOrEmpty(location));
            return typed.ManifestModule;
        }

        private S4GarrisonCohort SelectCohort()
        {
            Assembly extender=LoadedAssembly("SHCDESE"), redBird=LoadedAssembly("RedBird.Core");
            string path=Path.Combine(run.GameRoot,"BepInEx","patchers","SHCDESE.KillSwitch","SHCDESE.KillSwitch.Preloader.dll");
            S4GarrisonCohort selected;
            using(var preloader=Mono.Cecil.ModuleDefinition.ReadModule(path))
                selected=S4GarrisonCohort.Select(Evidence.Sha256File(extender.Location),extender.ManifestModule.ModuleVersionId,
                    Evidence.Sha256File(redBird.Location),redBird.ManifestModule.ModuleVersionId,Evidence.Sha256File(path),preloader.Mvid);
            run.Ev.Json("type","s4-reviewed-cohort","cohort",selected.Name);
            return selected;
        }
        private static Assembly LoadedAssembly(string name)
        {
            Assembly[] a=AppDomain.CurrentDomain.GetAssemblies().Where(x=>x.GetName().Name==name).ToArray();
            Require(a.Length==1 && !a[0].IsDynamic && !string.IsNullOrEmpty(a[0].Location),"Loaded assembly is absent/ambiguous: "+name);
            return a[0];
        }
        private Module Pin(string name,string sha,string mvid)
        {
            Assembly a=LoadedAssembly(name);
            Require(a.ManifestModule.ModuleVersionId==Guid.Parse(mvid) && Evidence.Sha256File(a.Location)==sha,"Loaded/disk identity differs: "+name);
            using(var disk=Mono.Cecil.ModuleDefinition.ReadModule(a.Location))
                Require(disk.Mvid==a.ManifestModule.ModuleVersionId,"Loaded/disk MVID differs: "+name);
            run.Ev.Json("type","s4-loaded-contract","assembly",name,"location",a.Location,
                "sha256",sha,"loadedMvid",a.ManifestModule.ModuleVersionId.ToString(),"diskMvidMatched",true);
            return a.ManifestModule;
        }
        private static void Require(bool pass,string reason) { if(!pass) throw new InvalidOperationException(reason); }
        private FieldInfo Field(Module m,int token,string type,string name,Type value,bool isStatic,bool readOnly)
        {
            var f=m.ResolveField(ManagedToken(m,token));
            string detail=ObserveMember(m,token,type,f,f?.DeclaringType?.GetFields(Declared).Cast<MemberInfo>().ToArray(),
                f?.FieldType.AssemblyQualifiedName,f?.IsStatic,null);
            Require(f!=null && f.Module==m && f.DeclaringType.FullName==type && f.Name==name && f.FieldType==value &&
                f.IsStatic==isStatic && f.IsInitOnly==readOnly && f.DeclaringType.GetFields(Declared).Contains(f),"Declared field differs: "+type+"."+name+detail);
            bool publicField=type.StartsWith("ByzantineSdk.GameMapperAPI",StringComparison.Ordinal) ||
                (type=="CrusaderDE.MainViewModel" && name!="instance" && name!="_MEMode" && name!="_show_HUD_Main") || type=="SHCDESE.Interop.GameBuilding" ||
                type=="SHCDESE.EventAPI.BuildingR3EventHooks" || type.Contains("<>c__DisplayClass4_0");
            Require(publicField?f.IsPublic:f.IsPrivate,"Declared field access differs: "+type+"."+name+detail);
            return f;
        }
        private MethodInfo Method(Module m,int token,string type,string name,Type result,bool isStatic,params Type[] args)
        {
            var f=m.ResolveMethod(ManagedToken(m,token)) as MethodInfo;
            string detail=ObserveMember(m,token,type,f,f?.DeclaringType?.GetMethods(Declared).Cast<MemberInfo>().ToArray(),
                f?.ReturnType.AssemblyQualifiedName,f?.IsStatic,f==null?null:string.Join(",",f.GetParameters().Select(p=>p.ParameterType.AssemblyQualifiedName)));
            Require(f!=null && f.Module==m && f.DeclaringType.FullName==type && f.Name==name && f.ReturnType==result &&
                f.IsStatic==isStatic && f.GetParameters().Select(p=>p.ParameterType).SequenceEqual(args) &&
                f.DeclaringType.GetMethods(Declared).Contains(f),"Declared method differs: "+type+"."+name+detail);
            return f;
        }
        // Constructor-only metadata observations retain the original strict guards.
        // No native invocation, method handles, callback reflection or fallback.
        private string ObserveMember(Module expected,int token,string type,MemberInfo member,MemberInfo[] declared,
            string valueType,bool? isStatic,string parameters)
        {
            Require(++memberObservations<=128,"S4 member observation bound exceeded");
            Module actual=member?.Module;
            Type expectedType=expected.Assembly.GetType(type,false);
            int runtimeToken=ManagedToken(expected,token);
            MemberInfo[] sameToken=(declared??new MemberInfo[0]).Where(x=>x.MetadataToken==runtimeToken).Take(4).ToArray();
            bool moduleEqual=actual==expected, contained=member!=null && declared!=null && declared.Contains(member);
            string detail="; resolved="+(member?.ToString()??"<null>")+"; token="+(member?.MetadataToken.ToString("x8")??"<null>")+
                "; moduleEqual="+moduleEqual+"; declaredContains="+contained+"; sameTokenDeclared="+sameToken.Length;
            run.Ev.Json("type","s4-member-observation","ordinal",memberObservations,"expectedToken",token,"canonicalToken",token,"expectedRuntimeToken",runtimeToken,
                "expectedDeclaringType",type,"resolvedName",member?.Name,"resolvedToken",member?.MetadataToken,
                "declaringType",member?.DeclaringType?.AssemblyQualifiedName,"valueType",valueType,"isStatic",isStatic,"parameters",parameters,
                "moduleEqual",moduleEqual,"declaredContains",contained,"sameTokenDeclaredCount",sameToken.Length,
                "sameTokenDeclared",string.Join(" | ",sameToken.Select(x=>x.DeclaringType.FullName+"."+x.Name+
                    ";moduleEqual="+(x.Module==expected)+";assemblyReferenceEqual="+ReferenceEquals(x.Module.Assembly,expected.Assembly))),
                "assemblyReferenceEqual",actual!=null && ReferenceEquals(actual.Assembly,expected.Assembly),
                "declaringTypeReferenceEqual",member!=null && ReferenceEquals(member.DeclaringType,expectedType),
                "expectedModuleName",expected.Name,"expectedModuleScopeName",expected.ScopeName,"expectedModuleMvid",expected.ModuleVersionId.ToString(),
                "actualModuleName",actual?.Name,"actualModuleScopeName",actual?.ScopeName,"actualModuleMvid",actual?.ModuleVersionId.ToString(),
                "expectedTypeModuleEqual",expectedType!=null && expectedType.Module==expected,
                "expectedTypeModuleIsManifest",expectedType!=null && expectedType.Module==expected.Assembly.ManifestModule,
                "expectedIsManifest",expected==expected.Assembly.ManifestModule,
                "scope","Bounded constructor metadata observation; original Module equality, signature and declared Contains guards remain authoritative.");
            return detail;
        }
        // Exact bc8 canonical-image -> pinned BepCore Cecil 0.10.4 serialization.
        // The canonical disk hash/MVID guards above and all member predicates remain.
        // SE tokens separately use the selected exact reviewed cohort below.
        // No by-name lookup, unknown-token fallback or unrelated-module translation.
        private int ManagedToken(Module module,int canonicalToken)
        {
            if(module==se) return cohort.Token(canonicalToken);
            if(module!=managed) return canonicalToken;
            switch(canonicalToken)
            {
                case 0x060005a0: return 0x060006cb; // System.Void MainControls::StopAllPlacement()
                case 0x06001b95: return 0x06001d74; // System.Void CrusaderDE.HUD_Main::NewBuildScreenCastle(System.Boolean)
                case 0x06000106: return 0x06000147; // System.Void EngineInterface::PlaceMapperItem(System.Int32,System.Int32,System.Int32,System.Int32,System.Int32,System.Boolean,System.Boolean,System.Int32)
                case 0x06000eeb: return 0x06001051; // System.Int32 CrusaderDE.MainViewModel::get_MEMode()
                case 0x06001008: return 0x0600116e; // System.Boolean CrusaderDE.MainViewModel::get_Show_HUD_Main()
                case 0x06000581: return 0x060006ac; // System.Int32 MainControls::get_CurrentAction()
                case 0x06000585: return 0x060006b0; // System.Int32 MainControls::get_CurrentSubAction()
                case 0x04000a0e: return 0x0400274d; // CrusaderDE.HUD_Main CrusaderDE.MainViewModel::HUDmain
                case 0x04000a03: return 0x04002742; // CrusaderDE.MainViewModel CrusaderDE.MainViewModel::instance
                case 0x04000a2f: return 0x0400276e; // System.Int32 CrusaderDE.MainViewModel::buildScreenID
                case 0x04000a32: return 0x04002771; // System.Int32 CrusaderDE.MainViewModel::SubMode
                case 0x04000a39: return 0x04002778; // System.Boolean CrusaderDE.MainViewModel::IsMapEditorMode
                default: throw new InvalidOperationException("Unqualified canonical game token: "+canonicalToken.ToString("x8"));
            }
        }
        private object Hook(int token,string name,Type argument)
        {
            Type expected=typeof(R3EventHook<>).MakeGenericType(argument);
            var f=Field(sdk,token,"ByzantineSdk.GameMapperAPI",name,expected,true,true);
            object value=f.GetValue(null); Require(value!=null,"SDK hook object absent: "+name); return value;
        }
        private Func<object,S4Event> Sampler(Type args,bool placement)
        {
            var p=Expression.Parameter(typeof(object),"value"); var typed=Expression.Convert(p,args);
            var members=new System.Collections.Generic.List<MemberBinding>();
            void Bind(string destination,Expression value) => members.Add(Expression.Bind(typeof(S4Event).GetField(destination,Declared),value));
            Bind("Kind",Expression.Constant(placement?S4EventKind.Mapper:S4EventKind.Start));
            var phase=Expression.Property(typed,nameof(EventHookBase.Phase));
            Bind("Phase",Expression.Condition(Expression.Equal(phase,Expression.Constant(EventHookPhase.Pre)),Expression.Constant(0),
                Expression.Condition(Expression.Equal(phase,Expression.Constant(EventHookPhase.Post)),Expression.Constant(1),Expression.Constant(-1))));
            Expression Getter(int token,string name,Type result) => Expression.Call(typed,Method(sdk,token,args.FullName,"get_"+name,result,false));
            Bind("Mapper",Getter(placement?0x0600008a:0x06000087,"Mapper",typeof(int)));
            if(!placement) Bind("Return",Expression.Convert(Getter(0x06000088,"Result",typeof(int)),typeof(long)));
            else
            {
                Bind("X",Getter(0x0600008b,"CursorTileX",typeof(int))); Bind("Y",Getter(0x0600008c,"CursorTileY",typeof(int)));
                Bind("Size",Getter(0x0600008d,"Size",typeof(int))); Bind("Player",Getter(0x0600008e,"PlayerId",typeof(int)));
                Bind("InGame",Getter(0x0600008f,"InGame",typeof(bool))); Bind("Constructing",Getter(0x06000090,"ConstructingOnly",typeof(bool)));
                Bind("Mouse",Getter(0x06000091,"MouseState",typeof(int))); Bind("Skip",Getter(0x06000093,"SkipOriginal",typeof(bool)));
            }
            return Expression.Lambda<Func<object,S4Event>>(Expression.MemberInit(Expression.New(typeof(S4Event)),members),p).Compile();
        }
        internal IDisposable SubscribeSdk(bool placement,Action<object> receive)
        {
            var m=typeof(S4GarrisonBindings).GetMethod(nameof(Subscribe),BindingFlags.NonPublic|BindingFlags.Static).MakeGenericMethod(placement?placementArgs:startedArgs);
            return (IDisposable)m.Invoke(null,new[]{placement?placementHook:startedHook,receive});
        }
        private static IDisposable Subscribe<T>(object hook,Action<object> receive) where T:EventHookBase
            => ((R3EventHook<T>)hook).Observable.Subscribe(value=>receive(value));

        internal void OpenMenu() { Context(false); ViewModelReadiness.ReadLoaded().HUDmain.NewBuildScreenCastle(false); }
        internal bool AcquireOwner()
        {
            Context(false); var d=tick.GetValue(null) as Delegate;
            if(d==null) return false;
            Require(d.GetInvocationList().Length==1 && d.Method.Module==garrison && d.Method.MetadataToken==callback.MetadataToken &&
                d.Target!=null && d.Target.GetType()==closure,"Exact retained driver/closure ownership differs");
            object b=capturedButton.GetValue(d.Target), a=capturedAction.GetValue(d.Target);
            Require(b!=null && b.GetType()==buttonType && a!=null && a.GetType()==actionType &&
                ReferenceEquals(buttonPlacement.GetValue(b),a),"Actual retained button/action chain differs");
            object n=actionPlacement.GetValue(a);
            Require(n!=null && n.GetType()==nativeType,"Actual native placement owner differs");
            var vm=ViewModelReadiness.ReadLoaded();
            var h=hud.GetValue(b) as CrusaderDE.HUD_Main;
            var grid=menu.GetValue(b) as Grid; var c=custom.GetValue(b) as Button; var s=stone.GetValue(b) as Button;
            if(h==null || grid==null || c==null || s==null) return false;
            Require(ReferenceEquals(h,vm.HUDmain) && ReferenceEquals(grid,h.FindName("BuildMenuGrid")) &&
                ReferenceEquals(s,h.FindName("ButtonBuildStoneBarracks")) && grid.Children.Contains(c),"Current HUD/namescope/menu membership differs");
            Require(Equals(c.Tag,"Imperial Garrison") && Equals(c.CommandParameter,"STRUCT_BARRACKS_STONE") &&
                Equals(s.CommandParameter,"STRUCT_BARRACKS_STONE") && s.Command!=null,"Actual current button/command identity differs");
            if((bool)failed.GetValue(b) || !(bool)visible.Invoke(b,null) || !(bool)four.Invoke(b,null) ||
                !c.IsEnabled || !c.IsHitTestVisible || c.Visibility!=Visibility.Visible) return false;
            if(owner!=null) Require(ReferenceEquals(owner,b) && ReferenceEquals(action,a) && ReferenceEquals(native,n) &&
                ReferenceEquals(actualHud,h) && ReferenceEquals(actualMenu,grid) && ReferenceEquals(actualCustom,c) && ReferenceEquals(actualStone,s) &&
                ReferenceEquals(driver.Target,d.Target),"Previously admitted live owner changed");
            driver=d; owner=b; action=a; native=n; actualHud=h; actualMenu=grid; actualCustom=c; actualStone=s;
            return true;
        }
        internal void Context(bool requireMenu)
        {
            Require(Thread.CurrentThread.ManagedThreadId==thread,"S4 UI/action call left its main-thread owner");
            var vm=ViewModelReadiness.ReadLoaded(); var d=global::Director.instance;
            Require(vm!=null && vm.HUDmain!=null && global::MainControls.instance!=null && global::LineDrawing.instance!=null &&
                global::EditorDirector.instance!=null && d!=null && d.SimRunning && !d.Paused && !d.MultiplayerGame &&
                vm.IsMapEditorMode && vm.MEMode==1 && vm.Show_HUD_Main,"Initialized single-player editor owners/context unavailable");
            int p=global::EditorDirector.instance.ActivePlayerID;
            Require(p>=1 && p<=8 && (Player==0 || Player==p),"Active editor owner changed"); Player=p;
            Require((bool)mapperAvailable.Invoke(null,null) && (bool)barracksAvailable.Invoke(null,null),"SDK capabilities did not survive startup");
            if(requireMenu) Require(vm.SubMode==10 && vm.buildScreenID==1 && AcquireOwner(),"Current admitted four-button menu is unavailable");
        }
        internal bool Arm(bool garrisonButton) { Context(true); return (bool)(garrisonButton?place:crusader).Invoke(owner,null); }
        internal void Reset() { Context(true); global::MainControls.instance.StopAllPlacement(); }
        internal bool IsCustom(uint global,int player)
        { Require(global<=int.MaxValue,"Current production identity API cannot accept this global id"); return (bool)isCustom.Invoke(native,new object[]{(int)global,player}); }
        internal int Ordinary(int player) => (int)ordinary.Invoke(native,new object[]{player});
        internal void NativeContext()
        {
            Require(Monitor.IsEntered(run.EngineLock),"Native admission/readback left the engine-lock owner");
            Require(!SHCDESE.API.GameNetworkAPI.IsMultiplayerGame(),"Native network state is not a single-player editor session");
        }
        private void QualifyManagedBodies()
        {
            Module m=managed;
            Il(Method(m,0x060005a0,"MainControls","StopAllPlacement",typeof(void),false),"7d6eadcb91f0384261fae090836f41aca018bb1a8d99ab022d08610229d8ec6c");
            Il(Method(m,0x06001b95,"CrusaderDE.HUD_Main","NewBuildScreenCastle",typeof(void),false,typeof(bool)),"329928f32ee13d24f34bad359138822006e22f1c9132654bd93d5d71cbe036a6");
            Il(Method(m,0x06000106,"EngineInterface","PlaceMapperItem",typeof(void),true,typeof(int),typeof(int),typeof(int),typeof(int),typeof(int),typeof(bool),typeof(bool),typeof(int)),"8e45e0171d7454243d65bd6176ce1a7052dde4bf8f54049e81c7b626f4c37041");
            Field(m,0x04000a0e,"CrusaderDE.MainViewModel","HUDmain",typeof(CrusaderDE.HUD_Main),false,false);
            Field(m,0x04000a03,"CrusaderDE.MainViewModel","instance",typeof(CrusaderDE.MainViewModel),true,false);
            Field(m,0x04000a2f,"CrusaderDE.MainViewModel","buildScreenID",typeof(int),false,false);
            Field(m,0x04000a32,"CrusaderDE.MainViewModel","SubMode",typeof(int),false,false);
            Field(m,0x04000a39,"CrusaderDE.MainViewModel","IsMapEditorMode",typeof(bool),false,false);
            Method(m,0x06000eeb,"CrusaderDE.MainViewModel","get_MEMode",typeof(int),false);
            Method(m,0x06001008,"CrusaderDE.MainViewModel","get_Show_HUD_Main",typeof(bool),false);
            Method(m,0x06000581,"MainControls","get_CurrentAction",typeof(int),false);
            Method(m,0x06000585,"MainControls","get_CurrentSubAction",typeof(int),false);
        }
        private void Il(MethodInfo method,string expected)
        {
            string serialized=expected;
            if(method.Module==managed)
            {
                switch(expected)
                {
                    case "7d6eadcb91f0384261fae090836f41aca018bb1a8d99ab022d08610229d8ec6c": serialized="b4abb61f5786d56fabf22169377618bfd1bf62cca5ebdf74e1968f22f307269e"; break;
                    case "329928f32ee13d24f34bad359138822006e22f1c9132654bd93d5d71cbe036a6": serialized="9010d7925198c1604bce57f3c0c929f0648ab99b7a8fc4327462b3fc32e7e55f"; break;
                    case "8e45e0171d7454243d65bd6176ce1a7052dde4bf8f54049e81c7b626f4c37041": serialized="911913e86b04606e68a66b81dbafbfe69a61d240643441208d1e87b05f99f5ea"; break;
                    default: throw new InvalidOperationException("Unqualified canonical game body: "+method.Name);
                }
            }
            byte[] code=method.GetMethodBody()?.GetILAsByteArray(); Require(code!=null,"Managed body absent: "+method.Name);
            string actual;
            using(var sha=System.Security.Cryptography.SHA256.Create())
                actual=BitConverter.ToString(sha.ComputeHash(code)).Replace("-","").ToLowerInvariant();
            run.Ev.Json("type","s4-managed-body-observation","method",method.Name,"runtimeToken",method.MetadataToken,
                "canonicalSha256",expected,"serializedExpectedSha256",serialized,"actualSha256",actual,"bytes",code.Length,
                "scope","Exact method-body hash only; canonical full-image disk pin retained; this does not hash the loaded image.");
            Require(actual==serialized,"Raw serialized managed IL differs: "+method.Name);
        }
        private void QualifyNamedReadbackSurface()
        {
            Module m=typeof(SHCDESE.Interop.GameBuilding).Module; Type t=typeof(SHCDESE.Interop.GameBuilding);
            string[] names={"r_AliveState","r_BuildingType","r_PlayerIdOwner","r_GlobalId","r_TilePositionXBegin","r_TilePositionYBegin","r_OccupyTileGridSize","r_StoneQuarry_StockPileBuildingId"};
            int[] tokens={0x04000692,0x04000693,0x04000695,0x04000696,0x0400069d,0x0400069e,0x040006a1,0x040006cf};   // unchanged in both reviewed SE cohorts
            Type[] types={typeof(SHCDESE.Interop.Enums.AliveState),typeof(SHCDESE.Interop.eStructs),typeof(ushort),typeof(uint),typeof(ushort),typeof(ushort),typeof(uint),typeof(ushort)};
            for(int i=0;i<names.Length;i++) Field(m,tokens[i],t.FullName,names[i],types[i],false,false);
            Type buildings=typeof(SHCDESE.API.GameBuildingManagerAPI), tiles=typeof(SHCDESE.API.GameTileManagerAPI);
            Method(m,0x06000a2a,buildings.FullName,"GetBuildingsAsSpan",typeof(Span<SHCDESE.Interop.GameBuilding>),false);
            Method(m,0x06000a2b,buildings.FullName,"TryGetBuildingById",typeof(bool),false,typeof(int),t.MakePointerType().MakeByRefType());
            Method(m,0x06000c91,tiles.FullName,"GetCurrentMapSize",typeof(int),false);
            Method(m,0x06000c8e,tiles.FullName,"GetTileId",typeof(int),false,typeof(int),typeof(int));
            Method(m,0x06000ca2,tiles.FullName,"GetTileBuildingId",typeof(ushort),false,typeof(int));
            Method(m,0x06000caa,tiles.FullName,"IsTileWalkableAndUnoccupied",typeof(bool),false,typeof(int));
            Method(m,0x06000cab,tiles.FullName,"IsTileInsideMapBounds",typeof(bool),false,typeof(int),typeof(int));
            Method(m,0x06000cac,tiles.FullName,"IsValidTileId",typeof(bool),false,typeof(int));
            MethodInfo network=typeof(SHCDESE.API.GameNetworkAPI).GetMethod("IsMultiplayerGame",Declared);
            Require(network!=null && network.IsPublic && network.IsStatic && network.ReturnType==typeof(bool) &&
                network.GetParameters().Length==0,"Published native network-state getter differs");
            // These are the current production SDK's named identity/footprint and
            // linked-training-ground roles; no N-fields, offsets or End fields.
        }
        private void QualifyEventsAndNoesis()
        {
            Module se=typeof(EventHookBase).Module;
            Method(se,0x06000520,typeof(EventHookBase).FullName,"get_Phase",typeof(EventHookPhase),false);
            Type hooks=typeof(BuildingR3EventHooks);
            Field(se,0x04002880,hooks.FullName,"OnBuildingSpawn",typeof(R3EventHook<SHCDESE.EventAPI.Buildings.BuildingSpawnEventArgs>),true,true);
            Field(se,0x04002883,hooks.FullName,"OnBuildStructure",typeof(R3EventHook<SHCDESE.EventAPI.Buildings.BuildStructureEventArgs>),true,true);
            Field(se,0x0400288b,hooks.FullName,"OnPlacementValidation",typeof(R3EventHook<SHCDESE.EventAPI.Buildings.BuildingPlacementValidationEventArgs>),true,true);
            // Callback properties are declared public scalar getters on the
            // hash/MVID-pinned types, not reflection-invoked in callbacks.
            void Getter(Type type,string name,Type result)
            {
                var p=type.GetProperty(name,Declared); var g=p?.GetGetMethod();
                Require(g!=null && !g.IsStatic && g.ReturnType==result && g.GetParameters().Length==0,"Declared event getter differs: "+type.FullName+"."+name);
            }
            Type spawn=typeof(SHCDESE.EventAPI.Buildings.BuildingSpawnEventArgs), build=typeof(SHCDESE.EventAPI.Buildings.BuildStructureEventArgs), validation=typeof(SHCDESE.EventAPI.Buildings.BuildingPlacementValidationEventArgs);
            foreach(var t in new[]{spawn,build,validation}) foreach(string n in new[]{"PlayerId","TileX","TileY"}) Getter(t,n,typeof(int));
            Getter(spawn,"Building",typeof(SHCDESE.Interop.eStructs)); Getter(spawn,"BuildingScale",typeof(int)); Getter(spawn,"ReturnValue",typeof(long));
            Getter(build,"Mappers",typeof(SHCDESE.Interop.eMappers)); Getter(build,"BuildingScaleUnknown",typeof(int)); Getter(build,"IsFree",typeof(bool));
            Method(se,0x0600088f,build.FullName,"get_Unknown1",typeof(int),false);
            Getter(validation,"Mappers",typeof(SHCDESE.Interop.eMappers)); Getter(validation,"Unknown1",typeof(int)); Getter(validation,"ForceBlockPlacementState",typeof(bool));
            Module noesisModule=typeof(Grid).Module;
            Method(noesisModule,0x06001214,"Noesis.FrameworkElement","FindName",typeof(object),false,typeof(string));
            Method(noesisModule,0x06002d25,"Noesis.Panel","get_Children",typeof(UIElementCollection),false);
            Require(typeof(UIElementCollection).GetMethod("Contains",new[]{typeof(UIElement)})?.MetadataToken==0x0600087e,"Noesis collection membership differs");
            Method(noesisModule,0x06000b6c,"Noesis.ButtonBase","get_Command",typeof(System.Windows.Input.ICommand),false);
            Method(noesisModule,0x06000b77,"Noesis.ButtonBase","get_CommandParameter",typeof(object),false);
            Method(noesisModule,0x06001274,"Noesis.FrameworkElement","get_Tag",typeof(object),false);
            Method(noesisModule,0x0600389d,"Noesis.UIElement","get_IsEnabled",typeof(bool),false);
            Method(noesisModule,0x060038a0,"Noesis.UIElement","get_IsHitTestVisible",typeof(bool),false);
            Method(noesisModule,0x060038bd,"Noesis.UIElement","get_Visibility",typeof(Visibility),false);
        }
    }
}
