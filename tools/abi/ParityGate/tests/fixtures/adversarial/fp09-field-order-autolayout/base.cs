using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public sealed class Settings {
  public int Health = 100;
  public int Armor = 5;
}
public static class P { public static void Main() { var s = new Settings(); foreach (var f in typeof(Settings).GetFields()) Console.Write(f.Name + "=" + f.GetValue(s) + " "); Console.WriteLine(); } }
