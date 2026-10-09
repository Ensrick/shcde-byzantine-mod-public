using System;
using System.Threading;

namespace ByzantineUnits
{
    /// <summary>Cosmetic R76 shot chains and original paced directional idles.
    /// R78 also handles native state changes that retain the preceding image.
    /// No native counters, AI, projectile events or gameplay values are written.</summary>
    public static class SentinelRangedAnimation
    {
        public const int First = 43008, PatternStride = 8192, HeightStride = 2048;
        public const int DrawUpdates = 57, ReleaseUpdates = 69, ReleaseEvent = 45;
        public const int AlertIdleFirst = 49152, RelaxedIdleFirst = 49664;
        public const int IdlePhases = 64, IdleUpdates = 320;
        public const int MaxSlot = RelaxedIdleFirst + IdlePhases * 8 - 1 + 6 * PatternStride;
        private static readonly int[] DrawStarts = {0,12,21,27,33,39,45,51};
        private static readonly int[] ReleaseStarts = {0,3,9,18,30,45,48,51};
        private static long sessionEpoch;
        public static void ResetSession() { Interlocked.Increment(ref sessionEpoch); }

        public struct State
        {
            internal bool Initialized, Ready, Idling;
            internal int Global, Owner, Phase, IdleOwner, Height;
            internal long Started, LastTick, IdleStarted, SessionEpoch;
        }

        private static bool IsAim(int slot) => slot>=320 && slot<=327 ||
            slot>=448 && slot<=479 || slot>=544 && slot<=575;
        private static bool IsRelease(int slot) => slot>=384 && slot<=447 ||
            slot>=480 && slot<=543 || slot>=576 && slot<=639;

        private static bool Complete(int first, Func<int,bool> has)
        {
            // Every requested pose is checked again below; endpoints establish
            // a complete export contract, never an allocation or native ID.
            return has(first) && has(first+455) && has(first+456) && has(first+463) &&
                has(first+464) && has(first+1015);
        }

        /// <summary>Eleven fixed one-time paint diagnostics; no per-pose keys.</summary>
        public static string DiagnosticKey(int artSlot, int owner, bool ready, int nativeSlot = -1)
        {
            if (artSlot<First && (owner==4 || owner==5 || owner==6 ||
                owner==0 && (IsAim(nativeSlot) || IsRelease(nativeSlot))))
                return "sentinel-r78:legacy-archery-fallback";
            if (artSlot < SentinelMeleeAnimation.First) return null;
            if (artSlot < First) return "sentinel-r77:melee";
            if (ready && owner==0) return "sentinel-r78:decision-wait";
            if (ready && owner==5 && IsRelease(nativeSlot)) return "sentinel-r78:release-handoff";
            if (ready && ((owner==5 && nativeSlot>=256 && nativeSlot<=319) ||
                (owner==6 && IsAim(nativeSlot)) || (owner==4 && (IsRelease(nativeSlot) || nativeSlot>=688 && nativeSlot<=718)) ||
                (owner==8 || owner==11) && (IsAim(nativeSlot) || IsRelease(nativeSlot) || nativeSlot>=256 && nativeSlot<=319)))
                return "sentinel-r78:retained-image";
            return owner==4 ? "sentinel-r77:draw" : owner==5 ? "sentinel-r77:aim" :
                owner==6 ? "sentinel-r77:release" : ready ? "sentinel-r77:ready" :
                owner==8 ? "sentinel-r77:alert-idle" : "sentinel-r77:relaxed-idle";
        }

        public static int ArtSlot(ref State state, long tick, int global, int owner,
            int nativeSlot, int facing, int aimBand, bool hasLivingRangedTarget,
            int fallback, Func<int,bool> hasFrame, int nativeState = -1)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (global <= 0 || tick < 0 || facing < 0 || facing > 7)
            { state=default; return fallback; }
            long epoch=Interlocked.Read(ref sessionEpoch);
            if (state.Global != global || tick < state.LastTick || state.SessionEpoch!=epoch)
                state=new State {Global=global,SessionEpoch=epoch};
            state.LastTick=tick;
            int bank=SentinelSlots.Pattern(global)*PatternStride;
            if (nativeState < 0) nativeState=owner;
            // ArcherUpdate writes AI5/6/0 without necessarily writing a new image.
            // Keep the current archery sequence only for these audited handoffs.
            // Real movement, melee, death and cheer states still reset below.
            bool drawImage=nativeSlot>=256 && nativeSlot<=319;
            bool releaseImage=IsRelease(nativeSlot);
            bool aimImage=IsAim(nativeSlot);
            bool waitImage=nativeSlot>=688 && nativeSlot<=718;
            bool retained=nativeState==0 && (drawImage || releaseImage || aimImage || waitImage) ||
                nativeState==5 && (drawImage || releaseImage) ||
                nativeState==6 && aimImage || nativeState==4 && (releaseImage || aimImage || waitImage) ||
                (nativeState==8 || nativeState==11) && (drawImage || releaseImage || aimImage);
            if (retained && state.Ready && hasLivingRangedTarget)
            {
                int first=First+bank+state.Height*HeightStride;
                if (Complete(first,hasFrame))
                {
                    int chosen=first+facing;
                    if (nativeState==5 && releaseImage && state.Initialized && state.Owner==6)
                    {
                        int handoffElapsed=(int)Math.Min(ReleaseUpdates-1,Math.Max(0,tick-state.Started));
                        chosen=first+464+handoffElapsed*8+facing;
                    }
                    else if (nativeState==5 && drawImage) chosen=first+(DrawUpdates-1)*8+facing;
                    else if (nativeState==6 && aimImage) chosen=first+456+facing;
                    if (hasFrame(chosen)) return chosen;
                }
                state=default; return fallback;
            }
            // AI0 is a decision state; never run the previous owner's clock over
            // an unrelated image or revive a cancelled chain through EffectiveState.
            if (nativeState==0 && !waitImage) { state=default; return fallback; }
            if ((owner==8 || owner==11) && nativeSlot>=688 && nativeSlot<=718)
            {
                state.Initialized=false;
                int ready=First+bank+state.Height*HeightStride;
                if (state.Ready && hasLivingRangedTarget && Complete(ready,hasFrame))
                {
                    int chosenReady=ready+facing;
                    if (hasFrame(chosenReady)) return chosenReady;
                }
                state.Ready=false;
                // Native front-only/ping-pong idle phase is deliberately not
                // used as the cosmetic clock. Repeated paints cannot speed it.
                if (!state.Idling || state.IdleOwner!=owner)
                { state.IdleStarted=tick; state.IdleOwner=owner; state.Idling=true; }
                int first=(owner==8 ? AlertIdleFirst : RelaxedIdleFirst)+bank;
                int phase=(int)((tick-state.IdleStarted)%IdleUpdates)/5;
                int chosen=first+phase*8+facing;
                return hasFrame(first) && hasFrame(first+511) && hasFrame(chosen) ? chosen : fallback;
            }
            state.Idling=false;
            int nativeFirst=owner==4 ? 256 : owner==5 ?
                nativeSlot>=544 && nativeSlot<=575 ? 544 : nativeSlot>=448 && nativeSlot<=479 ? 448 : 320 :
                owner==6 ? nativeSlot>=576 && nativeSlot<=639 ? 576 : nativeSlot>=480 && nativeSlot<=543 ? 480 : 384 : -1;
            int count=owner==5 ? (nativeFirst==320 ? 8 : 32) : 64;
            if (nativeFirst<0 || nativeSlot<nativeFirst || nativeSlot>=nativeFirst+count)
            { state=default; return fallback; }
            int phaseNative=(nativeSlot-nativeFirst)/8;
            if (!state.Initialized || state.Owner!=owner)
            {
                state.Height=owner==4 ? aimBand>0 ? 1 : aimBand<0 ? 2 : 0 :
                    nativeFirst==448 || nativeFirst==480 ? 1 : nativeFirst==544 || nativeFirst==576 ? 2 : 0;
                state.Initialized=true;state.Owner=owner;state.Phase=phaseNative;
                state.Started=tick-(owner==4 ? DrawStarts[phaseNative] : owner==6 ? ReleaseStarts[phaseNative] : 0);
            }
            else if (state.Phase!=phaseNative && owner!=5)
            {
                state.Started=tick-(owner==4 ? DrawStarts[phaseNative] : ReleaseStarts[phaseNative]);
                state.Phase=phaseNative;
            }
            int firstShot=First+bank+state.Height*HeightStride;
            if (!Complete(firstShot,hasFrame))
            { state.Ready=false; return fallback; }
            int elapsed=(int)Math.Min(int.MaxValue,Math.Max(0,tick-state.Started));
            int chosenShot;
            if (owner==5) chosenShot=firstShot+456+facing;
            else
            {
                int[] starts=owner==4 ? DrawStarts : ReleaseStarts;
                int limit=phaseNative==7 ? (owner==4 ? DrawUpdates : ReleaseUpdates) : starts[phaseNative+1];
                int pose=Math.Min(limit-1,Math.Max(starts[phaseNative],elapsed));
                chosenShot=firstShot+(owner==6 ? 464 : 0)+pose*8+facing;
            }
            if (!hasFrame(chosenShot)) { state.Ready=false; return fallback; }
            state.Ready=true;
            return chosenShot;
        }
    }
}
