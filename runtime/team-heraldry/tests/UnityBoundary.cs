// Explicit simulated Unity boundary: image upload/objects/geometry only.
// This cannot certify native rendering, Mono startup, or the in-game appearance.
using System;
using System.Runtime.CompilerServices;
namespace UnityEngine
{
    public class Object
    {
        public string name;
        public HideFlags hideFlags;
        private bool destroyed;
        public static int DestroyCount;
        public static void Destroy(Object value) { if (!ReferenceEquals(value, null)) { value.destroyed = true; DestroyCount++; } }
        public static void DontDestroyOnLoad(Object value) { }
        public static bool operator ==(Object a, Object b)
        {
            bool an = ReferenceEquals(a, null) || a.destroyed, bn = ReferenceEquals(b, null) || b.destroyed;
            return an || bn ? an && bn : ReferenceEquals(a, b);
        }
        public static bool operator !=(Object a, Object b) => !(a == b);
        public override bool Equals(object value) => ReferenceEquals(this, value);
        public override int GetHashCode() => RuntimeHelpers.GetHashCode(this);
    }
    public enum HideFlags { HideAndDontSave }
    public enum TextureFormat { RGBA32 }
    public enum FilterMode { Point, Bilinear }
    public enum TextureWrapMode { Clamp, Repeat }
    public enum SpriteMeshType { FullRect }
    public struct Vector2 { public float x, y; public Vector2(float x, float y) { this.x = x; this.y = y; } }
    public struct Vector4 { public float x, y, z, w; public Vector4(float x, float y, float z, float w) { this.x=x; this.y=y; this.z=z; this.w=w; } }
    public struct Color { public float r,g,b,a; public Color(float r,float g,float b,float a=1) {this.r=r;this.g=g;this.b=b;this.a=a;} }
    public struct Rect { public float x,y,width,height; public Rect(float x,float y,float width,float height) {this.x=x;this.y=y;this.width=width;this.height=height;} }
    public class Texture2D : Object
    {
        public int width, height;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public static int Uploads;
        public Texture2D(int width,int height,TextureFormat format,bool mipmap) {this.width=width;this.height=height;}
        public bool LoadImage(byte[] png,bool nonReadable)
        {
            Uploads++;
            if (png.Length<24 || png[0]!=137) return false;
            width=png[19];height=png[23];return true;
        }
    }
    public class Sprite : Object
    {
        public Texture2D texture;
        public Rect rect;
        public Vector2 pivot;
        public Vector4 border;
        public float pixelsPerUnit;
        public static Sprite Create(Texture2D texture,Rect rect,Vector2 normalizedPivot,float pixelsPerUnit=100,uint extrude=0,SpriteMeshType meshType=SpriteMeshType.FullRect,Vector4 border=default)
            => new Sprite {texture=texture,rect=rect,pivot=new Vector2(normalizedPivot.x*rect.width,normalizedPivot.y*rect.height),pixelsPerUnit=pixelsPerUnit,border=border};
    }
    public class Material : Object
    {
        public float cutoff;
        public Texture2D Mask;
        public Material() {}
        public Material(Material source) { cutoff=source.cutoff;Mask=source.Mask; }
        public void SetTexture(string name, Texture2D texture) { if(name!="_TeamMask")throw new Exception("Unexpected material write");Mask=texture; }
        public bool HasProperty(string name) => name=="_SpriteCutoff";
        public float GetFloat(string name) => cutoff;
    }
    public class SpriteRenderer : Object
    {
        public Sprite sprite;
        public Material sharedMaterial;
        public Color color;
    }
}
