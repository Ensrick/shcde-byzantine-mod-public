"""Authored optional capability tests; no native/metadata oracle qualification.

The production MetadataOption reader/guards and finite capability/supervisor
flow execute. Only QualifiedMetadata.from_oracle uses an explicitly sealed
synthetic catalog, and the existing supervisor fixture owns fake OS processes.
This is test authorship, not independent source approval or actor qualification.
"""
import hashlib
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'runtime/cataphract-fast-export-20261102/test_action_pilot.py').is_file())
FAST=ROOT/'runtime/cataphract-fast-export-20261102'
sys.path.insert(0,str(FAST))
import test_action_pilot as fixtures
import metadata_option
import test_metadata_option as metadata_fixtures

subject=fixtures.load('action_pilot',HERE/'action_pilot.py',FAST/'action_pilot.py')
fixtures.subject=subject


class MetadataCapabilityTests(unittest.TestCase):
    def setUp(self):
        self.base=fixtures.Tests('test_existing_foreign_renderer_guard_remains_active')
        self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.catalog=metadata_fixtures.fixture_catalog()
        self.oracle=metadata_fixtures.OptionTests().references(self.base.root)
        for path in (self.oracle,self.oracle.with_name('RESULT.json')):
            value=json.loads(path.read_text());value['fixture_marker']='a'
            path.write_text(json.dumps(value),encoding='utf-8')

    def validate(self,capability):
        return capability.validate(self.base.run,subject.WORKER,capability.args,subject.MAX_JOB_BYTES,30.)

    def mutate_same_stat(self,path):
        before=path.stat();raw=path.read_bytes();changed=raw.replace(b'"fixture_marker": "a"',b'"fixture_marker": "b"')
        self.assertNotEqual(raw,changed);self.assertEqual(len(raw),len(changed))
        path.write_bytes(changed);os.utime(path,ns=(before.st_atime_ns,before.st_mtime_ns))
        self.assertEqual((path.stat().st_size,path.stat().st_mtime_ns),(before.st_size,before.st_mtime_ns))

    def test_default_off_has_no_metadata_flag_reads_report_or_extra_sources(self):
        with patch.object(metadata_option,'read_reference',side_effect=AssertionError('OFF must never read oracle')),\
             patch.object(metadata_option.QualifiedMetadata,'from_oracle',side_effect=AssertionError('OFF must not qualify')):
            cap=self.base.capability();body=self.validate(cap)
        self.assertIsNone(cap.metadata_oracle);self.assertNotIn('--metadata-oracle',cap.args)
        self.assertNotIn('qualified_metadata',body)
        self.assertFalse({'metadata_option.py','native_image_metadata.py','image_headers.py'}&
                         {Path(row['path']).name for row in body['sources']})
        self.assertEqual(self.base.boundary.spawned,0)

    def test_enabled_exact_argument_two_raw_pins_and_helper_sources(self):
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=self.catalog):
            cap=self.base.capability(metadata_oracle=self.oracle)
            first=self.validate(cap);again=self.validate(cap)
        self.assertEqual(cap.args[-2:],('--metadata-oracle',str(self.oracle.resolve())))
        self.assertEqual(cap.args.count('--metadata-oracle'),1)
        self.assertEqual(first,again)
        report=first['qualified_metadata'];self.assertTrue(report['enabled'])
        self.assertEqual(set(report['reference_files']),{str(self.oracle),str(self.oracle.with_name('RESULT.json'))})
        for name,row in report['reference_files'].items():
            raw=Path(name).read_bytes()
            self.assertEqual(row,dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.assertTrue({'metadata_option.py','native_image_metadata.py','image_headers.py','view_probe.py','image_residency.py'}<=
                        {Path(row['path']).name for row in first['sources']})
        for args in (cap.args[:-2],cap.args[:-1]+(str(self.oracle.with_name('OTHER.json')),)):
            with self.assertRaisesRegex(ValueError,'canonical arguments'):
                cap.validate(self.base.run,subject.WORKER,args,subject.MAX_JOB_BYTES,30.)
        self.assertEqual(self.base.boundary.spawned,0)

    def test_selected_oracle_mutation_cannot_disagree_with_canonical_cli(self):
        alternate_root=self.base.root/'alternate';alternate_root.mkdir()
        alternate=metadata_fixtures.OptionTests().references(alternate_root)
        for admitted in (False,True):
            for mode in ('alternate-valid-path','enabled-to-none','default-none-to-path'):
                with self.subTest(admitted=admitted,mode=mode),\
                     patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=self.catalog):
                    cap=self.base.capability(metadata_oracle=None if mode=='default-none-to-path'else self.oracle)
                    if admitted:self.validate(cap)
                    cap.metadata_oracle=(None if mode=='enabled-to-none'else
                                         alternate if mode=='alternate-valid-path'else self.oracle)
                    with self.assertRaisesRegex(ValueError,'canonical worker argument'):
                        self.base.pilot(cap)
                    self.assertEqual(self.base.boundary.spawned,0)
                    self.assertFalse((self.base.run/'START').exists())

    def test_oracle_and_result_mutation_refuse_even_when_size_and_mtime_match(self):
        for name in ('ORACLE.json','RESULT.json'):
            with self.subTest(name=name):
                # Independent fixture per arm avoids a failed first arm being
                # mistaken for admission of the second mutated reference.
                path=self.oracle.with_name(name);raw=path.read_bytes()
                cap=self.base.capability(metadata_oracle=self.oracle)
                with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=self.catalog):
                    before=self.validate(cap);self.mutate_same_stat(path)
                    with self.assertRaisesRegex(ValueError,'metadata oracle bytes changed before START'):
                        self.validate(cap)
                self.assertEqual(before['qualified_metadata'],cap._metadata_proof)
                path.write_bytes(raw)
        self.assertEqual(self.base.boundary.spawned,0)

    def test_mutation_after_admission_withholds_spawn_and_start(self):
        cap=self.base.capability(metadata_oracle=self.oracle)
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=self.catalog):
            pilot=self.base.pilot(cap);original=self.base.boundary.job
            def changed_job(budget):
                job=original(budget);self.mutate_same_stat(self.oracle);return job
            pilot.job_factory=changed_job;result=pilot.run_pilot()
        self.assertEqual(result['state'],'FAILED');self.assertEqual(self.base.boundary.spawned,0)
        self.assertTrue(self.base.boundary.closed);self.assertFalse((self.base.run/'START').exists())

    def test_mutation_after_fake_spawn_withholds_start_and_closes_owned_child(self):
        cap=self.base.capability(metadata_oracle=self.oracle);original=self.base.boundary.affinity
        def changed_affinity(handle,mask):
            result=original(handle,mask);self.mutate_same_stat(self.oracle.with_name('RESULT.json'));return result
        self.base.boundary.k.SetProcessAffinityMask=changed_affinity
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',return_value=self.catalog):
            result=self.base.pilot(cap).run_pilot()
        self.assertEqual(result['state'],'FAILED');self.assertFalse(result['startedTokenIssued'])
        self.assertEqual(self.base.boundary.spawned,1);self.assertTrue(self.base.boundary.closed)

    def test_invalid_original_proof_refuses_before_any_fake_spawn(self):
        result=self.oracle.with_name('RESULT.json');value=json.loads(result.read_text())
        value['close_errors']=['missing original bookend'];result.write_text(json.dumps(value))
        with patch.object(metadata_option.QualifiedMetadata,'from_oracle',side_effect=AssertionError('Invalid proof must stop')):
            with self.assertRaisesRegex(ValueError,'unmodified metadata oracle proof'):
                self.base.pilot(self.base.capability(metadata_oracle=self.oracle))
        self.assertEqual(self.base.boundary.spawned,0);self.assertFalse((self.base.run/'START').exists())

    def test_exact_optional_cli_forwards_only_canonical_metadata_argument(self):
        args=[]
        options=dict(run_root=self.base.run,bank=self.base.bank,out=self.base.run/'numeric',
            scratch=self.base.bank.parent/'scratch',cache=self.base.cache,dll=self.base.dll,
            build_manifest=self.base.build,python=sys.executable,metadata_oracle=self.oracle)
        for name,value in options.items():args+=['--'+name.replace('_','-'),str(value)]
        args+=['--source-ref','a'*40,'--action','mace_rest','--max-phases','1']
        calls=[]
        class Pilot:
            def __init__(self,*values,**kwargs):calls.append((values,kwargs))
            def run_pilot(self):return dict(state='EXITED_ZERO_OUTPUT_VERIFICATION_REQUIRED',reason=None,bankWriter=True)
        with patch.dict(sys.modules,{'supervise':SimpleNamespace(PilotSupervisor=Pilot)}),patch('builtins.print'):
            self.assertEqual(subject.main(args),0)
        cap=calls[0][1]['bank_capability']
        self.assertEqual(cap.args[-2:],('--metadata-oracle',str(self.oracle.resolve())))
        self.assertEqual(calls[0][0][2],cap.args)
        self.assertEqual(self.base.boundary.spawned,0)


if __name__=='__main__':unittest.main()
