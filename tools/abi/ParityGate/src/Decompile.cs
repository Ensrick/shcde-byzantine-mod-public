using System.Diagnostics;
using System.Text;

namespace ParityGate;

// --decompile-diff: ilspycmd both assemblies as projects (one .cs file per top-level type) and write a
// unified diff per changed file. Informational only: it never changes the verdict.
static class Decompile
{
    public sealed class Result
    {
        public string Ilspycmd { get; set; }
        public string BaselineDir { get; set; }
        public string CandidateDir { get; set; }
        public string DiffDir { get; set; }
        public int IdenticalFiles { get; set; }
        public List<FileDiff> ChangedFiles { get; set; } = new();
        public List<string> OnlyBaseline { get; set; } = new();
        public List<string> OnlyCandidate { get; set; } = new();
        public string Error { get; set; }
    }

    public sealed class FileDiff
    {
        public string File { get; set; }
        public int RemovedLines { get; set; }
        public int AddedLines { get; set; }
        public string Diff { get; set; }
    }

    public static string FindIlspy(string explicitPath)
    {
        if (!string.IsNullOrEmpty(explicitPath)) return File.Exists(explicitPath) ? explicitPath : null;
        var names = OperatingSystem.IsWindows() ? new[] { "ilspycmd.exe", "ilspycmd.cmd", "ilspycmd" } : new[] { "ilspycmd" };
        foreach (var dir in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(System.IO.Path.PathSeparator))
        {
            if (string.IsNullOrWhiteSpace(dir)) continue;
            foreach (var n in names)
            {
                try
                {
                    var p = System.IO.Path.Combine(dir.Trim(), n);
                    if (File.Exists(p)) return p;
                }
                catch (ArgumentException) { }
            }
        }
        var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        foreach (var n in names)
        {
            var p = System.IO.Path.Combine(home, ".dotnet", "tools", n);
            if (File.Exists(p)) return p;
        }
        return null;
    }

    public static Result Run(string ilspy, string baseline, string candidate, string outDir, IReadOnlyList<string> refs)
    {
        var r = new Result { Ilspycmd = ilspy };
        outDir = System.IO.Path.GetFullPath(outDir);
        if (Directory.Exists(outDir) && Directory.EnumerateFileSystemEntries(outDir).Any())
        {
            // Never clean a folder: the caller names a fresh one.
            r.Error = "decompile-diff folder is not empty: " + outDir;
            return r;
        }
        Directory.CreateDirectory(outDir);
        r.BaselineDir = System.IO.Path.Combine(outDir, "baseline");
        r.CandidateDir = System.IO.Path.Combine(outDir, "candidate");
        r.DiffDir = System.IO.Path.Combine(outDir, "diff");
        foreach (var (dll, dir, log) in new[] { (baseline, r.BaselineDir, "ilspycmd-baseline.log"), (candidate, r.CandidateDir, "ilspycmd-candidate.log") })
        {
            var psi = new ProcessStartInfo(ilspy) { UseShellExecute = false, RedirectStandardOutput = true, RedirectStandardError = true };
            psi.ArgumentList.Add(System.IO.Path.GetFullPath(dll));
            psi.ArgumentList.Add("-p");
            psi.ArgumentList.Add("-o");
            psi.ArgumentList.Add(dir);
            psi.ArgumentList.Add("--disable-updatecheck");
            foreach (var re in refs)
            {
                psi.ArgumentList.Add("-r");
                psi.ArgumentList.Add(re);
            }
            using var p = Process.Start(psi);
            var stdout = p.StandardOutput.ReadToEndAsync();
            var stderr = p.StandardError.ReadToEndAsync();
            if (!p.WaitForExit(15 * 60 * 1000))
            {
                try { p.Kill(); } catch { }
                r.Error = "ilspycmd timed out on " + dll;
                return r;
            }
            File.WriteAllText(System.IO.Path.Combine(outDir, log), "exit " + p.ExitCode + "\n" + stdout.Result + stderr.Result, new UTF8Encoding(false));
            if (p.ExitCode != 0)
            {
                r.Error = "ilspycmd exit " + p.ExitCode + " on " + dll + " (see " + log + ")";
                return r;
            }
        }
        var fa = Files(r.BaselineDir);
        var fb = Files(r.CandidateDir);
        foreach (var rel in fa.Keys.Union(fb.Keys).OrderBy(x => x, StringComparer.Ordinal))
        {
            if (!fb.ContainsKey(rel)) { r.OnlyBaseline.Add(rel.Replace(Path.DirectorySeparatorChar, (char)47)); continue; }
            if (!fa.ContainsKey(rel)) { r.OnlyCandidate.Add(rel.Replace(Path.DirectorySeparatorChar, (char)47)); continue; }
            var a = ReadLines(fa[rel]);
            var b = ReadLines(fb[rel]);
            if (a.SequenceEqual(b, StringComparer.Ordinal)) { r.IdenticalFiles++; continue; }
            var h = TextDiff.Unified(a, b, context: 3, maxLines: int.MaxValue);
            var target = System.IO.Path.Combine(r.DiffDir, rel + ".diff");
            Directory.CreateDirectory(System.IO.Path.GetDirectoryName(target));
            var text = "--- baseline/" + rel.Replace('\\', '/') + "\n+++ candidate/" + rel.Replace('\\', '/') + "\n" + h.Unified;
            File.WriteAllText(target, text, new UTF8Encoding(false));
            r.ChangedFiles.Add(new FileDiff { File = rel.Replace('\\', '/'), RemovedLines = h.Deleted, AddedLines = h.Inserted, Diff = System.IO.Path.GetRelativePath(outDir, target).Replace('\\', '/') });
        }
        return r;
    }

    static Dictionary<string, string> Files(string root) =>
        Directory.Exists(root)
            ? Directory.EnumerateFiles(root, "*", SearchOption.AllDirectories).ToDictionary(f => System.IO.Path.GetRelativePath(root, f), f => f, StringComparer.OrdinalIgnoreCase)
            : new Dictionary<string, string>();

    static List<string> ReadLines(string path) =>
        File.ReadAllText(path).Replace("\r\n", "\n").Split('\n').ToList();
}
