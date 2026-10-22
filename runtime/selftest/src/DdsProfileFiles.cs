using System;
using System.IO;
using System.Text;

namespace ByzantineSelfTest
{
    // One finite checked sidecar; never called from an original upload/leaf body.
    internal sealed class DdsProfileFiles : IDdsProfileOutput
    {
        internal const int MaxLogBytes = 1024 * 1024, MaxStatusBytes = 4096;
        private readonly string logPath, statusPath;
        private readonly MemoryStream expected = new MemoryStream();
        private FileStream file;
        private int lines;
        private bool completed, aborted;
        private static readonly Encoding Utf8 = new UTF8Encoding(false, true);

        internal DdsProfileFiles(string runDir)
        {
            logPath = Path.Combine(runDir, "dds-phase.log");
            statusPath = Path.Combine(runDir, "dds-profile-status.json");
            file = new FileStream(logPath, FileMode.CreateNew, FileAccess.Write, FileShare.Read);
        }
        public void WriteLine(string line)
        {
            if (completed || aborted || file == null || line == null || line.IndexOfAny(new[] { '\r', '\n' }) >= 0 ||
                lines >= DdsFactoryPhaseState.RecordLineLimit + DdsFactoryPhaseState.TerminalLineLimit)
                throw new InvalidOperationException("DDS sidecar line bound/state.");
            byte[] bytes = Utf8.GetBytes(line + "\n");
            if (expected.Length + bytes.Length > MaxLogBytes) throw new InvalidOperationException("DDS sidecar byte bound.");
            file.Write(bytes, 0, bytes.Length); expected.Write(bytes, 0, bytes.Length); lines++;
        }
        public void Complete(int expectedLines)
        {
            if (completed || aborted || file == null || expectedLines != lines)
                throw new InvalidOperationException("DDS sidecar terminal line count.");
            file.Flush(true); file.Dispose(); file = null;
            Verify(logPath, expected.ToArray(), MaxLogBytes);
            completed = true; expected.Dispose();
        }
        public void WriteStatus(string status)
        {
            byte[] bytes = Utf8.GetBytes(status);
            if (bytes.Length > MaxStatusBytes) throw new InvalidOperationException("DDS status bound.");
            using (var statusFile = new FileStream(statusPath, FileMode.CreateNew, FileAccess.Write, FileShare.Read))
            { statusFile.Write(bytes, 0, bytes.Length); statusFile.Flush(true); }
            Verify(statusPath, bytes, MaxStatusBytes);
        }
        public void Abort()
        {
            if (aborted || completed) return;
            aborted = true;
            try { file?.Dispose(); } finally { file = null; expected.Dispose(); }
        }
        private static void Verify(string path, byte[] bytes, int limit)
        {
            using (var input = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            {
                if (input.Length != bytes.Length || input.Length > limit) throw new IOException("DDS sidecar length readback.");
                var actual = new byte[bytes.Length]; int read = 0;
                while (read < actual.Length)
                { int n = input.Read(actual, read, actual.Length - read); if (n == 0) throw new EndOfStreamException(); read += n; }
                for (int i = 0; i < actual.Length; i++) if (actual[i] != bytes[i]) throw new IOException("DDS sidecar byte readback.");
            }
        }
    }
}
