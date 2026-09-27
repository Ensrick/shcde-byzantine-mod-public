using System;
using System.Threading;
using UnityEngine;

namespace ByzantineUnits
{
    /// <summary>
    /// The only cross-plugin speech contract. ByzantinePreview's HopliteAudioRuntime is the single owner
    /// of the native speech detours (a second detour would fail its prologue guard). For a speech line
    /// that is not an exact Hoplite's, it asks here whether the queued native file belongs to a
    /// registered family (a native file prefix such as Sword_). The family's resolver sees the speaking
    /// unit and the native file and names a recording from its own pack, or null to keep the native clip;
    /// the owner then plays that recording through the game's MyAudioManager speech channel.
    /// Registration is safe to retry; lookups may come from the engine thread and clip loads from the
    /// Unity thread. ByzantinePreview binds to these public members by reflection.
    /// </summary>
    public static class ByzantineVoiceApi
    {
        /// <summary>
        /// Longest token <see cref="Resolve"/> returns. The owner queues "byzvoice:" plus the token, which
        /// must stay inside the 64-byte buffer the native speech generator fills.
        /// </summary>
        public const int MaxTokenLength = 48;
        private const int MaxPrefixLength = 16;
        private const char Separator = '|';

        private sealed class Family
        {
            internal readonly string Prefix, Owner;
            internal readonly Func<int, string, string> Resolve;
            internal readonly Func<string, AudioClip> Load;

            internal Family(string prefix, string owner, Func<int, string, string> resolve, Func<string, AudioClip> load)
            {
                Prefix = prefix;
                Owner = owner;
                Resolve = resolve;
                Load = load;
            }
        }

        private static readonly object gate = new object();
        private static Family[] families = new Family[0];

        /// <summary>
        /// Register a native voice family. A later call with the same prefix and owner replaces the
        /// callbacks; another owner cannot take it, and no two families may overlap (one prefix starting
        /// with the other), so a native file belongs to at most one family. Known family: Sword_
        /// (ByzantineUnits, the Varangian). The resolver receives the unit id and the queued native file
        /// as the game spelled it (for example fx\speech\sword_s1.wav).
        /// </summary>
        public static bool RegisterFamily(string nativePrefix, string owner,
            Func<int, string, string> resolve, Func<string, AudioClip> loadClip)
        {
            if (!IsName(nativePrefix, MaxPrefixLength, allowDot: false) || string.IsNullOrWhiteSpace(owner) ||
                resolve == null || loadClip == null) return false;
            lock (gate)
            {
                Family[] current = families;
                int at = -1;
                for (int i = 0; i < current.Length; i++)
                {
                    bool same = string.Equals(current[i].Prefix, nativePrefix, StringComparison.OrdinalIgnoreCase);
                    if (same && !string.Equals(current[i].Owner, owner, StringComparison.Ordinal)) return false;
                    if (!same && (current[i].Prefix.StartsWith(nativePrefix, StringComparison.OrdinalIgnoreCase) ||
                                  nativePrefix.StartsWith(current[i].Prefix, StringComparison.OrdinalIgnoreCase))) return false;
                    if (same) at = i;
                }
                var next = new Family[at < 0 ? current.Length + 1 : current.Length];
                Array.Copy(current, next, current.Length);
                next[at < 0 ? current.Length : at] = new Family(nativePrefix, owner, resolve, loadClip);
                Volatile.Write(ref families, next);
                return true;
            }
        }

        /// <summary>True when a registered family could answer for this native file.</summary>
        public static bool Handles(string nativeFile) => Find(Basename(nativeFile)) != null;

        /// <summary>
        /// The replacement token for the speaking unit's native file, or null to keep the native clip.
        /// Pass it to <see cref="LoadClip"/> unchanged. Resolver exceptions reach the caller.
        /// </summary>
        public static string Resolve(int unitId, string nativeFile)
        {
            Family family = Find(Basename(nativeFile));
            if (family == null || unitId <= 0) return null;
            string clip = family.Resolve(unitId, nativeFile);
            if (!IsName(clip, MaxTokenLength - family.Prefix.Length - 1, allowDot: true)) return null;
            return family.Prefix + Separator + clip;
        }

        /// <summary>The recording a <see cref="Resolve"/> token names, from its family's pack; null otherwise.</summary>
        public static AudioClip LoadClip(string token)
        {
            int split = token == null || token.Length > MaxTokenLength ? -1 : token.IndexOf(Separator);
            if (split <= 0) return null;
            string prefix = token.Substring(0, split), clip = token.Substring(split + 1);
            if (!IsName(clip, MaxTokenLength, allowDot: true)) return null;
            foreach (Family family in Volatile.Read(ref families))
                if (string.Equals(family.Prefix, prefix, StringComparison.Ordinal)) return family.Load(clip);
            return null;
        }

        private static Family Find(string basename)
        {
            if (string.IsNullOrEmpty(basename)) return null;
            foreach (Family family in Volatile.Read(ref families))
                if (basename.StartsWith(family.Prefix, StringComparison.OrdinalIgnoreCase)) return family;
            return null;
        }

        private static string Basename(string path)
        {
            if (path == null) return null;
            return path.Substring(Math.Max(path.LastIndexOf('\\'), path.LastIndexOf('/')) + 1);
        }

        /// <summary>ASCII letters, digits and underscores (and dots in a clip name), 1 to max characters.</summary>
        private static bool IsName(string text, int max, bool allowDot)
        {
            if (string.IsNullOrEmpty(text) || text.Length > max) return false;
            foreach (char c in text)
                if (!(c >= 'a' && c <= 'z') && !(c >= 'A' && c <= 'Z') && !(c >= '0' && c <= '9') && c != '_' &&
                    !(allowDot && c == '.')) return false;
            return true;
        }
    }
}
