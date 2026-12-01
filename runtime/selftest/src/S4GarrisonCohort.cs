namespace ByzantineSelfTest
{
    using System;

    // Diagnostic admission data only. Each tuple is qualified against an exact
    // official package, declared signatures and normalized IL. This selects no
    // hook or runtime fallback and does not claim that a live placement passed.
    internal sealed class S4GarrisonCohort
    {
        internal readonly string Name, SeSha, RedBirdSha, PreloaderSha;
        internal readonly Guid SeMvid, RedBirdMvid, PreloaderMvid;
        private readonly bool se2150;
        internal const int PatchToken = 0x0600007c;

        internal static readonly S4GarrisonCohort Legacy = new S4GarrisonCohort(false,"SE 2.14.6 / RedBird 1.5",
            "904f735abae1843d2faa2c0229f060c129f0c4c455db0eb5e9503019daa3f61d","cb76e769-44b6-4d35-9cbd-311dcdcb6c6c",
            "ee4b036c486077f7d8898ae054f124edde73e6ae1a059e8991c361e2b720d29f","0ca8fc0a-fb1d-4661-b68d-51f2000bad45",
            "6f205a3983c7e69c6c7d24080a8a9eb4d388cebf363ca608adb9fc8957a59828","6dfcf87e-0709-4ade-aa32-e547438318c0");
        // Official 40cf03c1 package; offline metadata/IL review 2026-12-01.
        internal static readonly S4GarrisonCohort Official215 = new S4GarrisonCohort(true,"SE 2.15.0 / RedBird 1.6",
            "e4e4694d948eee7b6704cf9ed7a45c52239d03b63fdde5924e4a111279c5f132","875c8b63-458b-49bc-b362-419444928505",
            "6e14108c9c8b98af8fb7ce202e03c770ce144e6f9ac01ae5958bd7fb0d8ca03a","f3fb097f-6dd4-4c92-89e2-446b61dbadba",
            "6602695bf7bc016b51cca6aaefab053ed66af9b2d42bc4b4c2c5514fe5d008e4","8d3f9399-6d40-498a-bedf-2ff04695dcc7");

        private S4GarrisonCohort(bool se2150,string name,string seSha,string seMvid,string redBirdSha,string redBirdMvid,string preloaderSha,string preloaderMvid)
        {
            this.se2150=se2150; Name=name; SeSha=seSha; SeMvid=Guid.Parse(seMvid);
            RedBirdSha=redBirdSha; RedBirdMvid=Guid.Parse(redBirdMvid);
            PreloaderSha=preloaderSha; PreloaderMvid=Guid.Parse(preloaderMvid);
        }

        // All six observations belong to one tuple. Correct individual files
        // from different releases are deliberately insufficient.
        internal static S4GarrisonCohort Select(string seSha,Guid seMvid,string redBirdSha,Guid redBirdMvid,string preloaderSha,Guid preloaderMvid)
        {
            if(Legacy.Matches(seSha,seMvid,redBirdSha,redBirdMvid,preloaderSha,preloaderMvid)) return Legacy;
            if(Official215.Matches(seSha,seMvid,redBirdSha,redBirdMvid,preloaderSha,preloaderMvid)) return Official215;
            throw new InvalidOperationException("S4 SE/RedBird/preloader cohort is not reviewed");
        }
        private bool Matches(string seSha,Guid seMvid,string redBirdSha,Guid redBirdMvid,string preloaderSha,Guid preloaderMvid)
            => SeSha==seSha && SeMvid==seMvid && RedBirdSha==redBirdSha && RedBirdMvid==redBirdMvid &&
                PreloaderSha==preloaderSha && PreloaderMvid==preloaderMvid;

        // Keys are the existing 2.14.6 S4 tokens. Full declared-member and typed
        // runtime signatures are still checked after translation. Unknown keys
        // refuse; this never searches by name or changes another module's token.
        internal int Token(int canonical)
        {
            switch(canonical)
            {
                case 0x06000520: return se2150?0x06000524:canonical; // EventHookBase.get_Phase
                case 0x0600088f: return se2150?0x060008ca:canonical; // BuildStructureEventArgs.get_Unknown1
                case 0x06000a2a: return se2150?0x06000a6b:canonical; // GetBuildingsAsSpan
                case 0x06000a2b: return se2150?0x06000a6c:canonical; // TryGetBuildingById
                case 0x06000c91: return se2150?0x06000cd3:canonical; // GetCurrentMapSize
                case 0x06000c8e: return se2150?0x06000cd0:canonical; // GetTileId
                case 0x06000ca2: return se2150?0x06000ce4:canonical; // GetTileBuildingId
                case 0x06000caa: return se2150?0x06000cec:canonical; // IsTileWalkableAndUnoccupied
                case 0x06000cab: return se2150?0x06000ced:canonical; // IsTileInsideMapBounds
                case 0x06000cac: return se2150?0x06000cee:canonical; // IsValidTileId
                case 0x04000692: case 0x04000693: case 0x04000695: case 0x04000696:
                case 0x0400069d: case 0x0400069e: case 0x040006a1: case 0x040006cf:
                case 0x04002880: case 0x04002883: case 0x0400288b:
                    return canonical; // Existing named building/readback fields retain their metadata identities.
                default: throw new InvalidOperationException("Unqualified S4 SE token: "+canonical.ToString("x8"));
            }
        }
    }
}
