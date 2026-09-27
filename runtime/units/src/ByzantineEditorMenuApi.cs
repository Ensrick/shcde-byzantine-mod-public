using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// The only cross-plugin editor-menu contract. ByzantinePreview registers its exact Hoplite
    /// and Border Rider placement actions here; ByzantineUnits never invokes a stock placement
    /// action for an external tile. Registration is safe to retry while either plugin starts.
    /// Register on the Unity thread; callbacks are called from the HUD's Unity update/click.
    /// </summary>
    public static class ByzantineEditorMenuApi
    {
        internal sealed class ExternalAction
        {
            internal readonly string Owner;
            internal readonly Func<bool> Ready;
            internal readonly Func<bool> TryArm;
            internal readonly string IconPath;

            internal ExternalAction(string owner, Func<bool> ready, Func<bool> tryArm, string iconPath)
            {
                Owner = owner;
                Ready = ready;
                TryArm = tryArm;
                IconPath = iconPath;
            }
        }

        private static readonly object gate = new object();
        private static readonly Dictionary<string, ExternalAction> external =
            new Dictionary<string, ExternalAction>(StringComparer.Ordinal);
        private static readonly Dictionary<string, ExternalAction> auxiliary =
            new Dictionary<string, ExternalAction>(StringComparer.Ordinal);
        private static bool active, available;

        /// <summary>True only after the ByzantineUnits menu has attached successfully to a HUD.</summary>
        public static bool IsAvailable { get { lock (gate) return available; } }

        /// <summary>True only while the Byzantine editor tab owns the Bedouin-sized troop strip.</summary>
        public static bool IsActive { get { lock (gate) return active; } }

        /// <summary>
        /// Register a unit tile. A later call with the same key and owner replaces callbacks and
        /// icon path; another owner cannot take that key. Known keys: byzantine:hoplite and
        /// byzantine:border_rider. A missing or false ready callback leaves the tile disabled.
        /// </summary>
        public static bool RegisterExternal(string key, string owner, Func<bool> ready,
            Func<bool> tryArm, string iconPath)
        {
            return Register(external, key, owner, ready, tryArm, iconPath);
        }

        /// <summary>Register a small non-placement control, presently byzantine:hoplite:cheer.</summary>
        public static bool RegisterAuxiliary(string key, string owner, Func<bool> ready,
            Func<bool> tryRun, string iconPath)
        {
            return Register(auxiliary, key, owner, ready, tryRun, iconPath);
        }

        private static bool Register(Dictionary<string, ExternalAction> table, string key, string owner,
            Func<bool> ready, Func<bool> action, string iconPath)
        {
            if (string.IsNullOrWhiteSpace(key) || string.IsNullOrWhiteSpace(owner) ||
                ready == null || action == null) return false;
            lock (gate)
            {
                if (table.TryGetValue(key, out ExternalAction previous) &&
                    !string.Equals(previous.Owner, owner, StringComparison.Ordinal)) return false;
                table[key] = new ExternalAction(owner, ready, action, iconPath);
                return true;
            }
        }

        internal static ExternalAction GetExternal(string key)
        {
            lock (gate) return external.TryGetValue(key, out ExternalAction entry) ? entry : null;
        }

        internal static ExternalAction GetAuxiliary(string key)
        {
            lock (gate) return auxiliary.TryGetValue(key, out ExternalAction entry) ? entry : null;
        }

        internal static void SetActive(bool value) { lock (gate) active = value && available; }

        internal static void SetAvailable(bool value)
        {
            lock (gate)
            {
                available = value;
                if (!value) active = false;
            }
        }
    }
}
