using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Emit;
using System.Reflection.PortableExecutable;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Loader;
using System.Security.Cryptography;
using BepInEx.Logging;
using RedBird.Abstractions.Hooks;
using RedBird.Abstractions.Hooks.Transaction;
using RedBird.Backends.NativeX64;
using RedBird.Core.Memory;
using RedBird.X64.Hooks.Transaction;
using SHCDESE.API;
using SHCDESE.API.Components.Timer;
using SHCDESE.Detours;
using SHCDESE.Interop;

// All mutation is private to this short-lived offline process. Real production
// constructors/subscribers and SE wrappers execute; game globals are represented
// by explicit fixture memory and native leaf functions, never a running game.
public sealed unsafe class StartupFixture : IDisposable
{
    public readonly Assembly Candidate;
    public readonly IntPtr ImageBase;
    public readonly byte[] Image;
    public readonly GameUnitManagerAPI UnitsAPI;
    public readonly StrongholdFrameProvider Frames = new StrongholdFrameProvider();
    public readonly ManualLogSource Log = new ManualLogSource("offline_fire_startup");
    public readonly object Placement;
    public readonly object Identities;
    public readonly object FireVariant;
    public readonly string NativeHash;
    public readonly IntPtr PlannerData;
    public readonly IntPtr IgnitionData, ProjectileData;
    public long IgnitionCalls => Marshal.ReadInt32(IgnitionData,8);
    public long ProjectileCalls => Marshal.ReadInt32(ProjectileData,8);
    public readonly MethodInfo ProjectileWrapper;
    private readonly ScanRegion region;
    private readonly HookTransaction plannerTransaction;
    private readonly IntPtr rows;
    private bool plannerWritten;
    public long PlannerReturn { get => Marshal.ReadInt64(PlannerData); set => Marshal.WriteInt64(PlannerData,value); }
    public long PlannerCalls => Marshal.ReadInt32(PlannerData,8);
    public bool PlannerProducesPath { get=>Marshal.ReadInt32(PlannerData,40)!=0; set=>Marshal.WriteInt32(PlannerData,40,value?1:0); }
    public (IntPtr Manager,int Unit,int X,int Y,int Flags) LastPlannerArgs => (new IntPtr(Marshal.ReadInt64(PlannerData,16)),Marshal.ReadInt32(PlannerData,24),Marshal.ReadInt32(PlannerData,28),Marshal.ReadInt32(PlannerData,32),Marshal.ReadInt32(PlannerData,36));
    public const BindingFlags Fields = BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.Instance | BindingFlags.Static;
    [DllImport("kernel32", SetLastError=true)] private static extern IntPtr VirtualAlloc(IntPtr address, UIntPtr size, uint type, uint protect);
    [DllImport("kernel32")] private static extern bool VirtualFree(IntPtr address, UIntPtr size, uint type);


    // Opt-in callback accounting fixture. No default constructor, mapped image,
    // HookTransaction, SE Original, plugin constructor or default teardown runs.
    private bool recordOnly, recordDisposed;
    private System.Collections.Generic.List<Action> recordRestore;
    private IntPtr recordUnits, recordProjectiles;
    public object RecordSyncRoot { get; private set; }
    public GameProjectileManagerAPI RecordProjectileAPI { get; private set; }

    public static StartupFixture CreateRecordOnly(string game, string candidate)
    {
        var f = (StartupFixture)RuntimeHelpers.GetUninitializedObject(typeof(StartupFixture));
        f.recordOnly = true;
        f.recordRestore = new System.Collections.Generic.List<Action>();
        try
        {
            static string Hash(string path) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(path))).ToLowerInvariant();
            if (Hash(typeof(object).Assembly.Location) != "244401a6d0b58b4c93fca78cc96a8b46916f401438c14246e6076adf1c05385a")
                throw new InvalidOperationException("Record-only fixture requires pinned NET9.0.13 CoreLib.");
            if (Hash(typeof(GameUnitManagerAPI).Assembly.Location) != "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175" ||
                Hash(Path.Combine(game, "BepInEx/plugins/000shcdese/SHCDESE.dll")) != "577f9aab5de504be0bfa2193c7deb734b26076ecbbaf0a408fc9abc4cc5e7175")
                throw new InvalidOperationException("Record-only fixture requires exact installed SE577.");
            if (Hash(candidate) != "ee793d47f01f9df9ae3bbc2a388e86181fb126e4d34f01aa01b0561697375bc7")
                throw new InvalidOperationException("Record-only fixture identity owner changed.");
            string sdkPath = Path.Combine(game, "BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll");
            if (Hash(sdkPath) != "ed3b4af6f37c7325a32d5561d0310a3136ae7827da0e9c077894d78175d95bd0")
                throw new InvalidOperationException("Record-only fixture SDK changed.");
            var sdk = AssemblyLoadContext.Default.LoadFromAssemblyPath(sdkPath);
            f.RecordSyncRoot = sdk.GetType("ByzantineSdk.GameSimulationAPI", true).GetProperty("SyncRoot", Fields).GetValue(null);
            if (f.RecordSyncRoot == null) throw new InvalidOperationException("Missing actual SDK lock.");
            var gameAssembly = AssemblyLoadContext.Default.LoadFromAssemblyName(new AssemblyName("Assembly-CSharp"));
            var mp = gameAssembly.GetType("Platform_Multiplayer", true);
            if ((bool)mp.GetProperty("MPGameActive", Fields).GetValue(null)) throw new InvalidOperationException("MP must be false.");
            if (!ReferenceEquals(gameAssembly.GetType("Director", true).GetField("instance", Fields).GetValue(null), null))
                throw new InvalidOperationException("Director must be genuinely null.");
            if (GameNetworkAPI.IsMultiplayerGame()) throw new InvalidOperationException("Network guard must remain false.");

            Set(f, nameof(Candidate), AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.GetFullPath(candidate)));
            Set(f, nameof(Log), new ManualLogSource("offline_actual_ordnance_callback"));
            if (typeof(ManualLogSource).GetField("LogEvent", Fields).GetValue(f.Log) != null)
                throw new InvalidOperationException("Fixture logger must be unregistered and have no listeners.");
            f.recordUnits = Marshal.AllocHGlobal(checked(sizeof(GameUnit) * 128));
            new Span<byte>((void*)f.recordUnits, checked(sizeof(GameUnit) * 128)).Clear();
            f.recordProjectiles = Marshal.AllocHGlobal(checked(sizeof(GameProjectile) * 128));
            new Span<byte>((void*)f.recordProjectiles, checked(sizeof(GameProjectile) * 128)).Clear();
            var unitAPI = (GameUnitManagerAPI)RuntimeHelpers.GetUninitializedObject(typeof(GameUnitManagerAPI));
            Set(unitAPI, "_unitArray", new SimpleNativeArray<GameUnit>((byte*)f.recordUnits, 128, false, false));
            Set(f, nameof(UnitsAPI), unitAPI);
            f.SupplyRecordLazy(unitAPI);
            f.RecordProjectileAPI = (GameProjectileManagerAPI)RuntimeHelpers.GetUninitializedObject(typeof(GameProjectileManagerAPI));
            Set(f.RecordProjectileAPI, "_projectileArray", new SimpleNativeArray<GameProjectile>((byte*)f.recordProjectiles, 128, false, false));
            f.SupplyRecordLazy(f.RecordProjectileAPI);
            Set(f, nameof(Placement), RuntimeHelpers.GetUninitializedObject(f.Candidate.GetType("ByzantineUnits.UnitPlacement", true)));
            Set(f, nameof(Identities), Activator.CreateInstance(f.Candidate.GetType("ByzantineUnits.UnitIdentities", true), true));
            Set(f.Placement, "engineLock", f.RecordSyncRoot);
            Set(f.Placement, "identities", f.Identities);
            Set(f.Placement, "saveRegistered", true);
            var host = f.Candidate.GetType("ByzantineUnits.UnitsPlugin", true).GetField("placement", Fields);
            object previous = host.GetValue(null);
            f.recordRestore.Add(() => host.SetValue(null, previous));
            host.SetValue(null, f.Placement);
            f.RecordVanguard(10, 1010);
            return f;
        }
        catch (Exception setup)
        {
            try { f.DisposeRecordOnly(); }
            catch (Exception cleanup) { throw new AggregateException("Record-only setup and restoration failed.", setup, cleanup); }
            throw;
        }
    }

    private void SupplyRecordLazy<T>(T supplied)
    {
        object lazy = typeof(T).GetField("_lazy", Fields).GetValue(null);
        var type = lazy.GetType();
        if ((bool)type.GetProperty("IsValueCreated").GetValue(lazy)) throw new InvalidOperationException("Manager Lazy already evaluated.");
        var state = type.GetField("_state", Fields); var factory = type.GetField("_factory", Fields); var value = type.GetField("_value", Fields);
        if (state == null || factory == null || value == null || state.IsInitOnly || factory.IsInitOnly || value.IsInitOnly)
            throw new InvalidOperationException("Pinned NET9 manager Lazy shape changed.");
        object oldState = state.GetValue(lazy), oldFactory = factory.GetValue(lazy), oldValue = value.GetValue(lazy);
        if (oldState == null || oldFactory == null) throw new InvalidOperationException("Manager Lazy is not an unevaluated factory.");
        recordRestore.Add(() => {
            value.SetValue(lazy, oldValue); factory.SetValue(lazy, oldFactory);
            System.Threading.Thread.MemoryBarrier(); state.SetValue(lazy, oldState);
            if (!ReferenceEquals(state.GetValue(lazy), oldState) || !ReferenceEquals(factory.GetValue(lazy), oldFactory) ||
                !ReferenceEquals(value.GetValue(lazy), oldValue)) throw new InvalidOperationException("Manager Lazy restoration failed.");
        });
        SupplyLazy(supplied); // Existing owner seam; only these two factories are supplied.
    }

    public void RecordVanguard(int slot, int global)
    {
        if (!recordOnly || recordDisposed || slot != 10 || global != 1010) throw new InvalidOperationException("Record-only unit bounds.");
        object[] lookup = { "byzantine:vanguard", null, null };
        if (!(bool)Candidate.GetType("ByzantineUnits.UnitCatalog", true).GetMethod("TryFind", Fields).Invoke(null, lookup))
            throw new InvalidOperationException("Actual Vanguard catalog entry missing.");
        var unit = Unit(slot); *unit = default;
        unit->r_GlobalId = (uint)global; unit->r_CurrentHealth = 100;
        unit->r_AliveState = SHCDESE.Interop.Enums.AliveState.IsAlive;
        unit->r_UnitChimp = (eChimps)(int)lookup[2].GetType().GetProperty("Chimp", Fields).GetValue(lookup[2]);
        unit->r_AIState = 11; unit->r_ControllableForPlayerId = 1;
        if (!(bool)Identities.GetType().GetMethod("Add", Fields).Invoke(Identities, new[] { (object)global, lookup[2] }))
            throw new InvalidOperationException("Exact Vanguard tag was not newly created.");
    }

    public void ClearRecordProjectiles()
    {
        if (!recordOnly || recordDisposed) throw new InvalidOperationException("Not an active record-only fixture.");
        new Span<byte>((void*)recordProjectiles, checked(sizeof(GameProjectile) * 128)).Clear();
    }

    public void RecordProjectile(int slot, uint global)
    {
        if (!recordOnly || recordDisposed || slot < 25 || slot > 26 || global == 0 ||
            !RecordProjectileAPI.TryGetProjectileById(slot, out GameProjectile* p) || p == null)
            throw new InvalidOperationException("Record-only projectile bounds.");
        *p = default; p->r_GlobalId = global; p->r_SourceUnitId = 10; p->r_PlayerSourceId = 1;
        p->r_ProjectileType = SHCDESE.Interop.Enums.ProjectileType.BedouinLance;
    }

    private void DisposeRecordOnly()
    {
        if (recordDisposed) return;
        recordDisposed = true;
        var errors = new System.Collections.Generic.List<Exception>();
        if (recordRestore != null) for (int i = recordRestore.Count - 1; i >= 0; i--)
            try { recordRestore[i](); } catch (Exception e) { errors.Add(e); }
        if (errors.Count != 0) throw new AggregateException("Record roots were not restored; retain buffers until process exit.", errors);
        if (recordUnits != IntPtr.Zero) { Marshal.FreeHGlobal(recordUnits); recordUnits = IntPtr.Zero; }
        if (recordProjectiles != IntPtr.Zero) { Marshal.FreeHGlobal(recordProjectiles); recordProjectiles = IntPtr.Zero; }
        // Fresh unregistered ManualLogSource owns no external handle. Do not call
        // unrelated default fixture, manager, Runtime or logger teardown methods.
    }

    public StartupFixture(string game, string candidate, string nativePath=null)
    {
        string runtimeSE=typeof(GameUnitManagerAPI).Assembly.Location;
        string installedSE=Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll");
        if(!SHA256.HashData(File.ReadAllBytes(runtimeSE)).SequenceEqual(SHA256.HashData(File.ReadAllBytes(installedSE))))
            throw new InvalidOperationException("Offline test host SE bytes differ from maintained game dependency. Rebuild the harness.");
        Candidate = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.GetFullPath(candidate));
        string native = nativePath ?? Path.Combine(game, "Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll");
        byte[] file = File.ReadAllBytes(native);
        NativeHash = Convert.ToHexString(SHA256.HashData(file));
        string pinned = (string)Candidate.GetType("ByzantineUnits.NativeGuard", true).GetField("CrusaderDllSha256", Fields).GetRawConstantValue();
        if (NativeHash != pinned) throw new InvalidOperationException("Fixture DLL does not match production native pin.");
        using var pe = new PEReader(new MemoryStream(file));
        Image = new byte[pe.PEHeaders.PEHeader.SizeOfImage];
        Array.Copy(file, Image, pe.PEHeaders.PEHeader.SizeOfHeaders);
        foreach (var section in pe.PEHeaders.SectionHeaders)
            Array.Copy(file, section.PointerToRawData, Image, section.VirtualAddress, section.SizeOfRawData);
        ImageBase = VirtualAlloc(IntPtr.Zero, (UIntPtr)Image.Length, 0x3000, 0x40);
        if (ImageBase == IntPtr.Zero) throw new System.ComponentModel.Win32Exception();
        Marshal.Copy(Image, 0, ImageBase, Image.Length);
        // Private mapped allocation has no loader filename. Populate only the
        // production hash cache after independently checking the actual file pin;
        // every constructor's image and live-site guards still execute unchanged.
        Candidate.GetType("ByzantineUnits.NativeGuard", true).GetField("loadedHash", Fields).SetValue(null, NativeHash);
        UnitsAPI = (GameUnitManagerAPI)RuntimeHelpers.GetUninitializedObject(typeof(GameUnitManagerAPI));
        Set(UnitsAPI, "_unitManager", Pointer.Box((void*)(ImageBase + 0x67E8400), typeof(GameUnitManager*)));
        Set(UnitsAPI, "_unitArray", new SimpleNativeArray<GameUnit>((byte*)(ImageBase + 0x67E8400 + 0x65c + 0x490), 128));
        SupplyLazy(UnitsAPI);
        var time = (GameTimeManagerAPI)RuntimeHelpers.GetUninitializedObject(typeof(GameTimeManagerAPI));
        Set(time, "_frameProvider", Frames);
        SupplyLazy(time);
        var tiles = (GameTileManagerAPI)RuntimeHelpers.GetUninitializedObject(typeof(GameTileManagerAPI));
        rows = Marshal.AllocHGlobal(800 * 3 * sizeof(int));
        for (int y = 0; y < 800; y++) Marshal.WriteInt32(rows, y * 12, y * 400);
        Set(tiles, "MapRowLookupTable", Pointer.Box((void*)rows, typeof(int*)));
        SupplyLazy(tiles);
        Placement = RuntimeHelpers.GetUninitializedObject(Candidate.GetType("ByzantineUnits.UnitPlacement",true));
        Identities = Activator.CreateInstance(Candidate.GetType("ByzantineUnits.UnitIdentities",true));
        Set(Placement, "engineLock", new object()); Set(Placement, "identities", Identities); Set(Placement, "saveRegistered", true);
        object[] catalog = { "byzantine:fire_siphoner", null, null };
        if (!(bool)Candidate.GetType("ByzantineUnits.UnitCatalog",true).GetMethod("TryFind", Fields).Invoke(null,catalog))
            throw new Exception("Missing actual catalog Fire Siphoner variant.");
        FireVariant = catalog[2];
        // Height is a native boundary, not the constructor's ownership guard.
        Marshal.Copy(new byte[] {0x31,0xc0,0xc3},0,ImageBase+0x6B990,3);
        PlannerData = Marshal.AllocHGlobal(64); ResetPlanner();
        region = ScanRegion.FromModule(ImageBase, "offline pinned CrusaderDE fixture");
        plannerTransaction = new HookTransaction(region, null, new HookTransactionOptions {
            FailureMode=TransactionFailureMode.RollbackAndThrow, OwnsHooks=true,
            Backend=new NativeDetourBackend(new NativeDetourOptions { SuspendThreadsDuringPatch=false }) });
        plannerTransaction.AddDetour(BulkUnitDetours.c_game_unit_issueorder_movehere_hook,
            HookTarget.FromRva(0x196280), BulkUnitDetours.c_game_unit_issueorder_movehere_hook_impl);
        Type projectileDetours=typeof(GameUnitManagerAPI).Assembly.GetType("SHCDESE.Detours.BulkProjectileDetours",true);
        IgnitionData=Marshal.AllocHGlobal(64); ProjectileData=Marshal.AllocHGlobal(64);
        PrepareLeaf(IgnitionData,0x9C120,71,true);
        // The private projectile Original is installed at a fixture-only text
        // address. The real SE wrapper/signature and subscribed Pre route run.
        PrepareLeaf(ProjectileData,0x9D000,73,false);
        AddInternalHook(projectileDetours,"c_game_spawn_fire_internal_hook","c_game_spawn_fire_internal_hook_impl",0x9C120);
        AddInternalHook(projectileDetours,"c_game_projectile_spawn_hook","c_game_projectile_spawn_hook_impl",0x9D000);
        ProjectileWrapper=projectileDetours.GetMethod("c_game_projectile_spawn_hook_impl",Fields);
        if (!plannerTransaction.Commit().IsCompleteSuccess || !BulkUnitDetours.c_game_unit_issueorder_movehere_hook.IsInstalled)
            throw new Exception("Expected actual SE planner handle did not install in fixture.");
    }
    private void PrepareLeaf(IntPtr data,int rva,long result,bool ignition)
    {
        for(int i=0;i<64;i++) Marshal.WriteByte(data,i,0); Marshal.WriteInt64(data,result);
        var bytes=new System.Collections.Generic.List<byte>(new byte[]{0x48,0xb8}); bytes.AddRange(BitConverter.GetBytes(data.ToInt64()));
        if(ignition) bytes.AddRange(new byte[]{0x89,0x48,0x10,0x89,0x50,0x14,0x44,0x89,0x40,0x18,0x44,0x89,0x48,0x1c,0x8b,0x54,0x24,0x28,0x89,0x50,0x20,0x8b,0x54,0x24,0x30,0x89,0x50,0x24});
        bytes.AddRange(new byte[]{0xff,0x40,0x08,0x48,0x8b,0x00,0xc3}); Marshal.Copy(bytes.ToArray(),0,ImageBase+rva,bytes.Count);
    }
    private void AddInternalHook(Type owner,string field,string method,int rva)
    {
        object handle=owner.GetField(field,Fields).GetValue(null); Type delegateType=handle.GetType().GetGenericArguments()[0];
        Delegate callback=owner.GetMethod(method,Fields).CreateDelegate(delegateType);
        GetType().GetMethod(nameof(AddTypedHook),Fields).MakeGenericMethod(delegateType).Invoke(this,new object[]{handle,callback,rva});
    }
    private void AddTypedHook<T>(object handle,object callback,int rva) where T:Delegate =>
        plannerTransaction.AddDetour((DetourHandle<T>)handle,HookTarget.FromRva((ulong)rva),(T)callback);
    public long ReleaseThroughSE(int source,int type) => (long)ProjectileWrapper.Invoke(null,new object[]{new NativePointer<GameProjectile>((GameProjectile*)ImageBase),source,(short)1,1,800,800,0,840,800,30,(SHCDESE.Interop.Enums.ProjectileType)type,0});
    public void ResetIgnition() { Marshal.WriteInt32(IgnitionData,8,0); }
    public (int Player,int X,int Y,int Height,int Spread,int A6) LastIgnitionArgs => (Marshal.ReadInt32(IgnitionData,16),Marshal.ReadInt32(IgnitionData,20),Marshal.ReadInt32(IgnitionData,24),Marshal.ReadInt32(IgnitionData,28),Marshal.ReadInt32(IgnitionData,32),Marshal.ReadInt32(IgnitionData,36));
    public void ResetPlanner(long result=1)
    {
        for(int i=0;i<64;i++) Marshal.WriteByte(PlannerData,i,0);
        Marshal.WriteInt64(PlannerData,result);
        Marshal.WriteInt32(PlannerData,40,1);
        if(plannerWritten) return;
        plannerWritten=true;
        // Windows x64 leaf records original args/count and returns a full Int64.
        var bytes = new System.Collections.Generic.List<byte>(new byte[]{0x48,0xb8});
        bytes.AddRange(BitConverter.GetBytes(PlannerData.ToInt64()));
        bytes.AddRange(new byte[]{0x48,0x89,0x48,0x10,0x89,0x50,0x18,0x44,0x89,0x40,0x1c,0x44,0x89,0x48,0x20,0x8b,0x54,0x24,0x28,0x89,0x50,0x24,0xff,0x40,0x08});
        // Model only the documented native planner boundary: a successful
        // Original writes the requested target tiles, planned bit and length.
        // A return value alone deliberately does not produce those observations.
        bytes.AddRange(new byte[]{0x48,0x83,0x38,0,0x7e,0}); int resultJump=bytes.Count-1;
        bytes.AddRange(new byte[]{0x83,0x78,0x28,0,0x74,0}); int pathJump=bytes.Count-1;
        bytes.AddRange(new byte[]{0x44,0x8b,0x50,0x18,0x4d,0x69,0xd2,0x90,0x04,0,0,0x4c,0x03,0xd1,
            0x66,0x45,0x89,0x82,0x44,0x07,0,0,0x66,0x45,0x89,0x8a,0x46,0x07,0,0,
            0x41,0x80,0x8a,0x4e,0x07,0,0,0x02,0x66,0x41,0xc7,0x82,0x54,0x07,0,0,0x01,0});
        bytes[resultJump]=checked((byte)(bytes.Count-resultJump-1)); bytes[pathJump]=checked((byte)(bytes.Count-pathJump-1));
        bytes.AddRange(new byte[]{0x48,0x8b,0x00,0xc3});
        Marshal.Copy(bytes.ToArray(),0,ImageBase+0x196280,bytes.Count);
    }
    public GameUnit* Unit(int id) { if (!UnitsAPI.TryGetUnitById(id,out GameUnit* u)) throw new Exception("Fixture unit ID"); return u; }
    public void Spawn(int id,int global,bool tagged=true)
    {
        var u=Unit(id); *u=default; u->r_GlobalId=(uint)global; u->r_AliveState=SHCDESE.Interop.Enums.AliveState.IsAlive;
        u->r_UnitChimp=(eChimps)(int)FireVariant.GetType().GetProperty("Chimp",Fields).GetValue(FireVariant);
        u->r_AIState=6; u->r_ControllableForPlayerId=1; u->r_CurrentWorldPositionX=800; u->r_CurrentWorldPositionY=800;
        if(tagged) Identities.GetType().GetMethod("Add",Fields).Invoke(Identities,new[]{(object)global,FireVariant});
    }
    public object CreateFlames(string root) => Activator.CreateInstance(Candidate.GetType("ByzantineUnits.FireSiphonerFlames",true), Fields,null,new[]{Log,Placement,root},null);
    public object CreateCombat(object flames)
    {
        Type type=Candidate.GetType("ByzantineUnits.FireSiphonerCombat",true);
        var ctor=type.GetConstructors(Fields).Single(c=>c.GetParameters().Last().ParameterType==typeof(ReadOnlySpan<byte>));
        var dm=new DynamicMethod("ConstructActualCombat",typeof(object),new[]{typeof(ManualLogSource),typeof(object),typeof(object),typeof(IntPtr),typeof(byte[])},typeof(StartupFixture).Module,true);
        ILGenerator il=dm.GetILGenerator(); il.Emit(OpCodes.Ldarg_0); il.Emit(OpCodes.Ldarg_1); il.Emit(OpCodes.Castclass,Placement.GetType());
        il.Emit(OpCodes.Ldnull); il.Emit(OpCodes.Ldarg_2); il.Emit(OpCodes.Castclass,flames.GetType()); il.Emit(OpCodes.Ldarg_3); il.Emit(OpCodes.Ldarg_S,(byte)4);
        il.Emit(OpCodes.Newobj,typeof(ReadOnlySpan<byte>).GetConstructor(new[]{typeof(byte[])})); il.Emit(OpCodes.Newobj,ctor); il.Emit(OpCodes.Ret);
        return ((CombatFactory)dm.CreateDelegate(typeof(CombatFactory)))(Log,Placement,flames,ImageBase,Image);
    }
    private delegate object CombatFactory(ManualLogSource log,object placement,object flames,IntPtr image,byte[] bytes);
    public static void Set(object host,string field,object value) => host.GetType().GetField(field,Fields).SetValue(host,value);
    public static object Get(object host,string field) => host.GetType().GetField(field,Fields).GetValue(host);
    public static void Raise(object hook,object args) => hook.GetType().GetMethod("Raise",Fields).Invoke(hook,new[]{args});
    public void SetTick(long tick) => Candidate.GetType("ByzantineUnits.UnitSprites",true).GetField("simulationTick",Fields).SetValue(null,tick);
    public void SetMultiplayer(bool active)
    {
        Type type=AssemblyLoadContext.Default.LoadFromAssemblyName(new AssemblyName("Assembly-CSharp")).GetType("Platform_Multiplayer",true);
        FieldInfo field=type.GetField("MPGameActive",Fields);
        if(field!=null) field.SetValue(null,active);
        else type.GetProperty("MPGameActive",Fields).SetValue(null,active);
    }
    private static void SupplyLazy<T>(T instance)
    {
        object lazy=typeof(T).GetField("_lazy",Fields).GetValue(null);
        lazy.GetType().GetField("_factory",Fields).SetValue(lazy,(Func<T>)(()=>instance));
    }
    public int TickSubscriptions => ((Action<int>)Get(Frames,"OnGameTick"))?.GetInvocationList().Length ?? 0;
    public void Tick(bool paused=false)
    {
        long tick=(long)Candidate.GetType("ByzantineUnits.UnitSprites",true).GetField("simulationTick",Fields).GetValue(null);
        var state=new FrameState(checked((int)tick),tick*25000,paused);
        Frames.Tick(in state);
    }
    public void Dispose()
    {
        if (recordOnly) { DisposeRecordOnly(); return; }
        plannerTransaction?.Dispose(); region?.Dispose();
        Marshal.FreeHGlobal(PlannerData); Marshal.FreeHGlobal(rows); VirtualFree(ImageBase,UIntPtr.Zero,0x8000); Log.Dispose();
        Marshal.FreeHGlobal(IgnitionData); Marshal.FreeHGlobal(ProjectileData);
    }
}
