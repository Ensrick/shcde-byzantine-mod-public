"""Source/pure diagnostic controls; actual EEVEE and ownership need native gate."""
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace as NS

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eevee_api_probe as target


class Controls(unittest.TestCase):
    def scene(self):
        return NS(render=NS(engine="CYCLES",filter_size=1.5,use_motion_blur=False,
            resolution_x=32,resolution_y=32,resolution_percentage=100,film_transparent=True),
            eevee=NS(taa_render_samples=1,use_raytracing=True,use_fast_gi=False))

    def fields(self,z=target.DEPTH):
        weight=np.zeros((32,32),np.float32);weight[4:28,4:28]=1
        weight[3,4]=np.float32(.1234130859375)
        rgba=np.zeros((32,32,4),np.float32);rgba[:,:,3]=weight;rgba[:,:,:3]=weight[:,:,None]*.2
        residual=np.float32(z-target.BIAS);integer=np.floor(residual)
        return dict(zip(target.FIELDS,(rgba,weight*z,weight*.25,weight,
            weight*residual,weight*integer,weight*(residual-integer))))

    def test_filter_is_distinct_scene_setting(self):
        scene=self.scene()
        self.assertEqual(target.configure(scene,.75)["filter_size"],.75)
        self.assertFalse(scene.eevee.use_raytracing)
        self.assertEqual(scene.eevee.taa_render_samples,64)
        with self.assertRaises(RuntimeError):target.configure(scene,.5)

    def test_film_and_motion_contract_refused(self):
        scene=self.scene();scene.render.use_motion_blur=True
        with self.assertRaises(RuntimeError):target.configure(scene,.75)
        scene=self.scene();scene.render.resolution_x=64
        with self.assertRaises(RuntimeError):target.configure(scene,.75)

    def test_post_render_readback_does_not_repair_changed_setting(self):
        scene=self.scene();before=target.configure(scene,.75)
        scene.render.filter_size=1.5
        self.assertNotEqual(target.settings_readback(scene),before)
        self.assertEqual(scene.render.filter_size,1.5)

    def test_exact_flat_diagnostic_has_no_quality_promotion(self):
        row=target.scalar_report(self.fields(),target.DEPTH,np)
        self.assertFalse(row["exact_filtered_depth_verified"])
        self.assertGreater(row["weight_off_k_over_64_grid"],0)
        self.assertEqual(row["scalar"]["centered"]["constant_mm_code_changes"],0)

    def test_half_transport_can_change_mm_despite_integer_fraction(self):
        fields=self.fields(29.34949)
        # Independently rounded weighted high and low components can change
        # the quotient. This is a mathematical negative, not native evidence.
        fields[target.EXTRA[1]][4,4]=np.float16(-.90051)
        fields[target.EXTRA[2]][4,4]=np.float16(.25)
        row=target.scalar_report(fields,29.34949,np)
        self.assertGreater(row["scalar"]["integer_fraction"]["constant_mm_code_changes"],0)

    def test_missing_or_nonfinite_field_refused(self):
        fields=self.fields();del fields[target.EXTRA[0]]
        with self.assertRaises(RuntimeError):target.scalar_report(fields,target.DEPTH,np)
        fields=self.fields();fields[target.PASSES[1]][5,5]=np.nan
        with self.assertRaises(RuntimeError):target.scalar_report(fields,target.DEPTH,np)

    def test_sloped_plane_does_not_invent_an_oracle(self):
        row=target.scalar_report(self.fields(),None,np)
        self.assertNotIn("constant_mm_code_changes",row["scalar"]["absolute"])
        self.assertIn("oracle is unavailable",row["scalar"]["absolute"]["analytic_scope"])


if __name__=="__main__":unittest.main()
