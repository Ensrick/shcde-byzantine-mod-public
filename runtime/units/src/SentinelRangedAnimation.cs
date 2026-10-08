using System;

namespace ByzantineUnits
{
    /// <summary>R73 candidate: cosmetic dense firing recovery and directional idles.
    /// Native states, counters, arrow release, damage and cadence remain untouched.
    /// No frames means the complete legacy route remains available.</summary>
    public static class SentinelRangedAnimation
    {
        public const int First = 43008, PatternStride = 8192, HeightStride = 2048;
        public const int DrawUpdates = 57, ReleaseUpdates = 69, ReleaseEvent = 45;
        public const int AlertIdleFirst = First + 3 * HeightStride;
        public const int RelaxedIdleFirst = AlertIdleFirst + 128, RestFirst = RelaxedIdleFirst + 128;
        public const int MaxSlot = RestFirst + 120 - 1 + 6 * PatternStride;
        private static readonly int[] DrawStarts = {0,12,21,27,33,39,45,51};
        private static readonly int[] ReleaseStarts = {0,3,9,18,30,45,48,51};

        public struct State
        {
            internal bool Initialized, Alert;
            internal int Global, Owner, Phase, IdleOwner, Height;
            internal long Started, LastTick;
        }

        public static int ArtSlot(ref State state, long tick, int global, int owner,
            int nativeSlot, int facing, int aimBand, int fallback, Func<int,bool> hasFrame)
        {
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            if (global <= 0 || facing < 0 || facing > 7) { state=default; return fallback; }
            if (state.Global != global || tick < state.LastTick) state=new State {Global=global};
            state.LastTick=tick;
            int bank=SentinelSlots.Pattern(global)*PatternStride;
            if ((owner==8 || owner==11) && nativeSlot>=688 && nativeSlot<=718)
            {
                state.Initialized=false;state.IdleOwner=owner;
                int phase=nativeSlot<704 ? nativeSlot-688 : nativeSlot-704;
                int first=nativeSlot>=704 ? RestFirst : owner==8 ? AlertIdleFirst : RelaxedIdleFirst;
                int chosen=first+bank+phase*8+facing;
                return hasFrame(first+bank) && hasFrame(first+bank+(nativeSlot>=704 ? 119 : 127)) && hasFrame(chosen) ? chosen : fallback;
            }
            int nativeFirst=owner==4 ? 256 : owner==5 ?
                nativeSlot>=544 && nativeSlot<=575 ? 544 : nativeSlot>=448 && nativeSlot<=479 ? 448 : 320 :
                owner==6 ? nativeSlot>=576 && nativeSlot<=639 ? 576 : nativeSlot>=480 && nativeSlot<=543 ? 480 : 384 : -1;
            int count=owner==5 ? (nativeFirst==320 ? 8 : 32) : 64;
            if (nativeFirst<0 || nativeSlot<nativeFirst || nativeSlot>=nativeFirst+count)
            { state.Initialized=false;state.IdleOwner=0; return fallback; }
            int phaseNative=(nativeSlot-nativeFirst)/8;
            if (!state.Initialized || state.Owner!=owner)
            {
                if (owner==4 || !state.Initialized) state.Alert=state.IdleOwner==8;
                state.Height=owner==4 ? aimBand>0 ? 1 : aimBand<0 ? 2 : 0 :
                    nativeFirst==448 || nativeFirst==480 ? 1 : nativeFirst==544 || nativeFirst==576 ? 2 : 0;
                state.Initialized=true;state.Owner=owner;state.Phase=phaseNative;
                state.Started=tick-(owner==4 ? DrawStarts[phaseNative] : owner==6 ? ReleaseStarts[phaseNative] : 0);
            }
            else if (state.Phase!=phaseNative && owner!=5)
            {
                // Native phase transitions synchronize observed time; repeated paints do not.
                state.Started=tick-(owner==4 ? DrawStarts[phaseNative] : ReleaseStarts[phaseNative]);
                state.Phase=phaseNative;
            }
            int firstShot=First+bank+state.Height*HeightStride+(state.Alert ? 1024 : 0);
            if (!hasFrame(firstShot) || !hasFrame(firstShot+455) ||
                !hasFrame(firstShot+456) || !hasFrame(firstShot+1015)) return fallback;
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
            return hasFrame(chosenShot) ? chosenShot : fallback;
        }
    }
}
