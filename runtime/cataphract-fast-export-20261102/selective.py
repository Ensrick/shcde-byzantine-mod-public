"""Finite native-reference contexts for profiling and material-transfer pilots.

Source preparation and all original material/pose/render mathematics are reused.
Unselected catalog entries are explicit empty placeholders: they do not select
materials or import shield geometry. The catalog is pruned before snapshots. This is a subset pilot,
not a complete bank or a qualification of omitted appearances.
"""
from pathlib import Path
import importlib.util

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('cat_fast_staged_snapshot', HERE / 'snapshot.py')
staged = importlib.util.module_from_spec(spec)
spec.loader.exec_module(staged)


class SelectiveCapture(staged.LowMemoryCapture):
    def __init__(self, item, scratch, *, selected, prepared=None):
        self.selected_keys = tuple(dict.fromkeys(selected))
        if not self.selected_keys or len(self.selected_keys) > 10:
            raise ValueError('Pilot must explicitly select one to ten native contexts')
        options = dict(mask_mode='native')
        if prepared is not None:
            if (not isinstance(prepared, dict) or set(prepared) != {'refs', 'donors'}
                    or any(not isinstance(value, dict) or not value for value in prepared.values())):
                raise ValueError('Prepared native references and donors must be explicit nonempty dictionaries')
            options.update(prepared)
        super().__init__(item, scratch, **options)
        absent = set(self.selected_keys) - self.cases.keys()
        if absent:
            raise ValueError('Unknown native contexts: ' + ', '.join(sorted(absent)))
        self.cases = {key: self.cases[key] for key in self.selected_keys}
        expected = {name for case in self.cases.values() for name in case['objects']}
        if set(self.sources) != expected:
            raise RuntimeError('Subset source union differs from selected full actors')
        self._hide_all_renderables()

    def _hide_all_renderables(self):
        # Session selection visits every donor; the last unselected donor may
        # remain visible but is intentionally absent from our source union.
        for ob in self.s.objects:
            if ob.type in ('MESH', 'CURVE'):
                ob.hide_render = True

    def snapshot(self, frame):
        super().snapshot(frame)
        # A source callback can reveal a donor. Only the later native activate/
        # batch method may make selected posed clones/tiles renderable.
        self._hide_all_renderables()

    def assert_render_isolation(self):
        allowed = {ob.as_pointer() for ob in self.clones.values()}
        allowed.update(ob.as_pointer() for group in self.tiles.values() for ob in group.values())
        unexpected = [ob.name for ob in self.s.objects if ob.type in ('MESH', 'CURVE')
                      and not ob.hide_render and ob.as_pointer() not in allowed]
        if unexpected:
            raise RuntimeError('Unsnapshotted source geometry is renderable: ' + ', '.join(unexpected))

    def add(self, key, *args, **kwargs):
        if key not in self.selected_keys:
            # The frozen constructor checks its catalog cardinality before it
            # builds the source union. Do not spend time selecting/importing
            # contexts this explicitly partial pilot will never render.
            self.cases[key] = dict(role='omitted', objects=set(), slots={},
                                   groups={}, advance=None)
            return None
        return super().add(key, *args, **kwargs)

    def diagnostics(self):
        value = super().diagnostics()
        value.update(frozen_snapshot_and_batch=False, frozen_batch=True,
                     snapshot_policy='stage-all-evaluations-before-linking-v1',
                     source_preparation_policy='selected-native-contexts-only',
                     selected_contexts=list(self.selected_keys), complete_bank=False)
        return value
