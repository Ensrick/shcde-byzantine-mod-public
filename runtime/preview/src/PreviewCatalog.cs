namespace ByzantinePreview
{
    /// <summary>A stock sprite file the preview can draw over: its name, GM enum entry and highest slot.</summary>
    public sealed class CarrierFile
    {
        public CarrierFile(string name, string gmName, int gm, int maxSlot)
        {
            Name = name; GmName = gmName; Gm = gm; MaxSlot = maxSlot;
        }

        /// <summary>The game's sprite name prefix, also the asset folder name (units/Unit/name).</summary>
        public string Name { get; }
        /// <summary>The Script Extender's name for the file's GM enum entry.</summary>
        public string GmName { get; }
        /// <summary>The GM number; SetBodySprite receives it as "file".</summary>
        public int Gm { get; }
        /// <summary>Highest slot registered for the file (spriteLoader.addGMFile).</summary>
        public int MaxSlot { get; }
    }

    /// <summary>One Byzantine unit and the stock unit whose sprites it replaces in the preview.</summary>
    public sealed class PreviewUnit
    {
        public PreviewUnit(string name, string carrier, string editorMapper, int editorMapperValue, params CarrierFile[] files)
        {
            Name = name; Carrier = carrier; EditorMapper = editorMapper; EditorMapperValue = editorMapperValue; Files = files;
        }

        public string Name { get; }
        public string Carrier { get; }
        /// <summary>The Map Editor's placement tool for the carrier (Enums.eMappers name), or null for none.</summary>
        public string EditorMapper { get; }
        /// <summary>That mapper's number, re-checked against the game at startup and by the offline checks.</summary>
        public int EditorMapperValue { get; }
        public CarrierFile[] Files { get; }
    }

    /// <summary>
    /// Every unit the preview knows. A unit shows in game only when its switch is on and its assets
    /// are installed; a unit without assets keeps the stock sprites. GM numbers and slot counts come
    /// from the game's managed code (Enums.cs, spriteLoader.cs addGMFile); the plugin re-checks each
    /// number against the installed Script Extender's GM enum at startup, and so do the offline checks.
    /// </summary>
    public static class PreviewCatalog
    {
        // Optional private B4 visual track. It is not a native GM file and must never be put
        // in Units[*].Files (that table is indexed by GM number 40 at the sprite hook).
        internal static readonly CarrierFile HopliteAlertFile =
            new CarrierFile("body_pikeman_alert", "GM_BODY_PIKEMAN", 40, HopliteAlertSequence.TotalSlots - 1);
        internal static readonly CarrierFile HopliteRestFile =
            new CarrierFile("body_pikeman_rest", "GM_BODY_PIKEMAN", 40, HopliteRestSequence.TotalSlots - 1);
        internal static readonly CarrierFile HopliteDigFile =
            new CarrierFile("body_pikeman_dig", "GM_BODY_PIKEMAN", 40, 479); // Hoplite R50: dense 480-frame dig atlas
        internal static readonly CarrierFile HopliteLadderFile =
            new CarrierFile("body_pikeman_ladder", "GM_BODY_PIKEMAN", 40, HopliteLadderSequence.TotalSlots - 1);

        // Editor mappers from Assembly-CSharp Enums.eMappers (EditorDirector.placeBuildingInteraction
        // sends every MAPPER_PEOPLE_* troop to placeEditorTroop, as the stock Units tab tiles do).
        public static readonly PreviewUnit[] Units =
        {
            new PreviewUnit("Hoplite", "Pikeman", "MAPPER_PEOPLE_PIKEMEN", 272,
                new CarrierFile("body_pikeman", "GM_BODY_PIKEMAN", 40, 1177)),
            new PreviewUnit("Vanguard", "Bedouin Skirmisher", "MAPPER_PEOPLE_BEDOUIN_SKIRMISHER", 404,
                new CarrierFile("body_skirmisher", "GM_BODY_BEDOUIN_SKIRMISHER", 212, 2427),
                new CarrierFile("body_javelin", "GM_BODY_JAVELIN", 220, 143)),
            new PreviewUnit("Sentinel", "Archer", "MAPPER_PEOPLE_ARCHERS", 270,
                new CarrierFile("body_archer", "GM_BODY_ARCHER", 18, 1751)),
            new PreviewUnit("Varangian", "Swordsman", "MAPPER_PEOPLE_SWORDSMEN", 275,
                new CarrierFile("body_swordsman", "GM_BODY_SWORDSMAN", 42, 1087)),
            new PreviewUnit("FireSiphoner", "Fire Thrower (Arabian grenadier)", "MAPPER_PEOPLE_ARAB_GRENADIER", 356,
                new CarrierFile("body_arab_grenadier", "GM_BODY_ARAB_GRENADIER", 196, 1255)),
            new PreviewUnit("IconBearer", "Bedouin healer", "MAPPER_PEOPLE_BEDOUIN_HEALER", 401,
                new CarrierFile("body_bedouin_healer", "GM_BODY_BEDOUIN_HEALER", 209, 1599)),
            new PreviewUnit("BorderRider", "Horse Archer", "MAPPER_PEOPLE_ARAB_HORSEMAN", 354,
                new CarrierFile("body_horse_archer", "GM_BODY_ARAB_HORSE", 199, 1455),
                new CarrierFile("body_horse_archer_top", "GM_BODY_ARAB_HORSEMAN", 194, 1455)),
            new PreviewUnit("Cataphract", "Knight", "MAPPER_PEOPLE_KNIGHTS", 276,
                new CarrierFile("body_knight", "GM_BODY_KNIGHT", 44, 1823)),
            new PreviewUnit("Lord", "Lord (the default body_lord appearance)", null, 0,
                new CarrierFile("body_lord", "GM_BODY_LORD", 100, 1679)),
        };
    }
}
