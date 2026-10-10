using System;
using System.Runtime.InteropServices;
using SHCDESE.API;
using SHCDESE.Interop;
using SHCDESE.Interop.Enums;

namespace ByzantineMountedHybrid
{
    internal sealed unsafe class NativeWorld
    {
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate int Graph(IntPtr path, int player, int from, int to, int mode);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate long Eligible(IntPtr manager, int id, int target, byte flag);
        [UnmanagedFunctionPointer(CallingConvention.Cdecl)] internal delegate long MoveFn(IntPtr manager, int id, int x, int y, int unknown);
        private readonly IntPtr module, manager;
        private readonly Graph graph;
        private readonly Eligible eligible;
        private readonly NativePlanner planner;
        internal NativeWorld(IntPtr module,BepInEx.Logging.ManualLogSource log=null)
        {
            this.module = module; manager = module + 0x67E8400;
            graph = Marshal.GetDelegateForFunctionPointer<Graph>(module + 0x0E2610);
            eligible = Marshal.GetDelegateForFunctionPointer<Eligible>(module + 0x1867A0);
            planner = new NativePlanner(log??new BepInEx.Logging.ManualLogSource("MountedHybridPlanner"),manager);
        }
        // Call the live entry so Script Extender's existing order observers remain in the path.
        internal bool Move(int id, int x, int y, out bool requestRespected)
        {
            long result=planner.Plan(id,x,y,0,out requestRespected);
            if(result<=0 || !requestRespected || !GameUnitManagerAPI.Instance.TryGetUnitById(id,out var u) || u==null ||
                u->r_TargetTilePositionX2!=x || u->r_TargetTilePositionY2!=y)return false;
            return ((u->r_PathPlanStateBitFlags&2)!=0 && u->r_PathPlanLength>0) ||
                (u->r_CurrentTilePositionX==x && u->r_CurrentTilePositionY==y && u->r_PathPlanLength==0);
        }
        internal static ushort U(GameUnit* u, int off) => *(ushort*)((byte*)u + off);
        internal static int I(GameUnit* u, int off) => *(int*)((byte*)u + off);
        internal static void W(GameUnit* u, int off, ushort value) => *(ushort*)((byte*)u + off) = value;
        internal bool Enemy(int id, GameUnit* u, int target, int global, out GameUnit* enemy)
        {
            enemy = null;
            if (target <= 0 || target >= Marshal.ReadInt32(manager) || target >= 10000 || target == id || global <= 0 ||
                !GameUnitManagerAPI.Instance.TryGetUnitById(target, out enemy) || enemy == null ||
                enemy->r_AliveState != AliveState.IsAlive || enemy->r_GlobalId != (uint)global) return false;
            int p = u->r_ControllableForPlayerId, q = enemy->r_ControllableForPlayerId;
            if (p < 1 || p > 8 || q < 1 || q > 8 ||
                Marshal.ReadInt32(module + 0x37EDF3C + p * 4) == Marshal.ReadInt32(module + 0x37EDF3C + q * 4)) return false;
            return eligible(manager, id, target, 0) == 0;
        }
        internal int Stance(GameUnit* u)
        {
            int tribe = U(u, 0x2D4);
            if (tribe <= 0 || tribe > 4500 || !GameTribeManagerAPI.Instance.TryGetTribeById(tribe, out GameTribe* t) || t == null) return 0;
            return (int)t->r_TribeStance;
        }
        internal static int Distance(GameUnit* a, GameUnit* b) =>
            Math.Max(Math.Abs((int)U(a, 0xB2) - U(b, 0xB2)), Math.Abs((int)U(a, 0xB4) - U(b, 0xB4)));
        internal int Nearby(int id, GameUnit* u, int radius, out int global)
        {
            global = 0; int owner = U(u, 0x92);
            if (owner < 1 || owner > 8) return 0;
            int count = Marshal.ReadInt32(module + 0x379CE58 + owner * 0x583C);
            if (count < 0 || count > 10000) return 0;
            int chosen = 0, best = radius + 1;
            // The native visibility/hostility list is rebuilt by the common simulation loop.
            for (int i = 0; i < count; i++)
            {
                int target = Marshal.ReadInt16(module + 0x38C19E8 + owner * 20000 + i * 2);
                int g = Marshal.ReadInt32(module + 0x38ED908 + owner * 40000 + i * 4);
                if (target <= 0 || target >= 10000 || !GameUnitManagerAPI.Instance.TryGetUnitById(target, out var possible) || possible == null ||
                    Distance(u, possible) >= best) continue;
                if (!Enemy(id, u, target, g, out var e)) continue;
                int d = Distance(u, e);
                if (d < best && Contact(u, e, out _, out _)) { chosen = target; global = g; best = d; }
            }
            return chosen;
        }
        private bool Tile(int x, int y, out int tile)
        {
            tile = 0;
            if (x < 0 || x >= 800 || y < 0 || y >= 800 || Marshal.ReadByte(module + 0x3A11EA4 + y * 800 + x) == 0) return false;
            tile = Marshal.ReadInt32(module + 0x402FF2C + y * 12) + x;
            return tile >= 0 && tile < 640000;
        }
        private bool ContactTile(GameUnit* u, int x, int y, int height)
        {
            if (!Tile(x, y, out int tile)) return false;
            uint flags = unchecked((uint)Marshal.ReadInt32(module + 0x48F71B0 + tile * 4));
            // Same mounted obstruction gate as 196280: no stair/wall/building tile.
            if ((flags & 0x10000130u) != 0) return false;
            int floor = Marshal.ReadByte(module + 0x4DDD350 + tile); // map + D7E5A0
            if (Math.Abs(floor - height) >= 16) return false;
            int current = I(u, 0xD0);
            if (current < 0 || current >= 640000) return false;
            int from = Marshal.ReadInt16(module + 0x50EC690 + current * 2);
            int to = Marshal.ReadInt16(module + 0x50EC690 + tile * 2);
            if (from <= 0 || to <= 0) return false;
            return graph(module + 0x60AD660, U(u, 0x92), from, to, U(u, 0x35C)) != 0;
        }
        internal bool Contact(GameUnit* u, GameUnit* enemy, out int x, out int y)
        {
            int tx = enemy->r_CurrentTilePositionX, ty = enemy->r_CurrentTilePositionY,
                height = enemy->r_HeightElevation + enemy->N0000006A;
            return Around(u, tx, ty, height, out x, out y);
        }
        internal bool Building(GameUnit* u, out int x, out int y)
        {
            x = y = 0; int b = U(u, 0x332), global = I(u, 0x39C);
            if (b <= 0 || b >= 4000 || global <= 0) return false;
            IntPtr record = module + 0x64CCBB0 + b * 0x32C;
            if (Marshal.ReadInt32(record + 0x134) != global || Marshal.ReadInt16(record + 0x12C) != 2) return false;
            // Native command has already chosen the contact tile (unit +3A4).
            int tile = I(u, 0x3A4);
            if (tile <= 0 || tile >= 640000) return false;
            int ty = Marshal.ReadInt16(module + 0x3AAE2A4 + tile * 2);
            if (ty < 0 || ty >= 800) return false;
            int tx = tile - Marshal.ReadInt32(module + 0x402FF2C + ty * 12);
            int h = Marshal.ReadByte(module + 0x4DDD350 + tile);
            // This is already the command's contact tile. Do not shift a legal
            // point one tile farther from the building by treating it as a unit.
            if(ContactTile(u,tx,ty,h)){x=tx;y=ty;return true;}
            return Around(u, tx, ty, h, out x, out y);
        }
        private bool Around(GameUnit* u, int tx, int ty, int height, out int x, out int y)
        {
            x = y = 0; int best = int.MaxValue;
            for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++)
            {
                if (dx == 0 && dy == 0) continue;
                int cx = tx + dx, cy = ty + dy;
                int d = Math.Max(Math.Abs(U(u, 0xC0) - cx), Math.Abs(U(u, 0xC2) - cy));
                if (d < best && ContactTile(u, cx, cy, height)) { best = d; x = cx; y = cy; }
            }
            return best != int.MaxValue;
        }
    }
}
