using BepInEx.Logging;
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace ByzantineIconBearer
{
    // Main-thread, bounded observations. No input, rendering mutation or native writes.
    internal sealed class Diagnostics : IDisposable
    {
        internal const int MaxRecords = 3000, MaxUnits = 32;
        private readonly ManualLogSource log;
        private readonly bool movement;
        private readonly Dictionary<int, Sample> units = new Dictionary<int, Sample>();
        private StreamWriter writer;
        private int records;
        private bool capped, unitCapped;
        private string waiting;
        private float lastWait = -100, lastRoute = -100;
        private string route;
        private sealed class Sample
        {
            internal int State, Speed, Crossbow, Facing, Slot, Variant, Target;
            internal long Beat;
            internal SpriteRenderer Renderer;
            internal Sprite Expected;
            internal Material Material;
            internal string Bank;
            internal bool FinalObserved;
        }
        internal Diagnostics(ManualLogSource logger, bool traceMovement, string folder)
        {
            log = logger; movement = traceMovement;
            try
            {
                Directory.CreateDirectory(folder);
                writer = new StreamWriter(Path.Combine(folder, "session-" + DateTime.UtcNow.ToString("yyyyMMddTHHmmssfffffffZ", CultureInfo.InvariantCulture) + ".log")) { AutoFlush = true };
            }
            catch (Exception ex) { log.LogWarning("[IBDIAG] stage=file-unavailable reason=" + ex.GetType().Name + "; BepInEx log remains available."); }
        }
        internal void Event(string stage, string detail = "")
        {
            if (records >= MaxRecords)
            {
                if (!capped) { capped = true; log.LogWarning("[IBDIAG] stage=trace-cap records=" + MaxRecords + "; restart for another trace."); }
                return;
            }
            records++;
            string line = "[IBDIAG] stage=" + stage + " utc=" + DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture) + " " + detail;
            log.LogInfo(line);
            if (writer == null) return;
            try { writer.WriteLine(line); }
            catch (Exception ex) { writer.Dispose(); writer = null; log.LogWarning("[IBDIAG] stage=file-write-failed reason=" + ex.GetType().Name); }
        }
        internal void Waiting(string reason, int attempts)
        {
            if (reason == waiting && Time.realtimeSinceStartup - lastWait < 10) return;
            waiting = reason; lastWait = Time.realtimeSinceStartup;
            Event("waiting", "reason=" + reason + " attempts=" + attempts + " elapsed=" + lastWait.ToString("F1", CultureInfo.InvariantCulture));
        }
        internal void Route(string reason)
        {
            if (reason == route && Time.realtimeSinceStartup - lastRoute < 10) return;
            route = reason; lastRoute = Time.realtimeSinceStartup; Event("paint-status", "reason=" + reason);
        }
        internal void Paint(int id, int global, int state, long beat, int speed, int carrier, int crossbow,
            int facing, int sourceSlot, int selectedSlot, string bank, SpriteRenderer renderer, int variant=0, uint counter=0, int target=0, int delay=0, uint started=0)
        {
            if (!movement) return;
            if (!units.TryGetValue(global, out Sample p))
            {
                if (units.Count >= MaxUnits)
                { if (!unitCapped) { unitCapped = true; Event("unit-trace-cap", "units=" + MaxUnits); } return; }
                p = new Sample(); units.Add(global, p);
            }
            bool changed = p.Renderer == null || p.State != state || p.Speed != speed || p.Crossbow != crossbow || p.Facing != facing || p.Variant != variant || p.Target != target || p.Bank != bank;
            if (changed || beat < p.Beat || beat - p.Beat >= 40)
            {
                Event("paint", "unit=" + id + " global=" + global + " state=" + state + " beat=" + beat +
                    " speed=" + speed + " carrier=" + carrier + " crossbow=" + crossbow + " facing=" + facing +
                    " sourceSlot=" + sourceSlot + " selectedSlot=" + selectedSlot + " bank=" + bank + " variant=" + variant + " counter=" + counter + " target=" + target + " delay=" + delay + " cycleStarted=" + started);
                p.Beat = beat; p.FinalObserved = false;
            }
            p.Bank = bank; p.Variant = variant; p.Target = target; p.State = state; p.Speed = speed; p.Crossbow = crossbow; p.Facing = facing; p.Slot = selectedSlot;
            p.Renderer = renderer; p.Expected = renderer.sprite; p.Material = renderer.sharedMaterial;
        }
        internal void ObserveFinal()
        {
            if (!movement) return;
            foreach (var e in units)
            {
                Sample p = e.Value;
                if (p.FinalObserved || p.Renderer == null) continue;
                p.FinalObserved = true;
                bool matches = ReferenceEquals(p.Renderer.sprite, p.Expected) && ReferenceEquals(p.Renderer.sharedMaterial, p.Material);
                Event("camera-observation", "global=" + e.Key + " selectedSlot=" + p.Slot + " finalMatches=" + (matches ? "true" : "false") +
                    " bank=" + p.Bank +
                    " expectedSprite=" + (p.Expected == null ? "null" : p.Expected.name) +
                    " actualSprite=" + (p.Renderer.sprite == null ? "null" : p.Renderer.sprite.name));
            }
        }
        public void Dispose() { writer?.Dispose(); writer = null; }
    }
}
