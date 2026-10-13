using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

using BepInEx;
[BepInPlugin("byz.units", "Byzantine Units", "0.1.66")]
[BepInDependency("shcde.scriptextender", "2.14.0")]
public sealed class UnitsPlugin {}
public static class P { public static void Main() { foreach (var d in typeof(UnitsPlugin).GetCustomAttributes(typeof(BepInDependency), false)) Console.WriteLine("requires SE >= " + ((BepInDependency)d).MinimumVersion); } }
