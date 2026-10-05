using System;
using System.IO;
using System.Linq;
using System.Reflection.PortableExecutable;
using System.Security.Cryptography;
using System.Text;
using Iced.Intel;

static class NativeClockAudit
{
    sealed class Output : FormatterOutput
    {
        internal readonly StringBuilder Text=new StringBuilder();
        public override void Write(string text,FormatterTextKind kind) => Text.Append(text);
    }
    static void Main(string[] args)
    {
        byte[] raw=File.ReadAllBytes(args[0]);
        string sha=Convert.ToHexString(SHA256.HashData(raw)).ToLowerInvariant();
        if(sha!="fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2") throw new Exception("Unsupported game image");
        using var pe=new PEReader(new MemoryStream(raw));
        const int start=0x1483F0, length=0x2500;
        byte[] bytes=pe.GetSectionData(start).GetContent(0,length).ToArray();
        var reader=new ByteArrayCodeReader(bytes); var decoder=Iced.Intel.Decoder.Create(64,reader); decoder.IP=(ulong)start;
        var formatter=new NasmFormatter(); var output=new Output(); var text=new StringBuilder();
        text.AppendLine("Read-only pinned Swordsman update neighbourhood; RVA 1483F0 from prior native audit.");
        text.AppendLine("Linear disassembly may include jump-table data and following functions. No hook or game execution.");
        text.AppendLine("Native SHA256: "+sha);
        foreach(int table in new[]{0x32F028,0x32F050})
            text.AppendLine($"FRAME TABLE {table:X8}: "+string.Join(",",pe.GetSectionData(table).GetContent(0,24).Select(b=>(sbyte)b)));
        text.AppendLine("Whole Swordsman unwind span hash: "+Convert.ToHexString(SHA256.HashData(bytes.AsSpan(0,0xFEF))).ToLowerInvariant());
        var pdata=pe.PEHeaders.SectionHeaders.First(s=>s.Name==".pdata");
        byte[] unwind=pe.GetSectionData(pdata.VirtualAddress).GetContent().ToArray();
        for(int i=0;i+12<=unwind.Length;i+=12)
        {
            uint lo=BitConverter.ToUInt32(unwind,i), hi=BitConverter.ToUInt32(unwind,i+4);
            if(lo>=start && lo<start+length) text.AppendLine($"UNWIND {lo:X8}..{hi:X8}");
        }
        while(reader.CanReadByte)
        {
            decoder.Decode(out Instruction instruction); output.Text.Clear(); formatter.Format(instruction,output);
            text.AppendLine($"{instruction.IP:X8}  {output.Text}");
        }
        Directory.CreateDirectory(Path.GetDirectoryName(args[1])); File.WriteAllText(args[1],text.ToString());
        Console.WriteLine("Wrote offline Swordsman clock disassembly; no native execution: "+args[1]);
    }
}
