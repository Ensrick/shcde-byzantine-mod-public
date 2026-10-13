using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public static class SlotTable {
  public static readonly int[] Slots = new int[2];
  public static readonly int Primary = 3;
}
public static class P { public static void Main() { try { SlotTable.Slots[SlotTable.Primary] = 7; Console.WriteLine("slots=" + SlotTable.Slots.Length + " primary ok"); } catch (Exception e) { Console.WriteLine(e.GetType().Name); } } }
