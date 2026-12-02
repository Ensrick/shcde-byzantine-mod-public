using System;

namespace ByzantineSelfTest
{
    // The paid probe uses the same exact provider tuples as the editor probe.
    // Its private-member tokens belong to the pinned Garrison, SDK and Units DLLs.
    internal static class S5PaidRecruitmentCohort
    {
        internal const string R3Sha = "8d77d5e9b30f6bdc2aa60055a5950ea75d259c9d1c9667a04a7d598e1da9d609";
        private static readonly Guid R3Mvid = new Guid("b58e2dc8-2e7f-419e-bf7d-bc9786b1bf15");

        internal readonly struct Stamp
        {
            internal readonly string Sha;
            internal readonly Guid Mvid;

            internal Stamp(string sha, Guid mvid)
            {
                Sha = sha;
                Mvid = mvid;
            }
        }

        internal static S4GarrisonCohort Select(Stamp extender, Stamp redBird, Stamp preloader,
            Stamp r3, bool preloaderPatchIsEmpty)
        {
            if (r3.Sha != R3Sha || r3.Mvid != R3Mvid || !preloaderPatchIsEmpty)
                throw new InvalidOperationException("Paid Garrison provider R3 or managed-load authority is not reviewed.");

            return S4GarrisonCohort.Select(extender.Sha, extender.Mvid, redBird.Sha, redBird.Mvid,
                preloader.Sha, preloader.Mvid);
        }
    }
}
