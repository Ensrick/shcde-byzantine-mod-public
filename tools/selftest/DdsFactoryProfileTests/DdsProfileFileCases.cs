using System;
using System.IO;
using System.Reflection;
using System.Text;

namespace ByzantineSelfTest
{
    // Actual checked-file implementation, in a fresh explicitly owned directory only.
    internal static partial class DdsFactoryProfileCases
    {
        private static readonly Encoding FileUtf8 = new UTF8Encoding(false, true);

        private static void RunFileCases(string ownedDirectory)
        {
            Check(!string.IsNullOrEmpty(ownedDirectory) && Path.IsPathRooted(ownedDirectory), "absolute owned file-fixture directory required");
            string root = Path.GetFullPath(ownedDirectory);
            Check(!Directory.Exists(root) && !File.Exists(root) && Directory.Exists(Path.GetDirectoryName(root)), "file-fixture root must be fresh with existing parent");
            Directory.CreateDirectory(root);
            Case("files_log_CreateNew_collision_preserves_existing", () =>
            {
                string dir = FileCaseDirectory(root, "log-collision"), path = Path.Combine(dir, "dds-phase.log");
                byte[] sentinel = FileUtf8.GetBytes("owned-existing-log\n"); File.WriteAllBytes(path, sentinel);
                bool refused = false;
                try { var unexpected = new DdsProfileFiles(dir); unexpected.Abort(); }
                catch (IOException) { refused = true; }
                Check(refused && SameBytes(File.ReadAllBytes(path), sentinel), "CreateNew replaced existing log");
            });
            Case("files_exact_lines_UTF8_bytes_complete_and_status", () =>
            {
                string dir = FileCaseDirectory(root, "exact"), log = Path.Combine(dir, "dds-phase.log");
                var output = new DdsProfileFiles(dir);
                try
                {
                    MustThrow(() => output.WriteLine("bad\nline"));
                    output.WriteLine("alpha"); output.WriteLine("\u03bc");
                    MustThrow(() => output.Complete(1)); output.Complete(2);
                    byte[] expected = FileUtf8.GetBytes("alpha\n\u03bc\n");
                    Check(SameBytes(File.ReadAllBytes(log), expected), "log bytes/BOM/newlines differ");
                    const string status = "{\"passed\":false,\"fixture\":true}";
                    output.WriteStatus(status);
                    Check(SameBytes(File.ReadAllBytes(Path.Combine(dir, "dds-profile-status.json")), FileUtf8.GetBytes(status)), "status readback differs");
                    MustThrow(() => output.WriteLine("after-complete"));
                    MustThrow(() => output.Complete(2));
                }
                finally { output.Abort(); }
            });
            Case("files_status_CreateNew_collision_preserves_existing", () =>
            {
                string dir = FileCaseDirectory(root, "status-collision"), path = Path.Combine(dir, "dds-profile-status.json");
                var output = new DdsProfileFiles(dir);
                try
                {
                    output.WriteLine("row"); output.Complete(1);
                    byte[] sentinel = FileUtf8.GetBytes("owned-existing-status"); File.WriteAllBytes(path, sentinel);
                    bool refused = false;
                    try { output.WriteStatus("{\"passed\":false}"); } catch (IOException) { refused = true; }
                    Check(refused && SameBytes(File.ReadAllBytes(path), sentinel), "CreateNew replaced existing status");
                }
                finally { output.Abort(); }
            });
            Case("files_tampered_log_refuses_actual_byte_readback", () =>
            {
                string dir = FileCaseDirectory(root, "tamper"), path = Path.Combine(dir, "dds-phase.log");
                var output = new DdsProfileFiles(dir);
                byte[] expected = FileUtf8.GetBytes("owned\n");
                try
                {
                    output.WriteLine("owned"); output.Complete(1);
                    byte[] changed = (byte[])expected.Clone(); changed[0] ^= 1; File.WriteAllBytes(path, changed);
                    MethodInfo verify = typeof(DdsProfileFiles).GetMethod("Verify", BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.DeclaredOnly,
                        null, new[] { typeof(string), typeof(byte[]), typeof(int) }, null);
                    Check(verify != null && verify.ReturnType == typeof(void), "actual file-reader fixture seam changed");
                    bool refused = false;
                    // Fixture-only invocation of our file checker, never a game/Hook/selected DDS target.
                    try { verify.Invoke(null, new object[] { path, expected, DdsProfileFiles.MaxLogBytes }); }
                    catch (TargetInvocationException failure) { refused = failure.InnerException is IOException; }
                    Check(refused, "same-length log tamper escaped actual byte comparison");
                }
                finally { output.Abort(); }
            });
            Case("files_physical_row_log_and_status_caps_exact_plus_one", () =>
            {
                string rowsDir = FileCaseDirectory(root, "row-cap"); var rows = new DdsProfileFiles(rowsDir);
                try
                {
                    int limit = DdsFactoryPhaseState.RecordLineLimit + DdsFactoryPhaseState.TerminalLineLimit;
                    Check(limit == 644, "physical row cap changed");
                    for (int i = 0; i < limit; i++) rows.WriteLine("r");
                    InvalidFileOperation(() => rows.WriteLine("r")); rows.Complete(limit);
                    Check(new FileInfo(Path.Combine(rowsDir, "dds-phase.log")).Length == 2 * limit, "extra row persisted");
                }
                finally { rows.Abort(); }
                string bytesDir = FileCaseDirectory(root, "byte-cap"); var bytes = new DdsProfileFiles(bytesDir);
                try
                {
                    Check(DdsProfileFiles.MaxLogBytes == 1024 * 1024, "physical log byte cap changed");
                    bytes.WriteLine(new string('x', DdsProfileFiles.MaxLogBytes - 1));
                    InvalidFileOperation(() => bytes.WriteLine("")); bytes.Complete(1); // One additional UTF-8 newline byte.
                    Check(new FileInfo(Path.Combine(bytesDir, "dds-phase.log")).Length == DdsProfileFiles.MaxLogBytes, "log exact byte cap differs");
                }
                finally { bytes.Abort(); }
                string statusDir = FileCaseDirectory(root, "status-cap"); var statusOutput = new DdsProfileFiles(statusDir);
                try
                {
                    Check(DdsProfileFiles.MaxStatusBytes == 4096, "physical status byte cap changed");
                    const string prefix = "{\"p\":\"", suffix = "\"}";
                    string exact = prefix + new string('x', DdsProfileFiles.MaxStatusBytes - prefix.Length - suffix.Length) + suffix;
                    Check(FileUtf8.GetByteCount(exact) == 4096, "fixture status byte arithmetic");
                    statusOutput.Complete(0); statusOutput.WriteStatus(exact);
                    InvalidFileOperation(() => statusOutput.WriteStatus(exact + " "));
                    Check(SameBytes(File.ReadAllBytes(Path.Combine(statusDir, "dds-profile-status.json")), FileUtf8.GetBytes(exact)), "status cap failure changed existing bytes");
                }
                finally { statusOutput.Abort(); }
            });
        }

        private static string FileCaseDirectory(string root, string label)
        { string path = Path.Combine(root, label); Check(!Directory.Exists(path) && !File.Exists(path), "file case replay"); Directory.CreateDirectory(path); return path; }
        private static bool SameBytes(byte[] a, byte[] b)
        { if (a.Length != b.Length) return false; for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false; return true; }
        private static void InvalidFileOperation(Action action)
        { bool refused = false; try { action(); } catch (InvalidOperationException) { refused = true; } Check(refused, "physical file bound did not refuse with its guard"); }
    }
}
