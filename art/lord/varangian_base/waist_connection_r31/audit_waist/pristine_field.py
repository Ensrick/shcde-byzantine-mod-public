"""Root-facing adapter for the read-only pristine angular/height guide."""
from source_belt_field import BeltSpatialGuide, CURRENT_HEADS, SOURCE_JSON_SHA

class BeltField(BeltSpatialGuide):
    def query(self, point):
        return self.sample(point)

    def receipt(self):
        return dict(source=str(self.path), source_sha256=SOURCE_JSON_SHA,
            original_source_files=self.source['source_files'],current_bind_heads=CURRENT_HEADS,
            owners=['pelvis','spine_01','spine_02'],
            interpolation='Exact periodic angle; clamp anatomical source height to local restricted-belt triangle support. Geometrically outermost torus sheet; stable original-triangle ID tie. Interpolate full source skin, then central normalization.',
            scope='Field only; below/above source belt is explicit clamped-height extension. No whole-body nearest transfer, raw geometry edits or native save. Do not claim clamped lower armor field is a human-authored lower tasset rig.',
            high_chest_boundary='Caller must fade to preserved source torso skin and skip rawZ>=1.12 exactly.',
            lower_attachment_boundary='Source-seed mounting transition is separate; historical <=.80 exact guard cannot fix observed lower-front flare. Any lower exceptions require explicit localized mapped IDs and preserved useful leg articulation.')
