"""Cache-only adapter: exact frozen all-tile snapshot, materials, lights and batch."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT / 'art/cataphract/production/full_variants_20261028'
sys.path.insert(0, str(FROZEN))
import tiled_capture as frozen
from image_reuse import Images

assert Path(frozen.__file__).resolve() == FROZEN / 'tiled_capture.py'
assert Path(sys.modules['capture'].__file__).resolve() == FROZEN / 'capture.py'
spec = importlib.util.spec_from_file_location('cat_cache_only_image_policy', HERE / 'policy.py')
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)


class LowMemoryCapture(frozen.TiledCapture):
    """Evict only clean packed-image caches around original constructor/guards."""

    def __init__(self, *args, **kwargs):
        self._image_reports = []
        with policy.ScopedImageBuffers(frozen.n, Images) as images:
            super().__init__(*args, **kwargs)
        self._image_reports.append(dict(stage='construction', **images.report()))

    def verify(self):
        with policy.ScopedImageBuffers(frozen.n, Images) as images:
            result = super().verify()
        self._image_reports.append(dict(stage='source-close', **images.report()))
        result['cache_only_candidate'] = self.diagnostics()
        return result

    def diagnostics(self):
        return dict(implementation='frozen-all-tiles-clean-cache-v1', image_scopes=self._image_reports,
                    tile_cases=len(self.tiles), tile_geometry=len(self.tile_geometry), tile_materials=len(self.tile_mats),
                    frozen_snapshot_and_batch=True, render_math_changed=False, source_assets_changed=False,
                    native_qualification_is_separate=True)
