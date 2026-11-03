"""Finite sequencing, field differences and declared native-RNA boundaries only."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock,patch

import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("variant_field_subject",HERE/"variant_field_probe.py")
subject=importlib.util.module_from_spec(spec);spec.loader.exec_module(subject)


class Adapter:
    def __init__(self):
        self.candidate=False;self.calls=[];self.closed=0;self.fail=None;self.restore_fail=False
        self.drift=False;self.cleanup_error=False;self.outputs=[]
    def prepare(self):self.calls.append("prepare");return dict(target=subject.TARGET)
    def signature(self):return ("candidate" if self.candidate else "reference")+("drift" if self.drift else "")
    def apply(self,value):self.candidate=value;self.calls.append(("apply",value))
    def render(self):
        self.calls.append(("render",self.candidate))
        if len([c for c in self.calls if isinstance(c,tuple) and c[0]=="render"])==self.fail:
            raise RuntimeError("primary_render_error")
        return dict(number=len(self.calls),candidate=self.candidate),dict(entries=4,render_seconds=.1)
    def binding_receipt(self):return dict(distinct_data_ids=1 if self.candidate else 2)
    def archive(self,label,payload):self.outputs.append(label);return dict(label=label)
    def compare(self,payload,reference):return dict(candidate=payload["candidate"],reference=reference["candidate"])
    def restore(self):
        self.calls.append("restore")
        if self.restore_fail:raise RuntimeError("binding_restore_error")
        self.candidate=False
    def close(self):self.closed+=1;return dict(complete=not self.cleanup_error,errors=["cleanup_error"] if self.cleanup_error else [])


class SequenceTests(unittest.TestCase):
    def run_probe(self,adapter,folder):return subject.VariantFieldExperiment(adapter,folder,lambda *a,**k:None).run()

    def test_five_same_film_arms_repeats_bookend_and_exact_restore(self):
        adapter=Adapter()
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_probe(adapter,folder)
            self.assertTrue(result["complete"])
            self.assertEqual([r["label"] for r in result["passes"]],[r[0] for r in subject.SEQUENCE])
            self.assertEqual([r["candidate"] for r in result["passes"]],[False,False,True,True,False])
            self.assertEqual([r["bindings"]["distinct_data_ids"] for r in result["passes"]],[2,2,1,1,2])
            self.assertIn("versus_candidate_first",result["passes"][3])
            self.assertIn("versus_reference_first",result["passes"][1])
            self.assertEqual(adapter.calls.count("restore"),5);self.assertEqual(adapter.closed,1)
            self.assertFalse(result["quality_equivalence_verified"] or result["hardware_blas_observed"] or result["promoted"])
            saved=json.loads((Path(folder)/"COMPARISON.json").read_text());self.assertEqual(len(saved["passes"]),5)

    def test_render_and_restore_and_cleanup_errors_preserve_primary_and_completed_passes(self):
        adapter=Adapter();adapter.fail=3;adapter.cleanup_error=True
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_probe(adapter,folder)
            self.assertFalse(result["complete"]);self.assertEqual(len(result["passes"]),2)
            self.assertIn("primary_render_error",result["errors"][0]);self.assertFalse(adapter.candidate)
            self.assertEqual(adapter.closed,1)
        adapter=Adapter();adapter.fail=1;adapter.restore_fail=True
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_probe(adapter,folder)
            self.assertIn("primary_render_error",result["errors"][0]);self.assertIn("binding_restore_error",result["errors"][0])
            self.assertEqual(adapter.closed,1)

    def test_preflight_failure_never_renders_and_still_closes(self):
        adapter=Adapter()
        def refuse():raise RuntimeError("unsupported target shader")
        adapter.prepare=refuse
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_probe(adapter,folder)
            self.assertFalse(result["complete"]);self.assertEqual(result["passes"],[])
            self.assertFalse(any(isinstance(c,tuple) and c[0]=="render" for c in adapter.calls));self.assertEqual(adapter.closed,1)

    def test_scene_drift_during_render_is_failure_before_evidence_promotion(self):
        adapter=Adapter();original=adapter.render
        def drift():
            value=original();adapter.drift=True;return value
        adapter.render=drift
        with tempfile.TemporaryDirectory() as folder:
            result=self.run_probe(adapter,folder)
            self.assertFalse(result["complete"]);self.assertIn("changed during render",result["errors"][0])
            self.assertEqual(adapter.closed,1)


class FieldTests(unittest.TestCase):
    def payload(self):
        from native_packet import encode
        rgba=np.zeros((4,4,4),np.float32);rgba[1:3,1:3]=(.1,.2,.3,1)
        depth=np.full((4,4),np.inf,np.float32);depth[1:3,1:3]=2.
        team=rgba[:,:,3]*np.float32(.5);weight=rgba[:,:,3].copy();aid=np.where(weight>0,2.,0.).astype(np.float32)
        packet,info=encode(rgba,depth,team,(10,10))
        return dict(fields=dict(rgba=rgba,aid=aid,weight=weight,team_aov=team),
            records={"view":dict(rgba=rgba,depth=depth,team=team,origin=(10,10),packet=packet,info=info)})

    def test_strict_original_float_bits_and_packet_codes_separate_from_noise(self):
        from native_packet_read import decode
        first=self.payload();same=self.payload()
        exact=subject.compare_payloads(first,same,np,decode)
        self.assertTrue(exact["strict_all_fields_equal"])
        self.assertTrue(exact["contexts"]["view"]["native_layer_payload_equal"])
        changed=self.payload();changed["fields"]["rgba"][1,1,0]=np.nextafter(np.float32(.1),np.float32(1))
        diff=subject.compare_payloads(changed,first,np,decode)
        self.assertFalse(diff["strict_all_fields_equal"]);self.assertEqual(diff["raw_fields"]["rgba"]["float32_bit_changes"],1)
        # Raw precision is reported even when the retained half/mm packet did
        # not change; that is not a tolerance-based quality acceptance.
        self.assertTrue(diff["contexts"]["view"]["native_layer_payload_equal"])

    def test_float32_dtype_layout_and_nonfinite_patterns_are_explicit(self):
        with self.assertRaises(ValueError):subject.numeric_comparison(np.zeros(2,np.float64),np.zeros(2,np.float32),np)
        a=np.array([np.inf,1.,np.nan],np.float32);b=np.array([np.inf,2.,0.],np.float32)
        row=subject.numeric_comparison(a,b,np)
        self.assertEqual(row["nonfinite_pattern_changes"],1);self.assertEqual(row["maximum_absolute"],1.)


class Collection(list):
    def foreach_get(self,key,out):out[:]=np.array([getattr(item,key) for item in self]).ravel()


def mesh():
    def prop(name,kind,width=1):return NS(identifier=name,type=kind,is_array=width>1,array_length=width)
    attribute=NS(name="sprite_team",data_type="FLOAT",domain="POINT",data=Collection([
        NS(value=.25,bl_rna=NS(properties=[prop("value","FLOAT")]))]))
    return NS(vertices=Collection([NS(co=(0.,0.,0.)),NS(co=(1.,0.,0.)),NS(co=(0.,1.,0.))]),
        edges=Collection([NS(vertices=(0,1))]),loops=Collection([NS(vertex_index=i) for i in range(3)]),
        polygons=Collection([NS(loop_start=0,loop_total=3,material_index=0,use_smooth=True)]),
        loop_triangles=Collection([NS(vertices=(0,1,2),loops=(0,1,2))]),
        corner_normals=Collection([NS(vector=(0.,0.,1.)) for _ in range(3)]),
        uv_layers=[NS(name="Fitted_armor_lamellae",active_render=True)],attributes=[attribute],
        has_custom_normals=True,normals_domain="CORNER",use_auto_texspace=True,
        texspace_location=(0.,0.,0.),texspace_size=(1.,1.,1.),calc_loop_triangles=lambda:None)


class GeometryAndOwnershipTests(unittest.TestCase):
    def cleanup_fixture(self,adapter_class,*,source_result=None):
        events=[];adapter=adapter_class.__new__(adapter_class)
        adapter.mesh=None;adapter.mesh_owned=False;adapter.original_mesh_ids=set()
        adapter.close_result=None;adapter.render_attempts=5
        adapter.bpy=NS(data=NS(meshes=[],objects=[]));adapter.restore=lambda:events.append('restore')
        class NodeSocketFloat:pass
        adapter.layout=[('z','native_z_',(NodeSocketFloat(),))]
        def layout(saved):events.append('layout');return saved
        adapter.cap=NS(verify=lambda:(events.append('guard') or source_result),_field_layout=layout,
            restore_single=lambda:events.append('single'),close=lambda:(events.append('pool') or dict(complete=True)))
        adapter.camera=None;adapter.owner=NS(close=lambda:(events.append('variant') or dict(whole_preflight=True)))
        adapter.images=NS(finish_bookend=lambda:(events.append('images') or dict(preserved=True)))
        return adapter,events,NodeSocketFloat

    def test_frozen273_actual_cleanup_RNA_JSON_RED_candidate_publishes_all_results_GREEN(self):
        raw=subprocess.check_output(['git','-C',str(HERE.parents[1]),'show',
            '273484f94fe6841cc8fa465cab870f2b43cfd2ee:runtime/cataphract-fast-export-20261102/variant_field_probe.py'])
        namespace={'__file__':str(HERE/'variant_field_probe.py'),'__name__':'frozen273_json_control'}
        exec(compile(raw,'frozen273_variant_field_probe.py','exec'),namespace)
        old,events,_=self.cleanup_fixture(namespace['NativeVariantAdapter'])
        red=old.close()
        with tempfile.TemporaryDirectory() as folder:
            sentinel=dict(complete=False,passes=['lastdurablepass'])
            subject.publish(folder,sentinel)
            with self.assertRaisesRegex(TypeError,'NodeSocketFloat'):
                namespace['publish'](folder,dict(complete=True,cleanup=red))
            self.assertEqual(json.loads((Path(folder)/'COMPARISON.json').read_text()),sentinel)
            candidate,events,_=self.cleanup_fixture(subject.NativeVariantAdapter)
            green=candidate.close();self.assertTrue(green['complete'])
            subject.publish(folder,dict(complete=True,cleanup=green))
            saved=json.loads((Path(folder)/'COMPARISON.json').read_text())
            self.assertEqual(saved['cleanup']['steps']['field_layout'],dict(restored=True,slots=1))
            self.assertIn('source_images',saved['cleanup']['steps']);self.assertIn('variant_materials',saved['cleanup']['steps'])
            self.assertEqual(events,['restore','guard','layout','single','pool','variant','images'])

    def test_unexpected_native_or_nonfinite_step_metadata_is_incomplete_but_still_publishes(self):
        for value in (object(),dict(nonfinite=float('nan'))):
            candidate,events,_=self.cleanup_fixture(subject.NativeVariantAdapter,source_result=value)
            result=candidate.close()
            self.assertFalse(result['complete']);self.assertIn('source_guard:',result['errors'][0])
            self.assertIn('images',events)
            with tempfile.TemporaryDirectory() as folder:
                subject.publish(folder,dict(complete=False,primary_error='preserved_renderer_error',cleanup=result))
                saved=json.loads((Path(folder)/'COMPARISON.json').read_text())
                self.assertEqual(saved['primary_error'],'preserved_renderer_error')

    def test_actual_render_entry_wrong_active_scene_or_layer_refuses_before_gpu(self):
        layer=NS(as_pointer=lambda:17);scene=NS(view_layers=[layer])
        for current_scene,current_layer in ((NS(),layer),(scene,NS(as_pointer=lambda:18))):
            adapter=subject.NativeVariantAdapter.__new__(subject.NativeVariantAdapter)
            adapter.cap=NS(s=scene);adapter.np=np;adapter.expected_view_layer=17
            rendered=[]
            adapter.bpy=NS(context=NS(scene=current_scene,view_layer=current_layer),
                ops=NS(render=NS(render=lambda:rendered.append(True))))
            with self.assertRaisesRegex(RuntimeError,'Active render Scene/viewLayer'):adapter.render()
            self.assertEqual(rendered,[])

    def test_complete_numeric_geometry_receipts_detect_normals_attributes_and_indices(self):
        original=mesh();before=subject.mesh_receipt(original,np)
        self.assertEqual(subject.mesh_receipt(mesh(),np),before)
        for change in (lambda m:setattr(m.corner_normals[0],"vector",(1.,0.,0.)),
                       lambda m:setattr(m.attributes[0].data[0],"value",.75),
                       lambda m:setattr(m.polygons[0],"material_index",1)):
            candidate=mesh();change(candidate);self.assertNotEqual(subject.mesh_receipt(candidate,np),before)
        candidate=mesh();candidate.attributes.append(NS(name="CAT_Native_Coord_1",data_type="FLOAT_VECTOR",domain="POINT",data=Collection()))
        self.assertEqual(subject.base_geometry(subject.mesh_receipt(candidate,np)),subject.base_geometry(before))

    def test_cleanup_restores_and_removes_candidate_pool_before_variant_then_image_guard(self):
        events=[];adapter=subject.NativeVariantAdapter.__new__(subject.NativeVariantAdapter)
        candidate=NS(as_pointer=lambda:99,users=0,use_fake_user=False)
        meshes=[candidate]
        class Meshes(list):
            def remove(self,item,*,do_unlink):
                self.asserted=do_unlink is False;events.append("mesh");super().remove(item)
        native_meshes=Meshes(meshes)
        adapter.mesh=candidate;adapter.mesh_owned=True;adapter.original_mesh_ids={1};adapter.close_result=None;adapter.render_attempts=0
        adapter.bpy=NS(data=NS(meshes=native_meshes,objects=[]))
        adapter.restore=lambda:events.append("restore")
        adapter.cap=NS(verify=lambda:events.append("guard"),restore_single=lambda:events.append("single"),
            close=lambda:(events.append("pool") or dict(complete=True)))
        adapter.layout=None;adapter.camera=None
        adapter.owner=NS(close=lambda:(events.append("variant") or dict(removed=3,whole_preflight=True)))
        adapter.images=NS(finish_bookend=lambda:(events.append("images") or dict(preserved=True)))
        result=adapter.close();self.assertTrue(result["complete"])
        self.assertEqual(events,["restore","guard","mesh","single","pool","variant","images"])
        self.assertIs(adapter.close(),result)

    def test_candidate_unknown_or_external_mesh_users_refuse_delete_but_attempt_other_cleanup(self):
        for owned,users in ((False,0),(True,1)):
            events=[];adapter=subject.NativeVariantAdapter.__new__(subject.NativeVariantAdapter)
            adapter.mesh=NS(as_pointer=lambda:99,users=users,use_fake_user=False)
            adapter.mesh_owned=owned;adapter.original_mesh_ids=set();adapter.close_result=None;adapter.render_attempts=0
            adapter.bpy=NS(data=NS(meshes=[adapter.mesh],objects=[]));adapter.restore=lambda:None
            adapter.cap=NS(verify=lambda:None,restore_single=lambda:None,close=lambda:(events.append("pool") or {}))
            adapter.layout=adapter.camera=adapter.owner=adapter.images=None
            result=adapter.close();self.assertFalse(result["complete"]);self.assertEqual(events,["pool"])
            self.assertEqual(len(adapter.bpy.data.meshes),1)


class EntryAndScopeTests(unittest.TestCase):
    def test_budget_refuses_invalid_or_oversized_job(self):
        self.assertEqual(subject.validate_budget(21*2**28),21*2**28)
        for value in (False,0,-1,5.25*2**30,21*2**28+1):
            with self.assertRaises(RuntimeError):subject.validate_budget(value)

    def test_source_and_execution_hard_job_before_assets_and_fixed_scope(self):
        raw=Path(subject.__file__).read_text();tree=ast.parse(raw)
        main=ast.get_source_segment(raw,next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="run_probe"))
        self.assertLess(main.index("pin_sources(args.source_ref"),main.index("await_start(args.start_token)"))
        self.assertLess(main.index("ExecutionInputs(ROOT"),main.index("await_start(args.start_token)"))
        self.assertLess(main.index("validate_budget"),main.index("import bpy"));self.assertLess(main.index("validate_budget"),main.index("import numpy"))
        prep=ast.get_source_segment(raw,next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=="prepare"))
        self.assertLess(prep.index("cap.tile_material(entry,source)"),prep.index("self.owner=VariantMaterials"))
        self.assertLess(prep.index("self.owner=VariantMaterials"),prep.index("cap._stage_pool(group)"))
        self.assertIn('for key in CASES:cap._coordinate_attributes(TARGET,self.mesh,cap.base_cases[key])',prep)
        self.assertLess(prep.index('"TARGET_PREFLIGHT.json"'),prep.index("self.owner.build()"))
        self.assertEqual(subject.CASES,("core_scale_steel","core_scale_fire_gilded"));self.assertEqual(subject.FACES,(0,4))
        self.assertEqual(len(subject.SEQUENCE),5)
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom)) and any(a.name.split('.')[0] in ('bpy','numpy','hybrid_batch') for a in n.names) for n in tree.body))
        calls=[ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)]
        self.assertEqual([n for n in calls if '.ops.' in n],['self.bpy.ops.render.render'])

    def test_cold_absolute_file_import_has_no_native_or_array_import(self):
        code='import runpy,sys,json;runpy.run_path(sys.argv[1],run_name="cold_probe");print(json.dumps({k:k in sys.modules for k in ("bpy","numpy","hybrid_batch")}))'
        p=subprocess.run([sys.executable,'-I','-c',code,str(HERE/'variant_field_probe.py')],cwd=HERE.parents[1],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(p.stdout),dict(bpy=False,numpy=False,hybrid_batch=False))

    def test_original_main_retains_default_spec_without_mutating_arguments(self):
        argv=["worker","--","--start-token","START","--out","OUT","--scratch","SCRATCH","--cache","CACHE","--source-ref","f"*40]
        with patch.object(sys,"argv",argv),patch.object(subject,"run_probe",return_value="done") as run:
            self.assertEqual(subject.main(),"done")
            self.assertIs(sys.argv,argv)
            self.assertEqual(run.call_args.kwargs,{})
            self.assertEqual(run.call_args.args[0].source_ref,"f"*40)
        defaults=subject.run_probe.__kwdefaults__
        self.assertEqual((defaults["cases"],defaults["faces"],defaults["target"]),(subject.CASES,subject.FACES,subject.TARGET))
        self.assertIs(defaults["adapter_factory"],subject.NativeVariantAdapter)

    def test_shared_runner_rejects_non_four_context_specs_before_dependency_import(self):
        for options in (dict(cases=()),dict(cases=("a",),faces=(0,)),dict(faces=(0,0)),dict(faces=(0,True)),dict(experiment="promoted")):
            with self.subTest(options=options),self.assertRaisesRegex(ValueError,"four-context"):
                subject.run_probe(NS(),**options)

    def test_shared_runner_pins_parent_and_adapter_before_start_or_assets(self):
        events=[];extra=HERE/"uv_effect_probe.py"
        def pins(ref,*,paths):events.append(("pins",list(paths)));return {}
        def await_start(path):events.append(("gate",path));raise RuntimeError("not admitted")
        modules={"hybrid_batch_probe":NS(validate_paths=lambda *a:a,pin_sources=pins,source_paths=lambda:[],
            StageLog=Mock(),current_memory_sampler=Mock()),"execution_inputs":NS(ExecutionInputs=lambda *a:events.append(("execution",))),
            "material_probe":NS(await_start=await_start)}
        args=NS(out=Path("OUT"),scratch=Path("SCRATCH"),cache=Path("CACHE"),source_ref="f"*40,start_token=Path("START"))
        with patch.dict(sys.modules,modules),self.assertRaisesRegex(RuntimeError,"not admitted"):
            subject.run_probe(args,cases=("core_scale_steel",),faces=(0,2,4,6),extra_sources=(extra,),experiment="saved-native-uv")
        self.assertEqual([event[0] for event in events],["pins","execution","gate"])
        self.assertIn(Path(subject.__file__),events[0][1]);self.assertIn(extra,events[0][1])

    def test_shared_runner_admits_derived_head_lod_label_with_pins_before_start(self):
        events=[];extra=HERE/"head_lod_probe.py"
        def pins(ref,*,paths):events.append(("pins",list(paths)));return {}
        def gate(path):events.append(("gate",path));raise RuntimeError("not admitted")
        modules={"hybrid_batch_probe":NS(validate_paths=lambda *a:a,pin_sources=pins,source_paths=lambda:[],
            StageLog=Mock(),current_memory_sampler=Mock()),"execution_inputs":NS(ExecutionInputs=lambda *a:events.append(("execution",))),
            "material_probe":NS(await_start=gate)}
        args=NS(out=Path("OUT"),scratch=Path("SCRATCH"),cache=Path("CACHE"),source_ref="f"*40,start_token=Path("START"))
        with patch.dict(sys.modules,modules),self.assertRaisesRegex(RuntimeError,"not admitted"):
            subject.run_probe(args,cases=("horse_Bay",),faces=(0,2,4,6),extra_sources=(extra,),experiment="derived-head-lod")
        self.assertEqual([row[0] for row in events],["pins","execution","gate"])
        self.assertIn(extra,events[0][1])


if __name__=="__main__":unittest.main()
