using BepInEx.Logging;
using MonoMod.RuntimeDetour;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using UnityEngine;

namespace ByzantinePreview
{
    /// <summary>
    /// Exact-tagged Hoplite speech. The native selection/generation/queue chain fixes the speaker
    /// *before* DE's async speech playback; a later selection change cannot give an ordinary
    /// Pikeman the Hoplite voice. Native hooks fail closed if another mod owns an entry point.
    /// These hooks are the only native speech owner: a line that is not an exact Hoplite's may be
    /// answered by a ByzantineUnits voice family (<see cref="ByzantineVoiceBridge"/>), else stays native.
    /// 0.1.18.1: when APIShared's unit-voice broker is present (<see cref="ApiSharedVoiceRoute"/>), APIShared
    /// owns the dispatcher and output entries and Preview answers its Troop.Dispatcher Pre rule with the same
    /// decisions; Preview then hooks only the selection entry (to name the clicked unit) and the clip loader.
    /// </summary>
    internal sealed unsafe class HopliteAudioRuntime : IDisposable
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void SelectUnitDelegate(IntPtr manager, int player, int unit, int group);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void SpeechDelegate(IntPtr manager, int chimpType, int category, int target);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void QueueSpeechDelegate(IntPtr manager, IntPtr filename);
        private delegate void PlaySpeechDelegate(SFXManager manager, int channel, string path,
            float volume, bool ignoreSpeechMuting, bool ignorePauseState);
        private delegate Task<AudioClip> LoadClipDelegate(MyAudioManager manager, string path);

        private const string SpeechMarker = "hoplite:";
        private const string SharedMarker = "byzvoice:";
        private const int RecruitChannel = 2;
        private readonly ManualLogSource log;
        private readonly HoplitePlacement placement;
        private readonly HopliteVoicePack pack;
        private readonly bool silent;
        private readonly object pendingGate = new object();
        private readonly Queue<(int Unit, int Global, bool Paid)> pendingRecruit =
            new Queue<(int, int, bool)>();
        private readonly ThreadLocal<int> selectedUnit = new ThreadLocal<int>(() => 0);
        private readonly ThreadLocal<bool> exactSpeech = new ThreadLocal<bool>(() => false);
        private readonly ThreadLocal<int> sharedChimp = new ThreadLocal<int>(() => 0);
        private readonly ByzantineVoiceBridge sharedVoices;
        private X64ManagedFunctionDetour<SelectUnitDelegate> selectHook;
        private X64ManagedFunctionDetour<SpeechDelegate> speechHook;
        private X64ManagedFunctionDetour<QueueSpeechDelegate> queueHook;
        private SelectUnitDelegate selectCallback;
        private SpeechDelegate speechCallback;
        private QueueSpeechDelegate queueCallback;
        private Hook managedSpeechHook, loadClipHook;
        private PlaySpeechDelegate managedSpeechCallback, originalPlaySpeech;
        private LoadClipDelegate loadClipCallback, originalLoadClip;
        private DateTime lastRecruit = DateTime.MinValue;
        private bool disposed;
        private ApiSharedVoiceRoute apiSharedRoute;
        private readonly object clickGate = new object();
        private int lastClickUnit;
        private long lastClickTicks;

        internal HopliteAudioRuntime(ManualLogSource log, HoplitePlacement placement, string datPath)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            pack = HopliteVoicePack.Load(datPath);
            silent = Application.isBatchMode;
            sharedVoices = new ByzantineVoiceBridge(log);
        }

        internal void Install(IntPtr libraryHandle, ReadOnlySpan<byte> originalImage)
        {
            if (disposed) throw new ObjectDisposedException(nameof(HopliteAudioRuntime));
            Assembly apiShared = ApiSharedVoiceRoute.FindLoaded();
            if (apiShared != null)
            {
                apiSharedRoute = ApiSharedVoiceRoute.TryCreate(apiShared, RouteApiShared, PlayRouted,
                    message => log.LogWarning(message), out string reason);
                if (apiSharedRoute != null) { InstallApiShared(libraryHandle, originalImage); return; }
                log.LogInfo("APIShared unit voice route not used (" + reason + "); Preview keeps its native speech route.");
            }
            // Same game build audited for Ranger's native voice route. The mapped-image hashes
            // identify the implementation; live prologues detect conflicting native detours.
            Guard(libraryHandle, originalImage, 0x3BC0,
                "6d8dcc0feeea4620711bfa47ac689ff4fb45e5d1e215212e51f36ec43482c372",
                "40535556574883ec78488b05d8473300");
            Guard(libraryHandle, originalImage, 0xEDF0,
                "4803d4192539ad72de6d1a35bd0a93b36bacbe51788c4da213c0cd6d2e808fbd",
                "48895c2408574883ec2083792800488b");
            Guard(libraryHandle, originalImage, 0x1918A0,
                "6ec891ad1af9a3c223782e12db0e7108821028b004511d542fba0c03c96527ab",
                "48895c240848896c2410488974241848");
            try
            {
                MethodInfo play = typeof(SFXManager).GetMethod("playSpeech", BindingFlags.Public | BindingFlags.Instance,
                    null, new[] { typeof(int), typeof(string), typeof(float), typeof(bool), typeof(bool) }, null)
                    ?? throw new MissingMethodException("SFXManager.playSpeech");
                managedSpeechCallback = PlaySpeech;
                managedSpeechHook = new Hook(play, managedSpeechCallback);
                originalPlaySpeech = managedSpeechHook.GenerateTrampoline<PlaySpeechDelegate>();
                MethodInfo load = typeof(MyAudioManager).GetMethod("LoadClip", BindingFlags.NonPublic | BindingFlags.Instance,
                    null, new[] { typeof(string) }, null) ?? throw new MissingMethodException("MyAudioManager.LoadClip");
                loadClipCallback = LoadClip;
                loadClipHook = new Hook(load, loadClipCallback);
                originalLoadClip = loadClipHook.GenerateTrampoline<LoadClipDelegate>();

                ulong imageBase = unchecked((ulong)libraryHandle.ToInt64());
                queueCallback = QueueSpeech;
                speechCallback = GenerateSpeech;
                selectCallback = SelectUnit;
                queueHook = new X64ManagedFunctionDetour<QueueSpeechDelegate>(imageBase + 0xEDF0, queueCallback, true);
                speechHook = new X64ManagedFunctionDetour<SpeechDelegate>(imageBase + 0x3BC0, speechCallback, true);
                selectHook = new X64ManagedFunctionDetour<SelectUnitDelegate>(imageBase + 0x1918A0, selectCallback, true);
                if (queueHook.Trampoline == null || speechHook.Trampoline == null || selectHook.Trampoline == null ||
                    !queueHook.IsHooked() || !speechHook.IsHooked() || !selectHook.IsHooked())
                    throw new InvalidOperationException("Hoplite native voice trampoline unavailable.");
                placement.HoplitePaidReserved += QueuePaidReservationBark;
                log.LogInfo("Hoplite voice ready: 26 one-to-one speech clips plus recruitment, exact tags only; " +
                    "Pikemen keep native voice. Ladder speech depends on the game's order path.");
            }
            catch { Dispose(); throw; }
        }

        // APIShared route only: the selection entry stays Preview's (APIShared does not hook it) so a selection
        // line can still be given to the clicked unit, as the native route does inside this call.
        private void InstallApiShared(IntPtr libraryHandle, ReadOnlySpan<byte> originalImage)
        {
            try
            {
                Guard(libraryHandle, originalImage, 0x1918A0,
                    "6ec891ad1af9a3c223782e12db0e7108821028b004511d542fba0c03c96527ab",
                    "48895c240848896c2410488974241848");
                MethodInfo load = typeof(MyAudioManager).GetMethod("LoadClip", BindingFlags.NonPublic | BindingFlags.Instance,
                    null, new[] { typeof(string) }, null) ?? throw new MissingMethodException("MyAudioManager.LoadClip");
                loadClipCallback = LoadClip;
                loadClipHook = new Hook(load, loadClipCallback);
                originalLoadClip = loadClipHook.GenerateTrampoline<LoadClipDelegate>();
                selectCallback = SelectUnit;
                selectHook = new X64ManagedFunctionDetour<SelectUnitDelegate>(
                    unchecked((ulong)libraryHandle.ToInt64()) + 0x1918A0, selectCallback, true);
                if (selectHook.Trampoline == null || !selectHook.IsHooked())
                    throw new InvalidOperationException("Hoplite selection trampoline unavailable.");
                placement.HoplitePaidReserved += QueuePaidReservationBark;
                log.LogInfo("Hoplite voice ready through APIShared " + apiSharedRoute.Version + " UnitVoiceEvents (" +
                    ApiSharedVoiceRoute.SourceKey + ", " + apiSharedRoute.Diagnostic + "): 26 one-to-one speech clips plus " +
                    "recruitment, exact tags only; Pikemen keep native voice. No Preview speech dispatcher/output detour; " +
                    "ByzantineUnits families, Border Rider and Hospitaller compose through this route as before.");
            }
            catch { Dispose(); throw; }
        }

        private void SelectUnit(IntPtr manager, int player, int unit, int group)
        {
            if (apiSharedRoute != null && unit > 0)
                lock (clickGate) { lastClickUnit = unit; lastClickTicks = Stopwatch.GetTimestamp(); }
            int previous = selectedUnit.Value;
            selectedUnit.Value = unit;
            try { selectHook.Trampoline(manager, player, unit, group); }
            finally { selectedUnit.Value = previous; }
        }

        private bool IsExactLocal(int unitId)
        {
            if (unitId <= 0) return false;
            placement.ReadIdentity(unitId, out int global, out bool tagged);
            if (!tagged) return false;
            Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
            if (unitId > units.Length) return false;
            ref GameUnit unit = ref units[unitId - 1];
            int owner = (byte)unit.r_ControllableForPlayerId | ((byte)(unit.r_ControllableForPlayerId >> 8) << 8);
            return unit.r_GlobalId == (uint)global && (int)unit.r_AliveState == 2 &&
                owner == GamePlayerManagerAPI.Instance.GetLocalPlayerId();
        }

        private int ResolveSpeaker()
        {
            if (selectedUnit.Value > 0) return IsExactLocal(selectedUnit.Value) ? selectedUnit.Value : 0;
            Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
            int owner = GamePlayerManagerAPI.Instance.GetLocalPlayerId();
            for (int index = 0; index < units.Length; index++)
            {
                ref GameUnit unit = ref units[index];
                if ((int)unit.r_AliveState != 2 || unit.r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN ||
                    (ushort)unit.r_UnitSelected == 0 || (ushort)unit.r_IsKilledByProjectile != 0 ||
                    ((byte)unit.r_ControllableForPlayerId | ((byte)(unit.r_ControllableForPlayerId >> 8) << 8)) != owner) continue;
                // Same first-selected local carrier that the native speech caller chooses.
                return IsExactLocal(index + 1) ? index + 1 : 0;
            }
            return 0;
        }

        private void GenerateSpeech(IntPtr manager, int chimpType, int category, int target)
        {
            bool previous = exactSpeech.Value;
            int previousShared = sharedChimp.Value;
            exactSpeech.Value = false;
            sharedChimp.Value = 0;
            try
            {
                if (!disposed && chimpType == (int)eChimps.CHIMP_TYPE_PIKEMAN &&
                    !GameNetworkAPI.IsMultiplayerGame() && ResolveSpeaker() > 0)
                    exactSpeech.Value = true;
                // Not an exact Hoplite: a ByzantineUnits voice family may claim the queued file.
                else if (!disposed && !GameNetworkAPI.IsMultiplayerGame())
                    sharedChimp.Value = chimpType;
            }
            catch (Exception ex) { log.LogWarning("Hoplite speaker identity unavailable: " + ex.Message); }
            try { speechHook.Trampoline(manager, chimpType, category, target); }
            finally
            {
                exactSpeech.Value = previous;
                sharedChimp.Value = previousShared;
            }
        }

        private void QueueSpeech(IntPtr manager, IntPtr filename)
        {
            IntPtr replacement = IntPtr.Zero;
            try
            {
                if (!disposed && exactSpeech.Value && filename != IntPtr.Zero &&
                    HopliteVoiceNames.TryMapNative(Marshal.PtrToStringAnsi(filename), out string name) && pack.Contains(name))
                {
                    replacement = Marshal.StringToHGlobalAnsi(SpeechMarker + name);
                    log.LogDebug("Hoplite voice queued: " + name);
                }
                else if (!disposed && sharedChimp.Value != 0 && filename != IntPtr.Zero)
                {
                    string token = sharedVoices.Resolve(Marshal.PtrToStringAnsi(filename), sharedChimp.Value, selectedUnit.Value);
                    if (token != null)
                    {
                        replacement = Marshal.StringToHGlobalAnsi(SharedMarker + token);
                        log.LogDebug("Byzantine voice queued: " + token);
                    }
                }
            }
            catch (Exception ex) { log.LogWarning("Hoplite speech capture unavailable: " + ex.Message); }
            try { queueHook.Trampoline(manager, replacement == IntPtr.Zero ? filename : replacement); }
            finally { if (replacement != IntPtr.Zero) Marshal.FreeHGlobal(replacement); }
        }

        private void PlaySpeech(SFXManager manager, int channel, string path, float volume,
            bool ignoreSpeechMuting, bool ignorePauseState)
        {
            if (path != null && path.StartsWith(SpeechMarker, StringComparison.Ordinal))
            {
                string name = path.Substring(SpeechMarker.Length);
                if (!disposed && pack.Contains(name) && !silent)
                    MyAudioManager.Instance.PlaySpeech(channel, "*", pack.MarkerFor(name), true, true,
                        ignoreSpeechMuting, ignorePauseState);
                return;
            }
            if (path != null && path.StartsWith(SharedMarker, StringComparison.Ordinal))
            {
                if (!disposed && !silent)
                    MyAudioManager.Instance.PlaySpeech(channel, "*", ByzantineVoiceBridge.PathPrefix +
                        path.Substring(SharedMarker.Length), true, true, ignoreSpeechMuting, ignorePauseState);
                return;
            }
            originalPlaySpeech(manager, channel, path, volume, ignoreSpeechMuting, ignorePauseState);
        }

        private Task<AudioClip> LoadClip(MyAudioManager manager, string path)
        {
            string token = ByzantineVoiceBridge.TokenFromPath(path);
            if (token != null) return Task.FromResult(!disposed ? sharedVoices.LoadClip(token) : null);
            string name = pack.NameFromMarker(path);
            if (name == null) return originalLoadClip(manager, path);
            try { return Task.FromResult(!disposed ? pack.GetClip(name) : null); }
            catch (Exception ex)
            {
                log.LogError("Hoplite voice decode failed: " + ex);
                return Task.FromResult<AudioClip>(null);
            }
        }

        // The clicked unit of the latest native selection, for a selection line only, at most half a second old,
        // and taken once. The native route had it on the thread while the selection generated its speech.
        private int TakeClick(int requestedUnitType, bool selectionLine)
        {
            int unit; long at;
            lock (clickGate)
            {
                unit = lastClickUnit; at = lastClickTicks;
                if (!selectionLine) return 0;
                lastClickUnit = 0;
            }
            if (unit <= 0 || Stopwatch.GetTimestamp() - at > Stopwatch.Frequency / 2) return 0;
            Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
            return unit <= units.Length && (int)units[unit - 1].r_UnitChimp == requestedUnitType ? unit : 0;
        }

        /// <summary>APIShared Pre rule (Unity thread): the native route's GenerateSpeech + QueueSpeech decisions.</summary>
        private string RouteApiShared(ApiSharedVoiceRoute.Request request)
        {
            if (disposed || GameNetworkAPI.IsMultiplayerGame()) return null;
            int clicked = TakeClick(request.RequestedUnitType, request.Situation == ApiSharedVoiceRoute.SelectionSituation);
            int previous = selectedUnit.Value;
            selectedUnit.Value = clicked;
            try
            {
                bool exact;
                try { exact = request.RequestedUnitType == (int)eChimps.CHIMP_TYPE_PIKEMAN && ResolveSpeaker() > 0; }
                catch (Exception ex) { log.LogWarning("Hoplite speaker identity unavailable: " + ex.Message); return null; }
                if (exact)
                {
                    if (!HopliteVoiceNames.TryMapNative(request.OriginalPath, out string name) || !pack.Contains(name)) return null;
                    log.LogDebug("Hoplite voice queued: " + name);
                    return pack.MarkerFor(name);
                }
                string token = sharedVoices.Resolve(request.OriginalPath, request.RequestedUnitType, clicked);
                if (token == null) return null;
                log.LogDebug("Byzantine voice queued: " + token);
                return ByzantineVoiceBridge.PathPrefix + token;
            }
            finally { selectedUnit.Value = previous; }
        }

        /// <summary>Plays a routed line exactly as the native route's PlaySpeech hook played its markers.</summary>
        private void PlayRouted(ApiSharedVoiceRoute.Request request, string path)
        {
            if (!disposed && !silent)
                MyAudioManager.Instance.PlaySpeech(request.Channel, "*", path, true, true,
                    request.IgnoreSpeechMuting, request.IgnorePauseState);
        }

        private void QueuePaidReservationBark(int unitId, int globalId)
        {
            if (!placement.IsTaggedLocalReservation(unitId, globalId)) return;
            lock (pendingGate) pendingRecruit.Enqueue((unitId, globalId, true));
        }

        /// <summary>Called on the Unity main thread for an exact editor placement or paid reservation.</summary>
        internal void Tick()
        {
            if (disposed || silent) return;
            BorderRiderVoices.Tick();
            (int Unit, int Global, bool Paid) pending;
            lock (pendingGate)
            {
                if (pendingRecruit.Count == 0) return;
                pending = pendingRecruit.Dequeue();
                pendingRecruit.Clear(); // burst placement gets one bark, never overlapping clips
            }
            if (disposed || silent || (DateTime.UtcNow - lastRecruit).TotalSeconds < 1.25) return;
            try
            {
                placement.ReadIdentity(pending.Unit, out int global, out bool tagged);
                bool exact = pending.Paid
                    ? placement.IsTaggedLocalReservation(pending.Unit, pending.Global)
                    : tagged && global == pending.Global && IsExactLocal(pending.Unit);
                if (!exact || GameNetworkAPI.IsMultiplayerGame()) return;
                lastRecruit = DateTime.UtcNow;
                MyAudioManager.Instance.PlaySpeech(RecruitChannel, "*",
                    pack.MarkerFor("Hoplite_Recruit1.wav"), false, true, false, false);
                log.LogInfo(pending.Paid
                    ? "Hoplite recruitment bark queued for an exact paid Garrison reservation."
                    : "Hoplite recruitment bark previewed on exact editor placement.");
            }
            catch (Exception ex) { log.LogWarning("Hoplite placement voice failed: " + ex.Message); }
        }

        private static void Guard(IntPtr handle, ReadOnlySpan<byte> image, int rva, string hash, string prologueHex)
        {
            if (handle == IntPtr.Zero || image.Length < rva + 256)
                throw new InvalidOperationException("Missing CrusaderDE.dll mapped image for Hoplite voice.");
            string actual;
            using (var sha = SHA256.Create())
                actual = BitConverter.ToString(sha.ComputeHash(image.Slice(rva, 256).ToArray())).Replace("-", "").ToLowerInvariant();
            if (actual != hash) throw new InvalidOperationException("Unknown native speech version at " + rva.ToString("X"));
            byte[] expected = Enumerable.Range(0, prologueHex.Length / 2)
                .Select(i => Convert.ToByte(prologueHex.Substring(i * 2, 2), 16)).ToArray();
            byte[] live = new byte[expected.Length];
            Marshal.Copy(IntPtr.Add(handle, rva), live, 0, live.Length);
            // Enumerable, as installed: LangVersion preview (FrameArt's field keyword) would bind MemoryExtensions.
            if (!Enumerable.SequenceEqual(live, expected))
                throw new InvalidOperationException("Another mod already detoured speech entry " + rva.ToString("X") +
                    "; Hoplite voice disabled to avoid a hook collision.");
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            placement.HoplitePaidReserved -= QueuePaidReservationBark;
            apiSharedRoute?.Disable();
            selectHook?.Dispose();
            speechHook?.Dispose();
            queueHook?.Dispose();
            managedSpeechHook?.Dispose();
            loadClipHook?.Dispose();
            pack.Dispose();
        }
    }
}
