using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public sealed class Settings {
  public int Health;
  public int Armor;
}
public static class P { public static void Main() { var s = new Settings(); s.Health = 100; s.Armor = 5; foreach (var f in typeof(Settings).GetFields()) Console.Write(f.Name + "=" + f.GetValue(s) + " "); Console.WriteLine(); } }
