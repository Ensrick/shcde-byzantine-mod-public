using System.Collections.Generic;
using System.IO;
using System.Text.Json;

namespace HospitallerTest
{
    internal sealed class Manifest
    {
        internal int schema;
        internal Page[] pages;
        internal Clip[] clips;
        internal static Manifest Parse(string json)
        {
            // Use the Script Extender's managed JSON library, not Unity script type metadata.
            using(var document=JsonDocument.Parse(json))
            {
                JsonElement root=document.RootElement;
                int schema=root.GetProperty("schema").GetInt32();
                if(schema!=1) throw new InvalidDataException("Unsupported Hospitaller atlas schema");
                var pages=new List<Page>();
                foreach(JsonElement page in root.GetProperty("pages").EnumerateArray())
                    pages.Add(new Page { image=page.GetProperty("image").GetString(),mask=page.GetProperty("mask").GetString(),
                        imageSha=page.GetProperty("imageSha").GetString(),maskSha=page.GetProperty("maskSha").GetString() });
                var clips=new List<Clip>();
                foreach(JsonElement clip in root.GetProperty("clips").EnumerateArray())
                {
                    var cells=new List<Cell>();
                    foreach(JsonElement cell in clip.GetProperty("cells").EnumerateArray())
                        cells.Add(new Cell { page=cell.GetProperty("page").GetInt32(),x=cell.GetProperty("x").GetInt32(),
                            y=cell.GetProperty("y").GetInt32(),w=cell.GetProperty("w").GetInt32(),h=cell.GetProperty("h").GetInt32(),
                            pivotX=cell.GetProperty("pivotX").GetSingle(),pivotY=cell.GetProperty("pivotY").GetSingle() });
                    clips.Add(new Clip { key=clip.GetProperty("key").GetString(),count=clip.GetProperty("count").GetInt32(),
                        seconds=clip.GetProperty("seconds").GetSingle(),loop=clip.GetProperty("loop").GetBoolean(),cells=cells.ToArray() });
                }
                return new Manifest { schema=schema,pages=pages.ToArray(),clips=clips.ToArray() };
            }
        }
    }
    internal sealed class Page { internal string image,mask,imageSha,maskSha; }
    internal sealed class Clip { internal string key; internal int count; internal float seconds; internal bool loop; internal Cell[] cells; }
    internal sealed class Cell { internal int page,x,y,w,h; internal float pivotX,pivotY; }
}
