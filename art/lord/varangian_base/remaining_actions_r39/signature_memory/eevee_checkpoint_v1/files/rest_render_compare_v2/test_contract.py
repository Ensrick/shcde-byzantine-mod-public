"""Bounded synthetic output/resource fixtures; no Blender or pixel quality proof."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
import run_compare as r


class ContractTests(unittest.TestCase):
    def test_resource_exit_zero_cannot_mask_stops(self):
        good = dict(exit_code=0, memory_samples=3, minimum_available_ram_gib_observed=2.1)
        r.clean_resource(good)
        for change in [dict(termination='wall'), dict(termination='reserve'), dict(monitor_failure='read'),
                       dict(exception_cleanup_owned_child_stopped=True), dict(memory_samples=0),
                       dict(minimum_available_ram_gib_observed=1.99), dict(minimum_available_ram_gib_observed=None),
                       dict(minimum_available_ram_gib_observed=float('nan')), dict(exit_code=1)]:
            with self.subTest(change=change), self.assertRaises((AssertionError, TypeError)):
                r.clean_resource({**good, **change})

    def test_complete_four_image_identity_and_missing_receipts(self):
        with tempfile.TemporaryDirectory(prefix='contract_', dir=r.OWN) as folder:
            out = Path(folder); freeze = dict(source=str(out/'source.blend'), source_sha256='source', phases=[240, 330],
                    view='front_quarter', limits=['synthetic only'], engines=[dict(id='cycles_cuda8_optix', engine='CYCLES', samples=8),
                    dict(id='eevee_next32_no_raytracing_review_only', engine='BLENDER_EEVEE_NEXT', samples=32)])
            entry = dict(source_sha256='source', freeze_sha256='freeze', resource_grant='test')
            observations = {str(phase): dict(actual_geometry_and_rigs_sha256='actor'+str(phase)) for phase in freeze['phases']}
            intent = {**entry, 'phases': freeze['phases'], 'view': freeze['view'], 'dimensions': [480, 576], 'source_fps': 60,
                      'observations': observations, 'framing': {key: {} for key in observations}, 'source_guards': {key: {} for key in observations}}
            r.write(out/'NATIVE_ENTRY.json', entry); r.write(out/'INTENT.json', intent); r.write(out/'CONTEXT.json', {'synthetic': True})
            rows = []; metadata_by_path = {}
            for engine in freeze['engines']:
                (out/engine['id']).mkdir()
                for phase in freeze['phases']:
                    path = out/engine['id']/f'frame_{phase}.png'; path.write_bytes(b'synthetic-not-a-real-pixel')
                    metadata = dict(File=freeze['source'], Frame=str(phase), Camera='R39 front_quarter',
                                    Note='R39 REVIEW ONLY '+engine['id']+' samples='+str(engine['samples'])+' source=source')
                    if engine['engine'] == 'CYCLES': metadata['cycles.ViewLayer.samples'] = '8'
                    metadata_by_path[str(path)] = metadata
                    row = dict(engine=engine, phase=phase, path=str(path), sha256=r.sha(path), metadata=metadata,
                               view='front_quarter', source_elapsed_seconds=(phase-240)/60, material_guard_exact=True,
                               actor_and_rig_fingerprint='actor'+str(phase), render_and_write_seconds=1., validation_seconds=.01,
                               actual_engine_settings=dict(engine=engine['engine'], samples=engine['samples'], cycles_device='GPU', cycles_denoiser='OPTIX', raytracing=False, cycles_use_denoising=True, cycles_denoising_use_gpu=True, cycles_compute_device_type='CUDA', cycles_seed=0, cycles_animated_seed=False),
                               actual_cycles_devices=['3080 Ti'], actual_eevee_backend=dict(renderer='3080 Ti', vendor='NVIDIA', backend='OPENGL'))
                    rows.append(row); r.write(path.with_suffix('.json'), row)
            result = {**entry, 'status': r.STATUS, 'native_saves': 0, 'native_solves': 0, 'complete_motion_clip': False,
                      'export_allowed': False, 'phases': freeze['phases'], 'images': 4, 'actual_source_unchanged': True,
                      'limits': freeze['limits'], 'rows': rows,
                      'evidence_sha256': {str(path.relative_to(out)).replace('\\', '/'): r.sha(path) for path in out.rglob('*.json')}}
            r.write(out/'RESULTS.json', result)
            common = SimpleNamespace(MAX_BYTES=5_000_000, png_info=lambda path: ((480, 576), metadata_by_path[str(path)]))
            self.assertEqual(r.completed(out, freeze, 'freeze', 'test', common)['images'], 4)
            for change in [dict(source_sha256='wrong'), dict(freeze_sha256='wrong'), dict(resource_grant='wrong'),
                           dict(status='RUNNING'), dict(native_saves=1), dict(export_allowed=True), dict(rows=rows[:3]),
                           dict(phases=[240, 332]), dict(evidence_sha256={})]:
                altered = {**result, **change}; (out/'RESULTS.json').write_text(json.dumps(altered))
                with self.subTest(change=change), self.assertRaises((AssertionError, StopIteration)):
                    r.completed(out, freeze, 'freeze', 'test', common)
            (out/'RESULTS.json').write_text(json.dumps(result))
            row = copy.deepcopy(rows[-1]); row['actual_engine_settings']['raytracing'] = True
            receipt = Path(row['path']).with_suffix('.json'); original_receipt = receipt.read_bytes(); receipt.write_text(json.dumps(row))
            altered = copy.deepcopy(result); altered['rows'][-1] = row
            altered['evidence_sha256'][str(receipt.relative_to(out)).replace('\\', '/')] = r.sha(receipt)
            (out/'RESULTS.json').write_text(json.dumps(altered))
            with self.assertRaises(AssertionError): r.completed(out, freeze, 'freeze', 'test', common)
            receipt.write_bytes(original_receipt)
            for change in [dict(cycles_use_denoising=False), dict(cycles_denoising_use_gpu=False),
                           dict(cycles_compute_device_type='CPU'), dict(cycles_seed=1), dict(cycles_animated_seed=True)]:
                row = copy.deepcopy(rows[0]); row['actual_engine_settings'].update(change)
                receipt = Path(row['path']).with_suffix('.json'); original_receipt = receipt.read_bytes(); receipt.write_text(json.dumps(row))
                altered = copy.deepcopy(result); altered['rows'][0] = row
                altered['evidence_sha256'][str(receipt.relative_to(out)).replace('\\', '/')] = r.sha(receipt)
                (out/'RESULTS.json').write_text(json.dumps(altered))
                with self.subTest(settings=change), self.assertRaises(AssertionError):
                    r.completed(out, freeze, 'freeze', 'test', common)
                receipt.write_bytes(original_receipt)
            (out/'RESULTS.json').write_text(json.dumps(result))
            Path(rows[0]['path']).unlink()
            with self.assertRaises((AssertionError, FileNotFoundError)): r.completed(out, freeze, 'freeze', 'test', common)


if __name__ == '__main__':
    unittest.main(verbosity=2)
