using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using UnityEngine;
namespace ByzantineBorderRiderActions
{
 internal sealed class PreviewBridge
 {
  private const BindingFlags Hidden=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
  internal delegate void ReadIdentity(int id,out int global,out bool tagged);
  private readonly PropertyInfo active,armed;
  private readonly MethodInfo read;
  private readonly FieldInfo bindings,unitId,chimp;
  private readonly FieldInfo cheerActive,cheerStarted;
  private readonly Func<SpriteRenderer,bool> isGhost;
  private object owner;private ReadIdentity readIdentity;
  internal PreviewBridge(string expectedHash)
  {
   var asm=AppDomain.CurrentDomain.GetAssemblies().Single(a=>a.GetName().Name=="ByzantinePreview");
   using(var sha=SHA256.Create())using(var stream=File.OpenRead(asm.Location))
    if(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant()!=expectedHash)throw new InvalidDataException("Installed Preview changed; Border Rider bridge requires a new contract check.");
   Type route=asm.GetType("ByzantinePreview.BorderRiderPlacement",true),swap=asm.GetType("ByzantinePreview.SpriteSwap",true);
   active=route.GetProperty("Active",Hidden);armed=route.GetProperty("IsArmed",Hidden);read=route.GetMethod("ReadIdentity",Hidden);
   Type binding=swap.GetNestedType("Binding",Hidden);bindings=swap.GetField("bindings",Hidden);
   unitId=binding?.GetField("UnitId",Hidden);chimp=binding?.GetField("Chimp",Hidden);
   var ghost=swap.GetMethod("IsEditorCursor",Hidden);
   cheerActive=swap.GetField("celebratePreviewActive",Hidden);cheerStarted=swap.GetField("celebratePreviewStarted",Hidden);
   if(active?.PropertyType!=route || armed?.PropertyType!=typeof(bool) || read?.ReturnType!=typeof(void) ||
      !read.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(int),typeof(int).MakeByRefType(),typeof(bool).MakeByRefType()}) ||
      unitId?.FieldType!=typeof(int) || chimp?.FieldType!=typeof(Chimp) || bindings==null || !typeof(IDictionary).IsAssignableFrom(bindings.FieldType) ||
      ghost?.ReturnType!=typeof(bool) || !ghost.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(SpriteRenderer)}) ||
      cheerActive?.FieldType!=typeof(bool) || cheerStarted?.FieldType!=typeof(float))
    throw new MissingMemberException("Border Rider Preview bridge contract changed.");
   isGhost=(Func<SpriteRenderer,bool>)Delegate.CreateDelegate(typeof(Func<SpriteRenderer,bool>),ghost);
  }
  private void Sync()
  {
   object current=active.GetValue(null);
   if(!ReferenceEquals(owner,current)){owner=current;readIdentity=current==null?null:(ReadIdentity)Delegate.CreateDelegate(typeof(ReadIdentity),current,read);}
  }
  internal bool Ghost(SpriteRenderer renderer){Sync();return owner!=null && (bool)armed.GetValue(owner) && isGhost(renderer);}
  internal bool Exact(int id,out int global)
  {global=0;Sync();if(id<=0||readIdentity==null)return false;readIdentity(id,out global,out bool tagged);return tagged&&global>0;}
  internal SpriteRenderer[] Renderers(){var map=(IDictionary)bindings.GetValue(null);return map==null?new SpriteRenderer[0]:map.Keys.Cast<SpriteRenderer>().ToArray();}
  internal Chimp CurrentChimp(SpriteRenderer renderer){var map=(IDictionary)bindings.GetValue(null);object b=map?[renderer];return b==null?null:(Chimp)chimp.GetValue(b);}
  internal bool Cheer(double now,out double seconds){seconds=now-(float)cheerStarted.GetValue(null);return (bool)cheerActive.GetValue(null) && seconds>=0 && seconds<4;}
  internal bool Bound(SpriteRenderer renderer,out int id,out int global,out Chimp c)
  {
   id=global=0;c=null;Sync();if(readIdentity==null)return false;
   var map=(IDictionary)bindings.GetValue(null);object b=map?[renderer];if(b==null)return false;
   id=(int)unitId.GetValue(b);c=(Chimp)chimp.GetValue(b);readIdentity(id,out global,out bool tagged);
   return tagged && global>0 && c!=null && c.objectID==id && (ReferenceEquals(c.sprRenderer,renderer)||ReferenceEquals(c.sprRenderer2,renderer));
  }
 }
}
