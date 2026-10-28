using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using ByzantineUnits;
using UnityEngine;
namespace ByzantineCataphractTest
{
 internal sealed class UnitsBridge
 {
  private const BindingFlags Flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
  private delegate bool Tag(int id,out int global,out UnitVariant variant,out int state,out int facing);
  private readonly FieldInfo placement,bindings,idField,chimpField,cheerField,weaponField,identitiesField;
  private readonly MethodInfo read,appearance;private readonly PropertyInfo armed;private readonly Func<SpriteRenderer,bool> ghost;
  private object owner;private Tag tag;
  internal UnitsBridge(string expected)
  {
   Assembly asm=typeof(UnitVariant).Assembly;
   using(var sha=SHA256.Create())using(var stream=File.OpenRead(asm.Location))
    if(BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant()!=expected)throw new InvalidDataException("Cataphract bridge: installed Units hash changed; requalification required.");
   Type swap=asm.GetType("ByzantineUnits.UnitSprites",true),route=asm.GetType("ByzantineUnits.UnitPlacement",true),binding=swap.GetNestedType("Binding",Flags);
   placement=swap.GetField("placement",Flags);bindings=swap.GetField("bindings",Flags);idField=binding?.GetField("UnitId",Flags);chimpField=binding?.GetField("Chimp",Flags);cheerField=swap.GetField("cheerActive",Flags);identitiesField=route.GetField("identities",Flags);
   read=route.GetMethod("TryReadTag",Flags);appearance=route.GetMethod("CataphractAppearanceFor",Flags);armed=route.GetProperty("ArmedVariant",Flags);
   weaponField=appearance?.ReturnType.GetField("Weapon",Flags);MethodInfo cursor=swap.GetMethod("IsEditorCursor",Flags);
   if(placement?.FieldType!=route||bindings==null||!typeof(IDictionary).IsAssignableFrom(bindings.FieldType)||idField?.FieldType!=typeof(int)||chimpField?.FieldType!=typeof(Chimp)||cheerField?.FieldType!=typeof(bool)||
      read?.ReturnType!=typeof(bool)||!read.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(int),typeof(int).MakeByRefType(),typeof(UnitVariant).MakeByRefType(),typeof(int).MakeByRefType(),typeof(int).MakeByRefType()})||
      armed?.PropertyType!=typeof(UnitVariant)||appearance==null||!appearance.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(int)})||weaponField==null||!weaponField.FieldType.IsEnum||Enum.GetUnderlyingType(weaponField.FieldType)!=typeof(byte)||
      cursor?.ReturnType!=typeof(bool)||!cursor.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(SpriteRenderer)})||identitiesField?.FieldType!=typeof(UnitIdentities))throw new MissingMemberException("Cataphract exact Units contract changed.");
   ghost=(Func<SpriteRenderer,bool>)Delegate.CreateDelegate(typeof(Func<SpriteRenderer,bool>),cursor);
  }
  private void Sync(){object current=placement.GetValue(null);if(!ReferenceEquals(owner,current)){owner=current;tag=current==null?null:(Tag)Delegate.CreateDelegate(typeof(Tag),current,read);}}
  internal bool Owns(UnitIdentities identities){object current=placement.GetValue(null);return current!=null&&ReferenceEquals(identitiesField.GetValue(current),identities);}
  internal bool Ready{get{Sync();return owner!=null;}}
  internal bool Cheer=>(bool)cheerField.GetValue(null);
  internal bool Ghost(SpriteRenderer r){Sync();return owner!=null&&((UnitVariant)armed.GetValue(owner))?.Key=="byzantine:cataphract"&&ghost(r);}
  internal SpriteRenderer[] Renderers(){var map=(IDictionary)bindings.GetValue(null);return map==null?new SpriteRenderer[0]:map.Keys.Cast<SpriteRenderer>().ToArray();}
  internal Chimp CurrentChimp(SpriteRenderer r){var map=(IDictionary)bindings.GetValue(null);object b=map?[r];return b==null?null:(Chimp)chimpField.GetValue(b);}
  internal bool Bound(SpriteRenderer renderer,out int id,out int global,out Chimp chimp)
  {
   id=global=0;chimp=null;Sync();if(tag==null)return false;
   var map=(IDictionary)bindings.GetValue(null);object b=map?[renderer];if(b==null)return false;
   id=(int)idField.GetValue(b);chimp=(Chimp)chimpField.GetValue(b);
   return chimp!=null&&chimp.objectID==id&&(ReferenceEquals(renderer,chimp.sprRenderer)||ReferenceEquals(renderer,chimp.sprRenderer2))&&tag(id,out global,out UnitVariant v,out _,out _)&&v?.Key=="byzantine:cataphract";
  }
  internal int Weapon(int global,int nativeSlot){object a=appearance.Invoke(owner,new object[]{global});int w=Convert.ToInt32(weaponField.GetValue(a));return w==0||w==1?w:nativeSlot>=720&&nativeSlot<=1439?1:0;}
  internal int LegacyWeapon(int global){Sync();object a=appearance.Invoke(owner,new object[]{global});int w=Convert.ToInt32(weaponField.GetValue(a));if(w<0||w>2)throw new InvalidDataException("Unknown saved Cataphract weapon.");return w;}
 }
}
