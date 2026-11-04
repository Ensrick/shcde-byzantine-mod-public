"""Strict-default negative proof classification and cold native fixture bounds."""
from copy import deepcopy
import ast
import importlib.util
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('thread_probe',HERE/'catalogue_thread_role_probe.py')
probe=importlib.util.module_from_spec(spec);spec.loader.exec_module(probe)


class Controls(unittest.TestCase):
    def observation(self):
        return dict(stage='catalogue_union_roundtrip',difference=dict(difference_count=1,truncated=False,
            records=[dict(path=['policy','render','threads'],before_exists=True,after_exists=True,before=1,after=2)]))

    def test_only_actual_exact_one_field_default_refusal_is_qualified(self):
        value=self.observation();error=RuntimeError('native exact fields differ');error.diagnostic=value
        self.assertEqual(probe.qualify_default_refusal(error),value)
        for fault in ('stage','count','truncated','extra','path','before','after','bool','missing'):
            d=deepcopy(value)
            if fault=='stage':d['stage']='other'
            if fault=='count':d['difference']['difference_count']=2
            if fault=='truncated':d['difference']['truncated']=True
            if fault=='extra':d['difference']['records'].append(d['difference']['records'][0])
            row=d['difference']['records'][0]
            if fault=='path':row['path']=['materials','paint']
            if fault=='before':row['before']=2
            if fault=='after':row['after']=3
            if fault=='bool':row['before']=True
            if fault=='missing':row['before_exists']=False
            bad=RuntimeError('controlled native difference');bad.diagnostic=d
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):probe.qualify_default_refusal(bad)

    def test_unrelated_or_missing_native_error_is_never_success(self):
        with self.assertRaises(RuntimeError):probe.qualify_default_refusal(RuntimeError('unexpected append failure'))

    def test_cold_import_never_loads_native_or_source_constructor(self):
        code="import runpy,sys;runpy.run_path(sys.argv[1],run_name='cold');assert 'bpy' not in sys.modules and 'numpy' not in sys.modules and 'frozen_catalogue' not in sys.modules"
        value=subprocess.run([sys.executable,'-I','-B','-c',code,str(HERE/'catalogue_thread_role_probe.py')],capture_output=True,text=True,timeout=15)
        self.assertEqual(value.returncode,0,value.stderr)

    def test_dynamic_unregistered_counter_helpers_are_explicitly_source_pinned(self):
        tree=ast.parse((HERE/'catalogue_thread_role_probe.py').read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        constants={n.value for n in ast.walk(main) if isinstance(n,ast.Constant) and isinstance(n.value,str)}
        self.assertTrue({'assembly_probe.py','cataphract-export-speed-20261029/system_probe.py',
            'cataphract-low-memory-pilot-20261029/supervise.py'}<=constants)

    def test_actual_orchestration_closes_each_owned_append_on_success_and_role_failure(self):
        # Controlled loader boundary: real orchestration, file pins, publication
        # and error handling; this does not establish native ownership itself.
        import frozen_catalogue as api
        import catalogue_thread_role as roles
        import frozen_catalogue_probe as producer
        import frozen_pose_probe as state
        for fault in (None,'wrong_default_difference','role_verify','close_refusal'):
            with self.subTest(fault=fault),TemporaryDirectory() as tmp:
                root=Path(tmp);source=root/'source';source.mkdir();out=root/'out';out.mkdir()
                path=source/'CATALOGUE_INPUT.json';path.write_text('{}')
                native=source/'FROZEN_CATALOGUE.blend';native.write_bytes(b'tiny-owned-input')
                cases={k:[dict(object=k,materials=['paint'],visible_camera=k!='B')] for k in 'ABC'}
                manifest=dict(file=producer.file_pin(native),cases=cases,object_aliases={k:k for k in 'ABC'},
                    catalogue_sha256='a'*64,fields=dict(materials={str(i):{} for i in range(4)},images={'image':{}},
                    policy=dict(render=dict(threads=1,threads_mode='FIXED'))))
                live=[0];calls=[];diagnostic=self.observation()
                if fault=='wrong_default_difference':diagnostic['difference']['records'][0]['path']=['uv']
                class Loader:
                    def __init__(self,bpy,np,native_path,value,*,thread_role=None):
                        self.role=thread_role;self._catalogue=deepcopy(value);live[0]+=1;calls.append(('construct',thread_role))
                    def load(self):
                        if self.role is None:
                            error=RuntimeError('Native canonical exact fields differ');error.diagnostic=diagnostic;raise error
                        calls.append(('load_role',self.role))
                    def verify(self):
                        if fault=='role_verify':raise RuntimeError('controlled role verification refusal')
                        return dict(recorded_source_threads=1,actual_source_threads=2,
                            raw_union_native_fields_exact=False,art_fields_exact_under_role=True)
                    def close(self):
                        calls.append(('close',self.role))
                        if fault=='close_refusal':return dict(complete=False,remaining_owned_ids=1)
                        live[0]-=1;return dict(complete=True,remaining_owned_ids=0)
                    def bindings(self,key):
                        row=cases[key][0]
                        return (NS(prototype=NS(name=key),source_alias=key,materials=(NS(name='paint'),),visible_camera=row['visible_camera']),)
                with patch.object(api,'validate_manifest',return_value=manifest),patch.object(api,'CatalogueLoader',Loader), \
                     patch.object(roles.Cpu1ToGpu2Role,'from_start_token',return_value='explicit-qualified-role'), \
                     patch.object(state,'native_state',side_effect=lambda _:dict(live=live[0])), \
                     patch.object(state,'cycles_registration',return_value=dict(stock=True)):
                    result=probe.run_fixture(None,None,None,path,out,lambda name:None,root/'START')
                if fault is None:
                    self.assertTrue(result['complete']);self.assertEqual(live[0],0)
                    self.assertEqual(calls,[('construct',None),('close',None),('construct','explicit-qualified-role'),
                        ('load_role','explicit-qualified-role'),('close','explicit-qualified-role')])
                else:
                    self.assertFalse(result['complete']);self.assertTrue(result['errors'])
                    self.assertTrue(any(c[0]=='close' for c in calls))
                    if fault!='close_refusal':self.assertEqual(live[0],0)
                    else:self.assertTrue(result['cleanup_errors'])


if __name__=='__main__':unittest.main()
