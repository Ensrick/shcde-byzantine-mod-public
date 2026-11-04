"""Pure launch/projection/actual loader seam tests; no native imports or calls."""
from copy import deepcopy
from datetime import datetime,timezone,timedelta
import hashlib
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import catalogue_thread_role as role
import frozen_catalogue as catalogue
import frozen_pose as native


class Controls(unittest.TestCase):
    def fields(self):
        return dict(policy=dict(render=dict(threads=1,threads_mode='FIXED',resolution_x=17),cycles=dict(samples=64)),
            objects=dict(mesh=dict(uv='original')),materials=dict(paint=dict(colour=[1,0,0])),images={})

    def admitted(self,path,identity=None,sample=None):
        identity=identity or dict(pid=10,parent_pid=9,native_arguments=['blender','-t','2'])
        sample=sample or (lambda:dict(job_limit_bytes=2**30))
        proof=dict(identity=identity,job_limit_bytes=2**30,token_path=str(path),
            token_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),token_threads=2)
        with patch.object(role,'observe_start',return_value=(proof,sample)),patch.object(role,'runtime_identity',return_value=identity):
            value=role.Cpu1ToGpu2Role.from_start_token(path)
        return value,identity

    def test_exact_single_field_projection_and_original_deep_immutability(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START';path.write_text('{}');value,identity=self.admitted(path)
            fields=self.fields();before=deepcopy(fields)
            with patch.object(role,'runtime_identity',return_value=identity):
                projected=value.project(fields);expected=deepcopy(before);expected['policy']['render']['threads']=2
                self.assertEqual(projected,expected);self.assertEqual(fields,before)
                receipt=value.receipt(projected);self.assertEqual(receipt['native_RNA_writes'],0)
            projected['objects']['mesh']['uv']='changed'
            self.assertEqual(fields,before)

    def test_source_threads_or_mode_never_arbitrarily_rebased(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START';path.write_text('{}');value,identity=self.admitted(path)
            for key,bad in [('threads',2),('threads',True),('threads',3),('threads_mode','AUTO')]:
                fields=self.fields();fields['policy']['render'][key]=bad
                with self.subTest(key=key,bad=bad),patch.object(role,'runtime_identity',return_value=identity),self.assertRaises(RuntimeError):value.project(fields)

    def test_runtime_process_arguments_token_or_job_changes_refuse(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START';path.write_text('{}');value,identity=self.admitted(path)
            bad=deepcopy(identity);bad['pid']=11
            with patch.object(role,'runtime_identity',return_value=bad),self.assertRaises(RuntimeError):value.project(self.fields())
            path.write_text('{"changed":true}')
            with patch.object(role,'runtime_identity',return_value=identity),self.assertRaises(RuntimeError):value.project(self.fields())
            path.write_text('{}');value,identity=self.admitted(path,sample=lambda:dict(job_limit_bytes=2**30))
            object.__setattr__(value,'_sample',lambda:dict(job_limit_bytes=2**30+1))
            with patch.object(role,'runtime_identity',return_value=identity),self.assertRaises(RuntimeError):value.project(self.fields())

    def test_cli_requires_one_explicit_supervisor_override_before_worker_boundary(self):
        for head in (['blender'],['blender','-t','1'],['blender','-t','2','-t','2'],
                     ['blender','-t2'],['blender','--threads=2'],['blender','-t','2','-t1']):
            with self.subTest(head=head),patch.object(sys,'argv',[*head,'--','-t','2']),self.assertRaises(RuntimeError):role.runtime_identity()
        for flag in ('-t','--threads'):
            with patch.object(sys,'argv',['blender',flag,'2','--','-t','1']):self.assertIn('native_arguments',role.runtime_identity())

    def test_role_cannot_be_constructed_without_supervised_factory(self):
        with self.assertRaises(TypeError):role.Cpu1ToGpu2Role()

    def test_actual_start_validator_requires_matching_fresh_identity_job_and_two_threads(self):
        import hybrid_batch_probe
        identity=dict(pid=10,parent_pid=9,native_arguments=['blender','-t','2'])
        token=dict(schema='cat-fast-pilot-start/1',pid=10,supervisorPid=9,
            jobCommitLimitBytes=2**30,blenderThreads=2,issuedUtc=datetime.now(timezone.utc).isoformat())
        sample=lambda:dict(job_limit_bytes=2**30)
        startup=dict(currentJob=dict(jobMemoryLimitEnabled=True,jobMemoryLimit=2**30))
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START'
            for fault in (None,'pid','parent','job','threads','float_threads','stale'):
                value=deepcopy(token)
                if fault=='pid':value['pid']=11
                if fault=='parent':value['supervisorPid']=8
                if fault=='job':value['jobCommitLimitBytes']=2**30+1
                if fault=='threads':value['blenderThreads']=1
                if fault=='float_threads':value['blenderThreads']=2.0
                if fault=='stale':value['issuedUtc']=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()
                path.write_text(__import__('json').dumps(value))
                with self.subTest(fault=fault),patch.object(role,'runtime_identity',return_value=identity),patch.object(hybrid_batch_probe,'current_memory_sampler',return_value=(sample,startup)):
                    if fault is None:self.assertEqual(role.observe_start(path)[0]['job_limit_bytes'],2**30)
                    else:
                        with self.assertRaises(RuntimeError):role.observe_start(path)

    def test_observe_start_rejects_actual_job_change_after_start_validation(self):
        import hybrid_batch_probe
        identity=dict(pid=10,parent_pid=9,native_arguments=['blender','-t','2'])
        token=dict(schema='cat-fast-pilot-start/1',pid=10,supervisorPid=9,
            jobCommitLimitBytes=2**30,blenderThreads=2,issuedUtc=datetime.now(timezone.utc).isoformat())
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START';path.write_text(__import__('json').dumps(token))
            startup=dict(currentJob=dict(jobMemoryLimitEnabled=True,jobMemoryLimit=2**30))
            with patch.object(role,'runtime_identity',return_value=identity),patch.object(hybrid_batch_probe,'current_memory_sampler',return_value=(lambda:dict(job_limit_bytes=2**30+1),startup)),self.assertRaises(RuntimeError):role.observe_start(path)

    def test_actual_loader_default_and_explicit_projection_keep_sealed_source(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START';path.write_text('{}');value,identity=self.admitted(path)
            manifest=dict(native={'build':'pinned'},scene_name='source',file=dict(bytes=1,sha256='a'*64),
                fields=self.fields(),material_names=['paint'],catalogue_sha256='b'*64)
            before=deepcopy(manifest);recorded=[]
            def parent_init(instance,bpy,np,path,projection):recorded.append(deepcopy(projection))
            with patch.object(catalogue,'validate_manifest',side_effect=deepcopy),patch.object(native.FrozenPoseLoader,'__init__',parent_init):
                strict=catalogue.CatalogueLoader(None,None,'source.blend',manifest)
                with patch.object(role,'runtime_identity',return_value=identity):
                    bridged=catalogue.CatalogueLoader(None,None,'source.blend',manifest,thread_role=value)
            self.assertEqual(recorded[0]['fields'],before['fields']);self.assertEqual(recorded[1]['fields']['policy']['render']['threads'],2)
            self.assertEqual(recorded[1]['file'],before['file']);self.assertEqual(bridged._catalogue,before);self.assertEqual(manifest,before)
            self.assertIsNone(strict._thread_role)
            with patch.object(catalogue,'validate_manifest',side_effect=deepcopy),self.assertRaises(RuntimeError):
                catalogue.CatalogueLoader(None,None,'source.blend',manifest,thread_role=lambda x:x)

    def test_actual_verify_changes_only_explicit_expected_field_and_refuses_other_changes(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'START';path.write_text('{}');value,identity=self.admitted(path)
            loader=catalogue.CatalogueLoader.__new__(catalogue.CatalogueLoader)
            loader.scene=object();loader.bpy=None;loader.np=None;loader.materials={}
            loader.owner=NS(preflight=lambda:None);loader._thread_role=value
            loader._catalogue=dict(fields=self.fields());original=deepcopy(loader._catalogue)
            actual=self.fields();actual['policy']['render']['threads']=2
            with patch.object(role,'runtime_identity',return_value=identity),patch.object(catalogue,'validate_manifest',side_effect=deepcopy),patch.object(catalogue,'catalogue_fields',return_value=actual):
                proof=loader.verify();self.assertEqual(proof['recorded_source_threads'],1);self.assertEqual(proof['actual_source_threads'],2)
                self.assertFalse(proof['raw_union_native_fields_exact']);self.assertTrue(proof['art_fields_exact_under_role'])
                self.assertEqual(loader._catalogue,original)
                for fault in ('threads','samples','uv','material'):
                    changed=deepcopy(actual)
                    if fault=='threads':changed['policy']['render']['threads']=3
                    if fault=='samples':changed['policy']['cycles']['samples']=63
                    if fault=='uv':changed['objects']['mesh']['uv']='different'
                    if fault=='material':changed['materials']['paint']['colour']=[0,0,0]
                    with self.subTest(fault=fault),patch.object(catalogue,'catalogue_fields',return_value=changed),self.assertRaises(RuntimeError):loader.verify()
                loader._thread_role=None
                with self.assertRaises(RuntimeError):loader.verify() # Strict default still rejects1->2.


if __name__=='__main__':unittest.main()
