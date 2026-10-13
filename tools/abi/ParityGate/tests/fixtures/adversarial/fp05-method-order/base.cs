using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public static class Hooks {
  public static void Arm() { Console.Write("arm "); }
  public static void Fire() { Console.Write("fire "); }
}
public static class P { public static void Main() { foreach (var m in typeof(Hooks).GetMethods(BindingFlags.Public | BindingFlags.Static | BindingFlags.DeclaredOnly)) m.Invoke(null, null); Console.WriteLine(); } }
