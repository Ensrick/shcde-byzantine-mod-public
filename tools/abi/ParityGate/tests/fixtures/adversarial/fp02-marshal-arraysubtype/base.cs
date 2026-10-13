using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

[StructLayout(LayoutKind.Sequential)]
public struct Rec { [MarshalAs(UnmanagedType.ByValArray, SizeConst = 4, ArraySubType = UnmanagedType.I4)] public int[] Slots; }
public static class P { public static void Main() { Console.WriteLine("SizeOf(Rec)=" + Marshal.SizeOf(typeof(Rec))); } }
