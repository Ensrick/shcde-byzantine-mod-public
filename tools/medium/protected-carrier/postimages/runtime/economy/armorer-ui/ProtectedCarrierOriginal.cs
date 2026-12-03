#if BYZ_PROTECTED_CARRIER_BINDING
using System;
using System.Threading;

namespace ByzantineArmorerUI
{
    // Main-to-satellite port. Its signature carries no APIShared or native pointer.
    internal interface IProtectedCarrierOriginal
    {
        object Gate { get; }
        bool HasCapacityAuthority { get; }
        bool TryOpen(int slot, out ProtectedCarrierInvocation call, out string reason);
    }

    internal static class ProtectedCarrierOriginalBinding
    {
        internal static bool TryPublish(ref IProtectedCarrierOriginal binding, IProtectedCarrierOriginal candidate,
            object gate, bool existingOriginalAndAperture, bool hasOrdinaryAuthority, bool idle, out string reason)
        {
            if (gate == null || !Monitor.IsEntered(gate) || candidate == null || !idle ||
                !existingOriginalAndAperture || hasOrdinaryAuthority)
            { reason = "Protected carrier binding requires the idle sole Original/aperture owner, without ordinary save/capacity authority."; return false; }
            try
            {
                if (!ReferenceEquals(candidate.Gate, gate) || !candidate.HasCapacityAuthority)
                { reason = "The matching protected provider and engine monitor are required."; return false; }
            }
            catch (Exception error)
            { reason = "Protected owner authority read failed: " + error.GetType().Name; return false; }
            if (Interlocked.CompareExchange(ref binding, candidate, null) != null)
            { reason = "The protected carrier binding is already published."; return false; }
            reason = string.Empty;
            return true;
        }
    }

    internal readonly struct ProtectedCarrierRetry
    {
        internal readonly int Slot, Carried;
        internal readonly uint Global;
        internal readonly ushort Owner, State;
        internal readonly short Timer;
        internal ProtectedCarrierRetry(int slot, uint global, ushort owner, int carried, ushort state, short timer)
        { Slot = slot; Global = global; Owner = owner; Carried = carried; State = state; Timer = timer; }
    }

    internal readonly struct ProtectedCarrierBranch
    {
        internal readonly MediumDeliveryOutcome Route;
        internal readonly ProtectedCarrierRetry? Retry;
        internal readonly Exception Error;
        internal ProtectedCarrierBranch(MediumDeliveryOutcome route, ProtectedCarrierRetry? retry, Exception error)
        { Route = route; Retry = retry; Error = error; }
    }

    internal sealed class ProtectedCarrierOriginalResult
    {
        internal readonly long Session, Generation;
        internal readonly int Slot, ApertureVisits;
        internal readonly uint Global;
        internal readonly ushort Owner;
        internal readonly bool OriginalInvoked, OriginalReturned, TailVerified;
        internal readonly Exception AdmissionError, OriginalError, VerificationError;
        internal readonly ProtectedCarrierBranch? FirstBranch;
        internal readonly string Reason;
        internal ProtectedCarrierOriginalResult(long session, long generation, int slot, uint global, ushort owner,
            bool invoked, bool returned, Exception originalError, int visits, ProtectedCarrierBranch? firstBranch,
            bool verified, Exception verificationError, string reason, Exception admissionError = null)
        {
            Session = session; Generation = generation; Slot = slot; Global = global; Owner = owner;
            OriginalInvoked = invoked; OriginalReturned = returned; OriginalError = originalError;
            ApertureVisits = visits; FirstBranch = firstBranch; TailVerified = verified;
            VerificationError = verificationError; Reason = reason; AdmissionError = admissionError;
        }

        internal static ProtectedCarrierOriginalResult Refused(int slot, string reason, Exception error = null) =>
            new ProtectedCarrierOriginalResult(0, 0, slot, 0, 0, false, false, null, 0, null, false, null, reason, error);
    }

    // Runs only inside the existing worker owner's admitted Original. No extra
    // hook, native timer write, or alternate Original is part of this binding.
    internal abstract class ProtectedCarrierInvocation
    {
        private readonly long session, generation;
        private readonly int slot;
        private readonly uint global;
        private readonly ushort owner;
        private bool running, invoked;
        private int visits;
        private ProtectedCarrierBranch? firstBranch;

        protected ProtectedCarrierInvocation(long session, long generation, int slot, uint global, ushort owner)
        { this.session = session; this.generation = generation; this.slot = slot; this.global = global; this.owner = owner; }

        internal MediumDeliveryOutcome Dispatch()
        {
            if (!running || ++visits != 1) return MediumDeliveryOutcome.Retry;
            ProtectedCarrierBranch choice;
            try
            {
                choice = Decide();
                if (choice.Route != MediumDeliveryOutcome.VirtualCommitted && choice.Route != MediumDeliveryOutcome.Retry)
                    choice = new ProtectedCarrierBranch(MediumDeliveryOutcome.Retry, null, choice.Error);
            }
            catch (Exception error) { choice = new ProtectedCarrierBranch(MediumDeliveryOutcome.Retry, null, error); }
            firstBranch = choice;
            return choice.Route;
        }

        internal ProtectedCarrierOriginalResult Run(Action original)
        {
            if (original == null || invoked)
                return ProtectedCarrierOriginalResult.Refused(slot, "Only the exact cached Original may run once.");
            invoked = true;
            running = true;
            bool returned = false;
            Exception nativeError = null, verifyError = null;
            try { original(); returned = true; }
            catch (Exception error) { nativeError = error; }
            finally { running = false; }

            bool verified = false;
            string reason = null;
            try { verified = Verify(returned, out reason) && returned; }
            catch (Exception error) { verifyError = error; }
            return new ProtectedCarrierOriginalResult(session, generation, slot, global, owner, true, returned, nativeError,
                visits, firstBranch, verified, verifyError, reason);
        }

        protected abstract ProtectedCarrierBranch Decide();
        protected abstract bool Verify(bool originalReturned, out string reason);
    }
}
#endif
