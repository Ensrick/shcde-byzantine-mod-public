using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public static class Gate { public static bool Allow(int hp) { return hp >= 0; } }
public static class P { public static void Main() { Console.WriteLine("Allow(0)=" + Gate.Allow(0)); } }
