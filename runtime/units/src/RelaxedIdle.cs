using System;

namespace ByzantineUnits
{
    /// <summary>Which of the Skirmisher's two idle kits a relaxed-idle clip belongs to.</summary>
    public enum IdleKit
    {
        /// <summary>Javelin in hand: the idle block 984-1239, drawn while the javelin cooldown is 0.</summary>
        Javelin = 0,
        /// <summary>No javelin (the sword kit): the idle block 1240-1495, drawn while the cooldown runs.</summary>
        Sword = 1,
    }

    /// <summary>
    /// One occasional relaxed-idle clip in a variant's extension slots (IDLE_CLIPS.md): phase p
    /// (1-32) of facing f is slot First + 8 x (p - 1) + f, facings in the carrier's order.
    /// </summary>
    public sealed class IdleClip
    {
        public IdleClip(string name, IdleKit kit, int first)
        {
            Name = name; Kit = kit; First = first;
        }

        public string Name { get; }
        public IdleKit Kit { get; }
        /// <summary>Slot of phase 1, facing 0.</summary>
        public int First { get; }
        /// <summary>Slot of phase 32, facing 7: every clip owns a whole 32-phase block.</summary>
        public int Last => First + RelaxedIdle.SlotsPerClip - 1;

        public int Slot(int phase, int facing) => First + 8 * (phase - 1) + facing;
    }

    /// <summary>
    /// Occasional clips spliced into the Skirmisher carrier's relaxed idle for a tagged unit (the
    /// Vanguard; IDLE_CLIPS.md). State 11 always plays idle loop B, phases 17-32, 5 updates each,
    /// closing on its own start (CARRIER_SKIRMISHER.md, "Idle (states 8 and 11)"). Each pass ends
    /// with one update of the end-of-pass frame (see <see cref="IsEndOfPass"/>). Each unit waits 3-8
    /// passes of loop B, chosen from its global ID, then at the seam (the request for phase 17) draws
    /// one clip of its kit instead, one clip phase per new native image. A clip is 16 or 32 phases,
    /// one or two whole passes, so it ends on phase 32 and loop B's phase 17 follows it. Any other
    /// state, request or kit stops the clip. Nothing is saved: after a load the unit's clock starts
    /// again. No Unity types, so the offline checks run the same code.
    /// </summary>
    public static class RelaxedIdle
    {
        /// <summary>CARRIER_SKIRMISHER.md: state 11 (relaxed, nearest enemy over 400) always plays loop B.</summary>
        public const int RelaxedState = 11;
        /// <summary>slot = 8 x phase + 976 + facing, phases 1-32, plus 256 while the cooldown runs.</summary>
        public const int JavelinIdleFirst = 984, SwordIdleFirst = 1240, IdleBlockSlots = 256;
        public const int LoopBFirstPhase = 17;
        public const int MaxPhases = 32, MinPhases = 16, SlotsPerClip = MaxPhases * 8;
        /// <summary>Loop B passes between clips: 80 updates each, so 6-16 s at normal speed.</summary>
        public const int MinWaitPasses = 3, MaxWaitPasses = 8;

        private const uint WaitSalt = 0x5741u, ClipSalt = 0xC11Bu;

        /// <summary>One unit's clock, kept with its renderer binding. The default is "not started".</summary>
        public struct State
        {
            internal bool Playing, Waiting;
            internal int Clip, Step, Waited, Wait, Events;

            /// <summary>True while a clip is on show or held; the sprite route re-checks such a unit every frame.</summary>
            public bool IsPlaying => Playing;
        }

        /// <summary>
        /// Whether a native request is a loop B frame of either idle kit, and whether it is loop B's
        /// seam, its first phase (17): slots 1112-1119 with the javelin, 1368-1375 without.
        /// </summary>
        public static bool IsLoopB(int nativeSlot, out IdleKit kit, out bool seam)
        {
            kit = IdleKit.Javelin;
            seam = false;
            int offset;
            if (nativeSlot >= JavelinIdleFirst && nativeSlot < JavelinIdleFirst + IdleBlockSlots)
                offset = nativeSlot - JavelinIdleFirst;
            else if (nativeSlot >= SwordIdleFirst && nativeSlot < SwordIdleFirst + IdleBlockSlots)
            {
                kit = IdleKit.Sword;
                offset = nativeSlot - SwordIdleFirst;
            }
            else return false;
            int phase = offset / 8 + 1;
            if (phase < LoopBFirstPhase) return false;
            seam = phase == LoopBFirstPhase;
            return true;
        }

        /// <summary>
        /// Whether a native request is the idle's end-of-pass frame. When a loop's table ends (the
        /// tables at RVA 0x3210B0 and 0x3210D8 are 1-16 and 17-32, each followed by 0), the idle
        /// handlers draw phase 1 for one update: image facing + 0x3D9 (SkirmisherUpdate case 8 at
        /// DEC:212992, case 11 at DEC:213022). That is loop A's first frame, 984-991 with the javelin
        /// or 1240-1247 while the cooldown runs, and in the relaxed idle it is the only request of
        /// those slots.
        /// </summary>
        public static bool IsEndOfPass(int nativeSlot, out IdleKit kit)
        {
            kit = nativeSlot >= SwordIdleFirst ? IdleKit.Sword : IdleKit.Javelin;
            return (nativeSlot >= JavelinIdleFirst && nativeSlot < JavelinIdleFirst + 8) ||
                   (nativeSlot >= SwordIdleFirst && nativeSlot < SwordIdleFirst + 8);
        }

        /// <summary>
        /// A clip's playable length in an atlas: the highest phase N with any frame, when N is 16 or
        /// 32 (one or two whole passes of loop B, so the clip ends where a pass ends) and phases 1 to N
        /// are complete in all 8 facings; otherwise 0, and the clip stays off. A clip with no frames
        /// is simply absent.
        /// </summary>
        public static int MeasureLength(IdleClip clip, Func<int, bool> hasFrame)
        {
            if (clip == null) throw new ArgumentNullException(nameof(clip));
            if (hasFrame == null) throw new ArgumentNullException(nameof(hasFrame));
            int last = 0;
            for (int phase = 1; phase <= MaxPhases; phase++)
                for (int facing = 0; facing < 8; facing++)
                    if (hasFrame(clip.Slot(phase, facing))) last = phase;
            if (last != MinPhases && last != MaxPhases) return 0;
            for (int phase = 1; phase <= last; phase++)
                for (int facing = 0; facing < 8; facing++)
                    if (!hasFrame(clip.Slot(phase, facing))) return 0;
            return last;
        }

        /// <summary>Every clip's playable length (0 = off); null when the variant has no clips.</summary>
        public static int[] Measure(IdleClip[] clips, Func<int, bool> hasFrame)
        {
            if (clips == null) return null;
            var lengths = new int[clips.Length];
            for (int i = 0; i < clips.Length; i++) lengths[i] = MeasureLength(clips[i], hasFrame);
            return lengths;
        }

        /// <summary>The startup log line that says which clips the atlas brought.</summary>
        public static string Describe(string unit, IdleClip[] clips, int[] lengths, Func<int, bool> hasFrame)
        {
            if (clips == null || lengths == null) return unit + ": no relaxed idle clips for this unit.";
            var parts = new string[clips.Length];
            for (int i = 0; i < clips.Length; i++)
            {
                bool any = false;
                for (int slot = clips[i].First; slot <= clips[i].Last && !any; slot++) any = hasFrame(slot);
                parts[i] = clips[i].Name + (lengths[i] > 0 ? $" {lengths[i]} phases" :
                    any ? " off (not 16 or 32 whole phases in all 8 facings)" : " not in the atlas");
            }
            return unit + " relaxed idle clips: " + string.Join("; ", parts) +
                ". Each plays now and then in the relaxed idle (AI state 11) of its kit.";
        }

        /// <summary>
        /// Step a unit's clock on a new native image, never on our own repaint of the same image.
        /// <paramref name="effectiveState"/> is SlotRemap.EffectiveState, so the update a unit
        /// spends deciding in state 0 changes nothing.
        /// </summary>
        public static void Advance(ref State s, IdleClip[] clips, int[] lengths, int nativeSlot, int effectiveState, int global)
        {
            if (clips != null && lengths != null && effectiveState == RelaxedState && IsEndOfPass(nativeSlot, out IdleKit endKit))
            {
                // The one-update end-of-pass frame between two passes neither steps nor ends a clip.
                if (s.Playing && clips[s.Clip].Kit != endKit) { s.Playing = false; s.Waiting = false; }
                return;
            }
            if (clips == null || lengths == null || effectiveState != RelaxedState ||
                !IsLoopB(nativeSlot, out IdleKit kit, out bool seam))
            {
                s.Playing = false;
                s.Waiting = false;
                return;
            }
            if (s.Playing)
            {
                if (clips[s.Clip].Kit == kit)
                {
                    if (s.Step < lengths[s.Clip]) { s.Step++; return; }
                    // A clip ends on a pass's phase 32, so the next image is the seam and loop B's
                    // phase 17 follows the clip's last phase. Only if the game restarted loop B during
                    // the clip does the last phase wait here for the seam.
                    if (!seam) return;
                    s.Playing = false;
                    BeginWait(ref s, global);
                    return;
                }
                s.Playing = false; // the kit changed under the clip
                s.Waiting = false;
            }
            if (!seam) return;
            if (!s.Waiting) { BeginWait(ref s, global); return; }
            if (++s.Waited < s.Wait) return;
            int clip = PickClip(clips, lengths, kit, global, s.Events++);
            if (clip < 0) { BeginWait(ref s, global); return; }
            s.Waiting = false;
            s.Playing = true;
            s.Clip = clip;
            s.Step = 1;
        }

        /// <summary>
        /// The slot to draw for a native request: the playing clip's phase in the request's facing,
        /// or the request itself. The end-of-pass frame inside a clip keeps the clip's current phase
        /// on show. Pure, so the per-frame re-check asks it without stepping.
        /// </summary>
        public static int ArtSlot(State s, IdleClip[] clips, int[] lengths, int nativeSlot, int effectiveState)
        {
            IdleKit kit = IdleKit.Javelin;
            if (!s.Playing || clips == null || lengths == null || effectiveState != RelaxedState ||
                !(IsLoopB(nativeSlot, out kit, out _) || IsEndOfPass(nativeSlot, out kit)) ||
                clips[s.Clip].Kit != kit || lengths[s.Clip] <= 0)
                return nativeSlot;
            // Both idle blocks start on a multiple of 8, so the request's facing is its low 3 bits.
            return clips[s.Clip].Slot(Math.Min(s.Step, lengths[s.Clip]), nativeSlot & 7);
        }

        private static void BeginWait(ref State s, int global)
        {
            s.Waiting = true;
            s.Waited = 0;
            s.Wait = MinWaitPasses + (int)(Hash(global, s.Events, WaitSalt) % (uint)(MaxWaitPasses - MinWaitPasses + 1));
        }

        private static int PickClip(IdleClip[] clips, int[] lengths, IdleKit kit, int global, int events)
        {
            int count = 0;
            for (int i = 0; i < clips.Length; i++) if (clips[i].Kit == kit && lengths[i] > 0) count++;
            if (count == 0) return -1;
            int pick = (int)(Hash(global, events, ClipSalt) % (uint)count);
            for (int i = 0; i < clips.Length; i++)
                if (clips[i].Kit == kit && lengths[i] > 0 && pick-- == 0) return i;
            return -1;
        }

        // Chris Wellons' lowbias32 finaliser: a unit's choices depend only on its global ID and how
        // many clips it has started, so units that stop together soon drift apart.
        private static uint Hash(int global, int events, uint salt) =>
            Mix(unchecked((uint)global * 0x9E3779B9u) ^ Mix(unchecked((uint)events + salt)));

        private static uint Mix(uint x)
        {
            unchecked
            {
                x ^= x >> 16; x *= 0x7FEB352Du;
                x ^= x >> 15; x *= 0x846CA68Bu;
                x ^= x >> 16;
                return x;
            }
        }
    }
}
