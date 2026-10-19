using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Reflection.Metadata;

// Controlled CLR boundary: actual EditorPixie helpers execute reflection and their cache policy.
// Unity null/lifetime and transforms below are explicit models; no game/Unity code is executed.
internal static class EditorPixieChecks
{
    private static int nextFrame = 100;
    internal static void Check(string game, Action<bool,string> report)
    {
        CheckMetadata(game, report);
        CheckOwner("Units", ByzantineUnits.EditorPixie.Is, () => ByzantineUnits.EditorPixie.Missing, report);
        CheckOwner("Preview", ByzantinePreview.EditorPixie.Is, () => ByzantinePreview.EditorPixie.Missing, report);
        ObjectPool.instance = null;
    }
    private static void CheckOwner(string owner, Func<UnityEngine.SpriteRenderer,bool> isPixie, Func<string> missing, Action<bool,string> report)
    {
        void Check(bool value,string name) => report(value,"editor-pixie/"+owner+"/"+name);
        void Start() {UnityEngine.Time.frameCount=nextFrame++;ObjectPool.instance=null;}
        ObjectPool Pool(UnityEngine.GameObject[] used) {var p=new ObjectPool();p.SetFixtureUsed(used);return p;}
        UnityEngine.SpriteRenderer Renderer(UnityEngine.Transform parent) {var r=new UnityEngine.SpriteRenderer();r.transform.parent=parent;return r;}
        Check(missing()==null,"protected_field_bound");
        Start();Check(!isPixie(null),"null_renderer_refused");
        var standalone=Renderer(new UnityEngine.Transform());Check(!isPixie(standalone),"null_pool_refused");
        foreach(var pair in new[]{("null_array",(UnityEngine.GameObject[])null),("empty_array",Array.Empty<UnityEngine.GameObject>()),("null_first",new UnityEngine.GameObject[]{null})})
        {Start();ObjectPool.instance=Pool(pair.Item2);Check(!isPixie(standalone),pair.Item1+"_refused");}
        Start();var first=new UnityEngine.GameObject();var pool=Pool(new[]{first});ObjectPool.instance=pool;
        var inside=Renderer(first.transform);var elsewhere=Renderer(new UnityEngine.Transform());var unparented=Renderer(null);
        Check(isPixie(inside),"general_parent_selected");Check(!isPixie(elsewhere),"different_parent_refused");Check(!isPixie(unparented),"unparented_refused");
        UnityEngine.Object.Destroy(inside);Check(!isPixie(inside),"destroyed_renderer_refused");
        // All three same-frame negatives fail the old frame-only cache independently.
        Start();first=new UnityEngine.GameObject();pool=Pool(new[]{first});ObjectPool.instance=pool;inside=Renderer(first.transform);Check(isPixie(inside),"replace_owner_prime");
        var second=new UnityEngine.GameObject();var replacement=Pool(new[]{second});var next=Renderer(second.transform);ObjectPool.instance=replacement;
        Check(!isPixie(inside)&&isPixie(next),"same_frame_owner_replacement_refuses_old_parent");
        Check(ReferenceEquals(ObjectPool.instance,replacement)&&ReferenceEquals(replacement.FixtureUsed[0],second),"replacement_inputs_unchanged");
        Start();first=new UnityEngine.GameObject();ObjectPool.instance=Pool(new[]{first});inside=Renderer(first.transform);Check(isPixie(inside),"null_owner_prime");ObjectPool.instance=null;
        Check(!isPixie(inside),"same_frame_null_owner_refuses_old_parent");
        Start();first=new UnityEngine.GameObject();pool=Pool(new[]{first});ObjectPool.instance=pool;inside=Renderer(first.transform);Check(isPixie(inside),"destroy_owner_prime");UnityEngine.Object.Destroy(pool);
        Check(!isPixie(inside),"same_frame_destroyed_owner_refuses_old_parent");Check(ReferenceEquals(ObjectPool.instance,pool),"destroyed_owner_input_preserved");
        Start();first=new UnityEngine.GameObject();pool=Pool(new[]{first});ObjectPool.instance=pool;inside=Renderer(first.transform);Check(isPixie(inside),"same_owner_prime");second=new UnityEngine.GameObject();next=Renderer(second.transform);pool.SetFixtureUsed(new[]{second});
        Check(isPixie(inside)&&!isPixie(next),"same_owner_same_frame_snapshot_preserved");UnityEngine.Time.frameCount=nextFrame++;
        Check(!isPixie(inside)&&isPixie(next),"frame_advance_refreshes_same_owner");
        UnityEngine.Object.Destroy(second.transform);Check(!isPixie(next),"destroyed_cached_transform_refused");
        Start();var dead=new UnityEngine.GameObject();UnityEngine.Object.Destroy(dead);ObjectPool.instance=Pool(new[]{dead});Check(!isPixie(standalone),"destroyed_first_object_refused");
    }
    private static void CheckMetadata(string game, Action<bool,string> report)
    {
        string managed=Path.Combine(game,"Stronghold Crusader Definitive Edition_Data","Managed");
        using var native=new Md(Path.Combine(managed,"Assembly-CSharp.dll"));
        using var unity=new Md(Path.Combine(managed,"UnityEngine.CoreModule.dll"));
        TypeDefinition pool=native.FindType("","ObjectPool");
        string baseName=pool.BaseType.Kind==HandleKind.TypeReference?native.TypeReferenceName((TypeReferenceHandle)pool.BaseType):"unexpected";
        report(baseName=="UnityEngine.MonoBehaviour","editor-pixie/metadata/ObjectPool_base");
        var used=pool.GetFields().Select(h=>native.Reader.GetFieldDefinition(h)).Single(f=>native.Reader.GetString(f.Name)=="ContainerUsedObjs");
        report((used.Attributes&FieldAttributes.FieldAccessMask)==FieldAttributes.Family&&(used.Attributes&FieldAttributes.Static)==0&&native.FieldSignature(used)=="UnityEngine.GameObject[]","editor-pixie/metadata/exact_protected_instance_GameObject_array");
        var instance=pool.GetFields().Select(h=>native.Reader.GetFieldDefinition(h)).Single(f=>native.Reader.GetString(f.Name)=="instance");
        report((instance.Attributes&FieldAttributes.FieldAccessMask)==FieldAttributes.Public&&(instance.Attributes&FieldAttributes.Static)!=0&&native.FieldSignature(instance)=="ObjectPool","editor-pixie/metadata/public_static_owner");
        foreach(var spec in new[]{("Time","get_frameCount","int()",true),("Component","get_transform","UnityEngine.Transform()",false),("GameObject","get_transform","UnityEngine.Transform()",false),("Transform","get_parent","UnityEngine.Transform()",false)})
        {
            var type=unity.FindType("UnityEngine",spec.Item1);var method=type.GetMethods().Select(h=>unity.Reader.GetMethodDefinition(h)).Single(m=>unity.Reader.GetString(m.Name)==spec.Item2);
            report((method.Attributes&MethodAttributes.MemberAccessMask)==MethodAttributes.Public&&((method.Attributes&MethodAttributes.Static)!=0)==spec.Item4&&unity.Signature(method)==spec.Item3,"editor-pixie/metadata/"+spec.Item1+"_"+spec.Item2);
        }
    }
}

namespace UnityEngine
{
    internal class Object
    {
        private bool destroyed;
        public static void Destroy(Object value) {if(!ReferenceEquals(value,null))value.destroyed=true;}
        public static bool operator ==(Object a,Object b)
        {
            bool an=ReferenceEquals(a,null)||a.destroyed,bn=ReferenceEquals(b,null)||b.destroyed;
            return an||bn?an&&bn:ReferenceEquals(a,b);
        }
        public static bool operator !=(Object a,Object b)=>!(a==b);
        public override bool Equals(object value)=>ReferenceEquals(this,value);
        public override int GetHashCode()=>base.GetHashCode();
    }
    internal class Component:Object
    {
        protected Transform ownTransform;
        protected Component(bool makeTransform) {if(makeTransform)ownTransform=new Transform();}
        public Component():this(true) {}
        public Transform transform=>ownTransform;
    }
    internal class Transform:Component
    {
        public Transform():base(false) {ownTransform=this;}
        public Transform parent {get;set;}
    }
    internal class GameObject:Object {public Transform transform {get;}=new Transform();}
    internal class SpriteRenderer:Component {}
    internal class MonoBehaviour:Component {}
    internal static class Time {public static int frameCount {get;set;}}
}
internal class ObjectPool:UnityEngine.MonoBehaviour
{
    public static ObjectPool instance;
    protected UnityEngine.GameObject[] ContainerUsedObjs;
    internal UnityEngine.GameObject[] FixtureUsed=>ContainerUsedObjs;
    internal void SetFixtureUsed(UnityEngine.GameObject[] value) {ContainerUsedObjs=value;}
}
