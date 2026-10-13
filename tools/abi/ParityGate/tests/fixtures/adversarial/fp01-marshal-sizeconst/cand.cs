using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

[StructLayout(LayoutKind.Sequential, CharSet = CharSet.Ansi)]
public struct Rec { public int Id; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 64)] public string Name; }
public static class P { public static void Main() { Console.WriteLine("SizeOf(Rec)=" + Marshal.SizeOf(typeof(Rec))); } }
