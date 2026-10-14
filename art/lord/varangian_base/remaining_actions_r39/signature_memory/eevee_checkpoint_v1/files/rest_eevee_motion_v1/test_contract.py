"""Bounded source-time/engine/PNG metadata/resource negatives; no native proof."""
import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zlib
import common_eevee as c
import run_rest as r

BASE=Path('__R39_BIND_WORK_ROOT_FWD__/media/rest_body_v1_source_v1/SPEC.json')


def spec():
    value=json.loads(BASE.read_text());value.update(schema='lord_r39_eevee_motion_spec/1',samples=32,render_engine='BLENDER_EEVEE_NEXT',raytracing=False)
    return value


def chunk(kind,payload):
    return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload)&0xffffffff)


class ContractTests(unittest.TestCase):
    def test_complete_original_source_plan_and_wrong_modes(self):
        good=spec();c.validate_spec(good);self.assertEqual(len(c.unique_phases(good)),90)
        for change in [dict(samples=8),dict(render_engine='CYCLES'),dict(raytracing=True),dict(fps=60),
                       dict(frames=good['frames'][:-1]),dict(source_scene_fps=30),dict(duration_seconds=2.9)]:
            with self.subTest(change=change),self.assertRaises(RuntimeError):c.validate_spec({**good,**change})
        wrong=copy.deepcopy(good);wrong['frames'][1]['scene_frame']=244
        with self.assertRaises(RuntimeError):c.validate_spec(wrong)

    def test_actual_parser_distinct_eevee_source_metadata(self):
        good=spec()
        with tempfile.TemporaryDirectory(prefix='metadata_',dir=r.OWN) as folder:
            path=Path(folder)/'synthetic_header.png'
            def png(note,phase='240',camera='R39 front_quarter'):
                values={'File':good['scene']['path'],'Frame':phase,'Camera':camera,'Note':note}
                raw=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',480,576,8,2,0,0,0))
                raw+=b''.join(chunk(b'tEXt',(k+'\0'+v).encode()) for k,v in values.items())+chunk(b'IEND',b'')
                path.write_bytes(raw)
            png(c.engine_note(good));c.validate_png(path,good,'front_quarter',240.)
            for values in [(c.engine_note(good).replace('samples=32','samples=8'),'240','R39 front_quarter'),
                           ('CYCLES','240','R39 front_quarter'),(c.engine_note(good),'242','R39 front_quarter'),
                           (c.engine_note(good),'240','R39 right_side')]:
                png(*values)
                with self.subTest(values=values),self.assertRaises(RuntimeError):c.validate_png(path,good,'front_quarter',240.)

    def test_exit_zero_cannot_mask_live_stop_or_missing_observations(self):
        good=dict(exit_code=0,memory_samples=3,minimum_available_ram_gib_observed=2.1)
        r.clean_resource(good)
        for change in [dict(termination='reserve'),dict(termination='wall'),dict(monitor_failure='read'),
                       dict(exception_cleanup_owned_child_stopped=True),dict(memory_samples=0),
                       dict(minimum_available_ram_gib_observed=None),dict(minimum_available_ram_gib_observed=float('nan')),
                       dict(minimum_available_ram_gib_observed=1.99),dict(exit_code=7)]:
            with self.subTest(change=change),self.assertRaises(RuntimeError):r.clean_resource({**good,**change})


if __name__=='__main__':unittest.main(verbosity=2)
