using System;

namespace ByzantineStartupArt
{
    /// <summary>
    /// PERF-02b (Units 0.1.77.3 / Preview 0.1.18.4): the S1 run of 2026-11-27 (run-20261127-141859) showed the stalling
    /// frames were page realizations on the Unity thread: one to four 16 MiB DDS uploads (6 to 45 ms each) plus, when the
    /// first draw followed the arm or placement by under a frame, the colour file's read and hash (26 to 72 ms). A unit or
    /// editor cursor that has not shown Byzantine art yet may wait a few frames instead: its page's files are read on the
    /// prefetch workers and uploaded at most one texture per Unity frame, shared by every plugin that compiles this file.
    /// Units already showing Byzantine art keep the synchronous path (no held or stock frames mid-animation).
    /// Pure .NET: the decisions and the frame budget are tested without Unity.
    /// </summary>
    internal static class FirstUseBudget
    {
        /// <summary>AppDomain slot shared by ByzantineUnits and ByzantinePreview (each compiles its own copy).</summary>
        internal const string Slot = "ByzantineArt.FirstUseUploadFrame.v1";

        /// <summary>Takes this frame's one first-use texture upload; false when any plugin already used it.</summary>
        internal static bool TryConsume(int frame)
        {
            object last = AppDomain.CurrentDomain.GetData(Slot);
            if (last is int used && used == frame) return false;
            AppDomain.CurrentDomain.SetData(Slot, frame);
            return true;
        }

        /// <summary>Whether this frame's first-use upload is still free (does not take it).</summary>
        internal static bool IsAvailable(int frame) => !(AppDomain.CurrentDomain.GetData(Slot) is int used && used == frame);

        /// <summary>A synchronous realization uploads now regardless; later first-use work waits for the next frame.</summary>
        internal static void Consume(int frame)
        {
            object last = AppDomain.CurrentDomain.GetData(Slot);
            if (!(last is int used) || used != frame) AppDomain.CurrentDomain.SetData(Slot, frame);
        }

        /// <summary>DdsTexture.PrefetchState values.</summary>
        internal const int Absent = 0, Pending = 1, Ready = 2, Failed = 3;

        internal enum Step { Done, Wait, UploadColour, UploadMask, Synchronous }

        /// <summary>
        /// Frames a first-use page waits for this frame's shared upload. Afterwards a file that is already read uploads even
        /// when another plugin used this frame's upload (Units 0.1.77.8 / Preview 0.1.18.8: no longer a synchronous read).
        /// </summary>
        internal const int MaxWaitFrames = 45;

        /// <summary>
        /// Units 0.1.77.8 / Preview 0.1.18.8: frames a page may wait for its background reads before the draw reads them on
        /// the Unity thread after all (about ten seconds at 60 fps; only a stalled disk reaches it).
        /// </summary>
        internal const int MaxStallFrames = 600;

        /// <summary>
        /// The next action for a page that is not realized yet; the caller has (re)requested any absent file first. A
        /// failed background read falls back to the verified synchronous read inside the upload (it reports the failure
        /// itself), so it counts as ready to upload. A file still queued or being read is waited for (Units 0.1.77.8 /
        /// Preview 0.1.18.8: never read again on the Unity thread) until MaxStallFrames; after MaxWaitFrames a read file
        /// uploads without waiting for this frame's shared upload.
        /// </summary>
        internal static Step Decide(bool realized, bool colourUploaded, int colourState, int maskState, bool budgetLeft, int waitedFrames)
        {
            if (realized) return Step.Done;
            if (waitedFrames > MaxStallFrames) return Step.Synchronous;
            int needed = colourUploaded ? maskState : colourState;
            if (needed == Absent || needed == Pending) return Step.Wait;
            if (!budgetLeft && waitedFrames <= MaxWaitFrames) return Step.Wait;
            return colourUploaded ? Step.UploadMask : Step.UploadColour;
        }
    }
}
