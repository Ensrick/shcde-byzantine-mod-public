"""Pure arithmetic/flow controls; GPU/EXR decoding/native owner are not emulated."""
import builtins
from contextlib import contextmanager
import io
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
import aov_split_probe as subject


def films(z, n):
    z=np.asarray(z,dtype=np.float32);n=np.broadcast_to(np.asarray(n,dtype=np.float64),z.shape)
    scaled=z*128.;hi=np.floor(scaled).astype(np.float32);lo=(scaled-hi).astype(np.float32)
    result={name:(a.astype(np.float64)*n/64.).astype(np.float32) for name,a in
        dict(aid=z,hi=hi,lo=lo,weight=np.ones(z.shape,np.float32),count=np.ones(z.shape,np.float32)).items()}
    valid=(z>=8)&(z<np.float32(65.534))
    result['bad']=((~valid).astype(np.float64)*n/64.).astype(np.float32)
    return result


def exr(*,pixel_type=2,size=32,channels=1):
    def attr(name,kind,value):return name+b'\0'+kind+b'\0'+struct.pack('<I',len(value))+value
    channel=b''.join((b'V'+str(i).encode()+b'\0'+struct.pack('<iB3xii',pixel_type,0,1,1)) for i in range(channels))+b'\0'
    box=struct.pack('<4i',0,0,size-1,size-1)
    return b'\x76\x2f\x31\x01\x02\x00\x00\x00'+attr(b'dataWindow',b'box2i',box)+attr(b'displayWindow',b'box2i',box)+attr(b'channels',b'chlist',channel)+attr(b'compression',b'compression',b'\x03')+b'\0'


class ArithmeticTests(unittest.TestCase):
    def test_dynamic_constant_exact_mean_partial_coverage_and_zero_handling(self):
        z=np.full((2,3),np.float32(np.float32(29)+np.float32(.2765)),np.float32)
        fields=films(z,[[0,1,63],[64,135,2000]])
        report,mean=subject.analyze(np,fields,expected_constant=z[0,0])
        self.assertEqual((report['covered_pixels'],report['uncovered_pixels'],report['maximum_writes']),(5,1,2000))
        self.assertTrue(report['exact_sum_reconstructed'] and report['correctly_rounded_float64_mean'])
        self.assertEqual(mean.dtype,np.float64);self.assertEqual(mean[0,0],0.)
        np.testing.assert_array_equal(mean[fields['weight']>0],float(z[0,0]))

    def test_exact_aggregate_of_different_writer_values(self):
        values=np.array([29.2765,29.27651,29.27648,8.,65.5339],np.float32)
        scaled=values*128.;hi=np.floor(scaled).astype(np.float32);lo=(scaled-hi).astype(np.float32)
        def sum32(a):
            total=np.float32(0.)
            for value in a:total=np.float32(total+value)
            return np.array([[np.float32(total/np.float32(64.))]],np.float32)
        fields=dict(aid=sum32(values),hi=sum32(hi),lo=sum32(lo),weight=sum32(np.ones(5,np.float32)),
            count=sum32(np.ones(5,np.float32)),bad=np.zeros((1,1),np.float32))
        report,mean=subject.analyze(np,fields)
        self.assertEqual(mean[0,0],sum(float(v) for v in values)/5.)
        self.assertEqual(report['maximum_writes'],5)

    def test_out_of_range_is_explicitly_detected_and_never_reconstructed(self):
        fields=films(np.full((2,2),80.2765,np.float32),64)
        report,mean=subject.analyze(np,fields,expect_out_of_range=True)
        self.assertTrue(report['range_witness_nonzero'] and report['reconstruction_refused'])
        self.assertFalse(report['exact_sum_reconstructed']);self.assertIsNone(mean)
        with self.assertRaisesRegex(RuntimeError,'range witness'):subject.analyze(np,fields)
        with self.assertRaisesRegex(RuntimeError,'not explicitly detected'):
            subject.analyze(np,films(np.full((2,2),29.,np.float32),64),expect_out_of_range=True)

    def test_counts_writer_mismatch_zero_payload_lattice_and_finite_guards(self):
        valid=films(np.full((2,2),29.2765,np.float32),[[0,1],[63,64]])
        for label,mutate in (
            ('count',lambda f:f['count'].__setitem__((1,1),.5)),
            ('zero',lambda f:f['aid'].__setitem__((0,0),1.)),
            ('lattice',lambda f:f['lo'].__setitem__((1,1),np.nextafter(f['lo'][1,1],np.float32(1.)))),
            ('finite',lambda f:f['hi'].__setitem__((1,1),np.inf))):
            with self.subTest(label=label):
                fields={key:value.copy() for key,value in valid.items()};mutate(fields)
                with self.assertRaises(RuntimeError):subject.analyze(np,fields)
        with self.assertRaisesRegex(RuntimeError,'2000'):subject.analyze(np,films(np.full((1,1),29.,np.float32),2001))
        with self.assertRaisesRegex(RuntimeError,'Integral'):subject.analyze(np,films(np.full((1,1),29.,np.float32),1.5))

    def test_all_uncovered_is_valid_and_returns_no_division_artifacts(self):
        report,mean=subject.analyze(np,films(np.full((2,2),29.,np.float32),0))
        self.assertEqual((report['covered_pixels'],report['uncovered_pixels']),(0,4))
        np.testing.assert_array_equal(mean,0.)


class FormatAndLogTests(unittest.TestCase):
    def test_scalar_header_refuses_half_wrong_extent_multichannel_and_truncation(self):
        self.assertEqual(subject.scalar_header(exr())['type'],'FLOAT32')
        for raw in (exr(pixel_type=1),exr(size=4),exr(channels=2),exr()[:30]):
            with self.subTest(length=len(raw)),self.assertRaises(RuntimeError):subject.scalar_header(raw)

    def test_native_log_requires_exact_five_named_optix64_jobs(self):
        nonce,device='123-4','fixture'
        text='CAT_AOV_SPLIT_BEGIN '+nonce+'\nAll OptiX knobs on default.\nBuffer allocate: __sbt,\n'
        job='Path tracing on: '+subject.GPU_NAME+' (OptiX) ['+device+']\nRendered 64 samples in 0.1 seconds\n'
        raw=(text+job*5+'CAT_AOV_SPLIT_END '+nonce+'\n').encode()
        self.assertEqual(len(subject.parse_log(raw,device,nonce)['jobs']),5)
        for invalid in (raw.replace(b'Rendered 64',b'Rendered 32',1),raw+raw,raw.replace(job.encode(),b'',1)):
            with self.assertRaises(RuntimeError):subject.parse_log(invalid,device,nonce)


class FlowTests(unittest.TestCase):
    def test_fixed_five_job_flow_reads_retires_archives_and_keeps_scope_separate(self):
        events,created,files=[],[],{}
        class Base:
            def __init__(self,bpy,np,cycles,out,**options):
                self.bpy,self.np,self.cycles,self.out=bpy,np,cycles,out
                self.result=dict(errors=[],cleanup_errors=[],cleanup=dict(complete=True));self.stock_class=object()
            def render_job(self,engine):
                self.assert_engine=engine;index=len(created);created.append(engine)
                label,_,_=subject.SEQUENCE[index]
                z=np.full((32,32),np.float32(np.float32(fixture.plane.pass_index)+np.float32(.2765)),np.float32)
                if label=='gradient':z+=np.linspace(-.125,.125,32,dtype=np.float32)[None,:]
                n=np.zeros((32,32));n[4:28,4:28]=64
                for name,array in films(z,n).items():
                    path=self.out/('j'+str(index)+'_'+name+'_0001.exr');path.write_bytes(exr());files[str(path)]=array
            def close(self):self.result['cleanup']=dict(complete=True)
        class Reader:
            def __init__(self,*args,**kwargs):pass
            def read_scalar(self,path,extent):
                self.extent=extent;value=files.pop(str(path));path.unlink();return value
        context=NS(scene=None,view_layer=None)
        @contextmanager
        def override(**values):
            before=context.scene,context.view_layer
            context.scene,context.view_layer=values['scene'],values['view_layer']
            try:yield
            finally:context.scene,context.view_layer=before
        context.temp_override=override
        bpy=NS(context=context,data=NS(images=[]))
        modules=dict(cycles_callback_probe=NS(Fixture=Base,PASSES=('Combined','oldZ','oldTeam','oldWeight'),
            pointer=lambda value:1,registered_engine=lambda *args:fixture.stock_class),
            shield_frozen_render=NS(DeviceScope=object),gpu_safety_probe=NS(check_output=lambda *a,**k:0,save=lambda *a:None),
            buffers=NS(NativeFieldReader=Reader))
        with tempfile.TemporaryDirectory() as directory,patch.dict(sys.modules,modules):
            out=Path(directory);fixture=subject.make_fixture(bpy,np,None,out,4096)
            def build():
                fixture.plane=NS(pass_index=0);fixture.gradient=NS(inputs=[None,NS(default_value=0.)])
                fixture.fraction=NS(inputs=[None,NS(default_value=.2765)])
                fixture.scene=NS(view_layers=[NS(update=lambda:events.append('update'))])
                fixture.output=NS(file_slots=[NS(path='') for _ in subject.FIELDS])
                fixture.writers={n:NS(inputs={'Value':NS(default_value=1.)}) for n in ('weight','count')}
            fixture.build=build;fixture.at=lambda stage:events.append(stage)
            fixture.policy=lambda:dict(device='fixture',samples=64)
            def geometry_contract():
                self.assertIn('update',events,'Owned layer must evaluate before the initial geometry witness')
                return dict(fixed=True)
            fixture.geometry_contract=geometry_contract
            fixture.writer_contract=lambda:dict(common_writers=True)
            with patch('sys.stderr',new=io.StringIO()):fixture.run()
            self.assertEqual(created,['CYCLES']*5)
            self.assertEqual(events.count('update'),6)
            self.assertEqual(fixture.result['fixed']['device'],'OPTIX')
            self.assertEqual(fixture.result['fixed']['sequence'],[list(row) for row in subject.SEQUENCE])
            self.assertEqual([row['label'] for row in fixture.rows],['constant','constant','gradient','gradient','out_of_range'])
            self.assertEqual((len(list(out.glob('*.npz'))),len(list(out.glob('*.exr'))),len(files)),(5,0,0))
            self.assertTrue(fixture.result['arithmetic_checks_passed'])
            self.assertFalse(fixture.result['old_CLY_identity_qualified'] or fixture.result['actor_cause_qualified'])
            self.assertTrue(fixture.rows[-1]['arithmetic']['reconstruction_refused'])

    def test_main_waits_for_START_before_git_output_or_native_imports(self):
        class Sentinel(Exception):pass
        def budget(token):raise Sentinel('START withheld')
        calls=[];safety=NS(__file__=str(subject.HERE/'resource_safety.py'),require_released_hold=lambda:{},
            load_work_envelope=lambda hold:NS(validate_pilot=lambda *a,**k:calls.append((a,k))))
        original_import=builtins.__import__
        def imports(name,*args,**kwargs):
            if name in ('bpy','numpy','cycles','mathutils'):raise AssertionError('Native import before START')
            return original_import(name,*args,**kwargs)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);argv=['worker','--background','--factory-startup','-t','2','--python-exit-code','1',
                '--debug-cycles','--verbose','3','--python',str(Path(subject.__file__).resolve()),'--',
                '--source-ref','a'*40,'--out',str(root/'numeric'),'--start-token',str(root/'START')]
            with patch.object(sys,'argv',argv),patch.dict(sys.modules,dict(resource_safety=safety,assembly_probe=NS(await_budget=budget))), \
                    patch.dict(os.environ,{},clear=False),patch.object(builtins,'__import__',imports), \
                    self.assertRaisesRegex(Sentinel,'START withheld'):
                os.environ.pop('CYCLES_CONCURRENT_STATES_FACTOR',None);subject.main()
            self.assertEqual(list(root.iterdir()),[])
        self.assertEqual(calls[0][1],dict(budget=4*2**30,resident=5*2**28,timeout=45,blender_threads=2,cycles_allocation_log=True))


if __name__=='__main__':unittest.main()
