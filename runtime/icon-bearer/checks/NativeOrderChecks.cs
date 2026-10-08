// Actual pinned enemy-cursor and right-click queue decision; map path test, selection box draw, speech
// and chore execution are named boundaries. Enemy eligibility/visibility/selected-unit query and order
// construction are real native code.
// This is a separate console process: no Steam, window, mouse input or running-game memory.
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using PolyHook2.Managed;
internal static unsafe class NativeOrderChecks
{
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate ulong Context(int mouse,byte down,byte up,byte over,byte a,byte b,byte c);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate int Query(IntPtr p,int id,int a,int b,int c);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void Draw(IntPtr p,int a,int b);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] private delegate void Chore(IntPtr p,int kind);
 internal static bool EnemyCursor(IntPtr module,IntPtr manager)
 {
  var hooks=new List<IDisposable>();
  Query yes=(p,id,a,b,c)=>1;
  Draw draw=(p,a,b)=>{};int queued=0;Chore queue=(p,kind)=>{if(kind==0x24)queued++;};
  try
  {
   hooks.Add(new X64ManagedFunctionDetour<Draw>((ulong)(module+0x00AEE0).ToInt64(),draw,true));
   hooks.Add(new X64ManagedFunctionDetour<Query>((ulong)(module+0x0E2610).ToInt64(),yes,true));
   hooks.Add(new X64ManagedFunctionDetour<Chore>((ulong)(module+0x023990).ToInt64(),queue,true));
   hooks.Add(new X64ManagedFunctionDetour<Draw>((ulong)(module+0x11CC30).ToInt64(),draw,true));
   // Exact selection remains carrier 79. Enemy under cursor is unit2, another team.
   Marshal.WriteInt32(manager+0x20,1);Marshal.WriteInt32(module+0x60AD56C,1);
   Marshal.WriteInt32(manager+0x10,1);Marshal.WriteInt32(module+0x8EC064,1);
   Marshal.WriteInt32(module+0x8EEF90,2);Marshal.WriteInt32(module+0x60AD560,0);
   Marshal.WriteInt16((IntPtr)((byte*)manager+0x65C+2*0x490),0x92,2);
   Marshal.WriteInt16((IntPtr)((byte*)manager+0x65C+2*0x490),0x30,0);
   Marshal.WriteInt32(module+0x37EDF3C+4,1);Marshal.WriteInt32(module+0x37EDF3C+8,2);
   var context=Marshal.GetDelegateForFunctionPointer<Context>(module+0x08C5F0);
   context(0,0,0,0,0,0,0);
   Console.WriteLine("NATIVE_CURSOR action="+Marshal.ReadInt32(module+0x60AD560)+" target="+Marshal.ReadInt32(module+0x60AD580)+" cursor="+Marshal.ReadInt32(module+0x60AD548));
   bool cursor=Marshal.ReadInt32(module+0x60AD560)==10 && Marshal.ReadInt32(module+0x60AD580)==2;
   if(!cursor)return false;
   context(0,1,0,0,0,0,0); // native right-down preparation
   context(0,0,0,0,1,0,0); // native right-up submits the command, no OS input
   Console.WriteLine("NATIVE_ORDER queued="+queued+" command="+Marshal.ReadInt32(module+0x86C1330)+" target="+Marshal.ReadInt32(module+0x86C1334)+" global="+Marshal.ReadInt32(module+0x86C1338));
   return cursor && queued==1 && Marshal.ReadInt32(module+0x86C1330)==4 &&
    Marshal.ReadInt32(module+0x86C1334)==2 && Marshal.ReadInt32(module+0x86C1338)==102;
  }
  finally {for(int i=hooks.Count-1;i>=0;i--)hooks[i].Dispose();}
 }
}
