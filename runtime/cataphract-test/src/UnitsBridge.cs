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
  // 0.1.1.1-0.1.1.12 requalification: the installed art banks bind units.sha256 into their closed source inventory, so the pin
  // stays 0.1.77 there and the requalified successors (contract proven unchanged) are accepted here: Units 0.1.77.1 to 0.1.77.11.
  internal const string QualifiedUnits="442ae56e0193f7a4135a7db54bdba8b708d5743e4c092edd47af9d4214e96554";
  internal static readonly string[] RequalifiedUnits={"9b16af35c0ed502c2a701498ec104ce2311a9723b32cec49743023580e359f56","c1eca5d883969f17f9b642fa415c1060cbf4ea96803a50ae0b28df84c9c02c57","28e13b349a6fcf91995155cfbef6baf7bb9da4149dacb2c4e7dd70dda2fef6f5","42fe5134bf52a943f705328bc51b81c68c25804e599ffd6648054efab1391a14","dc9174e85b70b3ef5bd588f03dce3eaff866cdc6907fbf598db173eb0584681f","3597deee169e8c03a6431e7dbf984c5e51a3dcec7a2ca343078ec1890d5197a5","85bdccda733d20dc21c2f64c2382a7ee0e8da4240ae788caec86c94b4b4bc24a","cd98444f4ebb37de3edc13a6b6ed1c01ad83144ec1dff6696ab742b5d40802f9","993cdcf6ac952bb18e08b9279563a2723ce37e5d94299d700d6a3f71a78ea015","0b9ac789ff950aef849f566029159b1a46dd6a7eeb6a99818bc9695abd724c1f","6b064b9a47a23a530b23fd69dbf2770cb162db53b13cdbdde58b262331a32696"};
  private delegate bool Tag(int id,out int global,out UnitVariant variant,out int state,out int facing);
  private readonly FieldInfo placement,bindings,idField,chimpField,cheerField,weaponField;
  private readonly MethodInfo read,appearance;private readonly PropertyInfo armed;private readonly Func<SpriteRenderer,bool> ghost;
  private object owner;private Tag tag;
  internal UnitsBridge(string expected)
  {
   Assembly asm=typeof(UnitVariant).Assembly;
   using(var sha=SHA256.Create())using(var stream=File.OpenRead(asm.Location))
    {string actual=BitConverter.ToString(sha.ComputeHash(stream)).Replace("-","").ToLowerInvariant();if(actual!=expected&&!(expected==QualifiedUnits&&Array.IndexOf(RequalifiedUnits,actual)>=0))throw new InvalidDataException("Cataphract bridge: installed Units hash changed; requalification required.");}
   Type swap=asm.GetType("ByzantineUnits.UnitSprites",true),route=asm.GetType("ByzantineUnits.UnitPlacement",true),binding=swap.GetNestedType("Binding",Flags);
   placement=swap.GetField("placement",Flags);bindings=swap.GetField("bindings",Flags);idField=binding?.GetField("UnitId",Flags);chimpField=binding?.GetField("Chimp",Flags);cheerField=swap.GetField("cheerActive",Flags);
   read=route.GetMethod("TryReadTag",Flags);appearance=route.GetMethod("CataphractAppearanceFor",Flags);armed=route.GetProperty("ArmedVariant",Flags);
   weaponField=appearance?.ReturnType.GetField("Weapon",Flags);MethodInfo cursor=swap.GetMethod("IsEditorCursor",Flags);
   if(placement?.FieldType!=route||bindings==null||!typeof(IDictionary).IsAssignableFrom(bindings.FieldType)||idField?.FieldType!=typeof(int)||chimpField?.FieldType!=typeof(Chimp)||cheerField?.FieldType!=typeof(bool)||
      read?.ReturnType!=typeof(bool)||!read.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(int),typeof(int).MakeByRefType(),typeof(UnitVariant).MakeByRefType(),typeof(int).MakeByRefType(),typeof(int).MakeByRefType()})||
      armed?.PropertyType!=typeof(UnitVariant)||appearance==null||!appearance.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(int)})||weaponField==null||!weaponField.FieldType.IsEnum||Enum.GetUnderlyingType(weaponField.FieldType)!=typeof(byte)||
      cursor?.ReturnType!=typeof(bool)||!cursor.GetParameters().Select(p=>p.ParameterType).SequenceEqual(new[]{typeof(SpriteRenderer)}))throw new MissingMemberException("Cataphract exact Units contract changed.");
   ghost=(Func<SpriteRenderer,bool>)Delegate.CreateDelegate(typeof(Func<SpriteRenderer,bool>),cursor);
  }
  private void Sync(){object current=placement.GetValue(null);if(!ReferenceEquals(owner,current)){owner=current;tag=current==null?null:(Tag)Delegate.CreateDelegate(typeof(Tag),current,read);}}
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
 }
}
