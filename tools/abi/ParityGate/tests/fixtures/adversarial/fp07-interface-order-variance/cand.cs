using System; using System.Reflection; using System.Runtime.InteropServices; using System.Runtime.CompilerServices; using System.Collections.Generic;

public interface IGet<out T> { T Get(); }
public sealed class A {} public sealed class B {}
public sealed class C : IGet<B>, IGet<A> { A IGet<A>.Get() { return new A(); } B IGet<B>.Get() { return new B(); } }
public static class P { public static void Main() { IGet<object> g = (IGet<object>)(object)new C(); Console.WriteLine("variant dispatch -> " + g.Get().GetType().Name); } }
