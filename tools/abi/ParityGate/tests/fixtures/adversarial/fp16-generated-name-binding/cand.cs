using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;
public static class P {
  static int Use(Func<int> f) { return f(); }
  static int Helper() { return Use(() => 22); }
  public static void Main() {
    Console.WriteLine(Use(() => 11) + Helper());
    var c = typeof(P).GetNestedType("<>c", BindingFlags.NonPublic);
    var m = c.GetMethod("<Main>b__1_0", BindingFlags.NonPublic | BindingFlags.Instance);
    Console.WriteLine("by-name <Main>b__1_0 -> " + (m == null ? "missing" : m.Invoke(c.GetField("<>9").GetValue(null), null)));
  }
}