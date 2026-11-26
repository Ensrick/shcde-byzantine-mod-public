// Fixture-only native leaves for the production Medium custody partial.
// No SDK/runtime capability, production constructor, native admission, hook or live
// layout is qualified by these records. Only explicit fields/pointer reads are doubled.
global using GameUnit = ConsumerControllerFixture.NativeGameUnit;
global using GameBuilding = ConsumerControllerFixture.NativeGameBuilding;
global using GameUnitManagerAPI = ConsumerControllerFixture.NativeUnitManager;
global using GameBuildingManagerAPI = ConsumerControllerFixture.NativeBuildingManager;
global using GameGlobalsManager = ConsumerControllerFixture.NativeGlobals;
global using AliveState = ConsumerControllerFixture.NativeAliveState;
global using eChimps = ConsumerControllerFixture.NativeChimp;
global using eStructs = ConsumerControllerFixture.NativeBuildingType;

using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace ConsumerControllerFixture
{
    // The enum widths/life values match the actual consumer's startup guards.
    // Role labels 20/15/11 were read from the existing Extender source Enums.cs /
    // EStructs.cs. Their use here remains a fixture boundary, not ABI evidence.
    internal enum NativeAliveState : short
    {
        None = 0, NeedsInit = 1, IsAlive = 2, MarkedForDeletion = 3,
        Unknown = 4, Unknown5 = 5, Paused = 6
    }
    internal enum NativeChimp : ushort
    {
        CHIMP_TYPE_NULL = 0, CHIMP_TYPE_PEASANT = 1, CHIMP_TYPE_ARMOURER = 20
    }
    internal enum NativeBuildingType : ushort
    {
        STRUCT_NULL = 0, STRUCT_ARMOURY = 11, STRUCT_ARMOURERS_WORKSHOP = 15
    }

    [StructLayout(LayoutKind.Explicit, Size = 0x490)]
    internal struct NativeGameUnit
    {
        [FieldOffset(0x88)] public NativeAliveState r_AliveState;
        [FieldOffset(0x8A)] public NativeChimp r_UnitChimp;
        [FieldOffset(0x92)] public ushort r_ControllableForPlayerId;
        [FieldOffset(0x94)] public uint r_GlobalId;
        [FieldOffset(0x29C)] public ushort r_IsKilledByProjectile;
        // Fixture convenience field. Production Carry reads the same two raw bytes.
        [FieldOffset(0x384)] public ushort Carry;
    }

    [StructLayout(LayoutKind.Explicit, Size = 0x32C)]
    internal struct NativeGameBuilding
    {
        [FieldOffset(0xD0)] public NativeAliveState r_AliveState;
        [FieldOffset(0xD2)] public NativeBuildingType r_BuildingType;
        [FieldOffset(0xD6)] public ushort r_PlayerIdOwner;
        [FieldOffset(0xD8)] public uint r_GlobalId;
    }

    internal sealed unsafe class NativeUnitManager
    {
        internal static NativeUnitManager Instance { get; set; }
        internal readonly Dictionary<int, IntPtr> Units = new Dictionary<int, IntPtr>();
        internal bool FailReads;
        internal int ReadCalls;

        internal bool TryGetUnitById(int slot, out NativeGameUnit* unit)
        {
            ReadCalls++;
            unit = null;
            if (FailReads || !Units.TryGetValue(slot, out IntPtr address) || address == IntPtr.Zero) return false;
            unit = (NativeGameUnit*)address;
            return true;
        }
    }

    internal sealed unsafe class NativeBuildingManager
    {
        internal static NativeBuildingManager Instance { get; set; }
        internal readonly Dictionary<int, IntPtr> Buildings = new Dictionary<int, IntPtr>();
        internal bool FailReads;
        internal int ReadCalls;

        internal bool TryGetBuildingById(int slot, out NativeGameBuilding* building)
        {
            ReadCalls++;
            building = null;
            if (FailReads || !Buildings.TryGetValue(slot, out IntPtr address) || address == IntPtr.Zero) return false;
            building = (NativeGameBuilding*)address;
            return true;
        }
    }

    internal sealed class NativeGlobals
    {
        internal static NativeGlobals Instance { get; set; }
        internal ulong GameBuildingManagerVA;
    }

    // A synchronous, LIFO fixture scope owns exactly two tiny allocations and only
    // these fixture statics. No real game addresses are read or allocated. ImageBase
    // and manager base are arithmetic origins so production pointer equations must
    // still select the exact owned slot, including wrong-pointer refusal tests.
    internal sealed unsafe class NativeArena : IDisposable
    {
        private const int SlotCount = 4, UnitSize = 0x490, BuildingSize = 0x32C;
        private const int UnitArrayOffset = 0x67E8400 + 0x65C;
        private readonly NativeUnitManager priorUnits;
        private readonly NativeBuildingManager priorBuildings;
        private readonly NativeGlobals priorGlobals;
        private IntPtr unitArena, buildingArena;
        private bool disposed;

        internal NativeUnitManager UnitManager { get; }
        internal NativeBuildingManager BuildingManager { get; }
        internal NativeGlobals Globals { get; }
        internal IntPtr ImageBase
        {
            get { RequireAlive(); return IntPtr.Subtract(unitArena, UnitArrayOffset); }
        }

        internal NativeArena()
        {
            if (IntPtr.Size != 8) throw new PlatformNotSupportedException("The fixture pointer equations require X64.");
            priorUnits = NativeUnitManager.Instance;
            priorBuildings = NativeBuildingManager.Instance;
            priorGlobals = NativeGlobals.Instance;
            UnitManager = new NativeUnitManager();
            BuildingManager = new NativeBuildingManager();
            Globals = new NativeGlobals();
            try
            {
                unitArena = Marshal.AllocHGlobal(SlotCount * UnitSize);
                buildingArena = Marshal.AllocHGlobal(SlotCount * BuildingSize);
                new Span<byte>((void*)unitArena, SlotCount * UnitSize).Clear();
                new Span<byte>((void*)buildingArena, SlotCount * BuildingSize).Clear();
                for (int slot = 1; slot < SlotCount; slot++)
                {
                    UnitManager.Units.Add(slot, IntPtr.Add(unitArena, slot * UnitSize));
                    BuildingManager.Buildings.Add(slot, IntPtr.Add(buildingArena, slot * BuildingSize));
                }
                Globals.GameBuildingManagerVA = checked((ulong)buildingArena.ToInt64() - 0x5CUL);
                NativeUnitManager.Instance = UnitManager;
                NativeBuildingManager.Instance = BuildingManager;
                NativeGlobals.Instance = Globals;
            }
            catch
            {
                if (buildingArena != IntPtr.Zero) Marshal.FreeHGlobal(buildingArena);
                if (unitArena != IntPtr.Zero) Marshal.FreeHGlobal(unitArena);
                buildingArena = unitArena = IntPtr.Zero;
                throw;
            }
        }

        internal NativeGameUnit* Unit(int slot)
        {
            RequireSlot(slot);
            return (NativeGameUnit*)IntPtr.Add(unitArena, slot * UnitSize);
        }
        internal NativeGameBuilding* Building(int slot)
        {
            RequireSlot(slot);
            return (NativeGameBuilding*)IntPtr.Add(buildingArena, slot * BuildingSize);
        }
        private void RequireSlot(int slot)
        {
            RequireAlive();
            if (slot < 1 || slot >= SlotCount) throw new ArgumentOutOfRangeException(nameof(slot));
        }
        private void RequireAlive()
        {
            if (disposed) throw new ObjectDisposedException(nameof(NativeArena));
        }
        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            // Restore even when a negative case deliberately set an Instance to null.
            NativeUnitManager.Instance = priorUnits;
            NativeBuildingManager.Instance = priorBuildings;
            NativeGlobals.Instance = priorGlobals;
            UnitManager.Units.Clear();
            BuildingManager.Buildings.Clear();
            Marshal.FreeHGlobal(buildingArena);
            Marshal.FreeHGlobal(unitArena);
            buildingArena = unitArena = IntPtr.Zero;
        }
    }
}

// Import-only namespaces for the production partial. All native types above are
// explicit fixture aliases; the real plugin never compiles this file.
namespace SHCDESE.API { }
namespace SHCDESE.GameGlobals { }
namespace SHCDESE.Interop { }
namespace SHCDESE.Interop.Enums { }
