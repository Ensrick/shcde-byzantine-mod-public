"""Pure command/preparation/lifecycle controls; no encoder or GPU execution."""
import ast
from copy import deepcopy
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import batch_pilot as subject


class Process:
    def __init__(self,*args,**kwargs):
        self.returncode=0;self.terminated=False;self.pid=123
        kwargs['stdout'].write('[Using DirectCompute 5.0 on "NVIDIA GeForce RTX 3080 Ti"]\n')
    def poll(self):return self.returncode
    def terminate(self):self.terminated=True;self.returncode=-1
    def wait(self,timeout=None):return self.returncode
    def kill(self):self.terminate()


class Controls(unittest.TestCase):
    def test_actual_production_single_command_and_candidate_share_exact_flags(self):
        path=HERE.parent/'troop-dds-20261012/conversion/pipeline.py'
        tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_encoder')
        calls=[]
        def popen(argv,**kwargs):calls.append(argv);return Process(argv,**kwargs)
        ns=dict(subprocess=NS(Popen=popen,STDOUT=subprocess.STDOUT),os=os,time=time,
            process_memory=lambda p:{},dds_info=lambda p:dict(alphaMode=1))
        exec(compile(ast.Module(body=[node],type_ignores=[]),'actual_production_run_encoder','exec'),ns)
        with TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'unique.png';source.write_bytes(b'controlled-boundary-only')
            output=root/'single'
            ns['run_encoder'](root/'texconv.exe',source,output,'BC7_UNORM','gpu',32)
            self.assertEqual(calls,[subject.command(root/'texconv.exe',output,source=source)])
            batch=subject.command(root/'texconv.exe',root/'batch',file_list=root/'list.txt')
            self.assertEqual(batch[1:-2],[*subject.COMMON,'-o',str(root/'batch'),*subject.GPU])
            self.assertEqual(batch[-2:],['--file-list',str(root/'list.txt')])
        with self.assertRaises(ValueError):subject.command('encoder','out')
        with self.assertRaises(ValueError):subject.command('encoder','out',source='one',file_list='many')

    def test_unique_ascii_file_list_contains_same_owned_inputs_without_options(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);inputs=[]
            for i in range(4):p=root/(str(i)+'.png');p.write_bytes(b'controlled');inputs.append(p)
            target=root/'inputs.txt';subject.write_file_list(target,inputs)
            self.assertEqual(target.read_bytes(),(''.join(str(p.resolve())+'\n' for p in inputs)).encode('ascii'))
            with self.assertRaises(ValueError):subject.write_file_list(root/'bad.txt',[inputs[0]]*4)
            with self.assertRaises(ValueError):subject.write_file_list(root/'short.txt',inputs[:3])

    def test_owned_process_cleanup_runs_when_parent_floor_guard_refuses(self):
        class Running(Process):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.returncode=None
        instances=[]
        def popen(*args,**kwargs):p=Running(*args,**kwargs);instances.append(p);return p
        def guard():raise RuntimeError('controlled physical floor')
        runner=subject.EncoderProcesses(NS(process_memory=lambda p:{}),guard)
        with TemporaryDirectory() as tmp,patch.object(subject.subprocess,'Popen',side_effect=popen):
            with self.assertRaisesRegex(RuntimeError,'physical floor'):runner.run(['owned'],Path(tmp)/'output')
            self.assertTrue(instances[0].terminated);self.assertFalse(runner.records[0]['complete'])
            self.assertTrue((Path(tmp)/'output/PROCESS.json').is_file())

    def test_gpu_fallback_or_warning_never_counts_as_qualified(self):
        class Fallback(Process):
            def __init__(self,*args,**kwargs):
                self.returncode=0;kwargs['stdout'].write('WARNING: using CPU codec\n')
                self.pid=123
        runner=subject.EncoderProcesses(NS(process_memory=lambda p:{}),lambda:None)
        with TemporaryDirectory() as tmp,patch.object(subject.subprocess,'Popen',Fallback):
            with self.assertRaisesRegex(ValueError,'GPU device'):runner.run(['owned'],Path(tmp)/'output')

    def test_preparation_preserves_original_rgba_and_uses_original_canonical_mask(self):
        import numpy as np
        from PIL import Image
        policy_dir=HERE.parent/'troop-dds-20261012/conversion';sys.path.insert(0,str(policy_dir))
        import mask_policy as policy
        with TemporaryDirectory() as tmp:
            root=Path(tmp);pixels=np.arange(4*4*4,dtype=np.uint8).reshape(4,4,4)
            pages={}
            for action,number in subject.SELECTION:
                (root/action).mkdir()
                for mask in (False,True):Image.fromarray(pixels).save(root/action/('page0_m.png' if mask else 'page0.png'))
                pages[action,number]=NS(width=4,height=4,colour_sha=subject.sha(root/action/'page0.png'),
                    mask_sha=subject.sha(root/action/'page0_m.png'),relative=lambda mask=False,a=action:f'{a}/page0{"_m" if mask else ""}.png')
            binding=dict(shaderProof={},policySource={})
            core=NS(require_policy=lambda p:None,pixel_sha=policy.pixel_sha,canonical_mask=policy.canonical_mask,MASK_POLICY=policy.MASK_POLICY)
            rows=subject.prepare(NS(directory=root,pages=pages),core,binding,root/'prepared')
            self.assertEqual(len(rows),4)
            for row in rows:
                with Image.open(row['input']) as image:actual=np.asarray(image.convert('RGBA'))
                self.assertTrue(np.array_equal(actual,policy.canonical_mask(pixels) if row['role']=='mask' else pixels))
                self.assertEqual(row['logicalPixelSHA256'],policy.pixel_sha(pixels))
                self.assertEqual(subject.sha(root/row['source']),row['oldSHA256'])
                if row['role']=='mask':self.assertEqual(row['maskEncoding']['originalLogicalRG_SHA256'],row['maskEncoding']['derivedLogicalRG_SHA256'])

    def test_actual_pilot_rejects_any_whole_file_difference_before_quality_stage(self):
        # Process/preparation/quality are controlled boundaries; exercise the
        # actual pipeline's whole-file gate, order and final file bookends.
        for corrupt in (False,True):
            with self.subTest(corrupt=corrupt),TemporaryDirectory() as tmp:
                out=Path(tmp);rows=[];quality=[]
                def prepare(*args):
                    root=args[-1];root.mkdir()
                    for i in range(4):
                        path=root/(str(i)+'.png');path.write_bytes(b'controlled-input')
                        rows.append(dict(input=str(path),input_sha256=subject.sha(path)))
                    return rows
                class Runner:
                    records=[]
                    def run(self,argv,output):
                        output.mkdir()
                        sources=([Path(x) for x in Path(argv[-1]).read_text().splitlines()]
                            if '--file-list' in argv else [Path(argv[-1])])
                        for source in sources:
                            data=b'A'*160
                            if corrupt and '--file-list' in argv:data=data[:-1]+b'B'
                            (output/(source.stem+'.dds')).write_bytes(data)
                        return dict(gpu_device_banners=1)
                core=NS(dds_info=lambda p:dict(bytes=p.stat().st_size))
                sample=lambda:{k:6*2**30 for k in ('available_physical_bytes','caller_available_commit_bytes','system_available_commit_bytes')}
                pilot=subject.BatchPilot(None,core,None,out,Path('encoder'),sample);pilot.runner=Runner()
                def validate(inputs,cohort):
                    quality.append(cohort)
                    return dict(records=[dict(target=Path(r['dds_path']).relative_to(out).as_posix(),
                        newSHA256=subject.sha(Path(r['dds_path'])),dds=core.dds_info(Path(r['dds_path']))) for r in inputs])
                pilot.validate=validate
                with patch.object(subject,'prepare',side_effect=prepare):
                    if corrupt:
                        with self.assertRaisesRegex(ValueError,'Complete DDS bytes differ'):pilot.run()
                        self.assertEqual(quality,[])
                    else:
                        self.assertTrue(pilot.run()['complete']);self.assertEqual(quality,['single','batch'])


if __name__=='__main__':unittest.main()
