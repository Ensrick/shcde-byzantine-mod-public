"""Bounded source/control/metric checks; no Blender, GPU or art qualification."""
import ast
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eevee_actor_probe as target


class Counting:
    def __init__(self,**values):self.__dict__.update(values);self.__dict__["writes"]=[]
    def __setattr__(self,key,value):self.writes.append((key,value));self.__dict__[key]=value


def scene():
    ray=Counting(resolution_scale="2",screen_trace_quality=.25,screen_trace_thickness=.2,
        trace_max_roughness=.5,use_denoise=True,denoise_spatial=True,denoise_temporal=True,denoise_bilateral=True)
    eevee=Counting(taa_render_samples=64,use_raytracing=False,use_fast_gi=True,use_shadows=True,
        shadow_ray_count=1,shadow_step_count=6,ray_tracing_method="SCREEN",fast_gi_method="GLOBAL_ILLUMINATION",
        fast_gi_resolution="2",fast_gi_quality=.25,fast_gi_step_count=8,fast_gi_ray_count=2,
        ray_tracing_options=ray)
    return NS(render=Counting(engine="CYCLES",filter_size=1.5,use_motion_blur=False),eevee=eevee,
        cycles=Counting(device="GPU",samples=64,filter_width=.75,pixel_filter_type="BLACKMAN_HARRIS",
            use_denoising=False,use_adaptive_sampling=False,seed=0,use_animated_seed=False))


class Adapter:
    def __init__(self):
        self.scene=scene();self.renderer_attempts=[];self.calls=[];self.closed=0;self.finished=0
        self.fail_render=None;self.change_signature=False;self.fail_close=False;self.fail_restore=False
    def update_passes(self):pass
    def render(self,*,first):
        self.calls.append((self.scene.render.engine,first));self.renderer_attempts.append(self.scene.render.engine)
        if len(self.calls)==self.fail_render:raise RuntimeError("primary-render-failure")
        return {str(i):len(self.calls) for i in range(4)},dict(entries=4,render_seconds=.1)
    def signature(self):return "changed" if self.change_signature and len(self.calls)>1 else "fixed"
    def archive(self,label,records):return dict(label=label,entries=len(records))
    def compare(self,records,reference):return dict(exact=records==reference)
    def finish_packed(self):self.finished+=1
    def close(self):
        self.closed+=1
        if self.fail_close:raise RuntimeError("cleanup-failure")
    def verify(self):return dict(original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged=True)


class SettingsTests(unittest.TestCase):
    def test_filter_only_changes_engine_and_taa_filter_without_gi_changes(self):
        s=scene();scope=target.Settings(s);saved=scope.saved
        receipt=scope.configure("eevee_filter_only")
        self.assertEqual(receipt["settings"]["eevee"],saved["eevee"])
        self.assertEqual(receipt["settings"]["ray"],saved["ray"])
        self.assertEqual(s.render.filter_size,.75)
        self.assertEqual(s.cycles.filter_width,.75)
        self.assertTrue(scope.restore()["exact"])

    def test_trace_roundtrip_and_repeat_use_no_redundant_setters(self):
        s=scene();scope=target.Settings(s);scope.configure("eevee_trace")
        self.assertTrue(s.eevee.use_raytracing)
        self.assertEqual(s.eevee.ray_tracing_options.resolution_scale,"1")
        self.assertFalse(s.eevee.ray_tracing_options.use_denoise)
        owners=scope.owners.values();before=[len(o.writes) for o in owners]
        repeat=scope.configure("eevee_trace_repeat")
        self.assertEqual(before,[len(o.writes) for o in owners])
        scope.assert_current(repeat);self.assertTrue(scope.restore()["exact"])

    def test_readonly_or_clamped_new_setting_is_refused(self):
        class Clamped(Counting):
            def __setattr__(self,name,value):super().__setattr__(name,.25 if name=="screen_trace_quality" else value)
        s=scene();s.eevee.ray_tracing_options=Clamped(**{k:getattr(s.eevee.ray_tracing_options,k) for k in target.RAY})
        scope=target.Settings(s)
        with self.assertRaisesRegex(RuntimeError,"RNA setter did not read back"):scope.configure("eevee_trace")
        self.assertTrue(scope.restore()["exact"])

    def test_protected_cycles_changes_and_bad_sampling_are_refused(self):
        s=scene();s.cycles.samples=16
        with self.assertRaises(RuntimeError):target.Settings(s)
        s=scene();scope=target.Settings(s);scope.configure("eevee_trace");s.cycles.seed=7
        with self.assertRaises(RuntimeError):scope.assert_current(scope.configure("eevee_trace_repeat"))


class MatrixTests(unittest.TestCase):
    def run_matrix(self,adapter):
        with tempfile.TemporaryDirectory() as folder:
            return target.Experiment(adapter,None,folder,lambda *a,**k:None).run()

    def test_six_arms_preserve_first_and_bookend_and_cleanup(self):
        adapter=Adapter();result=self.run_matrix(adapter)
        self.assertTrue(result["complete"])
        self.assertEqual([p["label"] for p in result["passes"]],list(target.ARMS))
        self.assertEqual([v[1] for v in adapter.calls],[True]+[False]*5)
        self.assertEqual([v[0] for v in adapter.calls],["CYCLES","CYCLES"]+["BLENDER_EEVEE_NEXT"]*3+["CYCLES"])
        self.assertEqual(result["completed_context_renders"],24)
        self.assertIn("same_engine_repeat",result["passes"][4])
        self.assertEqual(adapter.closed,1)
        self.assertFalse(result["quality_equivalence_verified"])
        self.assertFalse(result["native_depth_equivalence_verified"])
        self.assertTrue(result["settings_restored"]["exact"])

    def test_primary_failure_kept_separate_from_cleanup(self):
        adapter=Adapter();adapter.fail_render=3;adapter.fail_close=True
        result=self.run_matrix(adapter)
        self.assertFalse(result["complete"])
        self.assertIn("primary-render-failure",result["errors"][0])
        self.assertIn("cleanup-failure",result["restoration_errors"][0])
        self.assertTrue(result["settings_restored"]["exact"])

    def test_fixed_scene_mutation_fails_and_restores(self):
        adapter=Adapter();adapter.change_signature=True;result=self.run_matrix(adapter)
        self.assertFalse(result["complete"])
        self.assertIn("Fixed actor",result["errors"][0])
        self.assertEqual(adapter.scene.render.engine,"CYCLES")

    def test_unmatched_mode_refuses_missing_original_controls(self):
        with self.assertRaises(RuntimeError):target.Experiment(Adapter(),None,HERE,lambda:None,sequence="eevee-only")

    def test_color_metrics_keep_opaque_and_fringe_separate(self):
        a=np.zeros((2,2,4),np.float32);a[0,0]=(.2,.3,.4,1);b=a.copy();b[0,0,0]+=.1;b[1,1]=(.1,.1,.1,.5)
        row=target.color_metrics(dict(rgba=a,origin=(1,3)),dict(rgba=b,origin=(1,3)),np)
        self.assertEqual(row["occupancy_changes"],1)
        self.assertAlmostEqual(row["rgb_maximum_opaque"],.1,places=6)
        self.assertEqual(row["alpha_maximum"],.5)
        self.assertFalse(row["quality_equivalence_verified"])

    def test_api_mode_pins_newly_executed_batch_module(self):
        with patch.object(sys,"argv",["eevee_actor_probe.py","--","--settings-api"]):
            with patch("cycles_readback_probe.main") as entry:target.main()
        self.assertIn(HERE/"eevee_batch_probe.py",entry.call_args.kwargs["extra_sources"])
        self.assertIs(entry.call_args.kwargs["fixture_factory"],target.SettingsAPIFixture)

    def test_actor_entry_reuses_existing_constructor_and_stricter_job_cap(self):
        with patch.object(sys,"argv",["eevee_actor_probe.py"]),patch.object(target.batch,"main") as entry:target.main()
        self.assertIs(entry.call_args.kwargs["adapter_factory"],target.Adapter)
        self.assertEqual(entry.call_args.kwargs["maximum_job_bytes"],5*2**30)
        tree=ast.parse((HERE/"eevee_actor_probe.py").read_text())
        self.assertFalse(any(isinstance(n,ast.Import) and any(a.name=="bpy" for a in n.names) for n in tree.body))


if __name__=="__main__":unittest.main()
