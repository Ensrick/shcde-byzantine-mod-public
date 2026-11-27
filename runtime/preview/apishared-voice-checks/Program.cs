// ApiSharedVoiceChecks <APIShared.dll> <game folder>
// Binds the production ApiSharedVoiceRoute to the given real APIShared.dll and drives APIShared's own registry and
// internal UnitVoiceEvents.Dispatch with constructed contexts (internal constructors, by reflection). Proves member
// binding, the readiness gate, one real registration, the Troop.Dispatcher filter, veto/playback semantics and
// fault isolation. Does not prove native capture, Unity playback, audibility or in-game speaker identity.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using ByzantinePreview;

internal static class Program
{
    private static int pass, fail;
    private static void Check(bool ok, string what) { if (ok) pass++; else { fail++; Console.WriteLine("FAIL " + what); } }

    private static int Main(string[] args)
    {
        if (args.Length < 2) { Console.Error.WriteLine("usage: ApiSharedVoiceChecks <APIShared.dll> <game folder>"); return 1; }
        string dll = Path.GetFullPath(args[0]), game = args[1];
        var search = new[] { Path.GetDirectoryName(dll), Path.Combine(game, "BepInEx", "core"),
            Path.Combine(game, "BepInEx", "plugins", "000shcdese"), Path.Combine(game, "Stronghold Crusader Definitive Edition_Data", "Managed") };
        AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
        {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string dir in search) { string path = Path.Combine(dir, name); if (File.Exists(path)) return Assembly.LoadFrom(path); }
            return null;
        };

        Check(ApiSharedVoiceRoute.FindLoaded() == null, "APIShared absent: FindLoaded is null, so Preview keeps its native route");
        Check(ApiSharedVoiceRoute.TryCreate(null, r => null, (r, p) => { }, null, out string absent) == null && absent == "APIShared is not loaded", "absent APIShared refused: " + absent);

        Assembly api = Assembly.LoadFrom(dll);
        Console.WriteLine($"APIShared under test: {api.GetName().Version} ({dll}), SHA-256 {Sha(dll)}");
        Check(ApiSharedVoiceRoute.FindLoaded() == api, "FindLoaded finds the loaded APIShared assembly by name");
        if (api.GetType("APIShared.Audio.UnitVoiceEvents", false) == null)
        {
            // An APIShared older than 0.47 (the installed 0.9.2): no broker, Preview keeps its native route.
            Check(ApiSharedVoiceRoute.TryCreate(api, r => "x", (r, p) => { }, null, out string old) == null && old.Contains("needs 0.47.0 or newer"),
                "APIShared without UnitVoiceEvents is refused, so Preview keeps its native route: " + old);
            return Finish();
        }

        var routed = new List<ApiSharedVoiceRoute.Request>();
        var played = new List<string>();
        var warnings = new List<string>();
        Func<ApiSharedVoiceRoute.Request, string> answer = r => null;
        Action<ApiSharedVoiceRoute.Request, string> player = (r, p) => played.Add(p);
        var route = ApiSharedVoiceRoute.TryBind(api, r => { routed.Add(r); return answer(r); }, (r, p) => player(r, p), warnings.Add, out string bindReason);
        Check(route != null, "every member binds against this APIShared: " + bindReason);
        if (route == null) return Finish();
        Check(!route.SourceReady(out string notReady) && notReady.StartsWith("Troop.Dispatcher unavailable", StringComparison.Ordinal),
            "offline the Troop.Dispatcher source is not ready, so TryCreate falls back to the native route: " + notReady);
        Check(ApiSharedVoiceRoute.TryCreate(api, r => null, (r, p) => { }, null, out string createReason) == null && createReason == notReady,
            "TryCreate refuses while the source is unavailable and registers nothing");
        Check(route.TryRegister(out string registerReason), "real registration accepted: " + registerReason);
        var twin = ApiSharedVoiceRoute.TryBind(api, r => "twin", (r, p) => { }, null, out _);
        Check(twin != null && !twin.TryRegister(out string duplicate) && duplicate.Contains("registration refused"),
            "APIShared's registry refuses a second ByzantinePreview/byzantine.speech registration");

        Type events = api.GetType("APIShared.Audio.UnitVoiceEvents", true);
        Type preType = api.GetType("APIShared.Audio.UnitVoicePreEventArgs", true);
        MethodInfo dispatch = events.GetMethods(BindingFlags.NonPublic | BindingFlags.Static).Single(m => m.Name == "Dispatch");
        int originals = 0;
        object playback = typeof(Program).GetMethod(nameof(Wrap), BindingFlags.NonPublic | BindingFlags.Static)
            .MakeGenericMethod(preType).Invoke(null, new object[] { (Action<object>)(_ => originals++) });
        void Dispatch(object context) => dispatch.Invoke(null, new[] { context, playback, null });

        object ctx = Context(api, "Troop.Dispatcher", 25, 1, @"fx\speech\Pike_s1.wav", 3, true, false);
        answer = r => "hoplitevoice://Hoplite_s1.wav";
        Dispatch(ctx);
        Check(routed.Count == 1 && played.SequenceEqual(new[] { "hoplitevoice://Hoplite_s1.wav" }) && originals == 0 && route.Routed == 1,
            $"replacement vetoes the original presentation and plays the routed path once (routed={routed.Count}, played={played.Count}, originals={originals})");
        var seen = routed.Last();
        Check(seen.RequestedUnitType == 25 && seen.OriginalPath == @"fx\speech\Pike_s1.wav" && seen.Channel == 3 &&
              seen.IgnoreSpeechMuting && !seen.IgnorePauseState && seen.Situation == ApiSharedVoiceRoute.SelectionSituation && seen.SourceKey == "Troop.Dispatcher",
            "request copies unit type, original path, channel, muting/pause flags, Selection situation and source key exactly");

        answer = r => null;
        Dispatch(Context(api, "Troop.Dispatcher", 25, 2, @"fx\speech\Pike_m1.wav", 1, false, true));
        Check(routed.Count == 2 && played.Count == 1 && originals == 1 && route.Kept == 1, "no route keeps the original exactly once");
        Check(routed.Last().Situation == 2 && routed.Last().IgnorePauseState, "Move situation and pause flag pass through");

        Dispatch(Context(api, "Recruitment.European", 25, 0, @"fx\speech\Pike_r1.wav", 1, false, false));
        Check(routed.Count == 2 && originals == 2, "other source families never reach the rule (selection filter is APIShared's own)");

        Dispatch(Context(api, "Troop.Dispatcher", null, 1, @"fx\speech\Pike_s2.wav", 1, false, false));
        Check(routed.Count == 2 && originals == 3 && route.UnknownType == 1, "unknown requested unit type keeps the original");

        answer = r => throw new InvalidOperationException("router test fault");
        Dispatch(Context(api, "Troop.Dispatcher", 25, 1, @"fx\speech\Pike_s3.wav", 1, false, false));
        Check(originals == 4 && played.Count == 1 && route.Faults == 1 && warnings.Any(w => w.Contains("router test fault")),
            "a routing fault keeps the native line and is reported");

        answer = r => "byzantinevoice://Sword_|Varangian_s1.wav";
        player = (r, p) => throw new InvalidOperationException("player test fault");
        Dispatch(Context(api, "Troop.Dispatcher", 22, 1, @"fx\speech\sword_s1.wav", 1, false, false));
        Check(originals == 4 && route.Faults == 2, "a playback fault after the veto is reported and never doubles the line with the original");
        player = (r, p) => played.Add(p);

        route.Disable();
        int before = routed.Count;
        Dispatch(Context(api, "Troop.Dispatcher", 25, 1, @"fx\speech\Pike_s1.wav", 1, false, false));
        Check(routed.Count == before && originals == 5, "Disable stops the rule; the original plays");
        return Finish();
    }

    private static Action<T> Wrap<T>(Action<object> inner) => x => inner(x);

    private static object Context(Assembly api, string sourceKey, int? requested, int situation, string path, int channel, bool muting, bool pause)
    {
        Type sourceType = api.GetType("APIShared.Audio.UnitVoiceSource", true);
        Type situationType = api.GetType("APIShared.Audio.UnitVoiceSituation", true);
        Type evidenceType = api.GetType("APIShared.Audio.UnitVoiceEvidence", true);
        Type contextType = api.GetType("APIShared.Audio.UnitVoiceContext", true);
        object source = sourceType.GetConstructors(BindingFlags.NonPublic | BindingFlags.Instance).Single(c => c.GetParameters().Length == 9)
            .Invoke(new object[] { 1, 1, requested, "pikeman", Path.GetFileName(path).ToLowerInvariant(), Enum.ToObject(situationType, situation),
                Enum.GetValues(evidenceType).GetValue(0), 7L, sourceKey });
        return contextType.GetConstructors(BindingFlags.NonPublic | BindingFlags.Instance).Single(c => c.GetParameters().Length == 10)
            .Invoke(new object[] { source, path, 1L, channel, 1f, muting, pause, "en-US", "EnglishSpeech", null });
    }

    private static string Sha(string path)
    {
        using (var sha = System.Security.Cryptography.SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-", "").ToLowerInvariant();
    }

    private static int Finish()
    {
        Console.WriteLine($"{(fail == 0 ? "PASS" : "FAIL")} {pass} checks passed, {fail} failed");
        return fail == 0 ? 0 : 1;
    }
}
