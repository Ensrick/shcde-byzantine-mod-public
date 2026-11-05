"""Maintained render-arm integration; fake Blender context/backend, real crop.

The pinned old method must fail the same owned-layer expectation that passes
the current method. Native transform evaluation is qualified separately.
"""
import ast
from contextlib import contextmanager
import hashlib
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np
from test_hybrid_batch import capture, Object, FakeMatrix, pool, view

BASELINE_REF = "fe42aa14f2609445bbb5b6fb054723a9dfd5dc7c"
BASELINE_PATH = "runtime/cataphract-fast-export-20261102/hybrid_batch.py"
BASELINE_SHA256 = "05395c834bb1f311b3b4f87af5b2fce1f518b4e56558d878937aa48577670833"


def fixture(directory, *, fail_update=False, wrong_override=False, caller_owned=False):
    cap = capture(directory, selected=["horse_Bay"], max_contexts=1, tile_width=64)
    cap.snapshot(96)
    obj = Object(cap.clones["body"].data.copy()); obj.material_slots[0].link = "DATA"
    light = NS(hide_render=True, matrix_world=np.eye(4))
    cap._slots = [dict(objects=[obj], lights=[light])]
    cap.tiles, cap.tile_lights = {0:{"body":obj}}, {0:[light]}
    cap.s.cycles = NS(device="GPU", samples=64, use_denoising=False, use_adaptive_sampling=False)
    cap.cam.right, cap.cam.up, cap.cam.d = np.array([1.,0.,0.]), np.array([0.,1.,0.]), np.array([0.,0.,1.])
    cap.out = NS(file_slots=[NS(path="")])
    cap.fields = NS(file_slots=[NS(path="") for _ in range(3)], mute=True)
    entry = next(iter(cap.entry_views)); boxes = {entry:(10,12,6,6)}
    cap._slots[0]["pieces"] = {piece.key:piece for piece in cap.render_catalog.pieces("horse_Bay",entry)}
    plan = view.plan_batches(boxes, width=64, max_pixels=1024)[0]
    rgba = np.zeros((plan.height,plan.width,4),np.float32); _,px,py = plan.placements[0]
    rgba[py+1:py+5,px+1:px+5] = [.2,.3,.4,1.]
    weight = rgba[:,:,3].copy(); fields = NS(rgba=rgba,aid=weight*5,weight=weight,team=weight*.4)
    events, stages = [], []
    def owned_update():
        events.append("owned_update")
        if fail_update: raise RuntimeError("injected owned layer failure")
    owned_layer = NS(as_pointer=lambda:102,update=owned_update)
    cap.s.as_pointer = lambda:101; cap.s.view_layers = [owned_layer]
    factory = NS(as_pointer=lambda:201)
    factory_layer = NS(as_pointer=lambda:202,update=lambda:events.append("factory_update"))
    context = NS(scene=cap.s if caller_owned else factory,
                 view_layer=owned_layer if caller_owned else factory_layer)
    original = context.scene, context.view_layer
    @contextmanager
    def override(**values):
        before = context.scene, context.view_layer
        context.scene = factory if wrong_override else values["scene"]
        context.view_layer = values["view_layer"]
        try: yield
        finally: context.scene, context.view_layer = before
    context.temp_override = override
    def render(arm,extent):
        if events != ["owned_update"]: raise AssertionError("Owned layer must be evaluated before backend")
        if (context.scene,context.view_layer) != original: raise AssertionError("Caller context must restore before backend")
        events.append("backend"); return fields,{}
    cap.render_backend = NS(engine_id="OWNED_DIRECT",validate=lambda arm:None,render=render)
    cap.s.render.engine = "OWNED_DIRECT"
    cap.stage = lambda name,**metadata:stages.append((name,metadata))
    runtime = NS(context=context,ops=NS(render=NS(render=lambda:(_ for _ in ()).throw(AssertionError("Stock render forbidden")))))
    return NS(cap=cap,obj=obj,entry=entry,boxes=boxes,plan=plan,runtime=runtime,events=events,
        stages=stages,original=original,fields=fields)


def baseline_arm(runtime):
    root = Path(__file__).resolve().parents[2]
    raw = subprocess.run(["git","-C",str(root),"show",BASELINE_REF+":"+BASELINE_PATH],
        capture_output=True,check=True,timeout=5,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)).stdout
    if hashlib.sha256(raw).hexdigest() != BASELINE_SHA256: raise AssertionError("Pinned old production source changed")
    tree = ast.parse(raw.decode("utf8")); cls = next(v for v in tree.body if isinstance(v,ast.ClassDef) and v.name == "_Pool")
    method = next(v for v in cls.body if isinstance(v,ast.FunctionDef) and v.name == "_render_arm")
    namespace = dict(vars(pool),bpy=runtime)
    exec(compile(ast.Module(body=[method],type_ignores=[]),BASELINE_PATH+"@"+BASELINE_REF,"exec"),namespace)
    return namespace["_render_arm"]


class RenderArmContextTests(unittest.TestCase):
    def invoke(self,value,method=None):
        with patch.object(pool,"bpy",value.runtime):
            return (method or pool._Pool._render_arm)(value.cap,value.plan,value.boxes,"pbr2x",{value.entry:0})

    def test_pinned_old_production_path_fails_owned_layer_expectation(self):
        with tempfile.TemporaryDirectory() as directory:
            value=fixture(directory)
            with self.assertRaisesRegex(AssertionError,"Owned layer must be evaluated"):
                self.invoke(value,baseline_arm(value.runtime))
            self.assertEqual(value.events,["factory_update"])

    def test_maintained_path_updates_owned_layer_restores_context_and_preserves_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            value=fixture(directory); source=value.cap.sources["body"].data
            source_fields=(list(source.materials),list(source.uvs),list(source.normals))
            result,report=self.invoke(value)
            self.assertEqual(value.events,["owned_update","backend"])
            self.assertEqual((value.runtime.context.scene,value.runtime.context.view_layer),value.original)
            self.assertEqual([name for name,_ in value.stages],["pre_render","post_render","after_field_read"])
            context=value.stages[0][1]["context_update"]
            self.assertEqual(context,dict(before=dict(scene=201,view_layer=202),
                effective=dict(scene=101,view_layer=102),after=dict(scene=201,view_layer=202),
                owned=dict(scene=101,view_layer=102)))
            expected=FakeMatrix.Translation(view.tile_translation(value.cap.cam,value.boxes[value.entry],
                value.plan.placements[0][1:],(value.plan.width,value.plan.height),0.))@value.cap._native_face_matrices[0]["body"]
            np.testing.assert_array_equal(value.obj.matrix_world,expected)
            np.testing.assert_array_equal(result[value.entry]["depth"][1:5,1:5],5.)
            np.testing.assert_array_equal(result[value.entry]["team"][1:5,1:5],np.float32(.4))
            self.assertEqual((list(source.materials),source.uvs,source.normals),source_fields)
            self.assertEqual(report["transport"],"direct")

    def test_owned_caller_context_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            value=fixture(directory,caller_owned=True);self.invoke(value)
            context=value.stages[0][1]["context_update"]
            self.assertEqual(context["before"],context["effective"])
            self.assertEqual(context["before"],context["after"])

    def test_scoped_update_failure_restores_context_and_blocks_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            value=fixture(directory,fail_update=True)
            with self.assertRaisesRegex(RuntimeError,"injected owned layer"):self.invoke(value)
            self.assertEqual(value.events,["owned_update"])
            self.assertEqual((value.runtime.context.scene,value.runtime.context.view_layer),value.original)
            self.assertEqual(value.stages,[])

    def test_wrong_effective_scope_refuses_before_update_or_backend(self):
        with tempfile.TemporaryDirectory() as directory:
            value=fixture(directory,wrong_override=True)
            with self.assertRaisesRegex(RuntimeError,"owned Scene/view layer"):self.invoke(value)
            self.assertEqual(value.events,[])
            self.assertEqual((value.runtime.context.scene,value.runtime.context.view_layer),value.original)


if __name__ == "__main__":unittest.main()
