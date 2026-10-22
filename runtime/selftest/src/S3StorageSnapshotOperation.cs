using System;
using System.Threading;

namespace ByzantineSelfTest
{
    // The runtime supplies one private concrete OS boundary. Tests replace only this boundary.
    internal interface IS3StorageSnapshotBoundary
    {
        bool IsAuthorized { get; }
        bool Acquire(uint flags, out ulong module);
        S3StorageScalarPolicy.Plan ValidateAll(ulong heldModule);
        int ReadInt32(ulong address);
        bool ValidateAfter(ulong heldModule);
        bool Release(ulong heldModule);
    }

    internal sealed class S3StorageSnapshotResult
    {
        internal bool Acquired, ReleaseAttempted, Released, Passed;
        internal ulong HeldModule, Receiver;
        internal ulong[] ReadAddresses;
        internal int ReadAttempts, ReadSuccesses;
        internal int[] Cells;
        internal string Error, ReleaseError;
    }

    // One loader reference spans all validation and reads. No retry, finalizer or native call is hidden here.
    internal static class S3StorageSnapshotOperation
    {
        internal static bool AfterDescriptors(bool snapshotOptIn, bool descriptorsCollected) => snapshotOptIn && descriptorsCollected;
        internal static bool TryClaim(ref int attempted) => Interlocked.CompareExchange(ref attempted, 1, 0) == 0;
        internal const uint FromAddress = 4; // Neither PIN(1) nor UNCHANGED_REFCOUNT(2).
        internal static S3StorageSnapshotResult Run(IS3StorageSnapshotBoundary boundary)
        {
            var result = new S3StorageSnapshotResult();
            try
            {
                if (boundary == null || !boundary.IsAuthorized) throw new InvalidOperationException("snapshot-opt-in-or-boundary");
                result.Acquired = boundary.Acquire(FromAddress, out result.HeldModule);
                if (!result.Acquired) throw new InvalidOperationException("module-reference-acquisition-failed");
                if (result.HeldModule == 0) throw new InvalidOperationException("acquired-module-is-zero");
                var plan = boundary.ValidateAll(result.HeldModule);
                if (plan == null || plan.Addresses.Length != 7) throw new InvalidOperationException("complete-seven-cell-plan-required");
                result.Receiver = plan.Receiver;
                result.ReadAddresses = (ulong[])plan.Addresses.Clone();
                var values = new int[7];
                for (int i = 0; i < values.Length; i++)
                {
                    result.ReadAttempts++;
                    values[i] = boundary.ReadInt32(result.ReadAddresses[i]);
                    result.ReadSuccesses++;
                }
                if (!boundary.ValidateAfter(result.HeldModule)) throw new InvalidOperationException("post-read-boundary-drift");
                result.Cells = values;
            }
            catch (Exception ex) { result.Error = Bounded(ex); result.Cells = null; }
            finally
            {
                if (result.Acquired)
                {
                    result.ReleaseAttempted = true;
                    try
                    {
                        result.Released = boundary.Release(result.HeldModule);
                        if (!result.Released) result.ReleaseError = "FreeLibrary-returned-false";
                    }
                    catch (Exception ex) { result.ReleaseError = Bounded(ex); }
                }
            }
            result.Passed = result.Error == null && result.ReleaseError == null && result.Released && result.ReadSuccesses == 7;
            if (!result.Passed) result.Cells = null;
            return result;
        }

        private static string Bounded(Exception ex)
        {
            string value = ex.GetType().Name + ":" + ex.Message;
            return value.Length <= 256 ? value : value.Substring(0, 256);
        }
    }
}
