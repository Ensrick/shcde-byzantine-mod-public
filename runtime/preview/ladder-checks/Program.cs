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
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int MacroQuery(IntPtr context, int player, int from, int to, int mode);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate int ConnectionSelect(IntPtr context, int unitId, int from, int to);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate long RegisterConnection(IntPtr context, int recordId, int unitId);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate long BeginClimb(IntPtr manager, int unitId);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate long SelectionQuery(IntPtr manager);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    private delegate long WallApproach(IntPtr context, int wallTile, int unitId);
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
                CheckNativeRoute(route, module, placement);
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
                    int initialScreenOffset = 0;
                    for (int tick = 0; tick < 96; tick++)
                    {
                        int previousImage = (int)unit->r_AnimationFrame;
                        Shared(route, manager, 1);
                        if (tick == 0) initialScreenOffset = Marshal.ReadInt32((IntPtr)unit, 0x58);
                        int image = (int)unit->r_AnimationFrame;
                        RequireSlot(route, image, slots);
                        if (previousImage > 0 &&
                            (!route.TryPrivateSlot(1, 101, previousImage, out int delayedSlot) ||
                             delayedSlot != image - 889))
                            throw new Exception("Delayed Unity image lost or reversed the live climb phase");
                    }
                    Require(unit->r_HeightElevation == (direction == 0 ? 15 : 60) && unit->rung == 1,
                        "native rung movement " + (direction == 0 ? "ascends" : "descends") + ", facing " + facing);
                    int[] nativeOffsetSteps = { 2, 3, 2, 0, -2, -3, -2, 0 };
                    int actualOffset = Marshal.ReadInt32((IntPtr)unit, 0x58) - initialScreenOffset;
                    Require(actualOffset == nativeOffsetSteps[facing] * (direction == 0 ? 1 : -1),
                        "native horizontal rung offset " + (direction == 0 ? "ascent" : "descent") + ", facing " + facing);
                }
                Require(slots.Count == 96, "real shared ladder code reaches every private phase/facing slot");
                Require(route.TryPrivateSlot(1, 101, 1, out int standingRequest) &&
                    standingRequest == (int)unit->r_AnimationFrame - 889,
                    "a delayed standing request cannot flash carrier art during native climbing");
                Console.WriteLine("PASS: delayed Unity requests stay on the live climb phase through all ascent/descent rung seams");
                unit->r_AIState = 112;
                Require(!route.TryPrivateSlot(1, 101, (int)unit->r_AnimationFrame, out _), "native fall/death state cannot select private climb art");
                Require(log.Messages.Any(x => x.Contains("permission granted")) &&
                    log.Messages.Any(x => x.Contains("native climb reached")) &&
                    log.Messages.Any(x => x.Contains("private sprite selected")), "Enabled mode logs all three ladder milestones");
            }
            Require(Unit(manager, 1)->r_PathConnectionMode == 0 &&
                Unit(manager, 9999)->r_PathConnectionMode == 0,
                "disposal restores the exact Hoplites' original path mode");
            using (var trace = new HopliteLadderRoute(log, placement))
            {
                trace.Install(module, original, HopliteLadderRoute.RouteMode.Trace, true);
                Require(Permission(trace, manager, 1) == 0, "Trace mode forwards denial unchanged");
                GameTimeManagerAPI.Instance.RaiseTick();
                Require(Unit(manager, 1)->r_PathConnectionMode == 0, "Trace tick leaves native path mode unchanged");
            }
            NetworkIsolationChecks.Run(module, original, manager);
            Console.WriteLine("ALL LADDER CHECKS PASSED (real inline hooks, native macro route/connection registration/climb entry and ascent/descent; live cursor/alignment not asserted).");
            return 0;
        }
        catch (Exception ex) { Console.Error.WriteLine(ex); return 1; }
        finally { Marshal.FreeHGlobal(manager); }
    }
    private static void CheckNativeRoute(HopliteLadderRoute route, IntPtr module, HoplitePlacement placement)
    {
        // Routing helpers use the native global manager, not only their manager argument.
        // All writes below are in this standalone test process's loaded DLL image.
        IntPtr priorManager = GameUnitManagerAPI.Instance.Manager;
        IntPtr nativeManager = module + 0x67E8400;
        IntPtr context = module + 0x60AD660;
        IntPtr record = module + 0x60AF684 + 0x204;
        var query = Marshal.GetDelegateForFunctionPointer<MacroQuery>(module + 0xE2610);
        var select = Marshal.GetDelegateForFunctionPointer<ConnectionSelect>(module + 0xDF720);
        var register = Marshal.GetDelegateForFunctionPointer<RegisterConnection>(module + 0xF4630);
        var begin = Marshal.GetDelegateForFunctionPointer<BeginClimb>(module + 0x1988F0);
        var selectedCanClimb = Marshal.GetDelegateForFunctionPointer<SelectionQuery>(module + 0x182750);
        var wallApproach = Marshal.GetDelegateForFunctionPointer<WallApproach>(module + 0xB72C0);
        try
        {
            GameUnitManagerAPI.Instance.Manager = nativeManager;
            new Span<byte>(Unit(nativeManager, 1), 3 * 0x490).Clear();
            var unit = Unit(nativeManager, 1);
            unit->r_AliveState = AliveState.IsAlive;
            unit->r_UnitChimp = eChimps.CHIMP_TYPE_PIKEMAN;
            unit->r_GlobalId = 101;
            unit->r_AIState = 101;
            var stock = Unit(nativeManager, 2);
            stock->r_AliveState = AliveState.IsAlive;
            stock->r_UnitChimp = eChimps.CHIMP_TYPE_PIKEMAN;
            stock->r_GlobalId = 102;
            Marshal.WriteInt32(context, 2);
            Marshal.WriteInt32(record, 0, 1); // active
            Marshal.WriteInt32(record, 4, 1); // ladder class
            Marshal.WriteInt32(record, 8, 42);
            Marshal.WriteInt32(record, 16, 3); // ladderman subject
            Marshal.WriteInt32(record, 24, 1); // enabled
            Marshal.WriteInt32(record, 36, 1); // entry tile ID
            Marshal.WriteInt32(record, 48, 2); // exit tile ID
            Marshal.WriteInt32(record, 52, 11); // component A
            Marshal.WriteInt32(record, 56, 22); // component B
            Require(query(context, 0, 11, 22, unit->r_PathConnectionMode) == 0,
                "Pikeman mode 0 rejects the ladder despite the installed permission hook");
            GameTimeManagerAPI.Instance.RaiseTick();
            Require(unit->r_PathConnectionMode == 1 && stock->r_PathConnectionMode == 0,
                "tick reconciles only exact Hoplite path mode before order planning");
            Require(query(context, 0, 11, 22, unit->r_PathConnectionMode) == 22,
                "native macro query includes the ladder and reaches the wall component");
            Require(select(context, 1, 11, 22) == 1,
                "native selector calls the actual inline permission hook and chooses ladder 1");
            Require(select(context, 2, 11, 22) == 0,
                "native selector still rejects stock Pikeman on the same ladder");
            unit->r_SelectedConnectionRecordId = 1;
            Require(register(context, 1, 1) == 1 && unit->r_SelectedConnectionRecordGlobalId == 42,
                "native connection registration records the Hoplite's global ID");
            // Start routine looks up the live ladderman at the entry tile.
            Marshal.WriteInt32((IntPtr)unit, 0xD0, 1);
            Marshal.WriteInt16(module + 0x4C559B0 + 2, 3);
            Require(begin(nativeManager, 1) == 1 && unit->r_AIState == 104,
                "native route enters climb state 104 without forcing that state");
            unit->r_SpriteAnimationGroup = 1;
            unit->N000000FE = 16;
            Marshal.WriteByte(module + 0x4DDD350, 75);
            Shared(route, nativeManager, 1);
            Require(route.TryPrivateSlot(1, 101, 1, out int delayedEntry) && delayedEntry == 0,
                "a delayed standing request resolves to the live native climb frame");
            int updates = 1;
            for (; updates < 480 && unit->r_AIState == 104; updates++)
                Shared(route, nativeManager, 1);
            Require(updates == 480 && unit->r_AIState != 104 && unit->connectionClass == 0,
                "native five-rung climb exits and unregisters the ladder");
            Require(unit->r_SpriteAnimationGroup == 1 && unit->N000000FE == 16,
                "climb exit restores the settings saved before the first rung");
            // A native stats reset (or save load) puts the type default back to zero.
            unit->r_PathConnectionMode = 0;
            GameTimeManagerAPI.Instance.RaiseTick();
            Require(unit->r_PathConnectionMode == 1, "native reinitialization cannot leave a tagged Hoplite excluding ladders");
            Marshal.WriteInt32(record, 24, 0);
            Require(query(context, 0, 11, 22, unit->r_PathConnectionMode) == 0,
                "missing/disabled ladder is still rejected; no route is fabricated");
            // The wall cursor falls back to its attack/approach branch when this
            // macro query fails. Exercise its native selection and approach helpers
            // with a reachable ground tile beside the wall and no usable ladder.
            Marshal.WriteInt32(nativeManager, 4); // upper live ID bound
            Marshal.WriteInt16((IntPtr)unit, 0x30, 1); // selected
            Marshal.WriteInt16((IntPtr)unit, 0x92, 0); // current player
            Marshal.WriteInt32((IntPtr)unit, 0xD0, 1); // restore ground tile after the full climb exit
            Marshal.WriteInt16(module + 0x50EC690 + 2, 11); // unit ground component
            Marshal.WriteInt16(module + 0x50EC690 + 20, 22); // wall-top component
            Marshal.WriteInt16(module + 0x50EC690 + 22, 11); // adjacent ground component
            for (int n = 0; n < 8; n++) Write32(module, 0x405EDB0 + n * 4, 1);
            Require(selectedCanClimb(nativeManager) == 1,
                "native wall cursor selection helper recognizes the tagged Hoplite");
            Require(wallApproach(module + 0x64CCBB0, 10, 1) == 1,
                "native wall-attack approach still reaches adjacent ground without a ladder");
            unit->r_PathConnectionMode = 0;
            placement.Tags.Remove(101);
            Require(selectedCanClimb(nativeManager) == 0 &&
                wallApproach(module + 0x64CCBB0, 10, 1) == 1,
                "stock Pikeman and Hoplite retain the same native ground wall approach");
            placement.Tags.Add(101);
            unit->r_PathConnectionMode = 2;
            GameTimeManagerAPI.Instance.RaiseTick();
            Require(unit->r_PathConnectionMode == 2, "an explicit nonzero native path mode is preserved");
        }
        finally { GameUnitManagerAPI.Instance.Manager = priorManager; }
    }
    private static void RequireSlot(HopliteLadderRoute route, int image, System.Collections.Generic.HashSet<int> slots)
    {
        if (!route.TryPrivateSlot(1, 101, image, out int slot) || slot < 0 || slot >= 96)
            throw new Exception("Native climb image did not resolve to a guarded private slot: " + image);
        slots.Add(slot);
    }
}
