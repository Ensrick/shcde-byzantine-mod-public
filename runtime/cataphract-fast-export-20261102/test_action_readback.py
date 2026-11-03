"""Action handshake/entry policy controls; fake engine, not native pose proof."""
import copy
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import action_readback as subject
from test_pool_readback import compositor_fixture,FakeManager,ID


def fixture():
    cap,_=compositor_fixture();cap.native_cfg={"canvas":{"width":2,"height":2}}
    cap.sources={"body":ID(88,data=ID(89))};cap._slots=[dict(objects=[NS(hide_render=True)],lights=[])]
    main=("owned-fixture.blend",((cap.s.name,cap.s.as_pointer()),))
    proof=dict(main_identity=main,source_ref="a"*40,action="lance_walk",source_guard=dict(
        original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True,
        maximum_snapshot_error_m=0.,source={"sha256":"b"*64},native_canvas=dict(width=2,height=2)),
        image_bookend=dict(initial_image_count=1,packed_image_count=1,node_binding_trees=1,
            packed_payload_bytes_hashed=100,unknown_graphs=[],graph_inventory=dict(inventory_complete=True,overflow_kinds=[],binding_trees=1)),
        execution_inputs=dict(schema="cat-execution-inputs/1",source_ref="a"*40,action="lance_walk",
            files=[dict(bytes=100,normalized_sha256="c"*64,committed_normalized_sha256="c"*64)]))
    return cap,proof,main


class ActionTests(unittest.TestCase):
    def backend(self):
        cap,proof,main=fixture();FakeManager.instances=[]
        bpy=NS(data=NS(filepath=main[0],scenes=[cap.s]),events=cap._events)
        with patch('pool_readback.CyclesReadback',FakeManager),patch.dict(sys.modules,{"bpy":bpy,"cycles":NS()}):
            backend=subject.ActionPoolReadback(cap,"pbr2x",lambda:cap._events.append("heavy_guard"),proof)
        backend.manager._check=lambda:None
        backend.manager._busy=False;backend.manager._job=None;backend.manager._fields=None
        return backend,cap

    def test_entry_requires_real_structured_hash_inventory_identity_evidence(self):
        for fault in ("bare","source","error","image","graph","hash","ref","main","canvas"):
            cap,proof,main=fixture()
            if fault=="bare":proof=True
            elif fault=="source":proof['source_guard']={"preserved":True}
            elif fault=="error":proof['source_guard']['maximum_snapshot_error_m']=False
            elif fault=="image":proof['image_bookend']['packed_payload_bytes_hashed']=0
            elif fault=="graph":proof['image_bookend']['graph_inventory']['overflow_kinds']=['trees']
            elif fault=="hash":proof['execution_inputs']['files'][0]['committed_normalized_sha256']='d'*64
            elif fault=="ref":proof['execution_inputs']['source_ref']='d'*40
            elif fault=="main":proof['main_identity']=('foreign',())
            else:proof['source_guard']['native_canvas']['width']=3
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):subject.validate_entry(proof,cap,main)
        cap,proof,main=fixture();subject.validate_entry(proof,cap,main)

    def test_one_manager_three_poses_heavy_guard_once_after_parked_transitions(self):
        backend,cap=self.backend()
        with backend:
            backend.render("pbr2x",(4,3))
            for frame in (97,96):
                backend.begin_pose(frame)
                self.assertTrue(backend.parked)
                with self.assertRaisesRegex(RuntimeError,"parked"):backend.render("pbr2x",(4,3))
                cap.phase=frame;backend.end_pose(frame);backend.render("pbr2x",(4,3))
            self.assertNotIn("heavy_guard",cap._events)
            self.assertEqual(cap._events.count("manager.enter"),1)
            self.assertNotIn("manager.restore",cap._events)
        self.assertEqual(cap._events.count("heavy_guard"),1)
        self.assertEqual(cap._events.count("manager.restore"),1)
        self.assertEqual(backend.record['pose_transitions'],2)
        self.assertTrue(backend.record['lifecycle_scope'].startswith('One action'))
        self.assertIsNone(cap.render_backend)
        elapsed=backend.record['action_scope_seconds'];backend.close();self.assertEqual(backend.record['action_scope_seconds'],elapsed)

    def test_busy_visible_foreign_source_and_nonfinite_transition_refuse_before_parking(self):
        for fault in ("busy","visible","source","frame"):
            backend,cap=self.backend();backend.__enter__()
            if fault=="busy":backend.manager._busy=True
            elif fault=="visible":cap._slots[0]['objects'][0].hide_render=False
            elif fault=="source":cap.sources['body'].data=ID(90)
            with self.subTest(fault=fault),self.assertRaises(RuntimeError):backend.begin_pose(float('nan') if fault=="frame" else 97)
            self.assertFalse(backend.parked)
            backend.manager._busy=False;cap._slots[0]['objects'][0].hide_render=True;cap.sources['body'].data=ID(89)
            backend.close()

    def test_wrong_ready_frame_and_unannounced_phase_change_refuse(self):
        backend,cap=self.backend();backend.__enter__();backend.begin_pose(97)
        cap.phase=97
        with self.assertRaises(RuntimeError):backend.end_pose(96)
        self.assertTrue(backend.parked);backend.end_pose(97)
        cap.phase=96
        with self.assertRaises(RuntimeError):backend.render("pbr2x",(4,3))
        cap.phase=97;backend.close()

    def test_exception_while_parked_still_runs_final_source_policy_before_release(self):
        backend,cap=self.backend()
        with self.assertRaisesRegex(ValueError,"snapshot failed"):
            with backend:
                backend.begin_pose(97);cap.phase=97
                raise ValueError('snapshot failed')
        self.assertTrue(backend.closed);self.assertEqual(cap._events.count('heavy_guard'),1)

    def test_action_worker_is_explicit_and_preserves_catalog_injection(self):
        path=Path(__file__).with_name('action_readback_probe.py')
        spec=importlib.util.spec_from_file_location('action_worker_subject',path);worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
        calls=[];catalog=object()
        with patch.dict(sys.modules,{'hybrid_batch_probe':NS(main=lambda **kw:calls.append(kw))}):worker.main(catalog_factory=catalog)
        self.assertEqual(len(calls),1);self.assertEqual(calls[0]['backend_scope_lifetime'],'action')
        self.assertIs(calls[0]['catalog_factory'],catalog);self.assertIs(calls[0]['backend_scope_factory'],subject.ActionPoolReadback)


if __name__=="__main__":unittest.main()
