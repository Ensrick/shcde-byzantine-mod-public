"""Pure same-film transport-control guards; no Blender or asset loading."""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("samefilm_under_test", HERE/"samefilm_probe.py")
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


class PlanTests(unittest.TestCase):
    def test_matching_plan_uses_actual_order_for_identical_depth_offsets(self):
        called = []
        def planner(boxes, **kw):
            called.append((boxes, kw))
            return (NS(width=1536, height=100, placements=(("Bay0", 4, 4), ("White0", 100, 4))),)
        boxes = {"White0": (30, 40, 88, 92), "Bay0": (30, 40, 88, 92)}
        capture = NS(entry_views={"White0": ("horse_White", 0), "Bay0": ("horse_Bay", 0)},
                     max_pixels=2*1024*1024, _boxes=lambda entries: boxes)
        with patch.dict(sys.modules, {"view_batch": NS(plan_batches=planner)}):
            plan, keys = worker.matched_plan(capture)
        self.assertEqual(keys, ["Bay0", "White0"])
        self.assertEqual(called, [(boxes, dict(width=1536, max_pixels=2*1024*1024))])
        self.assertEqual(plan.placements[1], ("White0", 100, 4))

    def test_multiple_facings_and_groups_refused(self):
        c = NS(entry_views={"a": ("a", 0), "b": ("b", 1)})
        with patch.dict(sys.modules, {"view_batch": NS(plan_batches=lambda *a, **k: ())}):
            with self.assertRaises(ValueError): worker.matched_plan(c)
            c.entry_views = {"a": ("a", 0)}; c._boxes = lambda e: {}; c.max_pixels = 1
            with self.assertRaises(ValueError): worker.matched_plan(c)

    def test_exact_frozen_class_module_required(self):
        class TiledCapture: pass
        class Capture(TiledCapture): pass
        with patch.object(worker.inspect, "getfile", return_value=str(worker.FROZEN/"tiled_capture.py")):
            self.assertIs(worker.original_tiled(Capture()), TiledCapture)
        with patch.object(worker.inspect, "getfile", return_value=str(HERE/"view_batch.py")):
            with self.assertRaises(RuntimeError): worker.original_tiled(Capture())
        with self.assertRaises(RuntimeError): worker.original_tiled(NS())


class FieldTests(unittest.TestCase):
    def arrays(self):
        rgba=np.zeros((3, 4, 4), np.float32); rgba[1, 1:3]=(.25, .5, .75, 1)
        depth=np.full((3, 4), np.inf, np.float32); depth[1, 1:3]=30.123
        team=np.zeros((3, 4), np.float32)
        return rgba, depth, team

    def test_same_fields_and_background_infinity_give_exact_control(self):
        a=self.arrays(); r=worker.array_comparison(a, tuple(x.copy() for x in a))
        self.assertEqual(r["occupancy_changes"], 0)
        for key in ("rgb", "alpha", "team", "depth_metres", "depth_native_mm"):
            self.assertEqual(r[key]["changed"], 0)
            self.assertEqual(r[key]["maximum"], 0.)
        self.assertEqual(r["depth_metres"]["n"], 2)

    def test_real_field_differences_detected_and_native_rounding_matches(self):
        a=self.arrays(); b=tuple(x.copy() for x in a)
        b[0][1, 1, 3]=.5; b[1][1, 1]=30.125; b[2][1, 1]=.25
        r=worker.array_comparison(a, b)
        self.assertEqual(r["alpha"]["changed"], 1)
        self.assertEqual(r["team"]["maximum"], .25)
        self.assertEqual(r["depth_native_mm"]["maximum"], 2.)
        b[0][1, 2]=0
        self.assertEqual(worker.array_comparison(a,b)["occupancy_changes"],1)
        with self.assertRaises(ValueError): worker.array_comparison(a, (b[0][:2],b[1],b[2]))

    def test_geometry_receipt_detects_world_position_and_topology_changes(self):
        c=NS(points={"body": np.zeros((3,3))}, triangles={"body": np.array([[0,1,2]])},
             matrices={"body": np.eye(4)})
        original=worker.geometry_receipt(c)
        self.assertEqual(worker.geometry_receipt(c),original)
        c.points["body"][0,0]=.001
        self.assertNotEqual(worker.geometry_receipt(c),original)
        c.points["body"][0,0]=0; c.triangles["body"][0]=[2,1,0]
        self.assertNotEqual(worker.geometry_receipt(c),original)

    def test_state_receipt_detects_film_seed_transform_and_light_changes(self):
        body=NS(matrix_world=np.eye(4),hide_render=False,visible_camera=True,pass_index=100)
        light=NS(matrix_world=np.eye(4),hide_render=False,data=NS(energy=380.,type="AREA"))
        camera=NS(matrix_world=np.eye(4),data=NS(ortho_scale=12.,clip_start=.1,clip_end=3400.))
        scene=NS(render=NS(resolution_x=1536,resolution_y=200,resolution_percentage=100,
                           use_border=False,use_crop_to_border=False),
                 cycles=NS(samples=64,seed=0,use_animated_seed=False,use_adaptive_sampling=False,
                           use_denoising=False,filter_width=.75,device="GPU"))
        c=NS(tiles={"case":{"body":body}},tile_lights={"case":[light]},source_lights=[NS(hide_render=True)],
             cam=NS(cam=camera),s=scene)
        original=worker.render_state(c)
        self.assertEqual(worker.render_state(c),original)
        for obj,field,value in ((body,"pass_index",200),(light.data,"energy",220.),
                                (scene.render,"resolution_x",768),(scene.cycles,"seed",1)):
            old=getattr(obj,field);setattr(obj,field,value)
            self.assertNotEqual(worker.render_state(c),original);setattr(obj,field,old)
        body.matrix_world[0,3]=.001
        self.assertNotEqual(worker.render_state(c),original)


class SourceTests(unittest.TestCase):
    def test_token_precedes_native_and_array_imports_and_no_shader_edit(self):
        tree=ast.parse((HERE/"samefilm_probe.py").read_text(encoding="utf-8"))
        topimports=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom))]
        self.assertFalse(any(any(a.name in {"bpy","numpy","view_batch","source_refs"} for a in n.names)
                             for n in topimports if isinstance(n,ast.Import)))
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        gate=next(n.lineno for n in ast.walk(main) if isinstance(n,ast.Call)
                  and isinstance(n.func,ast.Name) and n.func.id=="await_start")
        for n in ast.walk(main):
            if isinstance(n,ast.Import) and any(a.name in {"bpy","numpy"} for a in n.names):
                self.assertGreater(n.lineno,gate)
        calls=[ast.unparse(n.func) for n in ast.walk(main) if isinstance(n,ast.Call)]
        self.assertIn("frozen.batch", calls);self.assertIn("capture.batch_faces",calls)
        self.assertNotIn("bpy.ops.render.render",calls)
        self.assertNotIn("bpy.ops.wm.save_as_mainfile",calls)


if __name__ == "__main__": unittest.main()
