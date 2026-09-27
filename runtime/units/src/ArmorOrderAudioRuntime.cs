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
        private delegate void MoveOrderDelegate(IntPtr manager, int unitId, int x, int y, int fifth, int sixth);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
        private delegate void TargetOrderDelegate(IntPtr manager, int unitId, int targetId);

        private const int MoveRva = 0x195E30, TargetRva = 0x11CC30;
        private const int QueueAppendRva = 0x1A41E0, ReturnQueueRva = 0xA98820;
        private const int MaxRecordDelta = 64, MaxPending = 64, MaxPerFrame = 4;
        private readonly ManualLogSource log;
        private readonly UnitPlacement placement;
        private readonly ArmorOrderPack pack;
        private readonly IntPtr returnQueue;
        private readonly bool silent;
        private readonly Queue<Pending> pending = new Queue<Pending>();
        private readonly Dictionary<int, int> recent = new Dictionary<int, int>();
        private readonly object pendingLock = new object();
        private MoveOrderDelegate moveCallback;
        private TargetOrderDelegate targetCallback;
        private X64ManagedFunctionDetour<MoveOrderDelegate> moveHook;
        private X64ManagedFunctionDetour<TargetOrderDelegate> targetHook;
        private AudioClip[] clips;
        private int singleVariation;
        private bool disposed, warned, clipsFailed;
        private volatile bool ready, playbackAvailable;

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
            CheckImage(image, QueueAppendRva, 128,
                "2df29c3f7f7c0a197b22757f3c2619db6efeb68e90b2060e65dc6d22bbcc2a82");
            returnQueue = IntPtr.Add(imageBase, ReturnQueueRva);
            try
            {
                moveCallback = OnMoveOrder;
                targetCallback = OnTargetOrder;
                ulong baseAddress = unchecked((ulong)imageBase.ToInt64());
                moveHook = new X64ManagedFunctionDetour<MoveOrderDelegate>(baseAddress + MoveRva, moveCallback, true);
                targetHook = new X64ManagedFunctionDetour<TargetOrderDelegate>(baseAddress + TargetRva, targetCallback, true);
                if (moveHook.Trampoline == null || targetHook.Trampoline == null ||
                    !moveHook.IsHooked() || !targetHook.IsHooked())
                    throw new InvalidOperationException("Armor order detours did not install.");
            }
            catch
            {
                targetHook?.Dispose();
                moveHook?.Dispose();
                throw;
            }
            log.LogInfo("Armor order accents ready for exact Vanguard and Varangian groups; stock and mixed groups keep native audio.");
        }

        private void OnMoveOrder(IntPtr manager, int unitId, int x, int y, int fifth, int sixth)
        {
            Prepare(unitId, out Context context, out QueueSnapshot before);
            moveHook.Trampoline(manager, unitId, x, y, fifth, sixth);
            Finish(context, before);
        }

        private void OnTargetOrder(IntPtr manager, int unitId, int targetId)
        {
            Prepare(unitId, out Context context, out QueueSnapshot before);
            targetHook.Trampoline(manager, unitId, targetId);
            Finish(context, before);
        }

        private void Prepare(int unitId, out Context context, out QueueSnapshot before)
        {
            context = default;
            before = default;
            if (disposed || silent || !ready || !playbackAvailable) return;
            try
            {
                if (GameNetworkAPI.IsMultiplayerGame()) return;
                if (!placement.TryArmorOrderGroup(unitId, out int global, out string key, out int count,
                    out int tileX, out int tileY)) return;
                context = new Context(unitId, global, key, count, tileX, tileY);
                before = Snapshot();
            }
            catch (Exception ex) { Warn(ex); }
        }

        private void Finish(Context context, QueueSnapshot before)
        {
            if (!context.Active || disposed || !playbackAvailable) return;
            try
            {
                lock (pendingLock)
                {
                    if (pending.Count >= MaxPending) return;
                    int now = Environment.TickCount;
                    if (recent.TryGetValue(context.Global, out int prior) && unchecked(now - prior) < 120) return;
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
                }
            }
            catch (Exception ex) { Warn(ex); }
        }

        private int SilenceNativeCue(QueueSnapshot before, int x, int y, int selectedCount)
        {
            QueueSnapshot after = Snapshot();
            if (before.Buffer == IntPtr.Zero || after.Buffer != before.Buffer || after.Count < before.Count ||
                after.Count - before.Count > MaxRecordDelta) return 0;
            int bytes = (after.Count - before.Count) * ArmorOrderRecord.Size;
            if (bytes == 0) return 0;
            var appended = new byte[bytes];
            Marshal.Copy(IntPtr.Add(after.Buffer, before.Count * ArmorOrderRecord.Size), appended, 0, bytes);
            if (!ArmorOrderRecord.TryFindSingle(appended, x, y, selectedCount, out int index, out int cue))
                return 0;
            IntPtr address = IntPtr.Add(after.Buffer, (before.Count + index) * ArmorOrderRecord.Size);
            var current = new byte[ArmorOrderRecord.Size];
            QueueSnapshot currentQueue = Snapshot();
            if (currentQueue.Buffer != after.Buffer || currentQueue.Count < after.Count) return 0;
            Marshal.Copy(address, current, 0, current.Length);
            for (int i = 0; i < current.Length; i++)
                if (current[i] != appended[index * current.Length + i]) return 0;
            Marshal.WriteInt16(address, 6, 0); // FX_NULL; command, speech, position and other SFX stay intact.
            return cue;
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
                return;
            }
            Camera camera = Camera.main;
            MyAudioManager audio = MyAudioManager.Instance;
            playbackAvailable = camera != null && GameMap.instance != null && audio != null;
            if (!playbackAvailable) return;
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
                try { audio.playSFX(clips[order.Clip], ArmorOrderRecord.Volume(order.Count), pan); }
                catch (Exception ex) { Warn(ex); }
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
            if (!live.SequenceEqual(expected))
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

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            ready = false;
            playbackAvailable = false;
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
