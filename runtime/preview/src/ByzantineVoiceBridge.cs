using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using System;
using System.Reflection;
using System.Threading;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>
    /// Border Rider speech and families registered with ByzantineUnits' ByzantineVoiceApi.
    /// HopliteAudioRuntime keeps sole ownership of the native speech detours and asks here only for a
    /// speech line that is not an exact Hoplite's. Reflection keeps the preview usable without
    /// ByzantineUnits, which loads after this plugin, so binding is retried at each line until found.
    /// </summary>
    internal sealed unsafe class ByzantineVoiceBridge
    {
        internal const string PathPrefix = "byzantinevoice://";
        private const string ApiName = "ByzantineUnits.ByzantineVoiceApi";

        private sealed class Binding
        {
            internal Func<string, bool> Handles;
            internal Func<int, string, string> Resolve;
            internal Func<string, AudioClip> Load;
        }

        private readonly ManualLogSource log;
        private readonly object gate = new object();
        private Binding binding;
        private bool unavailable;

        internal ByzantineVoiceBridge(ManualLogSource log) { this.log = log; }

        /// <summary>
        /// The replacement token for a queued native file, or null to keep it. The speaker is the clicked
        /// unit, else the first selected live local unit of the speaking carrier, the rule the Hoplite
        /// route uses for Pikemen; the units are scanned only for a file some family handles.
        /// </summary>
        internal string Resolve(string nativeFile, int chimpType, int clickedUnit)
        {
            if (BorderRiderVoiceNames.TryMapNative(nativeFile, out _))
            {
                int rider = clickedUnit > 0 ? clickedUnit : FirstSelectedLocal(chimpType);
                return rider > 0 ? BorderRiderVoices.TryGet(log)?.Resolve(rider, nativeFile) : null;
            }
            Binding api = Bind();
            if (api == null || !api.Handles(nativeFile)) return null;
            int speaker = clickedUnit > 0 ? clickedUnit : FirstSelectedLocal(chimpType);
            return speaker > 0 ? api.Resolve(speaker, nativeFile) : null;
        }

        internal static string TokenFromPath(string path) =>
            path != null && path.StartsWith(PathPrefix, StringComparison.Ordinal) ? path.Substring(PathPrefix.Length) : null;

        /// <summary>Build the family's clip on the Unity thread; null (the line is skipped) on any failure.</summary>
        internal AudioClip LoadClip(string token)
        {
            try
            {
                if (token != null && token.StartsWith(BorderRiderVoiceNames.TokenPrefix, StringComparison.Ordinal))
                    return BorderRiderVoices.TryGet(log)?.Clip(token.Substring(BorderRiderVoiceNames.TokenPrefix.Length));
                return Bind()?.Load(token);
            }
            catch (Exception ex)
            {
                log.LogError("Byzantine voice decode failed: " + ex);
                return null;
            }
        }

        private Binding Bind()
        {
            Binding bound = Volatile.Read(ref binding);
            if (bound != null) return bound;
            lock (gate)
            {
                if (binding != null || unavailable) return binding;
                Assembly units = Array.Find(AppDomain.CurrentDomain.GetAssemblies(),
                    a => string.Equals(a.GetName().Name, "ByzantineUnits", StringComparison.Ordinal));
                if (units == null) return null;
                try
                {
                    Type api = units.GetType(ApiName, throwOnError: false)
                        ?? throw new MissingMemberException(ApiName);
                    bound = new Binding
                    {
                        Handles = Create<Func<string, bool>>(api, "Handles", typeof(string)),
                        Resolve = Create<Func<int, string, string>>(api, "Resolve", typeof(int), typeof(string)),
                        Load = Create<Func<string, AudioClip>>(api, "LoadClip", typeof(string)),
                    };
                    Volatile.Write(ref binding, bound);
                    log.LogInfo("Voice families from ByzantineUnits connected to the exact speech route.");
                    return bound;
                }
                catch (Exception ex)
                {
                    unavailable = true;
                    log.LogWarning("Voice API of ByzantineUnits unavailable; its units keep native speech. " + ex.Message);
                    return null;
                }
            }
        }

        private static T Create<T>(Type api, string name, params Type[] parameters) where T : Delegate
        {
            MethodInfo method = api.GetMethod(name, BindingFlags.Public | BindingFlags.Static, null, parameters, null)
                ?? throw new MissingMethodException(ApiName, name);
            return (T)Delegate.CreateDelegate(typeof(T), method);
        }

        private static int FirstSelectedLocal(int chimpType)
        {
            Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
            int owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            for (int index = 0; index < units.Length; index++)
            {
                ref GameUnit unit = ref units[index];
                if ((int)unit.r_AliveState == 2 && (int)unit.r_UnitChimp == chimpType &&
                    (ushort)unit.r_UnitSelected != 0 && (ushort)unit.r_IsKilledByProjectile == 0 &&
                    ((byte)unit.r_ControllableForPlayerId | ((byte)(unit.r_ControllableForPlayerId >> 8) << 8)) == owner) return index + 1;
            }
            return 0;
        }
    }
}
