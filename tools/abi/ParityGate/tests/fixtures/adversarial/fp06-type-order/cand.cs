using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

[AttributeUsage(AttributeTargets.Class)] public sealed class AutoInit : Attribute {}
[AutoInit] public sealed class Hoplite { public Hoplite() { Console.Write("hoplite "); } }
[AutoInit] public sealed class Roster { public Roster() { Console.Write("roster "); } }
public static class P { public static void Main() { foreach (var t in typeof(P).Assembly.GetTypes()) if (t.IsDefined(typeof(AutoInit), false)) Activator.CreateInstance(t); Console.WriteLine(); } }
