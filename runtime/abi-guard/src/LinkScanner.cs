using Mono.Cecil;
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;

namespace ByzantineAbiGuard
{
    /// <summary>
    /// The in-game twin of tools/abi/AbiCheck (incident 2026-10-08, docs/incidents/): resolves every
    /// type, field (name and field type) and method (name and signature) each plugin references against
    /// the assemblies the game actually has, binding by simple name as Mono does for these unsigned
    /// assemblies. A plugin with unresolved references will throw MissingFieldException,
    /// MissingMethodException or TypeLoadException in every method that uses them.
    /// Shared by the plugin and by the offline checks (checks/), so both run the same code.
    /// </summary>
    public sealed class LinkScanner : IAssemblyResolver
    {
        public sealed class Result
        {
            public string Path, Assembly, Version;
            public List<string> Missing = new List<string>();
            public bool Unreadable;
        }

        private readonly Dictionary<string, string> index = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        private readonly Dictionary<string, AssemblyDefinition> cache = new Dictionary<string, AssemblyDefinition>(StringComparer.OrdinalIgnoreCase);
        private readonly string pluginsDir, seDir;

        public LinkScanner(string managedDir, string coreDir, string pluginsDir)
        {
            this.pluginsDir = pluginsDir;
            seDir = Path.Combine(pluginsDir, "000shcdese");
            // Same precedence as tools/abi/AbiCheck: runtime class libraries, BepInEx core, the
            // Script Extender bundle, then every other plugin folder.
            Add(managedDir, false);
            Add(coreDir, false);
            Add(seDir, true);
            foreach (var dir in Directory.GetDirectories(pluginsDir))
                if (!Same(dir, seDir)) Add(dir, true);
            foreach (var file in Directory.GetFiles(pluginsDir, "*.dll")) AddFile(file);
        }

        public string ScriptExtenderVersion
        {
            get
            {
                try { return AssemblyName.ReadVersion(Path.Combine(seDir, "SHCDESE.dll")); }
                catch { return "unknown"; }
            }
        }

        public IEnumerable<string> Targets()
        {
            foreach (var dir in Directory.GetDirectories(pluginsDir))
            {
                if (Same(dir, seDir)) continue;
                foreach (var f in Directory.GetFiles(dir, "*.dll", SearchOption.AllDirectories))
                    if (f.IndexOf(Path.DirectorySeparatorChar + "ARM64" + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) < 0) yield return f;
            }
            foreach (var f in Directory.GetFiles(pluginsDir, "*.dll")) yield return f;
        }

        public Result Check(string path)
        {
            var r = new Result { Path = path };
            ModuleDefinition module;
            try { module = ModuleDefinition.ReadModule(path, new ReaderParameters { AssemblyResolver = this, ReadingMode = ReadingMode.Deferred }); }
            catch (BadImageFormatException) { return null; }   // native DLL: not a binding target
            catch (Exception e) { r.Unreadable = true; r.Missing.Add("unreadable: " + e.GetType().Name); return r; }
            using (module)
            {
                r.Assembly = module.Assembly.Name.Name;
                r.Version = module.Assembly.Name.Version.ToString();
                var missingAssemblies = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var a in module.AssemblyReferences)
                    if (!index.ContainsKey(a.Name) && !IsFramework(a.Name)) { missingAssemblies.Add(a.Name); r.Missing.Add("assembly " + a.FullName); }
                foreach (var t in module.GetTypeReferences())
                {
                    if (t.Scope is ModuleReference || missingAssemblies.Contains(ScopeName(t))) continue;
                    TypeDefinition d = null;
                    try { d = t.Resolve(); } catch { }
                    if (d == null) r.Missing.Add("type [" + ScopeName(t) + "]" + t.FullName);
                }
                foreach (var m in module.GetMemberReferences())
                {
                    if (m.DeclaringType is ArrayType || missingAssemblies.Contains(ScopeName(m.DeclaringType))) continue;
                    IMemberDefinition d = null;
                    try { d = m is FieldReference f ? (IMemberDefinition)f.Resolve() : m is MethodReference mr ? mr.Resolve() : null; } catch { }
                    if (d == null && (m is FieldReference || m is MethodReference))
                        r.Missing.Add((m is FieldReference ? "field " : "method ") + "[" + ScopeName(m.DeclaringType) + "]" + m.FullName);
                }
            }
            return r;
        }

        public AssemblyDefinition Resolve(AssemblyNameReference name) => Resolve(name, new ReaderParameters());

        public AssemblyDefinition Resolve(AssemblyNameReference name, ReaderParameters parameters)
        {
            if (cache.TryGetValue(name.Name, out var a)) return a;
            if (!index.TryGetValue(name.Name, out var path)) throw new AssemblyResolutionException(name);
            a = AssemblyDefinition.ReadAssembly(path, new ReaderParameters { AssemblyResolver = this, ReadingMode = ReadingMode.Deferred });
            cache[name.Name] = a;
            return a;
        }

        public void Dispose()
        {
            foreach (var a in cache.Values) a.Dispose();
            cache.Clear();
        }

        private void Add(string dir, bool recursive)
        {
            if (!Directory.Exists(dir)) return;
            foreach (var f in Directory.GetFiles(dir, "*.dll", recursive ? SearchOption.AllDirectories : SearchOption.TopDirectoryOnly))
                if (f.IndexOf(Path.DirectorySeparatorChar + "ARM64" + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) < 0) AddFile(f);
        }

        private void AddFile(string f)
        {
            string name;
            try { name = System.Reflection.AssemblyName.GetAssemblyName(f).Name; }
            catch { return; }   // native or unreadable
            if (!index.ContainsKey(name)) index[name] = f;
        }

        private static bool IsFramework(string name) => name == "mscorlib" || name == "netstandard" || name.StartsWith("System.", StringComparison.Ordinal) || name == "System";

        private static bool Same(string a, string b) => string.Equals(Path.GetFullPath(a).TrimEnd('\\', '/'), Path.GetFullPath(b).TrimEnd('\\', '/'), StringComparison.OrdinalIgnoreCase);

        private static string ScopeName(TypeReference t)
        {
            while (t is TypeSpecification ts) t = ts.ElementType;
            while (t.DeclaringType != null) t = t.DeclaringType;
            return t.Scope is AssemblyNameReference a ? a.Name : t.Scope?.Name;
        }

        private static class AssemblyName
        {
            public static string ReadVersion(string path) => System.Reflection.AssemblyName.GetAssemblyName(path).Version.ToString();
        }
    }
}
