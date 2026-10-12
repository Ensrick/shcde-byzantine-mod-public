using Iced.Intel;
using RedBird.Core.Memory;
using RedBird.X64.Hooks;
using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;

namespace ByzantineMountedHybrid
{
    // Replace only the eight five-byte CALL instructions in Horse Archer's FSM.
    // Shared query/shoot entries are callable dependencies, never our patch sites.
    // A nearby tail-jump relay retains the original Win64 CALL stack/shadow space.
    internal sealed class NativeCallerRoutes : IDisposable
    {
        internal const int FunctionLength = 0x114B;
        // The outer update detour owns the entry; HybridController pins these bytes pristine.
        internal const int EntryLength = 32;
        internal static readonly int[] QuerySites = { 0x16E607, 0x16E63C, 0x16E74E, 0x16E989 };
        internal static readonly int[] ShootSites = { 0x16E945, 0x16E9AF, 0x16E9C1, 0x16EE6D };
        private readonly List<X64AssemblyPatch> patches = new List<X64AssemblyPatch>();
        private readonly List<Tuple<ulong, byte[]>> outputs = new List<Tuple<ulong, byte[]>>();
        private readonly Delegate queryRoot, shootRoot;
        private static readonly List<NativeCallerRoutes> FailedRoots = new List<NativeCallerRoutes>();
        private bool disposed;
        internal OwnSpanReport Coexistence { get; }

        // Every byte this plugin writes inside the Horse Archer controller: the outer
        // update detour at the entry and the eight five-byte CALLs it reroutes.
        internal static CodeSpan[] OwnSpans() =>
            new[] { new CodeSpan(HybridController.UpdateRva, EntryLength) }
                .Concat(QuerySites.Concat(ShootSites).OrderBy(s => s).Select(s => new CodeSpan(s, 5))).ToArray();

        internal NativeCallerRoutes(IntPtr module, ReadOnlySpan<byte> image,
            HybridController.QueryFn query, HybridController.ShootFn shoot, Action<int> afterInstall=null)
        {
            queryRoot = query; shootRoot = shoot;
            ByzantineUnits.NativeGuard.RequireImageBytes(image, HybridController.UpdateRva, FunctionLength,
                "569b2e3458fcb4e77e204427284623f84c13cc04ec6a8318886d1383b0d287af", "complete Horse Archer controller");
            ulong entry = unchecked((ulong)(module + HybridController.UpdateRva).ToInt64());
            // 0.1.3 (FWP-D2-01): verify only the spans this plugin owns. SE 2.14 installs
            // engage-range inline hooks inside this function whose displaced bytes end where
            // our CALLs at 16E63C/16E74E/16E989 begin (SE v2.14.1 BulkUnitDetours.cs:1136,
            // 1153-1164). Foreign bytes elsewhere are accepted; any overlap with an own span,
            // live or declared in SE's public hook list, refuses before a caller is changed.
            var liveFunction=CodePatch.Read(entry,FunctionLength);
            var window=new CodeSpan(HybridController.UpdateRva,FunctionLength);
            var declared=SeEngageSpans.Read(module,window,out string source);
            Coexistence=LivePatchPolicy.RequireOwnSpans(liveFunction,image.Slice(HybridController.UpdateRva,FunctionLength),
                HybridController.UpdateRva,OwnSpans(),declared,source);
            var decoder = Decoder.Create(64, new ByteArrayCodeReader(image.Slice(HybridController.UpdateRva, FunctionLength).ToArray()), entry);
            var found = new Dictionary<int, int>();
            // Confirm instruction boundaries through the final audited call. The
            // complete function is pinned independently, including its jump table.
            ulong last = unchecked((ulong)(module + ShootSites.Max() + 5).ToInt64());
            while (decoder.IP < last)
            {
                Instruction i = decoder.Decode();
                if (i.IsInvalid) throw new InvalidOperationException("Invalid Horse Archer call-site decode.");
                if (i.Mnemonic != Mnemonic.Call || i.Op0Kind != OpKind.NearBranch64) continue;
                int target = checked((int)(i.NearBranchTarget - unchecked((ulong)module.ToInt64())));
                if (target != HybridController.QueryRva && target != HybridController.ShootRva) continue;
                if (i.Length != 5) throw new InvalidOperationException("Expected five-byte native CALL.");
                found.Add(checked((int)(i.IP - unchecked((ulong)module.ToInt64()))), target);
            }
            if (found.Count != 8 || QuerySites.Any(s => !found.TryGetValue(s,out int t) || t != HybridController.QueryRva) ||
                ShootSites.Any(s => !found.TryGetValue(s,out int t) || t != HybridController.ShootRva))
                throw new InvalidOperationException("Horse Archer query/shoot call inventory differs.");
            foreach (int site in found.Keys)
            {
                byte[] live = CodePatch.Read(unchecked((ulong)(module+site).ToInt64()), 5);
                if (!live.AsSpan().SequenceEqual(image.Slice(site,5)))
                    throw new InvalidOperationException("Mounted hybrid caller conflict at RVA " + site.ToString("X"));
            }
            try
            {
                ulong qr = Relay(entry, queryRoot), sr = Relay(entry, shootRoot);
                foreach (int site in found.Keys.OrderBy(x=>x))
                {
                    ulong address = unchecked((ulong)(module + site).ToInt64());
                    ulong relay = found[site] == HybridController.QueryRva ? qr : sr;
                    var patch = new X64AssemblyPatch(address, 5, name:"mounted-hybrid-caller-"+site.ToString("X"));
                    patches.Add(patch);
                    patch.Generate((asm, _) => asm.call(relay));
                    if (patch.BodyByteCount != 5 || patch.OverwrittenByteCount != 5)
                        throw new InvalidOperationException("Caller patch must replace exactly its original CALL.");
                    int delta = checked((int)(unchecked((long)relay)-unchecked((long)address)-5));
                    var expected = new byte[5]; expected[0] = 0xE8; BitConverter.GetBytes(delta).CopyTo(expected,1);
                    outputs.Add(Tuple.Create(address,expected));
                    patch.Enable();
                    if (!patch.IsInstalled || !CodePatch.Read(address,5).AsSpan().SequenceEqual(expected))
                        throw new InvalidOperationException("Caller route did not publish its exact five bytes.");
                    afterInstall?.Invoke(patches.Count); // Isolated failure-injection seam; production passes no callback.
                }
            }
            catch
            {
                try { Dispose(); }
                catch { FailedRoots.Add(this); throw; } // Retain delegates if a partial route could not be detached.
                throw;
            }
        }
        private static ulong Relay(ulong near, Delegate callback)
        {
            IntPtr stub = NativeMemoryManager.AllocateStub(near,14);
            if (stub == IntPtr.Zero) throw new InvalidOperationException("No nearby caller relay memory.");
            ulong target = unchecked((ulong)Marshal.GetFunctionPointerForDelegate(callback).ToInt64());
            if (!NativeMemoryManager.WriteStub(stub,CodePatch.BuildAbsoluteJump(target)))
                throw new InvalidOperationException("Caller relay write failed.");
            // AllocateStub uses RedBird's shared process-lifetime slab. Never
            // unmap its page: that would invalidate other plugins' hook stubs.
            return unchecked((ulong)stub.ToInt64());
        }
        public void Dispose()
        {
            if (disposed) return;
            for (int i=patches.Count-1; i>=0; i--)
            {
                if (patches[i].IsInstalled && !CodePatch.Read(outputs[i].Item1,5).AsSpan().SequenceEqual(outputs[i].Item2))
                    throw new InvalidOperationException("Caller route changed by another owner; refusing destructive restoration.");
                patches[i].Dispose();
            }
            disposed=true;
            GC.KeepAlive(queryRoot); GC.KeepAlive(shootRoot);
        }
    }
}
