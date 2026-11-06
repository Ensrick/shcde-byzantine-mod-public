"""Actual worker adapter/verification bodies with explicit non-native boundaries."""
import ast
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import action_export as subject
import test_action_export as actions


def definitions(path,names,namespace):
    tree=ast.parse(path.read_text())
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    exec(compile(ast.Module(nodes,type_ignores=[]),str(path),'exec'),namespace)
    return namespace


class PartialConstructionTests(unittest.TestCase):
    recipe=actions.Tests.recipe
    capture=actions.Tests.capture
    client=actions.Tests.client
    writer=actions.Tests.writer
    exporter=actions.Tests.exporter
    folder=actions.Tests.folder
    assert_closed=actions.Tests.assert_closed

    def setUp(self):
        actions.Tests.setUp(self)

    def capture_adapter(self):
        assembly=definitions(HERE/'assembly_probe.py',{'inventory_identity','freeze_snapshot_boundary',
            'assert_snapshot_boundary','clear_owned_snapshot'},dict(__name__='actual_snapshot_cleanup'))
        mesh=NS(as_pointer=lambda:201,users=1)
        source=NS(as_pointer=lambda:101,data=mesh)
        scene=NS(name='fixture',as_pointer=lambda:301)
        full=NS(session=object(),s=scene,sources={'source':source},clones={},coordinates={},
            cases={'case':dict(objects=('source',),advance=lambda:None)},tiles={},tile_geometry={},phase=None)
        calls=[]
        def closed():calls.append('pool-close');return dict(complete=True,remaining_owned_ids=0)
        full.close=closed
        identity=lambda:('fixture.blend',(('fixture',301),))
        namespace=dict(subject.__dict__,bpy=NS(data=NS(objects=[source],meshes=[mesh])),
            pressure_gate=object(),cleanup_progress=None,create_capture=lambda *a,**k:full,identity=identity,
            freeze_snapshot_boundary=assembly['freeze_snapshot_boundary'],
            clear_owned_snapshot=assembly['clear_owned_snapshot'],scratch=self.outputs/'scratch',prepared={},encode=lambda:None)
        main=next(n for n in ast.parse((HERE/'action_export.py').read_text()).body
                  if isinstance(n,ast.FunctionDef) and n.name=='main')
        node=next(n for n in main.body if isinstance(n,ast.ClassDef) and n.name=='Capture')
        exec(compile(ast.Module([node],type_ignores=[]),str(HERE/'action_export.py'),'exec'),namespace)
        return namespace['Capture']({'action':'fixture'}),full,calls

    def source_verifier(self):
        root=self.outputs/'helper-root';root.mkdir()
        first,late=root/'first.py',root/'late.py'
        first.write_bytes(b'first committed helper\n');late.write_bytes(b'late committed helper\n')
        committed={p.name:p.read_bytes() for p in (first,late)}
        pin_sources=definitions(HERE/'hybrid_batch_probe.py',{'pin_sources'},
            dict(ROOT=root,re=re,hashlib=hashlib,subprocess=subprocess))['pin_sources']
        authenticate=lambda paths:pin_sources('1'*40,paths=paths,root=root,read_git=lambda p:committed[p])
        pins=authenticate([first])
        namespace=dict(subject.__dict__,ROOT=root,pins=pins,recipe={},
            args=NS(source_ref='1'*40,dll=None,build_manifest=None,resident_phase_commits=False),
            execution=NS(verify=lambda stage:None),reference=NS(frozen_sources=lambda recipe:None),
            verify_build=lambda *a:None,pin_sources=lambda ref,paths:authenticate(paths))
        if hasattr(subject,'ExecutedHelperWitness'):
            namespace['executed_sources']=subject.ExecutedHelperWitness(pins)
        main=next(n for n in ast.parse((HERE/'action_export.py').read_text()).body
                  if isinstance(n,ast.FunctionDef) and n.name=='main')
        node=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='verify')
        exec(compile(ast.Module([node],type_ignores=[]),str(HERE/'action_export.py'),'exec'),namespace)
        modules=patch.dict(sys.modules,{'partial_fixture_first':NS(__file__=str(first))})
        modules.start();self.addCleanup(modules.stop)
        return namespace['verify'],pins,late,committed

    def test_actual_adapter_closes_unsnapshotted_full_capture_without_missing_field_error(self):
        capture,full,calls=self.capture_adapter()
        self.assertTrue(all(not hasattr(full,k) for k in ('matrices','points','triangles')))
        result=capture.close()
        self.assertTrue(result['complete']);self.assertEqual(result['remaining_owned_resources'],0)
        self.assertEqual(calls,['pool-close'])
        self.assertTrue(all(getattr(full,k)=={} for k in ('clones','matrices','points','triangles')))

    def test_shadow_factory_failure_authenticates_new_committed_helpers_and_retains_witness(self):
        verify,pins,late,_=self.source_verifier();value=self.exporter(verify=verify)
        def broken():
            sys.modules['partial_fixture_late']=NS(__file__=str(late))
            raise EOFError('Truncated shadow stream')
        value.shadow_factory=broken
        with self.assertRaisesRegex(EOFError,'Truncated shadow stream'):value.run(1)
        result=subject.read(value.attempt/'END.json')
        self.assertEqual(result['cleanup_errors'],[])
        witness=result['final_source_witness']
        self.assertTrue(witness['complete']);self.assertEqual(witness['newly_authenticated_helpers'],['late.py'])
        self.assertEqual(set(witness['source_files']),{'first.py','late.py'})
        self.assertEqual(set(pins),{'first.py','late.py'})
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_missing_fields_on_active_snapshot_are_refused_before_pool_close(self):
        capture,full,calls=self.capture_adapter();full.phase=0
        with self.assertRaisesRegex(RuntimeError,'active pose'):capture.close()
        self.assertEqual(calls,[])
        self.assertFalse(hasattr(full,'matrices'))

    def test_existing_inconsistent_numeric_dictionary_is_not_discarded(self):
        capture,full,_=self.capture_adapter()
        full.matrices={};full.points={'unowned':[]};full.triangles={}
        with self.assertRaisesRegex(RuntimeError,'geometry dictionaries are inconsistent'):capture.close()
        self.assertEqual(full.points,{'unowned':[]})

    def test_new_uncommitted_helper_remains_a_final_source_failure(self):
        verify,pins,late,_=self.source_verifier();value=self.exporter(verify=verify)
        def broken():
            late.write_bytes(b'uncommitted helper\n')
            sys.modules['partial_fixture_late']=NS(__file__=str(late))
            raise EOFError('Truncated shadow stream')
        value.shadow_factory=broken
        with self.assertRaisesRegex(EOFError,'Truncated shadow stream'):value.run(1)
        result=subject.read(value.attempt/'END.json')
        self.assertFalse(result['final_source_witness']['complete'])
        self.assertIn('Uncommitted streamed-pool helper',result['final_source_witness']['error'])
        self.assertEqual(set(pins),{'first.py'})
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()

    def test_existing_exact_pin_cannot_change_even_when_normalized_source_is_committed(self):
        verify,pins,late,_=self.source_verifier();verify('before-construction');before=dict(pins)
        first=late.with_name('first.py');first.write_bytes(first.read_bytes().replace(b'\n',b'\r\n'))
        with self.assertRaisesRegex(RuntimeError,'helper bytes changed'):verify('after-construction')
        self.assertEqual(pins,before)

    def test_new_helpers_after_verified_construction_remain_refused(self):
        verify,pins,late,_=self.source_verifier();verify('before-construction');verify('after-construction')
        before=dict(pins);sys.modules['partial_fixture_late']=NS(__file__=str(late))
        with self.assertRaisesRegex(RuntimeError,'helper set changed after construction'):verify('final-close')
        self.assertEqual(pins,before)

    def test_final_source_witness_still_runs_when_cleanup_stop_guard_fails(self):
        verify,pins,_,_=self.source_verifier();value=self.exporter(verify=verify)
        def broken():
            value.stop_path.touch();raise EOFError('Truncated shadow stream')
        value.shadow_factory=broken
        with self.assertRaisesRegex(EOFError,'Truncated shadow stream'):value.run(1)
        result=subject.read(value.attempt/'END.json')
        self.assertTrue(result['final_source_witness']['complete'])
        self.assertEqual(result['final_source_witness']['source_files'],pins)
        self.assertTrue(any('STOP requested' in e for e in result['cleanup_errors']))
        self.assertFalse((self.folder/'progress.json').exists());self.assert_closed()


if __name__=='__main__':unittest.main()
