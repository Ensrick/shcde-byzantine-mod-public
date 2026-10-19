using SHCDESE.Interop;
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;

namespace ByzantineMountedHybrid
{
    internal static class NativeLayoutContracts
    {
        internal static readonly Dictionary<string,int> UnitFields = new Dictionary<string,int>
        {
            {"r_TicksAlive2",0x3C},{"r_AliveState",0x88},{"r_UnitChimp",0x8A},
            {"r_ControllableForPlayerId",0x92},{"r_GlobalId",0x94},
            {"r_CurrentWorldPositionX",0xB2},{"r_CurrentWorldPositionY",0xB4},
            {"r_HeightElevation",0xB6},{"N0000006A",0xB8},
            {"r_CurrentTilePositionX",0xC0},{"r_CurrentTilePositionY",0xC2},
            {"r_CurrentPositionTileId",0xD0},{"r_TargetTilePositionX2",0xE8},{"r_TargetTilePositionY2",0xEA},
            {"r_PathPlanStateBitFlags",0xF2},{"r_PathPlanLength",0xF8},
            {"r_IsKilledByProjectile",0x29C},{"r_AnimationTimer",0x2AC},{"r_AIState",0x2BC},{"r_TribeId",0x2D4},
            {"N000000B9_2",0x332},{"r_AttackingUnitId",0x33A},{nameof(GameUnit.r_AttackingUnitGlobalId),0x33C},
            {"r_RangedAttackTargetUnitId",0x340},{"r_PathConnectionMode",0x35C},
            {"r_AI_LastIssuedTribeCommand",0x398},{"r_AI_ContextTargetUnitId",0x39A},
            {"r_AI_ContextTargetUnitGlobalId",0x39C},{"r_AI_ContextTargetBuildingTileId",0x3A4},{"N000000D7",0x420}
        };
        internal static void Validate()
        {
            if(Marshal.SizeOf<GameUnit>()!=0x490)throw new InvalidOperationException("Mounted hybrid unit size changed.");
            foreach(var row in UnitFields)
                if(Marshal.OffsetOf<GameUnit>(row.Key).ToInt32()!=row.Value)
                    throw new InvalidOperationException("Mounted hybrid field contract changed: "+row.Key);
            // The three currently unnamed members are explicit, version-pinned
            // bindings, also compared to actual installed SE metadata by checks.
            if(typeof(GameUnit).GetField("N0000006A")?.FieldType!=typeof(short) ||
               typeof(GameUnit).GetField("N000000B9_2")?.FieldType!=typeof(ushort) ||
               typeof(GameUnit).GetField("N000000D7")?.FieldType!=typeof(uint))
                throw new InvalidOperationException("Mounted hybrid unnamed field type changed.");
            var attackingGlobal=typeof(GameUnit).GetField(nameof(GameUnit.r_AttackingUnitGlobalId));
            if(attackingGlobal==null || attackingGlobal.IsStatic || attackingGlobal.FieldType!=typeof(uint))
                throw new InvalidOperationException("Mounted hybrid attacking-unit global-ID field contract changed.");
        }
    }
}
