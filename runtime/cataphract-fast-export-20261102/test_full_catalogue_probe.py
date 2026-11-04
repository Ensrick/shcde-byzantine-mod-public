"""Full capture adapter and source-close lease controls; no Blender emulation."""
from types import SimpleNamespace as NS
import unittest

import full_catalogue_probe as subject
import frozen_pose as native


class ID:
    sequence = 100

    def __init__(self, name="id", **values):
        ID.sequence += 1
        self.p, self.name = ID.sequence, name
        self.__dict__.update(values)

    def as_pointer(self):
        return self.p


def capture():
    clones = {"logical_"+str(i): ID("Snapshot_"+str(i), material_slots=[None]) for i in range(170)}
    material = ID("OriginalPBR")
    render = ID("RenderCopy")
    keys = tuple("case_"+str(i) for i in range(74))
    names = list(clones)
    roles = ["core"]*8 + ["horse"]*6 + ["shield"]*60
    cases = {}
    for i, (key, role) in enumerate(zip(keys, roles)):
        members = {names[(i*3+j) % 170] for j in range(3)}
        cases[key] = dict(role=role, objects=members, groups={name: role for name in members},
            slots={name: (material,) for name in members})
    cap = NS(full_source=True, phase=96, clones=clones, sources=dict(clones), base_cases=cases,
        s=NS(camera=ID(), world=ID()), coordinates={}, source_lights=(ID(), ID()),
        materials={material.as_pointer(): render}, masks={}, material=lambda m: render)
    return cap, keys


class Source:
    def __init__(self): self.calls = 0

    def close(self):
        self.calls += 1
        return {"complete": True}


class Borrower:
    def __init__(self): self.fail = False; self.owner = NS(closed=False)

    def close(self):
        if self.fail: raise RuntimeError("foreign owner retained")
        self.owner.closed = True
        return dict(complete=True, remaining_owned_ids=0)


class FullCatalogueTests(unittest.TestCase):
    def test_actual_shape_maps_170_sources_74_cases_without_mutating_tables(self):
        cap, keys = capture()
        before = [(key, set(case["objects"]), dict(case["slots"])) for key, case in cap.base_cases.items()]
        spec = subject.spec_from_capture(cap, keys)
        self.assertEqual((len(spec.objects), len(spec.cases)), (170, 74))
        self.assertEqual(tuple(case.key for case in spec.cases), keys)
        self.assertEqual({row.source.name for case in spec.cases for row in case.bindings},
            {ob.name for ob in cap.clones.values()})
        self.assertTrue(all(row.visible_camera for case in spec.cases for row in case.bindings))
        self.assertEqual(before, [(key, set(case["objects"]), dict(case["slots"])) for key, case in cap.base_cases.items()])
        self.assertEqual(native.MAX_OBJECTS, 128)

    def test_inventory_and_source_coverage_refuse_wrong_scope(self):
        for edit in ("phase", "case_count", "roles", "source", "coverage"):
            cap, keys = capture()
            if edit == "phase": cap.phase = None
            elif edit == "case_count": keys = keys[:-1]
            elif edit == "roles": cap.base_cases[keys[0]]["role"] = "horse"
            elif edit == "source": cap.sources.pop(next(iter(cap.sources)))
            else:
                omitted = "logical_169"
                for case in cap.base_cases.values(): case["objects"].discard(omitted)
            with self.assertRaises(RuntimeError): subject.spec_from_capture(cap, keys)

    def test_materials_must_be_authoritative_pbr_copies_never_masks(self):
        for edit in ("none", "unregistered", "mask", "slots", "group"):
            cap, keys = capture()
            case = cap.base_cases[keys[0]]; name = next(iter(case["objects"]))
            if edit == "none": cap.material = lambda m: None
            elif edit == "unregistered": cap.material = lambda m: ID("Foreign")
            elif edit == "mask": cap.masks[1] = next(iter(cap.materials.values()))
            elif edit == "slots": case["slots"][name] = ()
            else: case["groups"][name] = "unknown"
            with self.assertRaises(RuntimeError): subject.spec_from_capture(cap, keys)

    def test_secondary_role_is_preserved_as_camera_invisible(self):
        cap, keys = capture(); case = cap.base_cases[keys[0]]
        name = next(iter(case["objects"])); case["groups"][name] = "horse"
        spec = subject.spec_from_capture(cap, keys)
        row = next(row for row in spec.cases[0].bindings if row.source is cap.clones[name])
        self.assertFalse(row.visible_camera)

    def test_coordinate_attribute_strings_are_preserved_not_rederived_from_gpu_pointer(self):
        original, copy, frozen = ID("OriginalFrame"), ID("CaptureCopy"), ID("FrozenFrame")
        key = 123456789
        name = "CAT_Native_Coord_"+str(key)
        cap = NS(coordinates={key: (original, copy)}, materials={1: NS(node_tree=NS(nodes=[
            NS(type="ATTRIBUTE", attribute_name=name)]))})
        builder = NS(coordinates={copy.as_pointer(): frozen})
        rows = subject.coordinate_bindings(cap, builder)
        self.assertEqual(rows[0]["attribute_name"], name)
        self.assertEqual(rows[0]["prototype"], "FrozenFrame")
        self.assertNotIn(str(frozen.as_pointer()), rows[0]["attribute_name"])
        cap.materials[1].node_tree.nodes[0].attribute_name = "CAT_Native_Coord_foreign"
        with self.assertRaisesRegex(RuntimeError, "undeclared coordinate"):
            subject.coordinate_bindings(cap, builder)

    def test_live_borrower_blocks_source_close_and_restore(self):
        source, borrower = Source(), Borrower()
        lease = subject.CaptureCloseLease(source); lease.attach(borrower)
        with self.assertRaisesRegex(RuntimeError, "deferred"): source.close()
        with self.assertRaisesRegex(RuntimeError, "unresolved"): lease.restore()
        self.assertEqual(source.calls, 0)
        lease.release()
        self.assertNotIn("close", vars(source))
        source.close(); self.assertEqual(source.calls, 1)

    def test_failed_borrower_close_keeps_gate_until_actual_success(self):
        source, borrower = Source(), Borrower(); borrower.fail = True
        lease = subject.CaptureCloseLease(source); lease.attach(borrower)
        with self.assertRaisesRegex(RuntimeError, "foreign owner"): lease.release()
        with self.assertRaisesRegex(RuntimeError, "deferred"): source.close()
        self.assertEqual(source.calls, 0)
        borrower.fail = False; lease.release()
        source.close(); self.assertEqual(source.calls, 1)

    def test_previous_instance_close_is_restored_exactly(self):
        source = Source(); prior = lambda: {"sentinel": 7}; source.close = prior
        lease = subject.CaptureCloseLease(source); lease.attach(Borrower()); lease.release()
        self.assertIs(source.close, prior)
        self.assertEqual(source.close(), {"sentinel": 7})

    def test_unclosed_owner_or_replaced_gate_refuses(self):
        source = Source(); lease = subject.CaptureCloseLease(source)
        liar = NS(owner=NS(closed=False), close=lambda: {"complete": True})
        lease.attach(liar)
        with self.assertRaisesRegex(RuntimeError, "did not close"): lease.release()
        with self.assertRaisesRegex(RuntimeError, "deferred"): source.close()
        source = Source(); lease = subject.CaptureCloseLease(source)
        source.close = lambda: None
        with self.assertRaisesRegex(RuntimeError, "replaced"): lease.restore()


if __name__ == "__main__": unittest.main()
