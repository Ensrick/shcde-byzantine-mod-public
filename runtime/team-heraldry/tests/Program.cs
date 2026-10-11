using System;
using ByzantineTeamHeraldry;

int checks = 0;
void Check(bool value, string name)
{
    if (!value) throw new Exception(name);
    checks++;
}
var gold = new object();
var white = new object();
var palette = new[] {
    ("red", .800f,.109f,.219f), ("blue",.058f,.572f,.831f),
    ("orange",.945f,.478f,.121f), ("yellow",1f,.823f,.137f),
    ("purple",.654f,.156f,.764f), ("black",.435f,.435f,.435f),
    ("light blue",.274f,.992f,.984f), ("green",.301f,.831f,.129f)
};
foreach (var (name,r,g,b) in palette)
    Check(ReferenceEquals(TeamArtworkPolicy.Choose(gold,white,r,g,b),name=="yellow"?white:gold), name);
// The game can remap any owner to any displayed color. The policy never reads an owner ID.
Check(ReferenceEquals(TeamArtworkPolicy.Choose(gold,white,1,.823f,.137f),white),"remapped yellow");
Check(ReferenceEquals(TeamArtworkPolicy.Choose(gold,white,.058f,.572f,.831f),gold),"remapped blue");
Check(ReferenceEquals(TeamArtworkPolicy.Choose(white,white,1,.823f,.137f),white),"existing white artwork");
Check(TeamArtworkPolicy.IsDisplayedYellow(.999f,.824f,.136f),"palette rounding");
Check(!TeamArtworkPolicy.IsDisplayedYellow(1,.823f,.145f),"different color refused");
Check(!TeamArtworkPolicy.IsDisplayedYellow(float.NaN,.823f,.137f),"invalid red refused");
// Re-evaluating each draw cannot leave a pooled renderer stuck on its previous team.
foreach (var rgb in new[] {(1f,.823f,.137f),(.8f,.109f,.219f),(1f,.823f,.137f)})
    Check(ReferenceEquals(TeamArtworkPolicy.Choose(gold,white,rgb.Item1,rgb.Item2,rgb.Item3),rgb.Item1==1?white:gold),"team transition");
try { TeamArtworkPolicy.Choose(gold,null,1,.823f,.137f); throw new Exception("missing white accepted"); }
catch (ArgumentException) { checks++; }
Check(ReferenceEquals(TeamArtworkPolicy.Choose(gold,null,.8f,.109f,.219f),gold),"normal bank remains usable");
Console.WriteLine($"PASS: {checks} shared palette/selection checks. No game runtime hook was tested.");
