"""Pure authored scalar/RNA doubles; no bpy, source assets, native arrays or render.

Only the actual named witness definitions are AST-loaded from candidate source.
The persistent-join reader is an explicit empty-field double. This qualifies
budget admission and unchanged traversal, never native full-input fidelity.
"""
import ast
import copy
from dataclasses import dataclass, FrozenInstanceError
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace as NS
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/"runtime/cataphract-fast-export-20261102").is_dir())
FAST = ROOT/"runtime/cataphract-fast-export-20261102"
TWO, FOUR = 2*2**20, 4*2**20
BASELINE_REF = "058b22c8e55dcf2c0c516ab8a29f942f5ff307eb"
BASELINE_SHA = {
    "catalogue_repeat_probe.py": "280496802b135664a7fbc495411f1803a7f759164125f1cbdb080448ecf87850",
    "actor_film_witness.py": "40b42eb82399ecbcbf6c687f617922b9fd33725756e0b3d24f195b9c2fc3c4eb",
}


def need(ok, message):
    if not ok: raise RuntimeError(message)


def definition(path, name):
    source = path if type(path) is bytes else path.read_text()
    return next(n for n in ast.parse(source).body if getattr(n, "name", None) == name)


@lru_cache(maxsize=2)
def baseline_source(filename):
    # Publication replaces live FAST helpers; the baseline is this exact commit.
    sys.path.insert(0, str(FAST))
    from execution_inputs import git_blob
    raw = git_blob(ROOT, BASELINE_REF, "runtime/cataphract-fast-export-20261102/"+filename)
    need(hashlib.sha256(raw).hexdigest() == BASELINE_SHA[filename], "Immutable helper baseline SHA differs")
    return raw


repeat = ModuleType("_full30_repeat_test_boundary")
repeat.__dict__.update(dataclass=dataclass, hashlib=hashlib, json=json, need=need)
sys.modules[repeat.__name__] = repeat  # dataclass resolves this authored module.
for name in ("StagedInputWitness", "staged_input_witness"):
    tree = ast.Module(body=[definition(HERE/"catalogue_repeat_probe.py", name)], type_ignores=[])
    exec(compile(tree, str(HERE/"catalogue_repeat_probe.py"), "exec"), repeat.__dict__)
spec = ModuleType("_full30_film_test_boundary")
spec.__file__ = str(HERE/"actor_film_witness.py")
exec(compile((HERE/"actor_film_witness.py").read_bytes(), spec.__file__, "exec"), spec.__dict__)


def identity(pointer, **values):
    return NS(as_pointer=lambda: pointer, session_uid=pointer+100, **values)


def fixture(*, padding=0):
    matrix = lambda: [[float(i == j) for j in range(4)] for i in range(4)]
    mesh = identity(1, name="empty-authored-mesh", vertices=[], edges=[], loops=[], polygons=[],
                    uv_layers=[], attributes=[])
    ob = identity(2, name="authored", type="MESH", data=mesh, hide_render=False,
        material_slots=[], matrix_world=matrix(), parent=None, constraints=[], modifiers=[],
        color=[1., 1., 1., 1.], users_collection=(),
        light_linking=NS(receiver_collection=None, blocker_collection=None))
    for key in ("hide_viewport", "visible_camera", "visible_shadow", "visible_diffuse", "visible_glossy",
                "visible_transmission", "visible_volume_scatter", "is_holdout", "is_shadow_catcher"):
        setattr(ob, key, False)
    ob.pass_index = 0
    mesh.materials = []
    source = identity(6, matrix_world=matrix(), users_collection=(), light_linking=ob.light_linking)
    clone = identity(7, data=mesh, matrix_world=matrix(), users_collection=(), light_linking=ob.light_linking)
    render = NS(engine="CYCLES", resolution_x=1536, resolution_y=326, resolution_percentage=100,
        use_border=False, use_crop_to_border=False, threads_mode="FIXED", threads=2,
        use_compositing=True, use_sequencer=False, use_persistent_data=False,
        film_transparent=True, use_motion_blur=False, pixel_aspect_x=1., pixel_aspect_y=1.)
    cycles = NS(device="GPU", samples=64, seed=0, use_animated_seed=False, use_adaptive_sampling=False,
        use_denoising=False, shading_system=False, filter_width=1., pixel_filter_type="BOX")
    dof = NS(use_dof=False, focus_distance=1., aperture_fstop=1., aperture_blades=0,
             aperture_rotation=0., aperture_ratio=1., focus_object=None)
    camera_data = identity(8, type="ORTHO", ortho_scale=1., clip_start=.1, clip_end=100.,
        lens=50., sensor_fit="AUTO", sensor_width=36., sensor_height=24., shift_x=0., shift_y=0., dof=dof)
    camera = identity(9, data=camera_data, matrix_world=matrix())
    scene = identity(10, objects=[ob], camera=camera, render=render, cycles=cycles,
        frame_current=0, frame_subframe=0., view_layers=[identity(11)],
        world=identity(12, use_nodes=False, color=[0., 0., 0.], node_tree=None))
    keys = tuple("case_"+str(i) for i in range(74))
    cap = NS(full_source=True, phase=0, max_contexts=30, render_keys=keys, s=scene,
        cam=NS(W=1536, H=326, ppm=57.37, px=768., py=163.,
               right=[1.,0.,0.], up=[0.,1.,0.], d=[0.,0.,1.]),
        sources={"body":source}, clones={"body":clone}, matrices={"body":matrix()},
        coordinates={}, coordinate_matrices={}, images=NS(keys={}),
        _slots=[dict(objects=[ob])], tile_geometry={"body":(mesh,None,None)})
    calls = []
    cap._preflight_meshes = lambda meshes, **options: calls.append("preflight")
    plan = NS(width=1536, height=326,
        placements=tuple((key+"__face_5", i, 0) for i, key in enumerate(keys[44:])))
    boxes = {row[0]:(0,0,1,1) for row in plan.placements}
    def base(cap, *, max_bytes=TWO):
        calls.append(("base", max_bytes))
        return repeat.StagedInputWitness(dict(render={name:getattr(cap.s.render,name) for name in
            ("engine","use_compositing","use_sequencer","use_persistent_data")},
            cycles={}, padding="x"*padding), dict(objects=1), max_bytes=max_bytes)
    def fields(mesh): calls.append("fields"); return {}
    return NS(cap=cap, plan=plan, boxes=boxes, base=base, fields=fields, calls=calls)


class FullGroupWitnessTests(unittest.TestCase):
    def film(self, value, **options):
        join = ModuleType("persistent_join")
        join.BUILTINS, join.LAYOUT = set(), {}
        join.field_schema = lambda mesh: ("empty-authored-schema",)
        join.fields = lambda mesh: {}
        join.fetch = join.attribute = lambda *args: (_ for _ in ()).throw(AssertionError("Unexpected numeric read"))
        with patch.dict(sys.modules, catalogue_repeat_probe=repeat, persistent_join=join), \
                patch.object(repeat, "staged_input_witness", value.base):
            return spec.film_witness(value.cap,value.plan,value.boxes,np=NS(),
                fields_fn=value.fields,shader_fn=lambda material: "a"*64,**options)

    def test_default_two_mib_rejects_and_four_accepts_same_detached_value(self):
        value = dict(padding="x"*(TWO+32), observed=1)
        with self.assertRaisesRegex(RuntimeError,"exceeds2MiB"):
            repeat.StagedInputWitness(value,{})
        first = repeat.StagedInputWitness(value,{"objects":30},max_bytes=FOUR)
        self.assertEqual(first.max_bytes,FOUR)
        value["observed"] = 2
        self.assertEqual(json.loads(first.raw)["observed"],1)
        with self.assertRaises(FrozenInstanceError): first.max_bytes = TWO
        second = repeat.StagedInputWitness(value,dict(first.populations),max_bytes=first.max_bytes)
        self.assertEqual(first.compare(second)["changed_fields"],1)
        self.assertFalse(first.compare(second)["observed_equal"])
        with self.assertRaisesRegex(RuntimeError,"exceeds2MiB"):
            repeat.StagedInputWitness(json.loads(first.raw),dict(first.populations))
        with self.assertRaisesRegex(RuntimeError,"exceeds4MiB"):
            repeat.StagedInputWitness({"padding":"x"*FOUR},{},max_bytes=FOUR)

    def test_only_exact_two_or_four_mib_are_admitted_before_serialization_or_rna(self):
        class NativeReadForbidden:
            def __getattr__(self,name): raise AssertionError("RNA touched: "+name)
        for limit in (True,False,None,0,TWO+1,3*2**20,FOUR+1,float(FOUR)):
            with self.subTest(limit=limit),self.assertRaisesRegex(RuntimeError,"max_bytes"):
                repeat.StagedInputWitness(object(),{},max_bytes=limit)
            with self.subTest(limit=limit),self.assertRaisesRegex(RuntimeError,"max_bytes"):
                repeat.staged_input_witness(NativeReadForbidden(),max_bytes=limit)
            value=fixture()
            with self.subTest(limit=limit),self.assertRaisesRegex(RuntimeError,"max_bytes"):
                self.film(value,max_bytes=limit)
            self.assertEqual(value.calls,[])

    def test_staged_scalar_default_and_forwarded_four_retain_same_raw_record(self):
        value=fixture()
        default=repeat.staged_input_witness(value.cap)
        larger=repeat.staged_input_witness(value.cap,max_bytes=FOUR)
        self.assertEqual(default.max_bytes,TWO)
        self.assertEqual(larger.max_bytes,FOUR)
        self.assertEqual(default.raw,larger.raw)
        self.assertEqual(default.record(),larger.record())
        self.assertEqual(repeat.StagedInputWitness.MAX_BYTES,TWO)

    def test_exact_full30_base_and_final_both_admit_more_than_two_mib(self):
        value=fixture(padding=TWO+32)
        with self.assertRaisesRegex(RuntimeError,"exceeds2MiB"): self.film(value)
        value.calls.clear();first=self.film(value,max_bytes=FOUR)
        self.assertEqual(value.calls[0],("base",FOUR))
        self.assertEqual(first.max_bytes,FOUR)
        self.assertGreater(len(first.raw),TWO)
        self.assertLessEqual(len(first.raw),FOUR)
        self.assertIn("film_meshes",json.loads(first.raw))
        rebuilt=repeat.StagedInputWitness(json.loads(first.raw),dict(first.populations),max_bytes=first.max_bytes)
        self.assertTrue(first.compare(rebuilt)["observed_equal"])

    def test_foreign_full30_scope_refuses_before_staged_or_numeric_reads(self):
        edits=(lambda v:setattr(v.cap,"full_source",False),lambda v:setattr(v.cap,"full_source",1),
            lambda v:setattr(v.cap,"phase",True),lambda v:setattr(v.cap,"phase",1),
            lambda v:setattr(v.cap,"max_contexts",True),lambda v:setattr(v.cap,"max_contexts",32),
            lambda v:setattr(v.plan,"width",1535),lambda v:setattr(v.plan,"height",327),
            lambda v:setattr(v.cap,"render_keys",v.cap.render_keys[:-1]),
            lambda v:setattr(v.cap,"render_keys",v.cap.render_keys[:-1]+v.cap.render_keys[:1]),
            lambda v:setattr(v.plan,"placements",v.plan.placements[:-1]),
            lambda v:setattr(v.plan,"placements",tuple(reversed(v.plan.placements))),
            lambda v:setattr(v.plan,"placements",tuple((a.replace("face_5","face_4"),x,y) for a,x,y in v.plan.placements)),
            lambda v:setattr(v.plan,"placements",(("foreign__face_5",0,0),)+v.plan.placements[1:]))
        for ordinal,edit in enumerate(edits):
            value=fixture();edit(value)
            with self.subTest(ordinal=ordinal),self.assertRaisesRegex(RuntimeError,"4MiB"):
                self.film(value,max_bytes=FOUR)
            self.assertEqual(value.calls,[])

    def test_normal_traversal_fields_and_comparison_ast_are_unchanged(self):
        def dumped(node):return ast.dump(node,include_attributes=False)
        old_class=definition(baseline_source("catalogue_repeat_probe.py"),"StagedInputWitness")
        new_class=definition(HERE/"catalogue_repeat_probe.py","StagedInputWitness")
        for name in ("record","_display","compare"):
            self.assertEqual(dumped(next(x for x in old_class.body if getattr(x,"name",None)==name)),
                             dumped(next(x for x in new_class.body if getattr(x,"name",None)==name)))
        for filename,name in (("catalogue_repeat_probe.py","staged_input_witness"),("actor_film_witness.py","film_witness")):
            old=definition(baseline_source(filename),name);new=copy.deepcopy(definition(HERE/filename,name))
            ordinal=next(i for i,x in enumerate(new.args.kwonlyargs) if x.arg=="max_bytes")
            del new.args.kwonlyargs[ordinal];del new.args.kw_defaults[ordinal]
            new.body=[n for n in new.body if not (
                isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
                and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=="validate_max_bytes")
                and not (name=="film_witness" and isinstance(n,ast.If)
                         and isinstance(n.test,ast.Compare) and isinstance(n.test.left,ast.Name)
                         and n.test.left.id=="max_bytes")
                and not (name=="film_witness" and isinstance(n,ast.Assign)
                         and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)
                         and n.targets[0].id=="options")]
            for node in ast.walk(new):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in ("staged_input_witness","StagedInputWitness"):
                    node.keywords=[x for x in node.keywords if x.arg!="max_bytes"
                        and not (x.arg is None and isinstance(x.value,ast.Name) and x.value.id=="options")]
            self.assertEqual(dumped(old),dumped(new))
        self.assertEqual(dumped(definition(baseline_source("actor_film_witness.py"),"coordinate_receipt")),
                         dumped(definition(HERE/"actor_film_witness.py","coordinate_receipt")))


if __name__=="__main__":unittest.main()
