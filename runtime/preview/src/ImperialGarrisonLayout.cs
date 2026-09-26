using System;
using System.Collections.Generic;

namespace ByzantinePreview
{
    /// <summary>Presentation data only. Prices and payment belong to the future recruitment route.</summary>
    public sealed class ImperialGarrisonSlot
    {
        internal ImperialGarrisonSlot(string key, string name, params string[] requirements)
        {
            Key = key;
            Name = name;
            Requirements = Array.AsReadOnly(requirements);
        }

        public string Key { get; }
        public string Name { get; }
        public IReadOnlyList<string> Requirements { get; }
    }

    /// <summary>Eight accepted art bays, Bedouin hitbox spacing, and the Barracks host, in logical pixels.</summary>
    public static class ImperialGarrisonLayout
    {
        public const int SlotCount = 8;
        public const int NativeRecruitCount = 7, NativeEquipmentCount = 9;
        public const int PanelWidth = 800, PanelHeight = 195;
        public const int StripWidth = 562, StripHeight = 195;
        public const int SourceWidth = 1124, SourceHeight = 390;
        public const int HitboxFirstX = 5, HitboxPitch = 69, HitboxTop = 28;
        public const int HitboxWidth = 72, HitboxHeight = 120;
        public const int ArtFirstCenterX = 35, ArtPitch = 70;
        public const int PortraitWidth = 56, PortraitHeight = 104, PortraitTop = 35;
        public const int EquipmentTop = 157, EquipmentIconWidth = 18, EquipmentIconHeight = 20;
        public const int EquipmentIconGap = 2;
        public const string ArtFileName = "imperial_garrison_recruitment_strip.png";

        // Default order is the author's official lineup in DESIGN.md. Changing the order or
        // provisional requirements changes only this table, never the accepted strip artwork.
        private static readonly IReadOnlyList<ImperialGarrisonSlot> slots = Array.AsReadOnly(new[]
        {
            new ImperialGarrisonSlot("hoplite", "Hoplite", "spear", "leather"),
            new ImperialGarrisonSlot("vanguard", "Vanguard", "gold", "sword"),
            new ImperialGarrisonSlot("sentinel", "Sentinel", "bow", "gold"),
            new ImperialGarrisonSlot("cataphract", "Cataphract", "mace", "heavy_armour", "horse"),
            new ImperialGarrisonSlot("varangian", "Varangian", "gold"),
            new ImperialGarrisonSlot("fire_siphoner", "Fire Siphoner", "gold", "pitch"),
            new ImperialGarrisonSlot("icon_bearer", "Icon Bearer", "sword"),
            new ImperialGarrisonSlot("border_rider", "Border Rider", "spear", "bow")
        });
        public static IReadOnlyList<ImperialGarrisonSlot> Slots => slots;

        // These European Barracks controls are suppressed only while an exact Imperial
        // Garrison is selected. Its right detail panel remains the native Barracks one.
        public static readonly IReadOnlyList<string> NativeRecruitCommands = Array.AsReadOnly(new[]
        {
            "CHIMP_TYPE_ARCHER", "CHIMP_TYPE_SPEARMAN", "CHIMP_TYPE_MACEMAN",
            "CHIMP_TYPE_XBOWMAN", "CHIMP_TYPE_PIKEMAN", "CHIMP_TYPE_SWORDSMAN",
            "CHIMP_TYPE_KNIGHT"
        });
        public static readonly IReadOnlyList<string> NativePortraitNames = Array.AsReadOnly(new[]
        {
            "BarracksArcher", "BarracksSpearman", "BarracksMaceman", "BarracksXBowman",
            "BarracksPikeman", "BarracksSwordsman", "BarracksKnight"
        });
        public static readonly IReadOnlyList<string> NativeRallyCommands = Array.AsReadOnly(new[]
        {
            "MAPPER_PLACE_ASSEMBLY_POINT1", "MAPPER_PLACE_ASSEMBLY_POINT3",
            "MAPPER_PLACE_ASSEMBLY_POINT4", "MAPPER_PLACE_ASSEMBLY_POINT2",
            "MAPPER_PLACE_ASSEMBLY_POINT5", "MAPPER_PLACE_ASSEMBLY_POINT6",
            "MAPPER_PLACE_ASSEMBLY_POINT7"
        });

        public static int HitboxX(int index) => HitboxFirstX + HitboxPitch * index;
        public static int ArtCenterX(int index) => ArtFirstCenterX + ArtPitch * index;
        public static int NativeEquipmentX(int index) => 16 + 60 * index;

        /// <summary>Existing game resources for physical goods only; gold stays in top cost text.</summary>
        public static string EquipmentResource(string requirement)
        {
            switch (requirement)
            {
                case "bow": return "UI-Buttons M001";
                case "spear": return "UI-Buttons M004";
                case "sword": return "UI-Buttons M007";
                case "mace": return "UI-Buttons M016";
                case "leather": return "UI-Buttons M019";
                case "heavy_armour": return "UI-Buttons M022";
                case "horse": return "UI-Buttons M025";
                case "pitch": return "UISprites I009";
                default: return null;
            }
        }

        public static bool ShouldDisplay(bool configured, bool isEditor, bool buildingHudVisible,
            int appSubMode, int selectedBuildingId, bool exactBuilding)
            => configured && !isEditor && buildingHudVisible && appSubMode == 1 &&
               selectedBuildingId > 0 && exactBuilding;
    }
}
