using System;
using System.Collections.Generic;
using System.Security.Cryptography;

namespace ByzantineSelfTest
{
    // Pure verdicts used by the real prepare-only probe. No IO, native calls or SDK binding.
    internal static class S3PreparedIdentityPolicy
    {
        internal const int TargetWindow = 64;
        internal const int MaximumCodeBytes = 4096;
        // Rows of tools/selftest/s3_prepare_cohort.txt: 108 when pinned on 2026-10-22, 110 after the 2026-11-27 read-only
        // regeneration from the installed game (every BepInEx/plugins/**/*.dll except the temporary harness).
        internal const int ExpectedCohortFiles = 110;
        private const ulong MaximumUserAddress = 0x00007fffffffffff;

        // The recreated delegate must come from the declared native entry at the actual call
        // site. This policy compares supported public delegate semantics, not native addresses.
        internal static bool SameSingleCastDelegate(Type expectedType, Delegate cached, Delegate recreated)
        {
            try
            {
                if (expectedType == null || !expectedType.IsSubclassOf(typeof(MulticastDelegate)) ||
                    !expectedType.IsSealed || expectedType.ContainsGenericParameters || cached == null || recreated == null ||
                    cached.GetType() != expectedType || recreated.GetType() != expectedType ||
                    cached.GetInvocationList().Length != 1 || recreated.GetInvocationList().Length != 1)
                    return false;
                return cached.Equals(recreated) && cached.Method.Equals(recreated.Method) &&
                    ReferenceEquals(cached.Target, recreated.Target);
            }
            catch (Exception) { return false; }
        }

        internal static bool CohortDigestMatches(byte[] bytes, string expected)
        {
            if (bytes == null || bytes.Length == 0 || bytes.Length > 512 * 640 || expected == null || expected.Length != 64)
                return false;
            byte[] hash;
            using (var sha = SHA256.Create()) hash = sha.ComputeHash(bytes);
            const string digits = "0123456789abcdef";
            for (int i = 0; i < hash.Length; i++)
                if (expected[i * 2] != digits[hash[i] >> 4] || expected[i * 2 + 1] != digits[hash[i] & 15]) return false;
            return true;
        }

        internal static Dictionary<string, string> ParseCohort(string text, int expectedCount)
        {
            if (text == null || text.Length == 0 || text.Length > 512 * 640 || expectedCount < 1 || expectedCount > 512)
                throw new FormatException("Cohort size is outside the finite bound.");
            var result = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            string[] rows = text.Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
            if (rows.Length != expectedCount) throw new FormatException("Cohort member count differs.");
            foreach (string row in rows)
            {
                if (row.Length < 68 || row.Length > 640 || row[64] != ' ' || row[65] != ' ')
                    throw new FormatException("Cohort row is not SHA256 plus a relative DLL path.");
                string sha = row.Substring(0, 64), path = row.Substring(66).Replace('\\', '/');
                for (int i = 0; i < sha.Length; i++)
                    if (!((sha[i] >= '0' && sha[i] <= '9') || (sha[i] >= 'a' && sha[i] <= 'f')))
                        throw new FormatException("Cohort SHA256 must be lowercase hexadecimal.");
                if (!path.StartsWith("BepInEx/plugins/", StringComparison.OrdinalIgnoreCase) ||
                    !path.EndsWith(".dll", StringComparison.OrdinalIgnoreCase) || path.IndexOf(':') >= 0 ||
                    path.IndexOf('\0') >= 0 || path.IndexOf("//", StringComparison.Ordinal) >= 0)
                    throw new FormatException("Cohort path is outside plugins or is malformed.");
                foreach (string part in path.Split('/'))
                    if (part.Length == 0 || part == "." || part == "..") throw new FormatException("Cohort path traversal refused.");
                if (path.StartsWith("BepInEx/plugins/ByzantineSelfTest/", StringComparison.OrdinalIgnoreCase))
                    throw new FormatException("The temporary harness is independently pinned by the runner.");
                if (result.ContainsKey(path)) throw new FormatException("Duplicate cohort path.");
                result.Add(path, sha);
            }
            return result;
        }

        internal static bool ExecutableRange(ulong address, int length, ulong regionBase, ulong regionLength,
            uint state, uint protection, uint type)
        {
            if (address == 0 || length < 1 || length > MaximumCodeBytes || address > MaximumUserAddress - (ulong)length ||
                regionBase == 0 || regionLength == 0 || regionLength > MaximumUserAddress || regionBase > MaximumUserAddress - regionLength ||
                regionBase > address || regionBase + regionLength < address + (ulong)length || state != 0x1000 ||
                (type != 0x20000 && type != 0x1000000) || (protection & ~0xffu) != 0) return false;
            return protection == 0x10 || protection == 0x20 || protection == 0x40 || protection == 0x80;
        }

        internal static bool PointersConsistent(ulong callback, ulong hookEntry, ulong originalEntry, ulong trampoline,
            int trampolineSize, int displacedCount, int chainDepth)
            => callback != 0 && callback == hookEntry && originalEntry != 0 && originalEntry == trampoline &&
               callback != originalEntry && trampolineSize > 0 && trampolineSize <= MaximumCodeBytes &&
               displacedCount > 0 && displacedCount <= TargetWindow && chainDepth == 1 &&
               originalEntry <= MaximumUserAddress - (ulong)trampolineSize;

        internal static bool TargetWindowUnchanged(byte[] expected, byte[] before, byte[] after, int displacedCount)
        {
            if (expected == null || before == null || after == null || expected.Length != TargetWindow ||
                before.Length != TargetWindow || after.Length != TargetWindow || displacedCount < 1 || displacedCount > TargetWindow)
                return false;
            for (int i = 0; i < TargetWindow; i++)
                if (expected[i] != before[i] || before[i] != after[i]) return false;
            return true;
        }
    }
}
