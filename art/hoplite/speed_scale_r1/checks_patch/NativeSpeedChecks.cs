using System;
using System.IO;
using System.Linq;
using System.Buffers.Binary;
using System.Reflection.Metadata;
using System.Reflection.PortableExecutable;

internal static class NativeSpeedChecks
{
    internal static void Check(string game)
    {
        int? spear=null,pike=null;
        foreach(string path in new[]{Path.Combine(game,"BepInEx/plugins/000shcdese/SHCDESE.dll"),
            Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Managed/Assembly-CSharp.dll")})
        {
            using var stream=File.OpenRead(path); using var pe=new PEReader(stream);
            var metadata=pe.GetMetadataReader();
            foreach(var handle in metadata.TypeDefinitions)
            {
                var type=metadata.GetTypeDefinition(handle);
                if(metadata.GetString(type.Name)!="eChimps")continue;
                foreach(var fieldHandle in type.GetFields())
                {
                    var field=metadata.GetFieldDefinition(fieldHandle);
                    string name=metadata.GetString(field.Name);
                    if(name!="CHIMP_TYPE_SPEARMAN" && name!="CHIMP_TYPE_PIKEMAN")continue;
                    var constant=metadata.GetConstant(field.GetDefaultValue());
                    byte[] bytes=metadata.GetBlobBytes(constant.Value);
                    int value=bytes.Length==2 ? BinaryPrimitives.ReadUInt16LittleEndian(bytes) :
                        bytes.Length==1 ? bytes[0] : BinaryPrimitives.ReadInt32LittleEndian(bytes);
                    if(name=="CHIMP_TYPE_SPEARMAN")spear=value;else pike=value;
                }
            }
        }
        if(!spear.HasValue||!pike.HasValue)throw new Exception("Native speed enum unavailable");
        using var nativeStream=File.OpenRead(Path.Combine(game,"Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll"));
        using var native=new PEReader(nativeStream);
        var table=native.GetSectionData(0x3230C0);
        int spearSpeed=BinaryPrimitives.ReadUInt16LittleEndian(table.GetContent(spear.Value*4,4).AsSpan());
        int pikeSpeed=BinaryPrimitives.ReadUInt16LittleEndian(table.GetContent(pike.Value*4,4).AsSpan());
        if(spearSpeed!=1||pikeSpeed!=2)throw new Exception("Pinned stock speed table differs from the checked fixture");
        Console.WriteLine($"PASS native speed table RVA0x3230C0: Spearman ID{spear} delay{spearSpeed}; Pikeman ID{pike} delay{pikeSpeed}. Runtime reads live API defaults.");
    }
}
