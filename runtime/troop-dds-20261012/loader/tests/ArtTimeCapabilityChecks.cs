// Controlled boundaries: the two SHCDESE namespace types below are test doubles
// compiled into this fixture, never the actual captured SE/game assembly.
using System;
using System.Collections.Generic;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using ByzantineTroopDds;

namespace ByzantineStartupHash
{
    public static class FastHash { public static SHA256 Create() { return SHA256.Create(); } }
}
namespace SHCDESE.API.Components.Timer
{
    public struct GameTimeStamp
    {
        public int CapturedGameTick;
        public GameTimeStamp(int tick) { CapturedGameTick = tick; }
    }
    public sealed class StrongholdFrameProvider { }
}
namespace SHCDESE.API
{
    public sealed class GameTimeManagerAPI
    {
        private static readonly Lazy<GameTimeManagerAPI> _lazy = new Lazy<GameTimeManagerAPI>(() => new GameTimeManagerAPI());
        private int _initialized;
        public static int Constructions, InstanceReads, Captures;
        public bool ThrowCapture;
        public static GameTimeManagerAPI Instance { get { InstanceReads++; return _lazy.Value; } }
        public GameTimeManagerAPI() { Constructions++; }
        public int Attempt { get { return _initialized; } set { _initialized = value; } }
        public Components.Timer.GameTimeStamp CaptureTimeStamp()
        {
            Captures++;
            if (ThrowCapture) throw new InvalidOperationException("controlled capture failure");
            return new Components.Timer.GameTimeStamp(87);
        }
    }
}

internal sealed class TimeMetadataDouble : IArtTimeMetadata
{
    public Lazy<SHCDESE.API.GameTimeManagerAPI> Lazy;
    public bool Contract = true, ThrowValidate, ThrowRead, ThrowFlag;
    public string ContractFailure = "wrong-contract";
    public int Reads, Attempts;
    public bool Validate(out string reason)
    { if (ThrowValidate) throw new InvalidOperationException(); reason = ContractFailure; return Contract; }
    public Lazy<SHCDESE.API.GameTimeManagerAPI> ReadLazy()
    { Reads++; if (ThrowRead) throw new InvalidOperationException(); return Lazy; }
    public int ReadAttempt(SHCDESE.API.GameTimeManagerAPI manager)
    { Attempts++; if (ThrowFlag) throw new InvalidOperationException(); return manager.Attempt; }
}

public static class ArtTimeCapabilityFixture
{
    private static int checks;
    private static readonly List<string> contracts = new List<string>();
    private static void Check(bool value, string contract)
    { if (!value) throw new InvalidOperationException(contract); checks++; contracts.Add(contract); }
    private static void Refuse(TimeMetadataDouble source, string contract)
    {
        Func<int> capture; string reason;
        Check(!ArtTimeCapability.TryBindCore(source, out capture, out reason) && capture == null && !string.IsNullOrEmpty(reason), contract);
    }
    private static string Quote(string value)
    { return "\"" + value.Replace("\\", "\\\\").Replace("\"", "\\\"") + "\""; }

    public static string Run()
    {
        int before = SHCDESE.API.GameTimeManagerAPI.Constructions;
        // Reproduce the unsafe Instance route as a bounded RED control; it must
        // construct the previously cold fixture manager. No real SE executes.
        SHCDESE.API.GameTimeManagerAPI unsafeManager = SHCDESE.API.GameTimeManagerAPI.Instance;
        Check(SHCDESE.API.GameTimeManagerAPI.Constructions == before + 1 && SHCDESE.API.GameTimeManagerAPI.InstanceReads == 1,
              "baseline unsafe Instance access is RED: it constructs a cold manager");
        int instanceReads = SHCDESE.API.GameTimeManagerAPI.InstanceReads;
        int factory = 0;
        var source = new TimeMetadataDouble { Lazy = new Lazy<SHCDESE.API.GameTimeManagerAPI>(() => { factory++; return new SHCDESE.API.GameTimeManagerAPI(); }) };
        Refuse(source, "cold production kernel refuses without constructing");
        Check(factory == 0 && !source.Lazy.IsValueCreated && source.Attempts == 0, "IsValueCreated precedes Value and attempt read");
        for (int i = 0; i < 3; i++) Refuse(source, "repeated cold query does not initialize");
        Check(factory == 0 && SHCDESE.API.GameTimeManagerAPI.InstanceReads == instanceReads, "no Instance fallback after cold refusals");
        foreach (string failure in new[] { "wrong-SE-hash", "wrong-corelib-hash", "wrong-MVID", "missing-field", "wrong-field-type", "wrong-field-flags", "wrong-method-signature", "wrong-source-IL" })
        {
            var bad = new TimeMetadataDouble { Contract = false, ContractFailure = failure, Lazy = source.Lazy };
            Refuse(bad, "contract refusal " + failure);
            Check(bad.Reads == 0 && factory == 0, "contract drift before lazy read " + failure);
        }
        Refuse(new TimeMetadataDouble(), "missing lazy refused");
        Refuse(new TimeMetadataDouble { ThrowValidate = true }, "metadata exception refused");
        Refuse(new TimeMetadataDouble { ThrowRead = true }, "lazy reflection exception refused");
        var entered = new ManualResetEvent(false);
        var release = new ManualResetEvent(false);
        Exception workerFailure = null;
        var partial = new TimeMetadataDouble { Lazy = new Lazy<SHCDESE.API.GameTimeManagerAPI>(() => {
            entered.Set(); release.WaitOne(); return new SHCDESE.API.GameTimeManagerAPI(); }) };
        var worker = new Thread(() => { try { var ignored = partial.Lazy.Value; } catch (Exception error) { workerFailure = error; } });
        worker.IsBackground = true;
        worker.Start();
        try
        {
            Check(entered.WaitOne(2000), "controlled partial constructor entered");
            Check(!partial.Lazy.IsValueCreated, "partial constructor not published by actual Lazy");
            Refuse(partial, "partial constructor refused without waiting/reentering");
            Check(partial.Attempts == 0, "partial constructor refusal reads no flag");
        }
        finally { release.Set(); Check(worker.Join(2000), "test-only worker released and joined"); entered.Dispose(); release.Dispose(); }
        Check(workerFailure == null && partial.Lazy.IsValueCreated, "successful factory publishes only after return");
        int thrownFactories = 0;
        var thrown = new TimeMetadataDouble { Lazy = new Lazy<SHCDESE.API.GameTimeManagerAPI>(() => { thrownFactories++; throw new InvalidOperationException(); }) };
        try { var ignored = thrown.Lazy.Value; } catch (InvalidOperationException) { }
        Check(!thrown.Lazy.IsValueCreated && thrownFactories == 1, "faulted actual Lazy remains uncreated");
        Refuse(thrown, "faulted factory refused without Value evaluation");
        Check(thrownFactories == 1, "faulted factory not retried");
        var nullValue = new TimeMetadataDouble { Lazy = new Lazy<SHCDESE.API.GameTimeManagerAPI>(() => null) };
        var unused = nullValue.Lazy.Value;
        Refuse(nullValue, "published null manager refused");
        var manager = new SHCDESE.API.GameTimeManagerAPI();
        var ready = new TimeMetadataDouble { Lazy = new Lazy<SHCDESE.API.GameTimeManagerAPI>(() => manager) };
        Check(ReferenceEquals(ready.Lazy.Value, manager), "controlled existing manager created outside query");
        Refuse(ready, "constructed flag0 refused");
        manager.Attempt = 2; Refuse(ready, "constructed flag2 refused");
        manager.Attempt = 1;
        int constructions = SHCDESE.API.GameTimeManagerAPI.Constructions;
        int captures = SHCDESE.API.GameTimeManagerAPI.Captures;
        Func<int> captureTick; string reason;
        Check(ArtTimeCapability.TryBindCore(ready, out captureTick, out reason), "existing constructed flag1 capability GREEN");
        Check(SHCDESE.API.GameTimeManagerAPI.Constructions == constructions && SHCDESE.API.GameTimeManagerAPI.Captures == captures,
              "binding creates no manager and captures no tick prematurely");
        Check(captureTick() == 87 && SHCDESE.API.GameTimeManagerAPI.Captures == captures + 1, "delegate captures controlled managed tick");
        Check(reason == ArtTimeCapability.Capability && !ArtTimeCapability.SubscriberCompletionVerified,
              "post-flag subscriber partial/failure never relabelled complete");
        manager.ThrowCapture = true;
        try { captureTick(); throw new Exception("capture swallowed"); }
        catch (InvalidOperationException) { Check(true, "later tick failure stays explicit for owner unknown accounting"); }
        Refuse(new TimeMetadataDouble { Lazy = ready.Lazy, ThrowFlag = true }, "flag reflection exception refused");
        Check(SHCDESE.API.GameTimeManagerAPI.InstanceReads == instanceReads, "all production queries avoid Instance getter");
        Func<int> runtimeCapture; string runtimeReason;
        Check(!ArtTimeCapability.TryBind(out runtimeCapture, out runtimeReason) && runtimeCapture == null,
              "real runtime guard refuses fixture assembly identity before static lazy access");
        Check(SHCDESE.API.GameTimeManagerAPI.InstanceReads == instanceReads, "runtime identity refusal has no Instance fallback");
        Type owner = typeof(SHCDESE.API.GameTimeManagerAPI);
        var flags = BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly;
        FieldInfo lazyField = owner.GetField("_lazy", flags), attemptField = owner.GetField("_initialized", flags);
        Check(RuntimeArtTimeMetadata.FieldContract(lazyField, owner, typeof(Lazy<SHCDESE.API.GameTimeManagerAPI>), FieldAttributes.Private | FieldAttributes.Static | FieldAttributes.InitOnly), "actual runtime field metadata contract positive");
        Check(!RuntimeArtTimeMetadata.FieldContract(lazyField, owner, typeof(int), FieldAttributes.Private), "actual runtime field type/flags mutation refused");
        Check(!RuntimeArtTimeMetadata.FieldContract(attemptField, typeof(string), typeof(int), FieldAttributes.Private), "actual wrong declaring type refused");
        Check(!RuntimeArtTimeMetadata.FieldContract(null, owner, typeof(int), FieldAttributes.Private), "actual missing field refused");
        MethodInfo method = owner.GetMethod("CaptureTimeStamp");
        Check(!RuntimeArtTimeMetadata.Body(method, new string('0', 64)), "actual runtime IL SHA mutation refused");
        Check(!RuntimeArtTimeMetadata.ContractBody(method, method.MetadataToken + 1, (int)method.Attributes,
              RuntimeArtTimeMetadata.Signature(method), new string('0',64)), "actual metadata token mutation refused");
        Check(!RuntimeArtTimeMetadata.ContractBody(method, method.MetadataToken, (int)method.Attributes,
              "wrong-signature", new string('0',64)), "actual method signature mutation refused");
        bool ambiguousConstructor = false;
        try { owner.GetConstructor(flags | BindingFlags.Public, null, Type.EmptyTypes, null); }
        catch (AmbiguousMatchException) { ambiguousConstructor = true; }
        Check(ambiguousConstructor, "baseline mixed Static/Instance constructor lookup is ambiguous on actual Mono");
        ConstructorInfo constructor = RuntimeArtTimeMetadata.InstanceConstructor(owner);
        Check(constructor != null && !constructor.IsStatic && constructor.DeclaringType == owner && constructor.GetParameters().Length == 0,
              "production instance-only lookup selects .ctor when .cctor is present without invoking either");
        Check(RuntimeArtTimeMetadata.InstanceConstructor(typeof(string)) == null,
              "production instance-only lookup refuses missing parameterless .ctor");
        bool mono = Type.GetType("Mono.Runtime") != null;
        bool actualCore = RuntimeArtTimeMetadata.ValidateCore();
        Check(mono ? actualCore : !actualCore, "captured game Mono corelib/lazy raw-IL contract verified only on pinned runtime");
        var names = new List<string>();
        foreach (Assembly assembly in AppDomain.CurrentDomain.GetAssemblies())
        {
            string name = assembly.GetName().Name;
            Check(!name.StartsWith("SHCDESE") && !name.StartsWith("Unity") && name != "Assembly-CSharp" && name != "BepInEx", "no actual game execution assembly loaded: " + name);
            names.Add(Quote(name));
        }
        return "{\"passed\":true,\"checks\":" + checks + ",\"real_mono\":" + (mono ? "true" : "false") +
            ",\"actual_core_contract_verified\":" + (actualCore ? "true" : "false") +
            ",\"native_game_calls\":0,\"test_only_worker_joined\":true,\"baseline_unsafe_instance_RED\":true,\"production_noncreating_GREEN\":true," +
            "\"subscriber_completion_verified\":false,\"loaded_assemblies\":[" + string.Join(",",names) + "],\"contracts\":[" +
            string.Join(",",contracts.ConvertAll(Quote)) + "]}";
    }
    public static int Main() { return 0; }
}
