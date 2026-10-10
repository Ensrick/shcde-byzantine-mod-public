using System;
using System.Collections.Generic;
using UnityEngine;

namespace ByzantinePreview
{
    // The patcher imports only the named method bodies. These declarations
    // resolve to the installed plugin's unchanged types, fields and methods.
    public static class HopliteDigSequence
    {
        public static bool IsCompleteAtlas(IReadOnlyList<FrameEntry> frames)
        {
            if (frames == null || frames.Count != 480) return false;
            var seen = new bool[480];
            foreach (FrameEntry f in frames)
            {
                if (f.Alternate || f.Slot < 0 || f.Slot >= 480 || seen[f.Slot]) return false;
                seen[f.Slot] = true;
            }
            return true;
        }

        public static bool DenseSlot(int nativeSlot, int state, int substep,
            bool exact, bool alternate, out int slot)
        {
            slot = -1;
            if (!exact || alternate || (state != 124 && state != 125) ||
                nativeSlot < 482 || nativeSlot > 601 || substep < 0 || substep > 3)
                return false;
            int local = nativeSlot - 482;
            int pose = local / 8 * 4 + (state == 125 ? 3 - substep : substep);
            slot = pose * 8 + local % 8;
            return true;
        }
    }

    public static class HopliteAppearance
    {
        public static string[] Patterns;
        private static uint Mix(uint value) { return value; } // resolved to installed Mix
        public static int ForGlobal(int global)
        {
            if (global <= 0) throw new ArgumentOutOfRangeException(nameof(global));
            uint id = (uint)global;
            int pattern = 1 + (int)(Mix(id ^ 0x53484945u) % (uint)(Patterns.Length - 1));
            int beard = (int)(Mix(id ^ 0x42454152u) & 1u);
            return pattern * 2 + beard;
        }
    }

    public class HoplitePlacement
    {
        public bool TryReadDig(int unit, int global, out int state, out int ignored,
            out int counter, out int substep)
        { state = ignored = counter = substep = -1; return false; }
    }

    public static class SpriteSwap
    {
        private static HoplitePlacement hoplites;
        private static object hopliteDigArt;
        private static Dictionary<SpriteRenderer, Binding> bindings;
        private static List<RefreshRequest> pendingRefresh;
        private static List<SpriteRenderer> staleBindings;
        private static void LogFailure(string operation, Exception ex) { }

        private static bool TryDigSlot(int nativeSlot, bool exact, bool alternate,
            out int slot, Binding binding)
        {
            slot = -1;
            if (!exact || alternate || hoplites == null || binding == null ||
                nativeSlot < 482 || nativeSlot > 601) return false;
            if (!hoplites.TryReadDig(binding.UnitId, binding.Global,
                out int state, out _, out _, out int substep)) return false;
            return HopliteDigSequence.DenseSlot(nativeSlot, state, substep, exact, alternate, out slot);
        }

        private static void RefreshDigTrack()
        {
            if (hopliteDigArt == null || hoplites == null) return;
            pendingRefresh.Clear(); staleBindings.Clear();
            foreach (KeyValuePair<SpriteRenderer, Binding> pair in bindings)
            {
                SpriteRenderer renderer = pair.Key; Binding b = pair.Value;
                if (renderer == null) { staleBindings.Add(renderer); continue; }
                if (!b.HasFrame || b.File != 40) continue;
                int native = b.Image - 1;
                if (b.PreviewingDig || b.WasHoplite && native >= 482 && native <= 601)
                    pendingRefresh.Add(new RefreshRequest(renderer, b));
            }
            foreach (SpriteRenderer stale in staleBindings) bindings.Remove(stale);
            foreach (RefreshRequest r in pendingRefresh)
            {
                try { SpriteMapping.SetBodySprite(r.Renderer, r.File, r.Image, r.Colour,
                    r.Alternate, r.ChopFeet, r.Transparency); }
                catch (Exception ex) { LogFailure("private dig track", ex); }
            }
            pendingRefresh.Clear(); staleBindings.Clear();
        }

        private class Binding
        {
            public int UnitId, Global, File, Image, Colour, ChopFeet, Transparency;
            public bool HasFrame, WasHoplite, PreviewingDig, Alternate;
        }
        private struct RefreshRequest
        {
            public SpriteRenderer Renderer;
            public int File, Image, Colour, ChopFeet, Transparency;
            public bool Alternate;
            public RefreshRequest(SpriteRenderer renderer, Binding b)
            { Renderer=renderer; File=b.File; Image=b.Image; Colour=b.Colour;
              ChopFeet=b.ChopFeet; Transparency=b.Transparency; Alternate=b.Alternate; }
        }
    }

    public static class SpriteMapping
    {
        public static void SetBodySprite(SpriteRenderer r, int file, int image, int colour,
            bool alternate, int chopFeet, int transparency) { }
    }
}
