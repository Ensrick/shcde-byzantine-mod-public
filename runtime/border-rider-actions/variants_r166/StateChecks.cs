using ByzantineBorderRiderActions;
using System.Security.Cryptography;

int checks=0;
void Yes(bool pass,string note){if(!pass)throw new Exception("FAIL "+note);checks++;}
string Card(Appearance a)=>a.Coat+":"+a.Shield;
for(ulong seed=1;seed<=128;seed++)
{
 var state=new VariantState(seed);
 for(int player=0;player<=8;player++)
 {
  var cards=new List<Appearance>();
  for(int i=0;i<84;i++)cards.Add(state.Assign(100000*player+i+1,player));
  for(int i=0;i<84;i+=6)Yes(cards.Skip(i).Take(6).Select(a=>a.Coat).Distinct().Count()==6,"every six contains each coat once");
  for(int i=0;i<84;i+=7)Yes(cards.Skip(i).Take(7).Select(a=>a.Shield).Distinct().Count()==7,"every seven contains each shield once");
  byte[] before=state.Save();Yes(Card(state.Assign(100000*player+1,(player+1)%9))==Card(cards[0]),"owner change keeps assigned appearance");Yes(before.SequenceEqual(state.Save()),"duplicate receipt and owner transfer draw no cards");
 }
 byte[] saved=state.Save();var loaded=new VariantState(999);loaded.Load(saved);Yes(saved.SequenceEqual(loaded.Save()),"exact save/load including permutations and RNG states");
 for(int i=0;i<85;i++)Yes(Card(state.Assign(900000+i,1))==Card(loaded.Assign(900000+i,1)),"future choices exactly preserved across save/load");
 var first=new VariantState(seed);var otherPlayer=new VariantState(seed);
 for(int i=0;i<60;i++)
 {
  otherPlayer.Assign(10000+i,2);
  Yes(Card(first.Assign(i+1,1))==Card(otherPlayer.Assign(i+1,1)),"other player cannot consume this player's bags");
 }
}
var varied=Enumerable.Range(1,256).Select(i=>new VariantState((ulong)i).Assign(1,1)).ToList();
Yes(varied.Select(a=>a.Coat).Distinct().Count()==6&&varied.Select(a=>a.Shield).Distinct().Count()==7,"first choices cover every option across seeds");
var protectedState=new VariantState(42);for(int i=1;i<=10;i++)protectedState.Assign(i,1);var valid=protectedState.Save();
void Reject(byte[] bytes,string note)
{
 bool rejected=false;try{protectedState.Load(bytes);}catch(InvalidDataException){rejected=true;}
 Yes(rejected,note);Yes(valid.SequenceEqual(protectedState.Save()),"rejected load preserves all prior state");
}
for(int n=0;n<valid.Length;n++)Reject(valid.Take(n).ToArray(),"truncated payload refused");
Reject(valid.Concat(new byte[]{0}).ToArray(),"trailing payload refused");
var bad=valid.ToArray();bad[0]^=1;Reject(bad,"unknown magic refused");bad=valid.ToArray();bad[4]=99;Reject(bad,"unknown schema refused");
bad=valid.ToArray();Array.Clear(bad,8,8);Reject(bad,"zero random seed refused");
bad=valid.ToArray();bad[24]=6;Reject(bad,"unknown sixth-index coat refused");bad=valid.ToArray();bad[25]=7;Reject(bad,"unknown seventh-index shield refused");
bad=valid.ToArray();Array.Copy(bad,20,bad,26,4);Reject(bad,"duplicate global identity refused");
protectedState.Prune(new HashSet<int>{1,3});Yes(protectedState.Count==2,"prune removes only missing identities");
var future=new VariantState(1);future.Load(valid);future.Prune(new HashSet<int>{1,3});
Yes(Card(protectedState.Assign(11,1))==Card(future.Assign(11,1)),"deaths do not restart remaining pools");
Yes(!protectedState.TryGet(10,out _),"removed or reused native slot has no old appearance lookup");
Console.WriteLine($"PASS {checks} production VariantState assertions: independent6/7 pools, all9 owners, duplicates/transfers, exact future save replay, corruption/refusal and pruning. No native/Unity/spawn integration claimed.");
