using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public static class P {
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
  static extern uint GetCurrentDirectoryW(uint n, [MarshalAs(UnmanagedType.LPArray, SizeConst = 260)] char[] buf);
  public static void Main() {
    var p = typeof(P).GetMethod("GetCurrentDirectoryW", BindingFlags.NonPublic | BindingFlags.Static).GetParameters()[1];
    var m = (MarshalAsAttribute)p.GetCustomAttributes(typeof(MarshalAsAttribute), false)[0];
    Console.WriteLine("MarshalAs.SizeConst=" + m.SizeConst);
  }
}
