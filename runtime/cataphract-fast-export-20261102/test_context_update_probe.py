"""Pure controls; native RNA transform evaluation and frozen ownership are fake."""
import builtins
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import context_update_probe as subject


def fixture(*, change_owned=False, update_failure=False, wrong_override=False, foreign_fields=False):
    """Only production ordering, observations and failure propagation are tested."""
    events, objects, scenes, owners = [], [], [], []
    serial = [100]
    def native(**fields):
        serial[0] += 1
        return NS(as_pointer=lambda p=serial[0]:p, session_uid=serial[0], **fields)
    factory_scene, factory_layer = native(name="Factory"), native(name="FactoryLayer")
    context = NS(scene=factory_scene, view_layer=factory_layer)
    source_fields = [dict(original="unchanged")]
    def context_state(bpy):
        return dict(scene=subject.pointer(context.scene), view_layer=subject.pointer(context.view_layer), windows=[])
    initial_context = context_state(None)
    def update_owned():
        events.append("owned_update")
        if update_failure: raise RuntimeError("injected owned update failure")
        if change_owned and events.count("owned_update") == 1:
            for obj in objects: obj.matrix_world[0][0] += 1e-7
    def new_scene(name):
        scene = native(name=name, collection=NS(objects=NS(link=lambda obj:events.append("link"))))
        layer = native(name="OwnedLayer", update=update_owned)
        scene.view_layers = [layer]; scenes.append(scene)
        return scene
    def new_object(name, data):
        obj = native(name=name, type="EMPTY", data=data, parent=None, constraints=[], modifiers=[],
            matrix_world=[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]], rotation_mode="XYZ")
        for key in subject.CHANNELS: setattr(obj, key, [1.,0.,0.,0.] if "quaternion" in key or key == "rotation_axis_angle" else [0.,0.,0.])
        objects.append(obj); return obj
    def bare_update():
        events.append("bare_update")
        if foreign_fields: source_fields[0]["original"] = "changed"
    factory_layer.update = bare_update
    @contextmanager
    def override(**values):
        before = context.scene, context.view_layer
        context.scene, context.view_layer = values["scene"], values["view_layer"]
        if wrong_override: context.scene = factory_scene
        try: yield
        finally: context.scene, context.view_layer = before
    context.temp_override = override
    class Owner:
        def __init__(self, bpy):
            self.before, self.closed = {}, False
            self.owned = []; owners.append(self)
        def add(self, kind, value): self.owned.append((kind,value)); events.append("own:"+kind); return value
        def preflight(self):
            events.append("preflight")
            if context_state(None) != initial_context: raise RuntimeError("fake owner context changed")
        def close(self):
            self.preflight(); self.closed = True
            return dict(complete=True, all_main_ids_users_and_incoming_exact=True,
                original_context_exact=True, remaining_owned_ids=0)
    bpy = NS(context=context, data=NS(scenes=NS(new=new_scene), objects=NS(new=new_object)))
    modules = dict(frozen_pose=NS(_Owner=Owner), cycles_callback_probe=NS(context_state=context_state,
        source_state=lambda before:deepcopy(source_fields[0])), mathutils=NS(Matrix=lambda values:[list(row) for row in values]))
    return NS(bpy=bpy, modules=modules, events=events, owners=owners, objects=objects,
              context=context, initial_context=initial_context, context_state=context_state)


class FixtureTests(unittest.TestCase):
    def run_case(self, value):
        with patch.dict(sys.modules, value.modules): return subject.run_fixture(value.bpy)

    def test_scoped_changes_are_observed_and_repeat_is_compared_without_rendering(self):
        value=fixture(change_owned=True); result=self.run_case(value)
        self.assertTrue(result["complete"],result)
        self.assertTrue(result["comparisons"]["assignment_to_bare"]["matrix_and_channels_equal"])
        self.assertEqual(len(result["comparisons"]["bare_to_owned"]["matrix_changed_objects"]),3)
        self.assertTrue(result["comparisons"]["owned_to_repeat"]["matrix_and_channels_equal"])
        self.assertEqual(value.events.count("bare_update"),1)
        self.assertEqual(value.events.count("owned_update"),2)
        self.assertEqual(len(result["observations"]),8)
        self.assertEqual((result["render_calls"],result["gpu_queries"]),(0,0))
        self.assertTrue(value.owners[0].closed)
        self.assertEqual(value.context_state(None),value.initial_context)

    def test_no_change_can_refute_the_hypothesis_without_failing_the_control(self):
        value=fixture(); result=self.run_case(value)
        self.assertTrue(result["complete"],result)
        self.assertTrue(all(v["matrix_and_channels_equal"] for v in result["comparisons"].values()))
        observed=result["observations"][1]
        self.assertEqual(observed["context"],value.initial_context)
        self.assertNotEqual(observed["owned_scene"],observed["context"]["scene"])
        self.assertEqual([v["rotation_mode"] for v in observed["objects"]],list(subject.MODES))

    def test_update_failure_restores_context_and_closes_owned_transaction(self):
        value=fixture(update_failure=True); result=self.run_case(value)
        self.assertFalse(result["complete"])
        self.assertTrue(any("injected owned update" in error for error in result["errors"]))
        self.assertEqual(result["cleanup_errors"],[])
        self.assertTrue(value.owners[0].closed)
        self.assertEqual(value.context_state(None),value.initial_context)

    def test_wrong_scope_and_factory_field_mutation_cannot_complete(self):
        for options in (dict(wrong_override=True),dict(foreign_fields=True)):
            with self.subTest(options=options):
                value=fixture(**options); result=self.run_case(value)
                self.assertFalse(result["complete"])
                self.assertTrue(result["errors"])
                self.assertTrue(value.owners[0].closed)
                self.assertEqual(value.context_state(None),value.initial_context)

    def test_observation_deadline_failure_still_attempts_cleanup(self):
        value=fixture(); clock=iter((0.,16.)).__next__
        with patch.dict(sys.modules,value.modules): result=subject.run_fixture(value.bpy,clock=clock)
        self.assertFalse(result["complete"])
        self.assertTrue(any("deadline" in error for error in result["errors"]))
        self.assertTrue(value.owners[0].closed)


class PureControls(unittest.TestCase):
    def test_object_observation_rejects_nonfinite_and_foreign_geometry(self):
        value=fixture()
        with patch.dict(sys.modules,value.modules):
            owner=subject.ContextUpdateFixture(value.bpy,lambda result:None);owner.build()
            obj=value.objects[0]
            obj.matrix_world[0][0]=float("nan")
            with self.assertRaisesRegex(RuntimeError,"finite"):subject.object_values(obj)
            obj.matrix_world[0][0]=1.;obj.data=object()
            with self.assertRaisesRegex(RuntimeError,"Empty"):subject.object_values(obj)

    def test_comparison_preserves_identity_and_signed_zero_changes(self):
        value=fixture()
        with patch.dict(sys.modules,value.modules):
            owner=subject.ContextUpdateFixture(value.bpy,lambda result:None);owner.build()
            first=[subject.object_values(obj) for obj in value.objects]
            second=deepcopy(first);second[0]["matrix"][0][1]=-0.0
            self.assertEqual(len(subject.compare_objects(first,second)["matrix_changed_objects"]),1)
            second[0]["pointer"] += 1
            with self.assertRaisesRegex(RuntimeError,"Same three"):subject.compare_objects(first,second)

    def test_publish_bounds_receipt_and_preserves_prior_file_on_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"receipt.json";subject.publish(path,dict(complete=True))
            before=path.read_bytes()
            with self.assertRaisesRegex(RuntimeError,"256KiB"):subject.publish(path,dict(oversized="x"*subject.MAX_REPORT_BYTES))
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(json.loads(before),dict(complete=True))
            self.assertFalse(path.with_suffix(".pending").exists())

    def test_actual_main_waits_for_START_before_git_output_or_native_imports(self):
        class Sentinel(Exception):pass
        events=[]
        def budget(token):events.append(("await_budget",token));raise Sentinel("START withheld")
        def forbidden(*args,**kwargs):raise AssertionError("Work reached before START")
        original_import=builtins.__import__
        def imports(name,*args,**kwargs):
            if name in ("bpy","numpy","cycles","mathutils"):raise AssertionError("Native import before START")
            return original_import(name,*args,**kwargs)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);token=root/"START"
            argv=["worker","--background","--factory-startup","-t","1","--python-exit-code","1",
                "--python",str(Path(subject.__file__).resolve()),"--","--source-ref","a"*40,
                "--out",str(root/"out"),"--start-token",str(token)]
            with patch.object(subject,"authorize"),patch.object(sys,"argv",argv), \
                    patch.dict(sys.modules,dict(assembly_probe=NS(await_budget=budget))), \
                    patch.object(Path,"mkdir",side_effect=forbidden),patch.object(builtins,"__import__",imports), \
                    self.assertRaisesRegex(Sentinel,"START withheld"):
                subject.main()
            self.assertEqual(list(root.iterdir()),[])
        self.assertEqual(events,[("await_budget",token)])

    def test_authority_binds_exact_worker_caps_before_work(self):
        calls=[]
        safety=NS(__file__=str(subject.HERE/"resource_safety.py"),require_released_hold=lambda:{"sentinel":True},
            load_work_envelope=lambda hold:NS(validate_pilot=lambda *args,**kwargs:calls.append((args,kwargs))))
        with patch.dict(sys.modules,dict(resource_safety=safety)):subject.authorize()
        self.assertEqual(len(calls),1)
        args,kwargs=calls[0]
        self.assertEqual(args[0],"runtime/cataphract-fast-export-20261102/context_update_probe.py")
        self.assertEqual(kwargs,dict(budget=512*2**20,resident=256*2**20,timeout=30,
            blender_threads=1,cycles_allocation_log=False))


if __name__ == "__main__":unittest.main()
