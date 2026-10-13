using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

[assembly: TypeForwardedTo(typeof(System.Uri))]
public static class P { public static void Main() { Console.WriteLine("ref " + typeof(System.Uri).Assembly.GetName().Name); var t = Type.GetType("System.Uri, Case"); Console.WriteLine("GetType(\"System.Uri, Case\") -> " + (t == null ? "null" : t.AssemblyQualifiedName)); } }
