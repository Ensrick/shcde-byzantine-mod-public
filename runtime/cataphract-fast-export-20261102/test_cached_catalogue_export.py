"""Actual maintained staging arm; named fake native/render/ownership boundaries."""
import ast
from collections import namedtuple
import copy
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
import weakref
from unittest.mock import patch

import numpy as np

import cached_catalogue_export as subject
from exact_packet_store import ExactPacketStore
from pending_packet_publications import DeferredPacketPublications
from native_packet import encode
from test_compact_packet_keys import fixture as snapshot_fixture, reseal, sha


class MatrixBoundary:
    def __matmul__(self, value): return self
    @staticmethod
    def Translation(value): return MatrixBoundary()


def maintained_arm():
    path=Path(subject.__file__).with_name("hybrid_batch.py")
    tree=ast.parse(path.read_text())
    pool=next(row for row in tree.body if isinstance(row,ast.ClassDef) and row.name=="_Pool")
    method=next(row for row in pool.body if isinstance(row,ast.FunctionDef) and row.name=="_render_arm")
    module=ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[]))
    namespace=dict(np=np,time=time,Matrix=MatrixBoundary,
        set_changed_scalar=lambda ob,key,value:setattr(ob,key,value),context_clip_end=lambda *a:3400.,
        tile_translation=lambda *a:None,bpy=NS(context=NS(view_layer=NS(update=lambda:None))))
    exec(compile(module,str(path),"exec"),namespace)
    return namespace["_render_arm"]


class Plan:
    width,height=16,8
    placements=(("A__3",0,0),("B__3",8,0))
    @property
    def pixels(self):return self.width*self.height


class PixelBoundary:
    def __init__(self,cap):self.cap=cap
    def set(self,scale):self.cap.events.append("pixel_set_"+str(scale))
    def restore(self):self.cap.events.append("pixel_restored")


class FakeBackend:
    engine_id="CACHED_TEST_ENGINE"
    def __init__(self,cap,mode,pre_close):
        self.cap,self.guard=cap,pre_close;self.closed=False;self.calls=0
        self.record=dict(complete=False)
    def __enter__(self):self.cap.render_backend=self;return self
    def validate(self,arm):
        assert self.cap.render_backend is self and not self.closed and arm=="pbr2x"
    def render(self,arm,extent):
        self.validate(arm);self.calls+=1;self.cap.events.append("actual_render_boundary")
        width,height=extent
        rgba=np.zeros((height,width,4),np.float32)
        for px in (2,10):rgba[2,px]=(.2,.1,.05,1.)
        fields=namedtuple("Fields","rgba aid team weight")(rgba,np.full((height,width),3.,np.float32),
            np.full((height,width),.25,np.float32),np.ones((height,width),np.float32))
        return fields,dict(complete=True)
    def close(self):
        self.guard();self.closed=True;self.cap.render_backend=None;self.record["complete"]=True
    def __exit__(self,*args):self.close()


class Cap(subject.CachedPacketStreamMixin):
    _render_arm=maintained_arm()
    def __init__(self,snapshot):
        self.input=snapshot;self.phase=96;self._closed=False;self.events=[]
        self.max_contexts=2;self.max_pixels=128;self.tile_width=16;self.mask_mode="native"
        self._pool_module=NS(PixelScale=PixelBoundary,plan_batches=lambda *a,**k:(Plan(),))
        self.entry_views={"A__3":("A",3),"B__3":("B",3)}
        self.cam=NS(W=8,H=8,ppm=114.74,R=np.array([1.,0.,0.],np.float64),cam=NS(data=NS(ortho_scale=1.,clip_end=10.)))
        self.native_cfg=dict(canvas=dict(width=4,height=4));self.original_clip_end=10.
        self.s=NS(render=NS(engine=FakeBackend.engine_id,threads=2,resolution_x=8,resolution_y=8),
            cycles=NS(device="GPU",samples=64,use_denoising=False,use_adaptive_sampling=False))
        self.fields=NS(mute=True,file_slots=[NS(path=name) for name in ("zaid","team","weight")])
        self.out=NS(file_slots=[NS(path="rgba")]);self.render_backend=None
        self.clones={};self.source_lights=[];self.source_light_matrices=[];self.tile_geometry={};self._render_calls=0
        self._slots=[];self.tiles={}
        for slot in range(2):
            ob=NS(hide_render=True,visible_camera=True,pass_index=0,material_slots=[])
            self._slots.append(dict(objects=[ob],lights=[],pieces=dict(body=NS(facing_anchor="body",camera_visible=True))))
            self.tiles[slot]=dict(body=ob)
        self.encode=encode
    def _boxes(self,entries):return {entry:(4,4,4,4) for entry in entries}
    def restore_single(self):self.events.append("restored_single")
    def _field_layout(self,saved=None):
        self.events.append("layout_restored" if saved is not None else "layout_staged")
        return ("original_layout",)
    def _stage_pool(self,group):self.events.append("pool_staged")
    def _facing_matrices(self,face):return dict(body=MatrixBoundary())
    def _assign(self,ob,piece,matrix):ob.matrix_world=matrix
    def assert_render_isolation(self):self.events.append("isolation_checked")
    def stage(self,name,**data):self.events.append(name)
    def stats(self):return dict(actual_render_calls=self._render_calls)


class CacheExportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.store=ExactPacketStore(self.root/"cache");self.ordinal=0

    def setup_stream(self,*,change=False,maximum=64*2**20):
        self.ordinal+=1;snapshot=snapshot_fixture()
        if change:
            snapshot.bundle.manifest["fields"]["materials"]["A_mat"]["settings"]["roughness"]=.7;reseal(snapshot)
        cap=Cap(snapshot)
        pending=DeferredPacketPublications(self.store,self.root/("pending_"+str(self.ordinal)))
        cache=subject.PacketCacheSession(cap,self.store,pending,renderer_semantics=sha("real-arm-fake-native-boundary"),
            encoder_semantics=sha("maintained-encode"),max_batch_bytes=maximum)
        backend=subject.cached_backend_class(FakeBackend)(cap,"pbr2x",lambda:None,packet_cache=cache)
        return cap,cache,backend

    def run_stream(self,cap,cache,backend,consume=None):
        rows=[]
        # This only emulates native receipt extraction. Staging/crop/encoding
        # below execute the ACTUAL maintained _render_arm and native encoder.
        with patch.object(subject,"actual_render_state",side_effect=lambda s:copy.deepcopy(cache.keys.render_template)):
            with backend:
                stats=cap.stream_cached_packets(consume or (lambda *args:rows.append(args)),cache)
        return rows,stats

    def close_publish(self,cap,cache):
        cap._closed=True;cap.input.closed=True
        receipt=dict(complete=True,remaining_owned_ids=0)
        return cache.publish_closed(pool_cleanup=receipt,source_cleanup=receipt,producer_ref="a"*40)

    def test_actual_staging_arm_cold_render_then_closed_publish_and_exact_hit(self):
        cap,cache,backend=self.setup_stream();rows,stats=self.run_stream(cap,cache,backend)
        self.assertEqual((backend.calls,cap._render_calls,stats["views"]),(1,1,2))
        self.assertLess(cap.events.index("isolation_checked"),cap.events.index("pre_render"))
        self.assertLess(cap.events.index("pre_render"),cap.events.index("packet_cache_miss"))
        self.assertLess(cap.events.index("packet_cache_miss"),cap.events.index("actual_render_boundary"))
        self.assertEqual(list(self.store.root.iterdir()),[self.store.root/"CACHE.json"])
        self.assertTrue(all(len(row)==4 and row[3]["raw_fields_available"] is False for row in rows))
        self.assertFalse(stats["fresh_unit_qualified"]);self.assertTrue(cap.fields.mute)
        self.assertEqual(len(self.close_publish(cap,cache)),2)
        hit,hcache,hbackend=self.setup_stream();other,hstats=self.run_stream(hit,hcache,hbackend)
        self.assertEqual((hbackend.calls,hit._render_calls,hstats["cache_hits"]),(0,0,1))
        self.assertEqual([row[:3] for row in rows],[row[:3] for row in other])
        self.assertTrue(all(row[3]["cache_hit"] for row in other))
        self.assertIn("pixel_restored",hit.events);self.assertIn("layout_restored",hit.events)

    def test_changed_hidden_context_invalidates_complete_batch(self):
        cap,cache,backend=self.setup_stream();self.run_stream(cap,cache,backend);self.close_publish(cap,cache)
        changed,other,other_backend=self.setup_stream(change=True)
        rows,stats=self.run_stream(changed,other,other_backend)
        self.assertEqual((other_backend.calls,stats["cache_misses"],len(rows)),(1,1,2))
        self.assertFalse(any(row[3]["cache_hit"] for row in rows))

    def test_partial_hit_renders_whole_batch_then_publishes_existing_key_idempotently(self):
        cap,cache,backend=self.setup_stream();self.run_stream(cap,cache,backend)
        name=next(iter(cache.pending._entries));value,packet=cache.pending._packet(name)
        self.store.publish(value["key"],packet,dict(schema="cat-packet-cache-proof/1",complete=True,
            inputs_verified=True,source_verified=True,ownership_closed=True,packet_sha256=value["sha256"],
            dependency_sha256=name,producer_ref="a"*40))
        other,session,engine=self.setup_stream();rows,stats=self.run_stream(other,session,engine)
        self.assertEqual((engine.calls,stats["cache_misses"],len(rows)),(1,1,2))
        self.assertTrue(all(not row[3]["cache_hit"] for row in rows))
        publications=self.close_publish(other,session)
        self.assertEqual(sorted(row["publication"]["reused"] for row in publications),[False,True])

    def test_previous_cropped_arrays_are_released_before_next_native_film(self):
        cap,cache,backend=self.setup_stream();refs=[]
        class First(Plan):placements=(("A__3",0,0),)
        class Second(Plan):placements=(("B__3",8,0),)
        cap._pool_module.plan_batches=lambda *a,**k:(First(),Second())
        def observed_encode(rgba,depth,team,origin):
            refs.extend(weakref.ref(value) for value in (rgba,depth,team))
            return encode(rgba,depth,team,origin)
        cap.encode=observed_encode
        original=FakeBackend.render
        def observed_render(engine,arm,extent):
            if engine.calls==1:self.assertTrue(refs and all(ref() is None for ref in refs))
            return original(engine,arm,extent)
        with patch.object(FakeBackend,"render",observed_render):self.run_stream(cap,cache,backend)
        self.assertEqual(backend.calls,2)
        self.assertTrue(all(ref() is None for ref in refs))

    def test_corrupt_existing_packet_refuses_before_render_or_emission(self):
        cap,cache,backend=self.setup_stream();self.run_stream(cap,cache,backend);self.close_publish(cap,cache)
        packet=next(self.store.root.glob("*/*/payload.bin"));raw=bytearray(packet.read_bytes());raw[-1]^=1;packet.write_bytes(raw)
        other,session,engine=self.setup_stream();emitted=[]
        with self.assertRaisesRegex(ValueError,"SHA256 differs"):
            self.run_stream(other,session,engine,lambda *args:emitted.append(args))
        self.assertEqual((engine.calls,emitted),(0,[]));self.assertTrue(session.failed)
        self.assertIn("pixel_restored",other.events)

    def test_no_publication_before_every_actual_close_or_after_callback_failure(self):
        cap,cache,backend=self.setup_stream();self.run_stream(cap,cache,backend)
        receipt=dict(complete=True,remaining_owned_ids=0)
        with self.assertRaisesRegex(RuntimeError,"closure required"):
            cache.publish_closed(pool_cleanup=receipt,source_cleanup=receipt,producer_ref="a"*40)
        cap._closed=True
        with self.assertRaises(RuntimeError):cache.publish_closed(pool_cleanup=receipt,source_cleanup=receipt,producer_ref="a"*40)
        cap.input.closed=True
        with self.assertRaises(RuntimeError):cache.publish_closed(pool_cleanup=dict(receipt,complete=False),source_cleanup=receipt,producer_ref="a"*40)
        self.assertEqual(list(self.store.root.iterdir()),[self.store.root/"CACHE.json"])
        other,session,engine=self.setup_stream()
        def fail(*args):raise ValueError("packet sink failed")
        with self.assertRaisesRegex(ValueError,"sink failed"):self.run_stream(other,session,engine,fail)
        self.assertTrue(session.failed);self.assertFalse(session.busy)
        with self.assertRaises(RuntimeError):self.close_publish(other,session)

    def test_hit_memory_bound_and_unbridged_pose_refuse_without_gpu(self):
        cap,cache,backend=self.setup_stream();self.run_stream(cap,cache,backend);self.close_publish(cap,cache)
        other,session,engine=self.setup_stream(maximum=1)
        with self.assertRaisesRegex(RuntimeError,"memory admission"):self.run_stream(other,session,engine)
        self.assertEqual(engine.calls,0)
        other,session,engine=self.setup_stream();other.input.phase=97
        with self.assertRaisesRegex(ValueError,"unbridged pose"):self.run_stream(other,session,engine)
        self.assertEqual(engine.calls,0)

    def test_body_and_restoration_failures_are_both_preserved(self):
        cap,cache,backend=self.setup_stream()
        original=cap.restore_single
        def restore():
            if "actual_render_boundary" in cap.events:raise RuntimeError("restore failed")
            original()
        cap.restore_single=restore
        with self.assertRaises(BaseExceptionGroup) as caught:
            self.run_stream(cap,cache,backend,lambda *args:(_ for _ in ()).throw(ValueError("sink failed")))
        self.assertEqual([str(error) for error in caught.exception.exceptions],["sink failed","restore failed"])
        self.assertTrue(cache.failed)


if __name__=="__main__":unittest.main()
