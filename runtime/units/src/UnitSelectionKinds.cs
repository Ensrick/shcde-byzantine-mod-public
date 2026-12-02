using System;
using System.Collections.Generic;

namespace ByzantineUnits
{
    /// <summary>
    /// A Byzantine kind with its own group on the troop selection bar: one UnitCatalog variant (each
    /// Varangian loadout separately), or a unit ByzantinePreview identifies (Hoplite, Border Rider).
    /// </summary>
    public sealed class SelectionKind
    {
        internal SelectionKind(int index, string key, string loadout, int carrier, string plural, string artKey, bool external)
        {
            Index = index; Key = key; Loadout = loadout; Carrier = carrier; Plural = plural; ArtKey = artKey; External = external;
        }

        /// <summary>Position in the shared selection catalog; the order of kinds sharing a carrier.</summary>
        public int Index { get; }
        public string Key { get; }
        public string Loadout { get; }
        /// <summary>The carrier's native chimp type (Enums.eChimps).</summary>
        public int Carrier { get; }
        /// <summary>The word that replaces the carrier's in the native "Select / Deselect ..." tooltip.</summary>
        public string Plural { get; }
        /// <summary>assets\menu_&lt;ArtKey&gt;.png, the approved editor menu icon.</summary>
        public string ArtKey { get; }
        /// <summary>Identified by ByzantinePreview (reflection), not by this plugin's UnitPlacement.</summary>
        public bool External { get; }
        public string DisplayName => Loadout == null ? Key : Key + ":" + Loadout;
    }

    internal static class UnitSelectionKinds
    {
        internal const string HopliteKey = "byzantine:hoplite", BorderRiderKey = "byzantine:border_rider";

        /// <summary>Every kind: the catalog's variants in catalog order, then ByzantinePreview's two.</summary>
        internal static readonly SelectionKind[] Kinds = BuildKinds();

        private static SelectionKind[] BuildKinds()
        {
            var kinds = new List<SelectionKind>();
            foreach (UnitVariant variant in UnitCatalog.Variants)
            {
                string plural, art;
                switch (variant.Key + "/" + variant.Loadout)
                {
                    case "byzantine:vanguard/": plural = "Vanguards"; art = "vanguard"; break;
                    case "byzantine:sentinel/": plural = "Sentinels"; art = "sentinel"; break;
                    case "byzantine:fire_siphoner/": plural = "Fire Siphoners"; art = "fire_siphoner"; break;
                    case "byzantine:cataphract/": plural = "Cataphracts"; art = "cataphract"; break;
                    case "byzantine:icon_bearer/": plural = "Icon Bearers"; art = "icon_bearer"; break;
                    case "byzantine:varangian/" + UnitCatalog.DanishAxe: plural = "Varangians (Danish axe)"; art = "varangian_danish_axe"; break;
                    case "byzantine:varangian/" + UnitCatalog.SwordShield: plural = "Varangians (sword and shield)"; art = "varangian_sword_shield"; break;
                    case "byzantine:varangian/" + UnitCatalog.OneHandAxe: plural = "Varangians (one-hand axe)"; art = "varangian_one_hand_axe"; break;
                    default: throw new InvalidOperationException("No selection-bar kind for " + variant.DisplayName);
                }
                kinds.Add(new SelectionKind(kinds.Count, variant.Key, variant.Loadout, variant.Chimp, plural, art, false));
            }
            // ByzantinePreview HoplitePlacement / BorderRiderPlacement.ReadIdentity: CHIMP_TYPE_PIKEMAN / CHIMP_TYPE_ARAB_HORSEMAN.
            kinds.Add(new SelectionKind(kinds.Count, HopliteKey, null, 25, "Hoplites", "hoplite", true));
            kinds.Add(new SelectionKind(kinds.Count, BorderRiderKey, null, 74, "Border Riders", "border_rider", true));
            return kinds.ToArray();
        }
    }
}
