using UnityEngine;
namespace ByzantinePreview;
internal sealed class BorderRiderPlacement{
 internal static BorderRiderPlacement Active{get;set;}=new();internal bool IsArmed=>Fixture.Armed;
 internal unsafe void ReadIdentity(int id,out int global,out bool tagged){global=0;tagged=false;if(SHCDESE.API.GameUnitManagerAPI.Instance.TryGetUnitById(id,out var u)){global=(int)u->r_GlobalId;tagged=(int)u->r_UnitChimp==74&&Fixture.Tags.Contains(global);}}
}
internal static class SpriteSwap{
 private sealed class Binding{internal int UnitId;internal Chimp Chimp;}
 private static readonly Dictionary<SpriteRenderer,Binding> bindings=new();
 private static bool celebratePreviewActive;private static float celebratePreviewStarted;
 internal static bool IsCheering=>celebratePreviewActive;
 private static bool IsEditorCursor(SpriteRenderer r)=>ReferenceEquals(r,Fixture.Ghost1)||ReferenceEquals(r,Fixture.Ghost2);
 internal static void Bind(Chimp c){bindings[c.sprRenderer]=new(){UnitId=c.objectID,Chimp=c};bindings[c.sprRenderer2]=new(){UnitId=c.objectID,Chimp=c};}
 internal static void Cheer(){celebratePreviewActive=true;celebratePreviewStarted=Time.realtimeSinceStartup;}
 internal static void Post(SpriteRenderer r,int file,int image){if((IsEditorCursor(r)&&Fixture.Armed)||(bindings.TryGetValue(r,out var b)&&Fixture.Exact(b.UnitId)))r.sprite=new(){name="ByzantinePreview_body_horse_archer-"+(image-1)};}
}
public static class Fixture{
 public static readonly HashSet<int> Tags=new();public static bool Armed;public static SpriteRenderer Ghost1,Ghost2;
 public static void Bind(Chimp c)=>SpriteSwap.Bind(c);public static void StartCheer()=>SpriteSwap.Cheer();
 public static void Init(){SpriteMapping.PostStock=SpriteSwap.Post;}
 internal static unsafe bool Exact(int id)=>SHCDESE.API.GameUnitManagerAPI.Instance.TryGetUnitById(id,out var u)&&(int)u->r_UnitChimp==74&&Tags.Contains((int)u->r_GlobalId);
}
