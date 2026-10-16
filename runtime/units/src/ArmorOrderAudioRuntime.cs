using BepInEx.Logging;
using PolyHook2.Managed;
using SHCDESE.API;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Threading;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// One armor accent per exact Vanguard/Varangian order. The audited native move and target-order
    /// callers choose the group's order cue; their original speech and order work always runs. A
    /// Varangian's 173-175 Swordsman walk cue is nulled only in the new positional return records,
    /// then the custom accent plays on Unity's main thread. Vanguard has no Swordsman walk cue.
    /// </summary>
    internal sealed unsafe class ArmorOrderAudioRuntime : IDisposable
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void MoveOrderDelegate(IntPtr manager, int tribeId, int x, int y, int fifth, int sixth);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void TargetOrderDelegate(IntPtr manager, int tribeId, int targetId);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void RoutedOrderDelegate(IntPtr tribeManager, int tribeId);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate int RepresentativeDelegate(IntPtr unitManager, int selectionMode);

        private const int MoveRva = 0x195E30, TargetRva = 0x11CC30;
        private const int BuildingOrderRva = 0x11C3F0, WallOrderRva = 0x11C490;
        private const int CueChooserRva = 0x11C650, CueWrapperRva = 0x2990;
        private const int RepresentativeRva = 0x18D460, UnitManagerRva = 0x67E8400;
        private const int QueueAppendRva = 0x1A41E0, ReturnQueueRva = 0xA98820;
        private const int MaxRecordDelta = 64, MaxPending = 64, MaxPerFrame = 4;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly ArmorOrderPack pack;
        private readonly IntPtr returnQueue;
        private readonly IntPtr unitManager;
        private readonly RepresentativeDelegate representative;
        private readonly bool silent;
        private readonly Queue<Pending> pending = new Queue<Pending>();
        private readonly Dictionary<int, int> recent = new Dictionary<int, int>();
        private readonly object pendingLock = new object();
        private readonly object diagnosticLock = new object();
        private readonly HashSet<string> diagnostics = new HashSet<string>(StringComparer.Ordinal);
        private MoveOrderDelegate moveCallback;
        private TargetOrderDelegate targetCallback;
        private RoutedOrderDelegate buildingCallback, wallCallback;
        private X64ManagedFunctionDetour<MoveOrderDelegate> moveHook;
        private X64ManagedFunctionDetour<TargetOrderDelegate> targetHook;
        private X64ManagedFunctionDetour<RoutedOrderDelegate> buildingHook, wallHook;
        private AudioClip[] clips;
        private int singleVariation;
        private bool disposed, warned, clipsFailed;
        private volatile bool ready, playbackAvailable;
        private int moveCalls, targetCalls, buildingCalls, wallCalls, exactGroups, mutedCues, queuedClips, playedClips;

        internal ArmorOrderAudioRuntime(ManualLogSource log, UnitPlacement placement, string packPath,
            IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.placement = placement ?? throw new ArgumentNullException(nameof(placement));
            pack = ArmorOrderPack.Read(packPath);
            silent = Application.isBatchMode;
            Guard(imageBase, image, MoveRva,
                "293da8c67ba16182fdbd41a25f5ca0aea396aa7824b63924baa95f2905297fb9",
                "48895c241048896c2418488974242048894c2408");
            Guard(imageBase, image, TargetRva,
                "f47fafc7a78f8eb887a90d6302bbfe2fa34d95c91afccc2c503c50da42b47fc7",
                "48895c240848896c2418565741564883ec20");
            Guard(imageBase, image, BuildingOrderRva,
                "e51b3f0c7a2d3ca2554cdca6a157b662d200d85ab86997cf434f2caec58d0780",
                "48895c24084889742410574883ec208bfa488bd9");
            Guard(imageBase, image, WallOrderRva,
                "a35e1ddeb99178bcbd44288c09e6f5364c8fc110c8cfa90a973493a6933cb750",
                "48895c24084889742410574883ec208bf2488bf9");
            CheckImage(image, CueChooserRva, 256,
                "7b84f3f84e6cb88d7134e3d329bfc1cf6595c7c3f5536c6e64887dcfc8b70a12");
            // This wrapper passes mode 1 to the queue append. The flag-0 wrapper at 0x2960
            // is a different sound path; matching it made every Swordsman cue fail open.
            CheckImage(image, CueWrapperRva, 64,
                "544fcfab86603d445910e1157b266188081945294e2f1631308654268c227c14");
            Guard(imageBase, image, RepresentativeRva,
                "f587b4cd734d322a05198da91ac5d6eec405b816d6609fafe291187d73aa1083",
                "48895c241855488d6c24804881ec8001");
            CheckImage(image, QueueAppendRva, 128,
                "2df29c3f7f7c0a197b22757f3c2619db6efeb68e90b2060e65dc6d22bbcc2a82");
            returnQueue = IntPtr.Add(imageBase, ReturnQueueRva);
            unitManager = IntPtr.Add(imageBase, UnitManagerRva);
            representative = (RepresentativeDelegate)Marshal.GetDelegateForFunctionPointer(
                IntPtr.Add(imageBase, RepresentativeRva), typeof(RepresentativeDelegate));
            try
            {
                moveCallback = OnMoveOrder;
                targetCallback = OnTargetOrder;
                buildingCallback = OnBuildingOrder;
                wallCallback = OnWallOrder;
                ulong baseAddress = unchecked((ulong)imageBase.ToInt64());
                moveHook = new X64ManagedFunctionDetour<MoveOrderDelegate>(baseAddress + MoveRva, moveCallback, true);
                targetHook = new X64ManagedFunctionDetour<TargetOrderDelegate>(baseAddress + TargetRva, targetCallback, true);
                buildingHook = new X64ManagedFunctionDetour<RoutedOrderDelegate>(baseAddress + BuildingOrderRva, buildingCallback, true);
                wallHook = new X64ManagedFunctionDetour<RoutedOrderDelegate>(baseAddress + WallOrderRva, wallCallback, true);
                if (moveHook.Trampoline == null || targetHook.Trampoline == null ||
                    buildingHook.Trampoline == null || wallHook.Trampoline == null ||
                    !moveHook.IsHooked() || !targetHook.IsHooked() ||
                    !buildingHook.IsHooked() || !wallHook.IsHooked())
                    throw new InvalidOperationException("Armor order detours did not install.");
            }
            catch
            {
                wallHook?.Dispose();
                buildingHook?.Dispose();
                targetHook?.Dispose();
                moveHook?.Dispose();
                throw;
            }
            log.LogInfo("Armor order accents ready for exact Vanguard and Varangian groups; stock and mixed groups keep native audio.");
        }

        private void OnMoveOrder(IntPtr manager, int tribeId, int x, int y, int fifth, int sixth)
        {
            Interlocked.Increment(ref moveCalls);
            Note("move-hook", "native move caller reached: selected tribe " + tribeId + ", destination " + x + "," + y);
            Prepare(tribeId, out Context context, out QueueSnapshot before);
            moveHook.Trampoline(manager, tribeId, x, y, fifth, sixth);
            Finish(context, before);
        }

        private void OnTargetOrder(IntPtr manager, int tribeId, int targetId)
        {
            Interlocked.Increment(ref targetCalls);
            Note("target-hook", "native target caller reached: selected tribe " + tribeId + ", target " + targetId);
            Prepare(tribeId, out Context context, out QueueSnapshot before);
            targetHook.Trampoline(manager, tribeId, targetId);
            Finish(context, before);
        }

        private void OnBuildingOrder(IntPtr tribeManager, int tribeId)
        {
            Interlocked.Increment(ref buildingCalls);
            Note("building-hook", "native building-target order reached: selected tribe " + tribeId);
            Prepare(tribeId, out Context context, out QueueSnapshot before);
            buildingHook.Trampoline(tribeManager, tribeId);
            Finish(context, before);
        }

        private void OnWallOrder(IntPtr tribeManager, int tribeId)
        {
            Interlocked.Increment(ref wallCalls);
            Note("wall-hook", "native wall/tile-target order reached: selected tribe " + tribeId);
            Prepare(tribeId, out Context context, out QueueSnapshot before);
            wallHook.Trampoline(tribeManager, tribeId);
            Finish(context, before);
        }

        private void Prepare(int tribeId, out Context context, out QueueSnapshot before)
        {
            context = default;
            before = default;
            if (disposed || silent) return;
            try
            {
                if (!ready || !playbackAvailable)
                {
                    Note("preflight-bypass", "order kept native audio: clips ready=" + ready +
                        ", playback available=" + playbackAvailable);
                    return;
                }
                if (GameNetworkAPI.IsMultiplayerGame())
                {
                    Note("multiplayer-bypass", "order kept native audio in multiplayer");
                    return;
                }
                // The hook's EDX is CurrentSelectedTribeId, not a unit ID. Native cue callers
                // use this same selection function to choose the sound's representative unit.
                int unitId = representative(unitManager, 1);
                Note("representative", "selected tribe " + tribeId + ", native representative unit " + unitId);
                if (!placement.TryArmorOrderGroup(tribeId, unitId, out int global, out string key, out int count,
                    out int tileX, out int tileY))
                {
                    if (placement.TryReadTag(unitId, out _, out UnitVariant tagged, out _, out _) &&
                        (tagged.Key == "byzantine:vanguard" || tagged.Key == "byzantine:varangian"))
                        Note("tagged-group-rejected-" + tagged.Key, "tagged unit " + unitId +
                            " failed local hovered-group validation for selected tribe " + tribeId +
                            " (local player " + GamePlayerManagerAPI.Instance.GetLocalPlayerId() + "); native audio kept");
                    return;
                }
                Interlocked.Increment(ref exactGroups);
                Note("exact-" + key, "exact selected group accepted: unit " + unitId +
                    ", count " + count + ", tile " + tileX + "," + tileY);
                context = new Context(unitId, global, key, count, tileX, tileY);
                before = Snapshot();
            }
            catch (Exception ex) { Note("prepare-error", ex.ToString()); Warn(ex); }
        }

        private void Finish(Context context, QueueSnapshot before)
        {
            if (!context.Active || disposed) return;
            if (!playbackAvailable)
            {
                Note("preflight-lost", "playback became unavailable after native order; native audio kept");
                return;
            }
            try
            {
                lock (pendingLock)
                {
                    if (pending.Count >= MaxPending)
                    {
                        Note("queue-full", "pending clip queue full; native audio kept");
                        return;
                    }
                    int now = Environment.TickCount;
                    if (recent.TryGetValue(context.Global, out int prior) && unchecked(now - prior) < 120)
                    {
                        Note("deduped", "same-unit order within 120 ms; native audio kept");
                        return;
                    }
                    int count = context.Count;
                    if (context.Key == "byzantine:varangian")
                    {
                        int cue = SilenceNativeCue(before, context.TileX, context.TileY, count);
                        if (cue == 0) return; // Native cue was not safely identified; preserve its audio.
                        count = ArmorOrderRecord.GroupCount(cue);
                    }
                    else if (context.Key != "byzantine:vanguard") return;
                    if (recent.Count > 10000) recent.Clear();
                    recent[context.Global] = now;
                    int clip = ArmorOrderRecord.ClipIndex(count, singleVariation++);
                    pending.Enqueue(new Pending(context.UnitId, context.Global, context.Key, clip, count));
                    Interlocked.Increment(ref queuedClips);
                    Note("queued-" + context.Key, "replacement clip " + clip + " queued for " + count + " unit(s)");
                }
            }
            catch (Exception ex) { Note("finish-error", ex.ToString()); Warn(ex); }
        }

        private int SilenceNativeCue(QueueSnapshot before, int x, int y, int selectedCount)
        {
            QueueSnapshot after = Snapshot();
            if (before.Buffer == IntPtr.Zero || after.Buffer != before.Buffer || after.Count < before.Count ||
                after.Count - before.Count > MaxRecordDelta)
            {
                Note("queue-snapshot", "native queue changed unexpectedly: before=" + before.Count +
                    ", after=" + after.Count + ", same buffer=" + (after.Buffer == before.Buffer));
                return 0;
            }
            int bytes = (after.Count - before.Count) * ArmorOrderRecord.Size;
            if (bytes == 0)
            {
                Note("queue-empty", "native order appended no positional sound record");
                return 0;
            }
            var appended = new byte[bytes];
            Marshal.Copy(IntPtr.Add(after.Buffer, before.Count * ArmorOrderRecord.Size), appended, 0, bytes);
            ArmorOrderRecord.CueSearchResult match = ArmorOrderRecord.FindSingle(appended, x, y,
                selectedCount, out int index, out int cue);
            if (match != ArmorOrderRecord.CueSearchResult.Match)
            {
                Note("cue-" + match, "native cue kept: expected tile " + x + "," + y +
                    ", selected " + selectedCount + ", appended " + DescribeRecords(appended));
                return 0;
            }
            IntPtr address = IntPtr.Add(after.Buffer, (before.Count + index) * ArmorOrderRecord.Size);
            var current = new byte[ArmorOrderRecord.Size];
            QueueSnapshot currentQueue = Snapshot();
            if (currentQueue.Buffer != after.Buffer || currentQueue.Count < after.Count)
            {
                Note("queue-race", "native queue changed before matching record could be silenced");
                return 0;
            }
            Marshal.Copy(address, current, 0, current.Length);
            for (int i = 0; i < current.Length; i++)
                if (current[i] != appended[index * current.Length + i])
                {
                    Note("record-race", "native sound record changed before it could be silenced");
                    return 0;
                }
            Marshal.WriteInt16(address, 6, 0); // FX_NULL; command, speech, position and other SFX stay intact.
            Interlocked.Increment(ref mutedCues);
            Note("native-muted", "Swordsman native cue " + cue + " changed to FX_NULL at appended record " + index);
            return cue;
        }

        private static string DescribeRecords(byte[] records)
        {
            var rows = new List<string>();
            int count = Math.Min(records.Length / ArmorOrderRecord.Size, 5);
            for (int index = 0; index < count; index++)
            {
                int offset = index * ArmorOrderRecord.Size;
                int Word(int at) => records[offset + at] | records[offset + at + 1] << 8;
                rows.Add("[cmd=" + Word(0) + ",id=" + Word(6) + ",tile=" + (short)Word(2) +
                    "," + (short)Word(4) + ",vol=" + (short)Word(0x16) +
                    ",pan=" + (short)Word(0x18) + ",mode=" + Word(0x1A) + "]");
            }
            return string.Join(" ", rows) + (records.Length / ArmorOrderRecord.Size > count ? " ..." : "");
        }

        private QueueSnapshot Snapshot()
        {
            var result = new QueueSnapshot(Marshal.ReadIntPtr(returnQueue), Marshal.ReadInt32(returnQueue, 8));
            return result.Count < 0 || result.Count > 1000000 ? default : result;
        }

        /// <summary>Called from UnitsDriver on Unity's main thread.</summary>
        internal void Tick()
        {
            if (disposed || silent || GameNetworkAPI.IsMultiplayerGame())
            {
                playbackAvailable = false;
                return;
            }
            if (clips == null && !clipsFailed) BuildClips();
            if (clips == null)
            {
                playbackAvailable = false;
                Note("clips-unavailable", "Unity armor clips did not load; native audio kept");
                return;
            }
            Camera camera = Camera.main;
            MyAudioManager audio = MyAudioManager.Instance;
            playbackAvailable = camera != null && GameMap.instance != null && audio != null;
            if (!playbackAvailable)
            {
                Note("playback-unavailable", "Unity playback preflight: camera=" + (camera != null) +
                    ", map=" + (GameMap.instance != null) + ", audio manager=" + (audio != null));
                return;
            }
            for (int n = 0; n < MaxPerFrame; n++)
            {
                Pending order;
                lock (pendingLock)
                {
                    if (pending.Count == 0) break;
                    order = pending.Dequeue();
                }
                float pan = 0f;
                try
                {
                    if (placement.LiveLocalVariant(order.UnitId)?.Key == order.Key &&
                        placement.TryReadTag(order.UnitId, out int global, out _, out _, out _) &&
                        global == order.Global && GameUnitManagerAPI.Instance.IsRendered(order.UnitId))
                    {
                        var world = GameUnitManagerAPI.Instance.GetCurrentUnityPosition(order.UnitId);
                        var view = camera.WorldToViewportPoint(new Vector3(world.X, world.Y, world.Z));
                        if (view.z > 0f) pan = Mathf.Clamp((view.x - 0.5f) * 2f, -1f, 1f);
                    }
                }
                catch (Exception ex) { Warn(ex); } // An unavailable position uses centered pan, not silence.
                try
                {
                    audio.playSFX(clips[order.Clip], ArmorOrderRecord.Volume(order.Count), pan);
                    Interlocked.Increment(ref playedClips);
                    Note("played-" + order.Key, "replacement clip " + order.Clip + " played with pan " + pan);
                }
                catch (Exception ex) { Note("playback-error-" + order.Key, ex.ToString()); Warn(ex); }
            }
        }

        private void BuildClips()
        {
            var built = new AudioClip[ArmorOrderPack.Clips];
            try
            {
                for (int index = 0; index < built.Length; index++)
                {
                    ArmorOrderPack.Entry entry = pack.Entries[index];
                    var samples = new float[entry.Pcm.Length];
                    for (int i = 0; i < samples.Length; i++) samples[i] = entry.Pcm[i] / 32768f;
                    built[index] = AudioClip.Create("Byzantine armor order " + (index + 1), entry.Frames,
                        entry.Channels, entry.Rate, false);
                    if (!built[index].SetData(samples, 0)) throw new InvalidDataException("Armor clip " + index + " did not load.");
                }
                clips = built;
                ready = true;
                Note("clips-loaded", "all five WAV-derived Unity clips loaded");
            }
            catch (Exception ex)
            {
                foreach (AudioClip clip in built) if (clip != null) UnityEngine.Object.Destroy(clip);
                clipsFailed = true;
                log.LogError("Armor order clips unavailable; native audio remains: " + ex);
            }
        }

        private static void Guard(IntPtr handle, ReadOnlySpan<byte> image, int rva, string hash, string prologue)
        {
            if (handle == IntPtr.Zero) throw new InvalidOperationException("CrusaderDE.dll is unavailable for armor orders.");
            CheckImage(image, rva, 256, hash);
            byte[] expected = Enumerable.Range(0, prologue.Length / 2)
                .Select(i => Convert.ToByte(prologue.Substring(i * 2, 2), 16)).ToArray();
            var live = new byte[expected.Length];
            Marshal.Copy(IntPtr.Add(handle, rva), live, 0, live.Length);
            // Enumerable, as installed: LangVersion preview (FrameArt's field keyword) would bind MemoryExtensions.
            if (!Enumerable.SequenceEqual(live, expected))
                throw new InvalidOperationException("Native order entry already detoured at 0x" + rva.ToString("X") + ".");
        }

        private static void CheckImage(ReadOnlySpan<byte> image, int rva, int length, string expected)
        {
            if (image.Length < rva + length) throw new InvalidOperationException("Incomplete native order image.");
            string actual;
            using (var sha = SHA256.Create())
                actual = BitConverter.ToString(sha.ComputeHash(image.Slice(rva, length).ToArray())).Replace("-", "").ToLowerInvariant();
            if (actual != expected) throw new InvalidOperationException("Unknown native order build at 0x" + rva.ToString("X") + ".");
        }

        private void Warn(Exception ex)
        {
            if (warned) return;
            warned = true;
            log.LogWarning("Armor order audio observer failed; other native audio remains: " + ex);
        }

        private void Note(string reason, string detail)
        {
            try
            {
                lock (diagnosticLock)
                    if (!diagnostics.Add(reason)) return;
                log.LogInfo("Armor order diagnostic [" + reason + "]: " + detail +
                    " (move=" + Volatile.Read(ref moveCalls) + ", target=" + Volatile.Read(ref targetCalls) +
                    ", building=" + Volatile.Read(ref buildingCalls) + ", wall=" + Volatile.Read(ref wallCalls) +
                    ", exact=" + Volatile.Read(ref exactGroups) + ", muted=" + Volatile.Read(ref mutedCues) +
                    ", queued=" + Volatile.Read(ref queuedClips) + ", played=" + Volatile.Read(ref playedClips) + ").");
            }
            catch { /* Diagnostics must never interrupt a native order or audio playback. */ }
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            ready = false;
            playbackAvailable = false;
            wallHook?.Dispose();
            buildingHook?.Dispose();
            targetHook?.Dispose();
            moveHook?.Dispose();
            lock (pendingLock) { pending.Clear(); recent.Clear(); }
            if (clips != null) foreach (AudioClip clip in clips) if (clip != null) UnityEngine.Object.Destroy(clip);
            clips = null;
        }

        private readonly struct QueueSnapshot
        {
            internal readonly IntPtr Buffer;
            internal readonly int Count;
            internal QueueSnapshot(IntPtr buffer, int count) { Buffer = buffer; Count = count; }
        }
        private readonly struct Context
        {
            internal readonly int UnitId, Global, Count, TileX, TileY;
            internal readonly string Key;
            internal bool Active => Key != null;
            internal Context(int unitId, int global, string key, int count, int tileX, int tileY)
            { UnitId = unitId; Global = global; Key = key; Count = count; TileX = tileX; TileY = tileY; }
        }
        private readonly struct Pending
        {
            internal readonly int UnitId, Global, Clip, Count;
            internal readonly string Key;
            internal Pending(int unitId, int global, string key, int clip, int count)
            { UnitId = unitId; Global = global; Key = key; Clip = clip; Count = count; }
        }
    }
}
