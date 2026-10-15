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

        /// <summary>Position in <see cref="SelectionBarPolicy.Kinds"/>; the order of kinds sharing a carrier.</summary>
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

    /// <summary>
    /// A carrier's native selection-bar button (HUD_Troops.InitializeComponent FindName list) and the
    /// tooltip text native shows for it (MainViewModel.ButtonTroopPanelMouseEnter: section and index of
    /// Translate.lookUpText, and the unit word in the English crusader.txt that our plural replaces).
    /// </summary>
    public sealed class CarrierButton
    {
        internal CarrierButton(int chimp, string chimpName, string button, string textSection, int textIndex, string nativeWord)
        {
            Chimp = chimp; ChimpName = chimpName; Button = button; TextSection = textSection; TextIndex = textIndex; NativeWord = nativeWord;
        }

        public int Chimp { get; }
        public string ChimpName { get; }
        public string Button { get; }
        /// <summary>Enums.eTextSections member name.</summary>
        public string TextSection { get; }
        public int TextIndex { get; }
        public string NativeWord { get; }
    }

    /// <summary>One group on the bar: a native chimp type (Kind -1) or a Byzantine kind.</summary>
    public struct BarEntry
    {
        public BarEntry(int type, int kind, int count) { Type = type; Kind = kind; Count = count; }
        public int Type { get; }
        public int Kind { get; }
        public int Count { get; }
        public override string ToString() => Kind < 0 ? Type + ":" + Count : Type + "/" + Kind + ":" + Count;
    }

    /// <summary>
    /// #64. The pure parts of <see cref="SelectionBar"/>: the kind and carrier tables, the group order and
    /// paging, and what a group click hands to the native deselect export. Checked offline
    /// (checks/SelectionBarChecks.cs).
    /// </summary>
    public static class SelectionBarPolicy
    {
        /// <summary>HUD_Troops: int[89] counts, type 55 never shown, eight buttons per page (SetupSelectedTroops).</summary>
        public const int PageSize = 8, MaxTypes = 89, SkippedType = 55;

        // Enums.eChimps values (decompile Enums.cs eChimps, CHIMP_TYPE_NULL = 0) and HUD_Troops.SetSelectedTroopPosition cases.
        public const int Archer = 22, Pikeman = 25, Swordsman = 27, Knight = 28, ArabHorseman = 74,
            ArabGrenadier = 76, BedouinHealer = 79, BedouinSkirmisher = 82;

        /// <summary>
        /// Carrier-profile data. Button names: HUD_Troops constructor FindName calls. Text: the
        /// MainViewModel.ButtonTroopPanelMouseEnter case of that button name; words: crusader.txt.
        /// </summary>
        public static readonly CarrierButton[] Carriers =
        {
            new CarrierButton(Archer, "CHIMP_TYPE_ARCHER", "ArchersSelected", "TEXT_BUBBLE_HELP_TEXT", 235, "Archers"),
            new CarrierButton(Pikeman, "CHIMP_TYPE_PIKEMAN", "PikemenSelected", "TEXT_BUBBLE_HELP_TEXT", 237, "Pikemen"),
            new CarrierButton(Swordsman, "CHIMP_TYPE_SWORDSMAN", "SwordsmenSelected", "TEXT_BUBBLE_HELP_TEXT", 239, "Swordsmen"),
            new CarrierButton(Knight, "CHIMP_TYPE_KNIGHT", "KnightsSelected", "TEXT_BUBBLE_HELP_TEXT", 241, "Knights"),
            new CarrierButton(ArabHorseman, "CHIMP_TYPE_ARAB_HORSEMAN", "ArabHorseArcherSelected", "TEXT_NEW_CTEXT", 11, "Horse Archer"),
            new CarrierButton(ArabGrenadier, "CHIMP_TYPE_ARAB_GRENADIER", "ArabGrenadierSelected", "TEXT_NEW_CTEXT", 13, "Fire Thrower"),
            new CarrierButton(BedouinHealer, "CHIMP_TYPE_BEDOUIN_HEALER", "BedouinHealerSelected", "TEXT_NEW_CTEXT", 187, "Healer"),
            new CarrierButton(BedouinSkirmisher, "CHIMP_TYPE_BEDOUIN_SKIRMISHER", "BedouinSkirmisherSelected", "TEXT_NEW_CTEXT", 190, "Skirmisher"),
        };

        public const string HopliteKey = "byzantine:hoplite", BorderRiderKey = "byzantine:border_rider";

        /// <summary>Every kind: the catalog's variants in catalog order, then ByzantinePreview's two.</summary>
        public static readonly SelectionKind[] Kinds = BuildKinds();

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
            kinds.Add(new SelectionKind(kinds.Count, HopliteKey, null, Pikeman, "Hoplites", "hoplite", true));
            kinds.Add(new SelectionKind(kinds.Count, BorderRiderKey, null, ArabHorseman, "Border Riders", "border_rider", true));
            return kinds.ToArray();
        }

        /// <summary>The kind of a catalog variant (by its catalog index), or -1.</summary>
        public static int KindOf(UnitVariant variant)
        {
            if (variant == null) return -1;
            foreach (SelectionKind kind in Kinds)
                if (!kind.External && kind.Key == variant.Key && kind.Loadout == variant.Loadout) return kind.Index;
            return -1;
        }

        public static int KindOf(string key)
        {
            foreach (SelectionKind kind in Kinds) if (kind.External && kind.Key == key) return kind.Index;
            return -1;
        }

        public static CarrierButton CarrierOf(int chimp)
        {
            foreach (CarrierButton carrier in Carriers) if (carrier.Chimp == chimp) return carrier;
            return null;
        }

        public static bool IsCarrier(int chimp)
        {
            foreach (SelectionKind kind in Kinds) if (kind.Carrier == chimp) return true;
            return false;
        }

        /// <summary>
        /// The tooltip for a kind: native's phrase for its carrier with the carrier's word replaced by the
        /// kind's plural, so it reads like its neighbours; "Select / Deselect &lt;plural&gt;" when native's
        /// text (another language) does not contain the English word.
        /// </summary>
        public static string Tooltip(string nativeText, string nativeWord, string plural)
        {
            if (!string.IsNullOrEmpty(nativeText) && !string.IsNullOrEmpty(nativeWord))
            {
                int at = nativeText.LastIndexOf(nativeWord, StringComparison.Ordinal);
                if (at >= 0) return nativeText.Substring(0, at) + plural + nativeText.Substring(at + nativeWord.Length);
            }
            return "Select / Deselect " + plural;
        }

        // ------------------------------------------------------------------ layout

        /// <summary>
        /// The groups in bar order: native's type order (0..88, 55 skipped), each kind straight after its
        /// carrier type, kinds of one carrier in kind order. <paramref name="nativeCounts"/> are the native
        /// counts with every kind unit already taken out; <paramref name="kindCounts"/> is indexed by kind.
        /// </summary>
        public static List<BarEntry> Entries(int[] nativeCounts, int[] kindCounts)
        {
            if (nativeCounts == null) throw new ArgumentNullException(nameof(nativeCounts));
            if (kindCounts == null) throw new ArgumentNullException(nameof(kindCounts));
            var entries = new List<BarEntry>();
            for (int type = 0; type < MaxTypes; type++)
            {
                if (type == SkippedType) continue;
                if (type < nativeCounts.Length && nativeCounts[type] > 0) entries.Add(new BarEntry(type, -1, nativeCounts[type]));
                for (int kind = 0; kind < kindCounts.Length && kind < Kinds.Length; kind++)
                    if (Kinds[kind].Carrier == type && kindCounts[kind] > 0) entries.Add(new BarEntry(type, kind, kindCounts[kind]));
            }
            return entries;
        }

        /// <summary>
        /// Pages for this many groups, eight per page. Native starts its second page at the 9th group but its
        /// third at the 18th and fourth at the 27th, so its 17th and 26th groups are never drawn
        /// (SetupSelectedTroops); ours is a plain eight per page.
        /// </summary>
        public static int Pages(int entries) => Math.Max(1, (entries + PageSize - 1) / PageSize);

        public static int ClampPage(int page, int pages) => Math.Max(0, Math.Min(pages - 1, page));

        /// <summary>Native's page-button rule, verbatim (SetupSelectedTroops): ButtonTroopPanelPage1 and Page2.</summary>
        public static void PageButtons(int pages, int page, out bool page1Visible, out bool page2Visible)
        {
            if (pages <= 1) { page1Visible = page2Visible = false; return; }
            if (page == 0) { page1Visible = true; page2Visible = false; }
            else if (page == pages - 1) { page1Visible = false; page2Visible = true; }
            else { page1Visible = page2Visible = true; }
        }

        // ------------------------------------------------------------------ clicks

        /// <summary>
        /// The selected IDs to hand to <c>EngineInterface.TroopSelectionChanged</c> so that exactly the kept
        /// IDs remain; empty means nothing to do. The export DESELECTS the IDs it is given (traced by the
        /// Expansion mod in the installed CrusaderDE.dll, SHA-256 FBCB9319...2831E2, unchanged since:
        /// DLL_TroopSelectionChanged RVA 0x87B20 sets a bit per given alive, owned, selected ID and queues
        /// game message 0x6C, whose handler clears the selection word of every flagged unit). So "keep only
        /// these" passes the complement.
        /// </summary>
        public static int[] IdsToDeselect(IReadOnlyList<int> selectedIds, Func<int, bool> keepAt)
        {
            if (selectedIds == null) throw new ArgumentNullException(nameof(selectedIds));
            if (keepAt == null) throw new ArgumentNullException(nameof(keepAt));
            var drop = new List<int>();
            for (int i = 0; i < selectedIds.Count; i++)
                if (!keepAt(i)) drop.Add(selectedIds[i]);
            return drop.ToArray();
        }

        /// <summary>A kind's own button: left keeps only that kind, right drops only that kind.</summary>
        public static Func<int, bool> KindClick(IReadOnlyList<int> kinds, int kind, bool left) =>
            i => (kinds[i] == kind) == left;

        /// <summary>
        /// The carrier's native button while a kind of that carrier is selected: native keeps/drops by type,
        /// which would take the kind along, so act only on the carrier's plain units. Left keeps only them,
        /// right drops only them.
        /// </summary>
        public static Func<int, bool> CarrierClick(IReadOnlyList<int> types, IReadOnlyList<int> kinds, int carrier, bool left) =>
            i => (types[i] == carrier && kinds[i] < 0) == left;

        /// <summary>Whether a carrier button click must go by ID: a kind of that carrier is selected and split.</summary>
        public static bool CarrierClickByIds(IReadOnlyList<int> types, IReadOnlyList<int> kinds, int carrier)
        {
            for (int i = 0; i < types.Count; i++) if (types[i] == carrier && kinds[i] >= 0) return true;
            return false;
        }
    }
}
