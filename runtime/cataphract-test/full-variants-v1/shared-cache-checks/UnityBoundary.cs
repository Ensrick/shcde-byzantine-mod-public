// Named compilation/lifecycle boundary only. Any graphics use fails immediately.
using System;
using System.Threading;
namespace UnityEngine
{
 internal static class Boundary
 {
  static int graphicsCalls;internal static int GraphicsCalls=>Volatile.Read(ref graphicsCalls);
  internal static void Graphics(){Interlocked.Increment(ref graphicsCalls);throw new NotSupportedException("Graphics are outside this file-only lifecycle fixture.");}
 }
 internal enum TextureFormat{RGBA32} internal enum FilterMode{Point} internal enum TextureWrapMode{Clamp}
 [Flags]internal enum HideFlags{HideAndDontSave=1} internal enum SpriteMeshType{FullRect}
 internal class Object{internal string name;internal HideFlags hideFlags;internal static void Destroy(Object value){Boundary.Graphics();}}
 internal sealed class Texture2D:Object
 {
  internal FilterMode filterMode;internal TextureWrapMode wrapMode;
  internal Texture2D(int width,int height,TextureFormat format,bool mipmap){Boundary.Graphics();}
  internal void LoadRawTextureData(byte[] value){Boundary.Graphics();}internal void Apply(bool mipmap,bool unreadable){Boundary.Graphics();}
 }
 internal sealed class Shader:Object{internal static Shader Find(string name){Boundary.Graphics();return null;}}
 internal sealed class Material:Object
 {internal Material(Shader shader){Boundary.Graphics();}internal void SetTexture(string key,Texture2D value){Boundary.Graphics();}internal void SetFloat(string key,float value){Boundary.Graphics();}}
 internal readonly struct Vector2{internal Vector2(float x,float y){}}
 internal readonly struct Rect{internal Rect(float x,float y,float width,float height){}}
 internal sealed class Sprite:Object
 {internal static Sprite Create(Texture2D texture,Rect rect,Vector2 pivot,float units,int extrude,SpriteMeshType mesh){Boundary.Graphics();return null;}}
}
