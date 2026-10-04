using System;
using System.Runtime.InteropServices;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineFlamePrototype
{
    public readonly struct RawUnitFrame
    {
        public readonly int Slot,GlobalId,Owner,Carrier,State,Facing,WorldX,WorldY,TileX,TileY,Height,TargetSlot;
        public RawUnitFrame(int slot,GameUnit unit)
        {
            Slot=slot;GlobalId=(int)unit.r_GlobalId;Owner=unit.r_ControllableForPlayerId|(unit.N00000569<<8);
            Carrier=(int)unit.r_UnitChimp;State=unit.r_AIState;Facing=(int)unit.r_Direction&7;
            WorldX=unit.r_CurrentWorldPositionX;WorldY=unit.r_CurrentWorldPositionY;
            TileX=unit.r_CurrentTilePositionX;TileY=unit.r_CurrentTilePositionY;
            Height=unit.r_HeightElevation;TargetSlot=unit.r_RangedAttackTargetUnitId;
        }
    }
    public readonly struct RawTileFrame
    {
        public readonly int TileId,Height,BuildingId;
        public RawTileFrame(int id,int height,int building) { TileId=id;Height=height;BuildingId=building; }
    }
    /// <summary>
    /// Read-only compatibility adapter, not registered. Raw native coordinates
    /// and tile heights are calibration evidence, not usable collision volumes.
    /// Host supplies its actual engine lock and verified native-build gate.
    /// </summary>
    public sealed unsafe class NativeReadSnapshot
    {
        private readonly object engineLock;
        private readonly Func<bool> nativeBuildVerified;
        public NativeReadSnapshot(object actualEngineLock,Func<bool> nativeBuildVerified)
        {
            engineLock=actualEngineLock??throw new ArgumentNullException(nameof(actualEngineLock));
            this.nativeBuildVerified=nativeBuildVerified??throw new ArgumentNullException(nameof(nativeBuildVerified));
            if(Marshal.SizeOf(typeof(GameUnit))!=1168||Offset(nameof(GameUnit.r_GlobalId))!=0x94||
                Offset(nameof(GameUnit.r_CurrentWorldPositionX))!=0xB2||Offset(nameof(GameUnit.r_HeightElevation))!=0xB6)
                throw new InvalidOperationException("Unexpected installed Script Extender unit layout.");
        }
        private static int Offset(string name)=>Marshal.OffsetOf(typeof(GameUnit),name).ToInt32();
        public bool TryReadUnit(int slot,out RawUnitFrame snapshot)
        {
            snapshot=default;
            if(slot<=0||!nativeBuildVerified())return false;
            lock(engineLock)
            {
                if(!GameUnitManagerAPI.Instance.TryGetUnitById(slot,out GameUnit* unit)||unit==null||
                    unit->r_AliveState!=AliveState.IsAlive||unit->r_GlobalId==0||unit->r_GlobalId>int.MaxValue)return false;
                snapshot=new RawUnitFrame(slot,*unit);return true;
            }
        }
        public bool TryReadTile(int x,int y,out RawTileFrame snapshot)
        {
            snapshot=default;
            if(x<0||y<0||x>=800||y>=800||!nativeBuildVerified())return false;
            lock(engineLock)
            {
                var api=GameTileManagerAPI.Instance;int id=api.GetTileId(x,y);
                if(!api.IsValidTileId(id))return false;
                snapshot=new RawTileFrame(id,api.GetTileHeight(id),api.GetTileBuildingId(id));return true;
            }
        }
    }
}
