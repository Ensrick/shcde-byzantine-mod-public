using BepInEx;
using BepInEx.Logging;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;
using System;
using System.IO;
using System.Text;

namespace ByzantinePreview
{
    /// <summary>
    /// Opt-in, read-only native-tick evidence for deciding when the private Hoplite jog may
    /// replace the B3 walk. This never changes a unit, sprite, speed table, or order.
    /// </summary>
    internal sealed unsafe class HopliteMovementTrace : IDisposable
    {
        private const int MaxTicks = 40 * 180;
        private readonly ManualLogSource log;
        private readonly HoplitePlacement hoplites;
        private readonly object engineLock;
        private StreamWriter writer;
        private int firstTick = -1;
        private int lastFlushTick;
        private bool disposed;

        internal HopliteMovementTrace(ManualLogSource log, HoplitePlacement hoplites)
        {
            this.log = log ?? throw new ArgumentNullException(nameof(log));
            this.hoplites = hoplites ?? throw new ArgumentNullException(nameof(hoplites));
            engineLock = typeof(global::EngineInterface).GetField("threadLock",
                System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic)
                ?.GetValue(null) ?? throw new MissingFieldException("EngineInterface.threadLock");
            GameTimeManagerAPI.Instance.OnTick += OnTick;
            log.LogInfo("Hoplite movement trace armed: read-only, 180 seconds after the first exact Hoplite appears.");
        }

        private void OnTick(int tick)
        {
            if (disposed) return;
            try
            {
                using (ByzantineStartupArt.EngineScope.Enter(engineLock))
                {
                    Span<GameUnit> units = GameUnitManagerAPI.Instance.GetUnitsAsSpan();
                    if (writer == null)
                    {
                        for (int index = 0; index < units.Length; index++)
                        {
                            ref GameUnit unit = ref units[index];
                            if (unit.r_AliveState != AliveState.IsAlive || unit.r_GlobalId == 0 ||
                                unit.r_UnitChimp != eChimps.CHIMP_TYPE_PIKEMAN) continue;
                            hoplites.ReadIdentity(index + 1, out int global, out bool tagged);
                            if (tagged && global == unit.r_GlobalId)
                            {
                                Start(tick);
                                break;
                            }
                        }
                    }
                    if (writer == null) return;
                    if (unchecked((uint)(tick - firstTick)) >= MaxTicks)
                    {
                        Finish("180-second tick limit reached");
                        return;
                    }
                    int hopliteCount = 0, stockPikemen = 0, archers = 0, crossbowmen = 0;
                    for (int index = 0; index < units.Length; index++)
                    {
                        ref GameUnit unit = ref units[index];
                        if (unit.r_AliveState != AliveState.IsAlive || unit.r_GlobalId == 0) continue;
                        string role;
                        if (unit.r_UnitChimp == eChimps.CHIMP_TYPE_PIKEMAN)
                        {
                            hoplites.ReadIdentity(index + 1, out int global, out bool tagged);
                            if (tagged && global == unit.r_GlobalId)
                            {
                                if (hopliteCount++ >= 4) continue;
                                role = "Hoplite";
                            }
                            else
                            {
                                if (stockPikemen++ >= 2) continue;
                                role = "Pikeman";
                            }
                        }
                        else if (unit.r_UnitChimp == eChimps.CHIMP_TYPE_ARCHER)
                        {
                            if (archers++ >= 2) continue;
                            role = "Archer";
                        }
                        else if (unit.r_UnitChimp == eChimps.CHIMP_TYPE_XBOWMAN)
                        {
                            if (crossbowmen++ >= 2) continue;
                            role = "Crossbowman";
                        }
                        else continue;
                        writer.Write(tick); writer.Write('\t'); writer.Write(role);
                        writer.Write('\t'); writer.Write(index + 1);
                        writer.Write('\t'); writer.Write(unit.r_GlobalId);
                        writer.Write('\t'); writer.Write((byte)unit.r_ControllableForPlayerId);
                        writer.Write('\t'); writer.Write(unit.r_UnitSelected);
                        writer.Write('\t'); writer.Write(unit.r_AIState);
                        writer.Write('\t'); writer.Write(unit.r_PathPlanStateBitFlags);
                        writer.Write('\t'); writer.Write(unit.r_CurrentPathPlanIndex);
                        writer.Write('\t'); writer.Write(unit.r_PathPlanLength);
                        writer.Write('\t'); writer.Write(unit.r_CurrentSpeed);
                        writer.Write('\t'); writer.Write(unit.r_CurrentSpeed2);
                        writer.Write('\t'); writer.Write(unchecked((short)unit.r_SpeedBonus));
                        writer.Write('\t'); writer.Write(unchecked((short)unit.r_PathPlanRelated1));
                        writer.Write('\t'); writer.Write(unit.r_AliveTicks1);
                        writer.Write('\t'); writer.Write(unit.r_AliveTicks2);
                        writer.Write('\t'); writer.Write(unit.r_CurrentWorldPositionX);
                        writer.Write('\t'); writer.Write(unit.r_CurrentWorldPositionY);
                        writer.Write('\t'); writer.Write((int)unit.r_Direction);
                        writer.WriteLine();
                    }
                    if (unchecked((uint)(tick - lastFlushTick)) >= 40)
                    {
                        writer.Flush();
                        lastFlushTick = tick;
                    }
                }
            }
            catch (Exception ex)
            {
                log.LogWarning("Hoplite movement trace stopped without affecting native movement: " + ex);
                Finish("failure");
            }
        }

        private void Start(int tick)
        {
            string directory = Path.Combine(Paths.ConfigPath, "ByzantinePreview");
            Directory.CreateDirectory(directory);
            string path = Path.Combine(directory, "HopliteMovementTrace-" +
                DateTime.Now.ToString("yyyyMMdd-HHmmss-fff") + ".tsv");
            writer = new StreamWriter(new FileStream(path, FileMode.CreateNew, FileAccess.Write,
                FileShare.Read, 65536), new UTF8Encoding(false), 65536);
            writer.WriteLine("tick\trole\tunitId\tglobalId\towner\tselected\taiState\tpathState\tpathIndex\tpathLength\tbaseSpeed\tactiveSpeed\tspeedBonus\tpathDelay\tlastAttemptMarker\tunitClock\tworldX\tworldY\tdirection");
            firstTick = lastFlushTick = tick;
            log.LogInfo("Hoplite movement trace recording to " + path);
        }

        private void Finish(string reason)
        {
            if (disposed) return;
            disposed = true;
            GameTimeManagerAPI.Instance.OnTick -= OnTick;
            if (writer != null)
            {
                try { writer.Dispose(); }
                catch (Exception ex) { log.LogWarning("Hoplite movement trace close failed: " + ex.Message); }
                writer = null;
            }
            log.LogInfo("Hoplite movement trace stopped: " + reason + ". No unit data was changed.");
        }

        public void Dispose() => Finish("disposed");
    }
}
