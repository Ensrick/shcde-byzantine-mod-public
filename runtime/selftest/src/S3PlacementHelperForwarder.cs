using System;
using System.Runtime.InteropServices;
using System.Threading;

namespace ByzantineSelfTest
{
    // FBCB9319 / RVA7B060: raw integer result, including occupied-cell result2.
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    internal delegate int S3PlacementCellNative(IntPtr receiver, int packedTileId,
        int playerId, int mapperRaw, int argument5);

    internal readonly struct S3PlacementHelperRecord
    {
        internal readonly IntPtr Receiver;
        internal readonly int PackedTileId, PlayerId, MapperRaw, Argument5, Result, Sequence;
        internal readonly S3PlacementScalars? EntryScalars;
        internal readonly string ScalarProblem;
        internal S3PlacementHelperRecord(IntPtr receiver, int id, int player, int mapper,
            int argument5, int result, int sequence, S3PlacementScalars? scalars, string problem)
        {
            Receiver = receiver; PackedTileId = id; PlayerId = player; MapperRaw = mapper;
            Argument5 = argument5; Result = result; Sequence = sequence;
            EntryScalars = scalars; ScalarProblem = problem;
        }
    }

    // No address resolution, native calls of its own, hooking, logging or activation.
    // The supplied original represents the one call already made by the native caller.
    internal sealed class S3PlacementHelperForwarder
    {
        internal const int MaximumSamples = 256; // Chosen work budget, not a native call-count claim.
        private readonly S3PlacementCellNative original;
        private readonly IS3PlacementScalarSource scalars;
        private readonly object gate;
        private readonly Func<bool> lifetimeIsCurrent;
        private readonly Func<bool> readScopeIsCurrent;
        private volatile bool capture;
        private int depth, thread, player, mapper, argument5, limit;
        private IntPtr receiver;
        internal int Calls { get; private set; }
        internal int Samples { get; private set; }
        internal int Filtered { get; private set; }
        internal int ObserverFaults { get; private set; }
        private int originalExceptions, unqualifiedCallbacks;
        internal int OriginalExceptions => Volatile.Read(ref originalExceptions);
        internal int UnqualifiedCallbacks => Volatile.Read(ref unqualifiedCallbacks);
        internal int ScopeRefused { get; private set; }
        internal int ScalarReadFailures { get; private set; }
        internal int Generation { get; private set; }
        internal bool BudgetExceeded { get; private set; }
        internal S3PlacementHelperRecord? FirstNonzero { get; private set; }

        internal S3PlacementHelperForwarder(S3PlacementCellNative original,
            IS3PlacementScalarSource scalars, object gate, Func<bool> lifetimeIsCurrent)
        {
            this.original = original ?? throw new ArgumentNullException(nameof(original));
            this.scalars = scalars ?? throw new ArgumentNullException(nameof(scalars));
            this.gate = gate ?? throw new ArgumentNullException(nameof(gate));
            this.lifetimeIsCurrent = lifetimeIsCurrent ?? throw new ArgumentNullException(nameof(lifetimeIsCurrent));
            readScopeIsCurrent = ScopeIsCurrent;
        }

        internal void Begin(IntPtr receiver, int player, int mapper, int argument5, int sampleLimit = MaximumSamples)
        {
            if (!Monitor.IsEntered(gate) || depth != 0 || capture)
                throw new InvalidOperationException("Helper capture requires the owned idle simulation boundary.");
            if (receiver == IntPtr.Zero || sampleLimit < 1 || sampleLimit > MaximumSamples || !lifetimeIsCurrent())
                throw new InvalidOperationException("Helper receiver lifetime or capture budget is unqualified.");
            this.receiver = receiver; this.player = player; this.mapper = mapper; this.argument5 = argument5;
            thread = Environment.CurrentManagedThreadId; limit = sampleLimit;
            Calls = Samples = Filtered = ObserverFaults = ScopeRefused = ScalarReadFailures = 0;
            originalExceptions = unqualifiedCallbacks = 0;
            BudgetExceeded = false; FirstNonzero = null; Generation++;
            capture = true; // Publish after the complete scope has been established.
        }

        internal void Stop()
        {
            if (!Monitor.IsEntered(gate)) throw new InvalidOperationException("Helper stop requires the owned boundary.");
            capture = false;
        }

        private bool ScopeIsCurrent()
            => capture && Monitor.IsEntered(gate) && Environment.CurrentManagedThreadId == thread && lifetimeIsCurrent();

        internal int Forward(IntPtr actualReceiver, int id, int actualPlayer, int actualMapper, int actualArgument5)
        {
            int currentDepth = Interlocked.Increment(ref depth);
            bool sampled = false;
            int sequence = 0;
            S3PlacementScalars? before = null;
            string problem = null;
            try
            {
                try
                {
                    // Wrong-thread/unlocked/reentrant calls still forward unchanged, without pointer reads.
                    if (capture && (currentDepth != 1 || !Monitor.IsEntered(gate) || Environment.CurrentManagedThreadId != thread))
                        Interlocked.Increment(ref unqualifiedCallbacks);
                    if (capture && currentDepth == 1 && Monitor.IsEntered(gate) && Environment.CurrentManagedThreadId == thread)
                    {
                        Calls++;
                        if (FirstNonzero.HasValue) { /* Already have the sole retained record. */ }
                        else if (actualReceiver != receiver || actualPlayer != player || actualMapper != mapper || actualArgument5 != argument5)
                            Filtered++;
                        else if (Samples >= limit) BudgetExceeded = true;
                        else if (ScopeIsCurrent())
                        {
                            sequence = ++Samples; sampled = true;
                            if (!scalars.TryRead(unchecked((ulong)actualReceiver.ToInt64()), readScopeIsCurrent, out before, out problem))
                                ScalarReadFailures++;
                        }
                        else ScopeRefused++;
                    }
                }
                catch (Exception) { ObserverFaults++; sampled = false; }

                int result;
                try
                {
                    // Exactly one unchanged forwarding call. No catch converts its exception or result.
                    result = original(actualReceiver, id, actualPlayer, actualMapper, actualArgument5);
                }
                catch { Interlocked.Increment(ref originalExceptions); throw; }

                if (sampled && result != 0)
                {
                    try
                    {
                        if (!ScopeIsCurrent()) { before = null; problem = "scope-after-original"; }
                        // Entry-only sequential scalars. Native execution may have changed them afterwards.
                        FirstNonzero = new S3PlacementHelperRecord(actualReceiver, id, actualPlayer, actualMapper,
                            actualArgument5, result, sequence, before, problem);
                    }
                    catch (Exception) { ObserverFaults++; }
                }
                return result;
            }
            finally { Interlocked.Decrement(ref depth); }
        }

    }
}
