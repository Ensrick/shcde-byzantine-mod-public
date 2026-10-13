using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

[AttributeUsage(AttributeTargets.Class, AllowMultiple = true)] public sealed class Step : Attribute { public readonly string V; public Step(string v) { V = v; } }
[Step("second")] [Step("first")] public sealed class Pipeline {}
public static class P { public static void Main() { foreach (Step s in typeof(Pipeline).GetCustomAttributes(typeof(Step), false)) Console.Write(s.V + " "); Console.WriteLine(); } }
