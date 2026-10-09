using System;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using SHCDESE.Interop;

namespace ByzantineOrdnance
{
    internal static unsafe class CooldownContract
    {
        internal static void Require(IntPtr imageBase, ReadOnlySpan<byte> image)
        {
            if (imageBase == IntPtr.Zero || image.Length < 0x178350 + 0x2236 ||
                typeof(GameUnit).GetField("N00000206")?.FieldType != typeof(ushort) ||
                Marshal.OffsetOf(typeof(GameUnit), "N00000206").ToInt32() != 0x44C) throw new InvalidOperationException("Skirmisher cooldown ABI mismatch: field=" +
                    typeof(GameUnit).GetField("N00000206")?.FieldType + "; offset=" + Marshal.OffsetOf(typeof(GameUnit), "N00000206") + "; image=" + image.Length);
            using (var sha = SHA256.Create())
                if (BitConverter.ToString(sha.ComputeHash(image.Slice(0x178350, 0x2236).ToArray())).Replace("-", "") != "444E03D05172FEE00BCEB2D5A6E857604B09AECE689EAA69E5DBEF33C4A32E33")
                    throw new InvalidOperationException("Skirmisher native cooldown body changed.");
        }
        internal static void Block(GameUnit* unit) { if (unit->N00000206 < 2) unit->N00000206 = 2; }
    }
}
