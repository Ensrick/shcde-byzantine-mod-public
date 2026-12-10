using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
class Audit {
 static void Main(string[] args) {
  var a=AssemblyDefinition.ReadAssembly(args[0]);
  foreach(var t in a.MainModule.Types) foreach(var m in t.Methods) if(m.HasBody) {
   bool action=m.Body.Instructions.Any(i=>i.Operand is MethodReference r && r.Name=="GameAction");
   bool trade=m.Body.Instructions.Any(i=>i.OpCode.Code==Code.Ldc_I4 && (Equals(i.Operand,1024)||Equals(i.Operand,1025)));
   if(action&&trade)Console.WriteLine("Buy/Sell command callsite: "+t.FullName+" :: "+m.Name);
   foreach(var i in m.Body.Instructions) if(i.Operand is MethodReference r && (r.Name=="set_BuyPriceText" || r.Name=="set_TradeGoodsImage" || r.Name=="set_TradeGoodsAmountText"))
    Console.WriteLine("Trade panel writer: "+t.FullName+" :: "+m.Name+" -> "+r.Name);
  }
 }
}
