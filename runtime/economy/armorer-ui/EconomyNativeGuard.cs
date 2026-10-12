using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

namespace ByzantineArmorerUI
{
    /// <summary>
    /// Build checks for the plugin's own native calls and hooks (FireDamageHook, VanguardPitchScoop):
    /// the loaded CrusaderDE.dll file must be the build their addresses were read from, and the
    /// bytes they rely on must hash as in it. Each failure throws, so its caller stays off.
    /// </summary>
    internal static class EconomyNativeGuard
    {
        /// <summary>CrusaderDE.dll, the build every RVA in this plugin was read from.</summary>
        internal const string CrusaderDllSha256 = "FBCB93195FC7EFCA9BDAC5204852EFDD76F9818F59A6711750D77C9CEF2831E2";

        private static readonly object gate = new object();
        private static string loadedHash;

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        private static extern uint GetModuleFileNameW(IntPtr module, StringBuilder path, uint size);

        /// <summary>The loaded DLL file's SHA-256 must be <see cref="CrusaderDllSha256"/>; hashed once a process.</summary>
        internal static void RequirePinnedDll(IntPtr imageBase)
        {
            if (imageBase == IntPtr.Zero) throw new InvalidOperationException("CrusaderDE.dll is unavailable.");
            string hash;
            lock (gate)
            {
                if (loadedHash == null) loadedHash = FileSha256(ModulePath(imageBase));
                hash = loadedHash;
            }
            if (!string.Equals(hash, CrusaderDllSha256, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException($"CrusaderDE.dll is another build (SHA-256 {hash.Substring(0, 12)}..., " +
                    $"the plugin's addresses are for {CrusaderDllSha256.Substring(0, 12)}...).");
        }

        /// <summary>The load-time image's bytes at rva must hash as expected (lower-case hex).</summary>
        internal static void RequireImageBytes(ReadOnlySpan<byte> image, int rva, int length, string sha256, string what)
        {
            if (image.Length < rva + length) throw new InvalidOperationException("Incomplete CrusaderDE.dll image.");
            string hash;
            using (var sha = SHA256.Create())
                hash = BitConverter.ToString(sha.ComputeHash(image.Slice(rva, length).ToArray())).Replace("-", "").ToLowerInvariant();
            if (hash != sha256)
                throw new InvalidOperationException($"Unknown CrusaderDE.dll code at 0x{rva:X} ({what}).");
        }

        private static string ModulePath(IntPtr module)
        {
            var path = new StringBuilder(1024);
            uint length = GetModuleFileNameW(module, path, (uint)path.Capacity);
            if (length == 0 || length >= path.Capacity) throw new InvalidOperationException("The CrusaderDE.dll path is unavailable.");
            return path.ToString();
        }

        private static string FileSha256(string path)
        {
            using (var sha = SHA256.Create())
            using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "");
        }
    }
}
