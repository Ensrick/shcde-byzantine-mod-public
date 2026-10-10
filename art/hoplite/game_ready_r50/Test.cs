using System;
using System.Collections;
using System.Reflection;
using System.Linq;

static class Tests
{
 static int checks;
 static void Check(bool good,string why){checks++;if(!good)throw new Exception(why);}
 static int Main(string[] args)
 {
  var assembly=Assembly.LoadFile(System.IO.Path.GetFullPath(args[0]));
  var seq=assembly.GetType("ByzantinePreview.HopliteDigSequence",true);
  var dense=seq.GetMethod("DenseSlot",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic);
  Check(dense!=null,"Production dense selector missing");
  for(int f=0;f<8;f++)foreach(int state in new[]{124,125})
  {
   int last=-1;
   for(int update=0;update<60;update++)
   {
    int phase=state==124?update/4:14-update/4;
    object[] parameters={482+phase*8+f,state,update%4,true,false,-1};
    Check((bool)dense.Invoke(null,parameters),"Valid dig/fill rejected");
    int actual=(int)parameters[5],expected=(state==124?update:59-update)*8+f;
    Check(actual==expected,"Forward/reverse native sequence wrong");
    if(last>=0)Check(actual-last==(state==124?8:-8),"Discontinuous sequence");last=actual;
    Check((bool)dense.Invoke(null,parameters)&&(int)parameters[5]==actual,"Pause changed pose");
   }
  }
  foreach(object[] bad in new[]{new object[]{481,124,0,true,false,-1},new object[]{602,124,0,true,false,-1},new object[]{482,106,0,true,false,-1},new object[]{482,124,-1,true,false,-1},new object[]{482,124,4,true,false,-1},new object[]{482,124,0,false,false,-1},new object[]{482,124,0,true,true,-1}})
   Check(!(bool)dense.Invoke(null,bad)&&(int)bad[5]==-1,"Invalid/foreign frame did not fall through");
  var ft=assembly.GetType("ByzantinePreview.FrameEntry",true);var listType=typeof(System.Collections.Generic.List<>).MakeGenericType(ft);var complete=seq.GetMethod("IsCompleteAtlas",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic);
  IList List(int count,bool alt=false,int duplicate=-1){var result=(IList)Activator.CreateInstance(listType);for(int i=0;i<count;i++)result.Add(Activator.CreateInstance(ft,new object[]{i==duplicate?0:i,alt,0,0,0,1,1,0f,0f,64f}));return result;}
  Check((bool)complete.Invoke(null,new object[]{List(480)}),"Complete dense atlas rejected");
  foreach(var bad in new[]{List(120),List(479),List(481),List(480,true),List(480,false,479)})Check(!(bool)complete.Invoke(null,new object[]{bad}),"Incomplete/invalid atlas accepted");
  Check(!(bool)complete.Invoke(null,new object[]{null}),"Null atlas accepted");
  var appearance=assembly.GetType("ByzantinePreview.HopliteAppearance",true);var choose=appearance.GetMethod("ForGlobal",BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static);int[] buckets=new int[14];
  for(int i=1;i<=10000;i++){int pick=(int)choose.Invoke(null,new object[]{i});Check(pick>=2&&pick<14,"Blank shield spawned");Check(pick==(int)choose.Invoke(null,new object[]{i}),"Appearance changed for stable ID");buckets[pick]++;}
  Check(buckets.Skip(2).All(n=>n>600),"Missing pattern/beard variation");
  Console.WriteLine("PASS: "+checks+" production-method checks; forward/reverse 60-update cycles, facings, pause, invalid identity/state, atlas completeness, six stable shield patterns/both beards.");
  return 0;
 }
}
