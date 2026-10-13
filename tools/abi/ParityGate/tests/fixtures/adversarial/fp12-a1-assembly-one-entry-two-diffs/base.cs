using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

[assembly: AssemblyVersion("0.1.66.0")]
[assembly: AssemblyMetadata("MinimumScriptExtender", "2.14.1")]
public static class P { public static void Main() { foreach (AssemblyMetadataAttribute a in typeof(P).Assembly.GetCustomAttributes(typeof(AssemblyMetadataAttribute), false)) Console.WriteLine(a.Key + "=" + a.Value); } }
