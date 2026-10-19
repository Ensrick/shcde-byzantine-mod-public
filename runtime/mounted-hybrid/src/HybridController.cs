using BepInEx.Logging;
using PolyHook2.Managed;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;

namespace ByzantineMountedHybrid
{
    internal sealed unsafe class HybridController : IDisposable
    {
        internal const int UpdateRva = 0x16E440, QueryRva = 0x18E9A0, ShootRva = 0x180BE0, ImageLength = 0x1962C0;
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate void UpdateFn();
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate int QueryFn(IntPtr manager, int id);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate void ShootFn(int id);
        private readonly object engineLock;
        private readonly ManualLogSource log;
        private IntPtr module, manager;
        private NativeWorld world;
        private X64ManagedFunctionDetour<UpdateFn> update;
        private UpdateFn nativeUpdate, nativeTrampoline;
        private byte[] publishedUpdate;
        private bool updateDetached;
        private QueryFn query;
        private ShootFn shoot;
        private NativeCallerRoutes callers;
        private readonly UpdateFn updateCallback;
        private readonly QueryFn queryCallback;
        private readonly ShootFn shootCallback;
        private readonly Dictionary<uint, Engagement> active = new Dictionary<uint, Engagement>();
        private readonly uint[] sourceGlobals = new uint[10000];
        private static readonly List<HybridController> FailedRoots = new List<HybridController>();
        // Detachment restores native code but cannot retract a callback already
        // entered and waiting on engineLock. Keep its target and forwarders alive.
        private static readonly List<HybridController> RetiredRoots = new List<HybridController>();
        private int scopedId, records, pathNotes, contactNotes;
        private bool suppress, disposed, faulted;
        internal sealed class Engagement
        {
            internal int Id, SourceGlobal, Target, TargetGlobal, Command, CommandTarget, CommandGlobal, ReturnX, ReturnY, ExpectedX, ExpectedY, AnchorX, AnchorY;
            internal uint LastBeat, LastPlan, LastAccess;
            internal int ContactX, ContactY;
            internal bool HasAccess;
            internal bool Explicit, Building;
        }
        internal HybridController(ManualLogSource log)
        {
            this.log = log;
            engineLock = typeof(global::EngineInterface).GetField("threadLock", BindingFlags.Static | BindingFlags.NonPublic)?.GetValue(null)
                ?? throw new MissingFieldException("EngineInterface.threadLock");
            updateCallback = OnUpdate; queryCallback = OnQuery; shootCallback = OnShoot;
        }
        internal void Install(IntPtr m, ReadOnlySpan<byte> image)
        {
            lock(engineLock)
            {
                if(disposed || module!=IntPtr.Zero)throw new InvalidOperationException("Mounted controller cannot be reused.");
                try { InstallCore(m,image); }
                catch { Dispose(); throw; }
            }
        }
        private void InstallCore(IntPtr m, ReadOnlySpan<byte> image)
        {
            ByzantineUnits.NativeGuard.RequirePinnedDll(m);
            NativeLayoutContracts.Validate();
            Check(m, image, UpdateRva, "7e0e07f0cd25e4c75be8fd8e4f8ea052b224b76e510a823f8db4f6c99236707b");
            ByzantineUnits.NativeGuard.RequireImageBytes(image, QueryRva, 64, "fb64a45579f2f1dc2f269ae907e5aecb4d8ebc9b2b1f28b86fb338161fe1bb89", "callable target search");
            ByzantineUnits.NativeGuard.RequireImageBytes(image, ShootRva, 64, "9dc6896e92b2bd5df8d71afe459da8788f5f9623c9396cc4bba982b7c0a36255", "callable mounted shot");
            // FWP-D2-02: these are only called, never patched. Another owner's entry detour
            // (for example a pathing or wildlife fix) is accepted; a rewritten body is not.
            string graphEntry = RequireCallable(m, image, 0x0E2610, "d3fb0024544770447ff5ca6f39b64605ca0ae2f50cc8f5cc937892b8a03c49e9");
            string eligibleEntry = RequireCallable(m, image, 0x1867A0, "48de7313a9b0097e9db0ed553efd1100b59670e8770de9bb391f862aeb40a633");
            // This live entry is legitimately detoured by Script Extender. Validate canonical
            // code, then call the existing chain; never replace its hook.
            ByzantineUnits.NativeGuard.RequireImageBytes(image, 0x196280, 64,
                "b85a549852b138ff6766b08f9ca7bab9b68dfd8c83e8c721864fe0806c52c09d", "native move result");
            if (Marshal.SizeOf<GameUnit>() != 0x490 || Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_GlobalId)).ToInt32() != 0x94 ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AIState)).ToInt32() != 0x2BC ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AI_ContextTargetUnitId)).ToInt32() != 0x39A ||
                Marshal.OffsetOf<GameUnit>(nameof(GameUnit.r_AI_ContextTargetUnitGlobalId)).ToInt32() != 0x39C)
                throw new InvalidOperationException("Mounted hybrid native layout changed.");
            module = m; manager = m + 0x67E8400; world = new NativeWorld(m,log);
            query = Marshal.GetDelegateForFunctionPointer<QueryFn>(m+QueryRva);
            shoot = Marshal.GetDelegateForFunctionPointer<ShootFn>(m+ShootRva);
            nativeUpdate = Marshal.GetDelegateForFunctionPointer<UpdateFn>(m+UpdateRva);
            callers = new NativeCallerRoutes(m,image,queryCallback,shootCallback);
            log.LogInfo("[HYBRID] controller coexistence: " + callers.Coexistence + "; call-only E2610=" + graphEntry + " 1867A0=" + eligibleEntry);
            // Own the handle before enabling it. A newly entered callback waits
            // on this installation lock until its forwarding route is published.
            update = new X64ManagedFunctionDetour<UpdateFn>((ulong)(m + UpdateRva).ToInt64(), updateCallback, false);
            bool attached=update.Hook();
            nativeTrampoline=update.Trampoline;
            if(update.IsHooked())publishedUpdate=RedBird.Core.Memory.CodePatch.Read((ulong)(m+UpdateRva).ToInt64(),32);
            if (!attached || !update.IsHooked() || nativeTrampoline == null)
                throw new InvalidOperationException("Mounted hybrid detours failed to attach.");
            log.LogInfo("[HYBRID] controller-installed version=0.1.5 exact-identities only; caller-scoped bow suppression; live movement/contact QA pending");
        }
        // Own entry: the outer update detour replaces these bytes, so they must be pristine.
        private static void Check(IntPtr m, ReadOnlySpan<byte> image, int rva, string hash)
        {
            ByzantineUnits.NativeGuard.RequireImageBytes(image, rva, 64, hash, "mounted hybrid dependency");
            byte[] live = new byte[32]; Marshal.Copy(m + rva, live, 0, 32);
            for (int i = 0; i < live.Length; i++) if (live[i] != image[rva + i])
                throw new InvalidOperationException("Mounted hybrid conflict at RVA " + rva.ToString("X") + "; existing detour retained.");
        }
        // Call-only dependency: pinned on disk; live, pristine or a foreign entry detour.
        private static string RequireCallable(IntPtr m, ReadOnlySpan<byte> image, int rva, string hash)
        {
            ByzantineUnits.NativeGuard.RequireImageBytes(image, rva, 64, hash, "mounted hybrid call-only dependency");
            byte[] live = new byte[32]; Marshal.Copy(m + rva, live, 0, 32);
            LivePatchPolicy.ClassifyCallable(live, image.Slice(rva, 64), unchecked((ulong)(m + rva).ToInt64()), rva,
                LiveMemory.ReadPointer, LiveMemory.IsExecutable, out string detail);
            return detail;
        }
        private bool Exact(int id, out GameUnit* u, out HybridSettings settings)
        {
            u = null; settings = null;
            if (disposed || faulted || GameNetworkAPI.IsMultiplayerGame() || id < 1 || id >= 10000 ||
                !HybridUnits.Read(id, out int global, out settings) ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(id, out u) || u == null) return false;
            return u->r_GlobalId == (uint)global && (int)u->r_UnitChimp == 74 && u->r_AliveState == AliveState.IsAlive &&
                NativeWorld.U(u, 0x29C) == 0 && u->r_AIState < 108;
        }
        private int OnQuery(IntPtr m, int id) => suppress && id == scopedId && m == manager ? 0 : query(m, id);
        private void OnShoot(int id) { if (!suppress || id != scopedId) shoot(id); }
        private void OnUpdate()
        {
            lock(engineLock)
            {
                bool called=false, previousSuppress=suppress;int previousId=scopedId;
                try
                {
                    if(disposed)
                    {
                        // PolyHook frees its trampoline when unhooking. A late
                        // callback must use the restored native entry instead.
                        called=true; ForwardNative(); return;
                    }
                    int id = Marshal.ReadInt32(module + 0x9302C4);
                    if (Exact(id, out var u, out var settings))
                    {
                        scopedId = id; suppress = Decide(id, u, settings);
                        // The named planner dispatches mutable SE callbacks.
                        // A subscriber can recycle/cancel the source mid-call.
                        if(suppress && !Exact(id,out u,out settings))suppress=false;
                        if (suppress)
                        {
                            // Retire only this unit's unfinished bow sequence. Existing projectiles live independently.
                            NativeWorld.W(u, 0x420, 0); NativeWorld.W(u, 0x422, 0); NativeWorld.W(u, 0x340, 0);
                            if (u->r_AIState == 4) { u->r_AIState = 0; u->r_AnimationTimer = 0; }
                        }
                    }
                    called = true; ForwardNative();
                }
                catch (Exception ex)
                {
                    faulted = true; log.LogError("[HYBRID] failed closed; disabled for this session: " + ex);
                    // Do not dispatch native update twice if it already began.
                    if (!called) { called=true; ForwardNative(); }
                }
                finally { scopedId=previousId; suppress=previousSuppress; }
            }
        }
        private void ForwardNative()
        {
            // Called only under engineLock. On refused detach the old trampoline
            // remains owned/rooted; on successful detach it must never be used.
            if(updateDetached)nativeUpdate();
            else (nativeTrampoline??throw new InvalidOperationException("Mounted update forwarder is unavailable."))();
        }
        private bool Matches(GameUnit* u, Engagement e) => e.Command == NativeWorld.U(u, 0x398) &&
            e.CommandTarget == NativeWorld.U(u, 0x39A) && e.CommandGlobal == NativeWorld.I(u, 0x39C) &&
            e.ExpectedX == NativeWorld.U(u, 0xE8) && e.ExpectedY == NativeWorld.U(u, 0xEA);
        private bool Decide(int id, GameUnit* u, HybridSettings s)
        {
            uint beat = unchecked((uint)NativeWorld.I(u, 0x3C));
            // At most one generation of each native slot can own an engagement.
            // Reused IDs must not accumulate historical globals until the cap.
            uint oldGlobal=sourceGlobals[id];
            if(oldGlobal!=0 && oldGlobal!=u->r_GlobalId)active.Remove(oldGlobal);
            sourceGlobals[id]=u->r_GlobalId;
            active.TryGetValue(u->r_GlobalId, out var e);
            if (e != null && (e.Id != id || beat < e.LastBeat || !Matches(u, e)))
            { active.Remove(u->r_GlobalId); e = null; } // New order/recycled slot/load: never restore an obsolete order.
            int command = NativeWorld.U(u, 0x398), x = 0, y = 0;
            GameUnit* enemy = null;
            if (e == null)
            {
                int target = 0, global = 0;
                bool explicitOrder = command == 4 || command == 9;
                if (command == 4)
                {
                    target = NativeWorld.U(u, 0x39A); global = NativeWorld.I(u, 0x39C);
                    if (!world.Enemy(id, u, target, global, out enemy) || !world.Contact(u, enemy, out x, out y)) return false;
                }
                else if (command == 9) { if (!world.Building(u, out x, out y)) return false; }
                else
                {
                    // Preserve dig/patrol/forced ranged/other specialized commands.
                    if ((command != 0 && command != 3) || world.Stance(u) == 0 || (beat + (uint)id) % 12 != 0) return false;
                    target = world.Nearby(id, u, s.EngageTiles * 8, out global);
                    if (target == 0 || !world.Enemy(id, u, target, global, out enemy) || !world.Contact(u, enemy, out x, out y)) return false;
                }
                if (active.Count >= 10000) return false;
                e = new Engagement { Id = id, SourceGlobal = unchecked((int)u->r_GlobalId), Target = target, TargetGlobal = global, Explicit = explicitOrder, Building = command == 9,
                    Command = command, CommandTarget = NativeWorld.U(u, 0x39A), CommandGlobal = NativeWorld.I(u, 0x39C),
                    AnchorX = NativeWorld.U(u, 0xC0), AnchorY = NativeWorld.U(u, 0xC2),
                    ReturnX = command == 3 ? NativeWorld.U(u, 0xE8) : NativeWorld.U(u, 0xC0),
                    ReturnY = command == 3 ? NativeWorld.U(u, 0xEA) : NativeWorld.U(u, 0xC2), LastPlan = beat - 12,
                    LastAccess = beat, HasAccess = true, ContactX = x, ContactY = y };
                e.ExpectedX = NativeWorld.U(u, 0xE8); e.ExpectedY = NativeWorld.U(u, 0xEA);
                active.Add(u->r_GlobalId, e);
                if (records < 32) {records++;log.LogInfo("[HYBRID] melee-decision id=" + id + " global=" + u->r_GlobalId + " target=" + target + " explicit=" + explicitOrder + " path_pending=true");}
            }
            e.LastBeat = beat;
            bool valid = e.Building || world.Enemy(id, u, e.Target, e.TargetGlobal, out enemy);
            if (valid && unchecked(beat - e.LastAccess) >= 12)
            {
                e.LastAccess = beat;
                e.HasAccess = e.Building ? world.Building(u, out x, out y) : world.Contact(u, enemy, out x, out y);
                e.ContactX = x; e.ContactY = y;
            }
            x = e.ContactX; y = e.ContactY;
            bool reachable = valid && e.HasAccess;
            int leash = world.Stance(u) == 2 ? s.AggressiveLeashTiles : s.DefensiveLeashTiles;
            if (!e.Explicit && (world.Stance(u) == 0 || Math.Max(Math.Abs(NativeWorld.U(u, 0xC0) - e.AnchorX), Math.Abs(NativeWorld.U(u, 0xC2) - e.AnchorY)) > leash)) reachable = false;
            if (!reachable)
            {
                active.Remove(u->r_GlobalId);
                if (!e.Explicit && Matches(u, e))
                {
                    if(world.Move(id, e.ReturnX, e.ReturnY,out _) && StillOwnOrder(id,e,out u))u->r_AIState = 101;
                }
                else if (u->r_AIState == 4) u->r_AIState = 0;
                return false;
            }
            if (u->r_AIState == 106 || u->r_AIState == 107)
            {
                if(contactNotes<32){contactNotes++;log.LogInfo("[HYBRID] native-melee-observed id="+id+" global="+u->r_GlobalId+
                    " state="+u->r_AIState+" victim="+u->r_AttackingUnitId+" victim_global="+u->r_AttackingUnitGlobalId+
                    " command="+u->r_AI_LastIssuedTribeCommand+" damage_dispatch=native authorQA=pending");}
                return true;
            }
            if (unchecked(beat - e.LastPlan) >= 12)
            {
                e.LastPlan = beat;
                bool routed=world.Move(id, x, y,out bool respected);
                if(!respected || !StillOwnOrder(id,e,out u))
                {
                    if(pathNotes<32){pathNotes++;log.LogInfo("[HYBRID] melee-path-refused id="+id+" global="+e.SourceGlobal+" request_respected="+respected+" reason=observer-request-or-identity-order-changed");}
                    active.Remove(unchecked((uint)e.SourceGlobal));return false;
                }
                if (routed)
                {
                    u->r_AIState = 101;
                    e.ExpectedX = NativeWorld.U(u, 0xE8); e.ExpectedY = NativeWorld.U(u, 0xEA);
                }
                if(pathNotes<32){pathNotes++;log.LogInfo("[HYBRID] melee-path id="+id+" global="+e.SourceGlobal+" target="+e.Target+
                    " destination="+x+","+y+" accepted="+routed+" command="+u->r_AI_LastIssuedTribeCommand+
                    " state="+u->r_AIState+" path_flags="+u->r_PathPlanStateBitFlags+" path_length="+u->r_PathPlanLength);}
                // Crowding is not loss of access: keep the melee commitment until next route retry.
            }
            return true;
        }
        private bool StillOwnOrder(int id,Engagement e,out GameUnit* u)
        {
            return Exact(id,out u,out _) && u->r_GlobalId==unchecked((uint)e.SourceGlobal) &&
                e.Command==u->r_AI_LastIssuedTribeCommand && e.CommandTarget==u->r_AI_ContextTargetUnitId &&
                e.CommandGlobal==unchecked((int)u->r_AI_ContextTargetUnitGlobalId);
        }
        internal byte[] Save()
        {
            lock (engineLock) using (var stream = new MemoryStream()) using (var writer = new BinaryWriter(stream))
            {
                writer.Write(1); writer.Write(active.Count);
                foreach (var pair in active)
                {
                    var e = pair.Value; writer.Write(pair.Key);
                    foreach (int v in new[] { e.Id, e.Target, e.TargetGlobal, e.Command, e.CommandTarget, e.CommandGlobal,
                        e.ReturnX, e.ReturnY, e.ExpectedX, e.ExpectedY, e.AnchorX, e.AnchorY }) writer.Write(v);
                    writer.Write(e.LastBeat); writer.Write(e.LastPlan); writer.Write(e.Explicit); writer.Write(e.Building);
                }
                return stream.ToArray();
            }
        }
        internal void Load(byte[] bytes)
        {
            lock (engineLock)
            {
                active.Clear();Array.Clear(sourceGlobals,0,sourceGlobals.Length); if (bytes == null || bytes.Length == 0) return;
                var parsed = new Dictionary<uint, Engagement>();
                var sourceIds=new HashSet<int>();
                using (var stream = new MemoryStream(bytes)) using (var reader = new BinaryReader(stream))
                {
                    if (reader.ReadInt32() != 1) throw new InvalidDataException("Unknown hybrid save version.");
                    int count = reader.ReadInt32(); if (count < 0 || count > 10000) throw new InvalidDataException("Invalid hybrid save count.");
                    for (int i = 0; i < count; i++)
                    {
                        uint global = reader.ReadUInt32(); var e = new Engagement { SourceGlobal = unchecked((int)global), Id = reader.ReadInt32(), Target = reader.ReadInt32(), TargetGlobal = reader.ReadInt32(),
                            Command = reader.ReadInt32(), CommandTarget = reader.ReadInt32(), CommandGlobal = reader.ReadInt32(), ReturnX = reader.ReadInt32(), ReturnY = reader.ReadInt32(),
                            ExpectedX = reader.ReadInt32(), ExpectedY = reader.ReadInt32(), AnchorX = reader.ReadInt32(), AnchorY = reader.ReadInt32(),
                            LastBeat = reader.ReadUInt32(), LastPlan = reader.ReadUInt32(), Explicit = reader.ReadBoolean(), Building = reader.ReadBoolean() };
                        if (global == 0 || global > int.MaxValue || e.Id < 1 || e.Id >= 10000 || e.Target < 0 || e.Target >= 10000 ||
                            e.ReturnX < 0 || e.ReturnX >= 800 || e.ReturnY < 0 || e.ReturnY >= 800 ||
                            e.ExpectedX < 0 || e.ExpectedX >= 800 || e.ExpectedY < 0 || e.ExpectedY >= 800 ||
                            e.AnchorX < 0 || e.AnchorX >= 800 || e.AnchorY < 0 || e.AnchorY >= 800)
                            throw new InvalidDataException("Invalid hybrid engagement.");
                        // Access is always revalidated in the loaded world; never persist a route assumption.
                        if(!sourceIds.Add(e.Id))throw new InvalidDataException("Duplicate hybrid source slot.");
                        e.LastAccess = e.LastBeat - 12;
                        parsed.Add(global, e);
                    }
                    if (stream.Position != stream.Length) throw new InvalidDataException("Trailing hybrid save bytes.");
                }
                foreach (var pair in parsed){active.Add(pair.Key,pair.Value);sourceGlobals[pair.Value.Id]=pair.Key;}
            }
        }
        internal void Clear() { lock (engineLock){active.Clear();Array.Clear(sourceGlobals,0,sourceGlobals.Length);} }
        public void Dispose()
        {
            lock (engineLock)
            {
                if(disposed)return;
                disposed = true; suppress=false; scopedId=0; bool failed = false;
                // Restore inner calls while new update callbacks are still
                // serialized through our entry. Keep relay forwarders valid.
                try { callers?.Dispose(); }
                catch(Exception ex){failed=true;log.LogError("[HYBRID] caller detach failed: "+ex.Message);}
                try
                {
                    if(update!=null)
                    {
                        if(update.IsHooked())
                        {
                            var live=RedBird.Core.Memory.CodePatch.Read((ulong)(module+UpdateRva).ToInt64(),32);
                            if(publishedUpdate==null || !live.AsSpan().SequenceEqual(publishedUpdate))
                                throw new InvalidOperationException("Mounted update entry changed by another owner; refusing restoration.");
                            if(!update.UnHook() || update.IsHooked())
                                throw new InvalidOperationException("Mounted update entry did not detach.");
                        }
                        updateDetached=true;
                        update.Dispose();
                    }
                }
                catch(Exception ex){failed=true;log.LogError("[HYBRID] update detach failed: "+ex.Message);}
                if(update!=null || callers!=null)RetiredRoots.Add(this);
                if(failed)FailedRoots.Add(this);
                // Do not clear delegates/native entry: queued update/query/shot
                // callbacks must still forward exactly once after detachment.
                active.Clear();
                Array.Clear(sourceGlobals,0,sourceGlobals.Length);
            }
        }
    }
}
