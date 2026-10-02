using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using BepInEx.Logging;
using ByzantinePreview;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

// No game process, map or UI is launched. Native code runs against an isolated fixture.
internal static unsafe class Program
{
    private static void Require(bool condition, string message)
    {
        if (!condition) throw new Exception("FAIL: " + message);
        Console.WriteLine("PASS: " + message);
    }
    private static int Permission(HopliteLadderRoute route, IntPtr manager, int id, int kind = 1) =>
        (int)typeof(HopliteLadderRoute).GetMethod("OnPermission", BindingFlags.Instance | BindingFlags.NonPublic)
            .Invoke(route, new object[] { manager, id, kind });
    private static void Shared(HopliteLadderRoute route, IntPtr manager, int id) =>
        typeof(HopliteLadderRoute).GetMethod("OnSharedLadder", BindingFlags.Instance | BindingFlags.NonPublic)
            .Invoke(route, new object[] { manager, id });
    private static GameUnit* Unit(IntPtr manager, int id) => (GameUnit*)((byte*)manager + 0x65C) + id;
    private static void Write32(IntPtr module, int rva, int value) => Marshal.WriteInt32(module + rva, value);

    private static int Main(string[] args)
    {
        BepInEx.Paths.GameRootPath = args.Length > 0 ? args[0] :
            @"C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition";
        string path = Path.Combine(BepInEx.Paths.GameRootPath,
            "Stronghold Crusader Definitive Edition_Data", "Plugins", "x86_64", "CrusaderDE.dll");
        IntPtr manager = Marshal.AllocHGlobal(0x65C + 10000 * 0x490);
        try
        {
            new Span<byte>(manager.ToPointer(), 0x65C + 10000 * 0x490).Clear();
            IntPtr module = NativeLibrary.Load(path);
            byte[] original = new byte[0x19AC00];
            Marshal.Copy(module + 0x181E00, original, 0x181E00, 0x2C);
            Marshal.Copy(module + 0x19AB10, original, 0x19AB10, 0x60);
            GameUnitManagerAPI.Instance.Manager = manager;
            var placement = new HoplitePlacement();
            var log = new ManualLogSource();
            foreach (int id in new[] { 1, 2, 9999 })
            {
                var unit = Unit(manager, id);
                unit->r_UnitChimp = eChimps.CHIMP_TYPE_PIKEMAN;
                unit->r_AliveState = AliveState.IsAlive;
                unit->r_GlobalId = (uint)(id + 100);
            }
            placement.Tags.Add(101);
            placement.Tags.Add(10099);
            using (var route = new HopliteLadderRoute(log, placement))
            {
                route.Install(module, original, HopliteLadderRoute.RouteMode.Enabled, true);
                Require(Permission(route, manager, 1) == 1, "first Hoplite gains ladder permission through production callback");
                Require(Permission(route, manager, 2) == 0, "adjacent untagged Pikeman remains denied");
                Require(Permission(route, manager, 9999) == 1, "last live native ID works without out-of-range API lookup");
                Require(Permission(route, manager, 1, 3) == Permission(route, manager, 2, 3), "other connection classes retain native results");
                var unit = Unit(manager, 1);
                unit->r_GlobalId = 999;
                Require(Permission(route, manager, 1) == 0, "recycled native ID cannot inherit Hoplite permission");
                unit->r_GlobalId = 101;
                unit->r_AliveState = AliveState.None;
                Require(Permission(route, manager, 1) == 0, "dead tagged Hoplite remains denied");
                unit->r_AliveState = AliveState.IsAlive;

                // Shared routine's real record table: live ladder connection 1, global 42.
                Write32(module, 0x60AF684 + 0x204, 1);
                Write32(module, 0x60AF688 + 0x204, 1);
                Write32(module, 0x60AF68C + 0x204, 42);
                // Native target (0,0) is 75 height units above the fixture's base.
                Marshal.WriteByte(module + 0x4DDD350, 75);
                unit->r_AIState = 104;
                unit->r_SelectedConnectionRecordId = 1;
                unit->r_SelectedConnectionRecordGlobalId = 42;
                unit->connectionClass = 1;
                var slots = new System.Collections.Generic.HashSet<int>();
                for (short direction = 0; direction < 2; direction++)
                for (short facing = 0; facing < 8; facing++)
                {
                    unit->r_Direction = facing;
                    unit->rungTick = 0;
                    unit->rung = 0;
                    unit->descending = direction;
                    unit->r_HeightElevation = (ushort)(direction == 0 ? 0 : 75);
                    Marshal.WriteByte(module + 0x4DDD350, (byte)(direction == 0 ? 75 : 0));
                    unit->r_SpriteAnimationGroup = 1;
                    unit->N000000FE = 16;
                    for (int tick = 0; tick < 96; tick++)
                    {
                        Shared(route, manager, 1);
                        int image = (int)unit->r_AnimationFrame;
                        RequireSlot(route, image, slots);
                    }
                    Require(unit->r_HeightElevation == (direction == 0 ? 15 : 60) && unit->rung == 1,
                        "native rung movement " + (direction == 0 ? "ascends" : "descends") + ", facing " + facing);
                }
                Require(slots.Count == 96, "real shared ladder code reaches every private phase/facing slot");
                unit->r_AIState = 112;
                Require(!route.TryPrivateSlot(1, 101, (int)unit->r_AnimationFrame, out _), "native fall/death state cannot select private climb art");
                Require(log.Messages.Any(x => x.Contains("permission granted")) &&
                    log.Messages.Any(x => x.Contains("native climb reached")) &&
                    log.Messages.Any(x => x.Contains("private sprite selected")), "Enabled mode logs all three ladder milestones");
            }
            using (var trace = new HopliteLadderRoute(log, placement))
            {
                trace.Install(module, original, HopliteLadderRoute.RouteMode.Trace, true);
                Require(Permission(trace, manager, 1) == 0, "Trace mode forwards denial unchanged");
            }
            Console.WriteLine("ALL LADDER CHECKS PASSED (isolated callbacks and real native permission/climb routines; live pathfinding/alignment not asserted).");
            return 0;
        }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
        finally { Marshal.FreeHGlobal(manager); }
    }
    private static void RequireSlot(HopliteLadderRoute route, int image, System.Collections.Generic.HashSet<int> slots)
    {
        if (!route.TryPrivateSlot(1, 101, image, out int slot) || slot < 0 || slot >= 96)
            throw new Exception("Native climb image did not resolve to a guarded private slot: " + image);
        slots.Add(slot);
    }
}
