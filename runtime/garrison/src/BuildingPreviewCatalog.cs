namespace StrongholdStaticPreview
{
    internal sealed class BuildingPreviewEntry
    {
        internal BuildingPreviewEntry(string key, string label, global::Enums.eMappers mapper, int scale, float pixelsPerUnit)
        {
            Key = key;
            Label = label;
            Mapper = mapper;
            Scale = scale;
            PixelsPerUnit = pixelsPerUnit;
        }

        internal string Key { get; }
        internal string Label { get; }
        internal global::Enums.eMappers Mapper { get; }
        internal int Scale { get; }
        internal float PixelsPerUnit { get; }
        internal string File => "byz_" + Key + ".png";
    }

    internal static class BuildingPreviewCatalog
    {
        internal static readonly BuildingPreviewEntry[] Entries =
        {
            new BuildingPreviewEntry("tower", "Tower", global::Enums.eMappers.MAPPER_RUINS11, 4, 64f),
            new BuildingPreviewEntry("domed_church", "Church", global::Enums.eMappers.MAPPER_RUINS19, 5, 64f),
            new BuildingPreviewEntry("mosaic_basilica", "Mosaic", global::Enums.eMappers.MAPPER_RUINS34, 13, 40f),
            new BuildingPreviewEntry("column_temple", "Temple", global::Enums.eMappers.MAPPER_RUINS16, 6, 64f),
            new BuildingPreviewEntry("ruined_church", "Ruin", global::Enums.eMappers.MAPPER_RUINS11, 4, 100f)
        };
    }
}
