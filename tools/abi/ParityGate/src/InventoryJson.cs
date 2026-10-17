using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using ParityGate;

// Optional full Inventory.Build projection. No target method is invoked.
// Bodies are PG2 normalized IL, not original bytes/tokens. Neither this file
// nor the raw report makes a live reachability, initialization or hook claim.
static class InventoryJson
{
    static object Side(Inventory i) => new
    {
        assemblyDesc = i.AssemblyDesc, assemblyAttrs = i.AssemblyAttrs,
        moduleDesc = i.ModuleDesc, moduleAttrs = i.ModuleAttrs,
        characteristics = i.Characteristics, references = i.References,
        moduleReferences = i.ModuleReferences, resources = i.Resources,
        exportedTypes = i.ExportedTypes, typeRefKinds = i.TypeRefKinds,
        typeOrder = i.TypeOrder, literals = i.Literals,
        methodCount = i.MethodCount, bodyCount = i.BodyCount,
        types = i.Types.ToDictionary(t => t.Key, t => new
        {
            desc = t.Value.Desc, attrs = t.Value.Attrs,
            members = t.Value.Members.ToDictionary(m => m.Key, m => new
            {
                kind = m.Value.Kind, desc = m.Value.Desc, attrs = m.Value.Attrs,
                body = m.Value.Body?.Lines,
            }, StringComparer.Ordinal),
        }, StringComparer.Ordinal),
    };

    public static void Write(string path, string tool, FileInfoJson baseline,
        FileInfoJson candidate, List<string> normalization, bool keepNops,
        Inventory a, Inventory b)
    {
        var full = Path.GetFullPath(path);
        var bytes = Encoding.UTF8.GetBytes(JsonSerializer.Serialize(new
        {
            schema = "paritygate-full-inventory/1", tool,
            baseline = new { baseline.Sha256, baseline.Size, baseline.Assembly },
            candidate = new { candidate.Sha256, candidate.Size, candidate.Assembly },
            normalization, keepNops,
            baselineInventory = Side(a), candidateInventory = Side(b),
        }, new JsonSerializerOptions
        {
            WriteIndented = false, PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
            Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
        }) + "\n");
        if (bytes.Length > 8 * 1024 * 1024)
            throw new InvalidDataException("full inventory exceeds8MiB; no partial admission");
        Directory.CreateDirectory(Path.GetDirectoryName(full));
        using var output = new FileStream(full, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        output.Write(bytes);
    }
}
