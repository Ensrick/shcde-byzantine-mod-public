using ByzantineUnits;
int checks=0;
void Require(bool x,string why){if(!x)throw new Exception(why);checks++;}
var state=new VanguardShieldState();int id=1;
for(int player=1;player<=8;player++)
 for(int cycle=0;cycle<10;cycle++)
 {
  var bag=new HashSet<int>();
  for(int n=0;n<9;n++,id++)
  {
   var chosen=state.Assign(id,player);Require(bag.Add((int)chosen),"no repetition in9-card pool");
   Require(state.Assign(id,player)==chosen,"duplicate exact identity consumes no card");
  }
  Require(bag.SetEquals(Enumerable.Range(0,9)),"every pattern once");
 }
for(int n=0;n<4;n++,id++)state.Assign(id,1);
byte[] data=state.Save();var restored=new VanguardShieldState();restored.Load(data);
Require(data.SequenceEqual(restored.Save()),"saved IDs and remaining deck preserved");
for(int n=0;n<5;n++,id++)Require(state.Assign(id,1)==restored.Assign(id,1),"remaining draws survive load");
Require(state.GetOrDefault(0)==VanguardShield.ChevronsWhite,"unknown defaults safely");
Require(state.GetOrDefault(99999)==VanguardShield.ChevronsWhite,"unassigned old save defaults safely");
foreach(var bad in new[]{data.Take(10).ToArray(),data.Concat(new byte[]{0}).ToArray(),new byte[16]})
 {try{restored.Load(bad);throw new Exception("invalid save accepted");}catch(InvalidDataException){checks++;}}
Require(restored.Has(1),"invalid load does not destroy prior state");
Require(restored.Remove(1)&&!restored.Has(1),"deleted identity removed");
restored.Clear();Require(restored.Count==0,"new game resets identities and decks");
Console.WriteLine($"PASS {checks} production shield-state scenarios");
