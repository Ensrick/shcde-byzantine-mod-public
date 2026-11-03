"""Finite factory EEVEE filter/scalar-transport experiment, never qualification.

Use the existing factory builder, ownership/cleanup and committed START-gated
entry point. Stock EEVEE renders through the compositor into transient EXR32;
FILE images are bulk-read and removed. No custom renderer or asset import.
Integer/fraction and centered AOVs diagnose precision; they are not a claimed
lossless encoding of the filtered native millimetre depth.
"""
import hashlib
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cycles_callback_probe import Fixture, need, pointer, PASSES, differences

EXTRA = ("CAT_API_CENTER", "CAT_API_INTEGER", "CAT_API_FRACTION")
FIELDS = (*PASSES, *EXTRA)
ARMS = (("inherited_flat", 1.5, False), ("corrected_flat", .75, False),
        ("corrected_slope", .75, True), ("corrected_repeat", .75, False))
BIAS = 30.
DEPTH = 29.6825008392334


def settings_readback(scene):
    return dict(engine=scene.render.engine, filter_size=float(scene.render.filter_size),
        samples=int(scene.eevee.taa_render_samples), raytracing=bool(scene.eevee.use_raytracing),
        fast_gi=bool(scene.eevee.use_fast_gi), motion_blur=bool(scene.render.use_motion_blur),
        resolution=[scene.render.resolution_x, scene.render.resolution_y],
        percentage=scene.render.resolution_percentage, film_transparent=scene.render.film_transparent)


def configure(scene, width):
    need(width in (.75, 1.5), "Only the finite inherited/corrected filter arms are supported")
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.filter_size = width
    scene.eevee.taa_render_samples = 64
    # This fixture isolates filtering/transport. No PBR parity is inferred from
    # the explicitly inherited lighting configuration or the synthetic plane.
    scene.eevee.use_raytracing = False
    scene.eevee.use_fast_gi = True
    row = settings_readback(scene)
    need(row == dict(engine="BLENDER_EEVEE_NEXT", filter_size=width, samples=64,
        raytracing=False, fast_gi=True, motion_blur=False, resolution=[32, 32],
        percentage=100, film_transparent=True), "Actual finite EEVEE settings differ")
    return row


def scalar_report(fields, expected, np):
    need(set(fields) == set(FIELDS), "Every exact field association is required")
    need(all(v.dtype == np.float32 and np.isfinite(v).all() for v in fields.values()),
        "Finite actual float32 FILE arrays required")
    need(fields["Combined"].shape == (32, 32, 4) and
        all(fields[n].shape == (32, 32) for n in FIELDS[1:]), "Fixed full-film shapes required")
    a = fields["Combined"][:, :, 3]
    w = fields[PASSES[3]]
    active = w > 0
    need(int(active.sum()) >= 64 and float(a.max()) > .99 and float(w.max()) > .99,
        "Opaque analytic plane and AOV coverage are missing")
    need(float(w.min()) >= 0 and float(w.max()) <= 1.001, "Constant-one AOV exceeds finite bounds")
    scalar = {}
    decoded = {}
    for label, numerator in (("absolute", fields[PASSES[1]]),
            ("centered", fields[EXTRA[0]]),
            ("integer_fraction", fields[EXTRA[1]] + fields[EXTRA[2]])):
        z = np.divide(numerator, w, out=np.zeros_like(w), where=active)
        if label != "absolute": z[active] += BIAS
        need(np.isfinite(z[active]).all() and (z[active] > 0).all() and (z[active] < 65.534).all(),
            "Decoded supported camera-Z range exceeded")
        decoded[label] = z
        row = dict(positive_weight_pixels=int(active.sum()), minimum_m=float(z[active].min()),
            maximum_m=float(z[active].max()), quality_equivalence_verified=False)
        if expected is not None:
            delta = np.abs(z[active].astype(np.float64) - expected)
            row.update(analytic_constant_m=expected, maximum_constant_error_m=float(delta.max()),
                constant_mm_code_changes=int(np.count_nonzero(np.rint(z[active].astype(np.float64)*1000)
                    != round(expected*1000))))
        else:
            row["analytic_scope"] = "Slanted plane bounds only; filtered sample-mean oracle is unavailable"
        scalar[label] = row
    return dict(scalar=scalar, weight_minimum_positive=float(w[active].min()),
        weight_off_k_over_64_grid=int(np.count_nonzero(w[active].astype(np.float64)*64
            != np.rint(w[active].astype(np.float64)*64))),
        team_off_k_over_64_grid=int(np.count_nonzero(fields[PASSES[2]].astype(np.float64)*64
            != np.rint(fields[PASSES[2]].astype(np.float64)*64))),
        scalar_non_half_values={name:int(np.count_nonzero(value.astype(np.float16).astype(np.float32).view(np.uint32)
            != value.view(np.uint32))) for name,value in fields.items() if name != "Combined"},
        coverage=dict(beauty_positive=int((a>0).sum()), weight_positive=int(active.sum()),
            occupancy_disagreement=int(np.count_nonzero((a>0) != active))),
        linearity_diagnostic=differences({k:v for k,v in decoded.items() if k != "absolute"},
            {k:decoded["absolute"] for k in decoded if k != "absolute"}, np),
        exact_filtered_depth_verified=False,
        limit="R16F sample and progressive weighted-film rounding remain; no integer-count/1-over-64 assumption")


class EeveeAPIFixture(Fixture):
    def __init__(self, *args):
        super().__init__(*args, separate_jobs_only=True)
        self.result.update(mode="eevee-filter-depth-api", loop_tested=False,
            fixed=dict(film=[32,32], samples=64, arms=[a[0] for a in ARMS], bias_m=BIAS),
            candidate=[], exact_filtered_depth_verified=False,
            support_scope="Stock EEVEE synthetic filter/R16F AOV API diagnostics only; no PBR parity")

    def build(self):
        super().build()
        from buffers import NativeFieldReader
        self.reader=NativeFieldReader(lambda:self.bpy.data.images,max_pixels=32*32,unlink=False)
        s = self.scene
        self.plane = next(o for o in self.owned["objects"] if o.type == "MESH")
        self.plane.location = (.11, .07, 0)
        self.plane.rotation_euler.z = .17
        self.camera.location = (0, 0, DEPTH)
        self.camera.data.clip_end = 100
        nt = self.material.node_tree
        camera = next(n for n in nt.nodes if n.type == "CAMERA")
        def math_node(operation, left, right=None):
            node = nt.nodes.new("ShaderNodeMath"); node.operation = operation
            if type(left) in (int,float): node.inputs[0].default_value = left
            else: nt.links.new(left,node.inputs[0])
            if right is not None:
                if type(right) in (int,float): node.inputs[1].default_value = right
                else: nt.links.new(right,node.inputs[1])
            return node.outputs[0]
        centered = math_node("SUBTRACT",camera.outputs["View Z Depth"],BIAS)
        integer = math_node("FLOOR",centered)
        fraction = math_node("SUBTRACT",centered,integer)
        for name,socket in zip(EXTRA,(centered,integer,fraction)):
            a = s.view_layers[0].aovs.add(); a.name=name; a.type="VALUE"
            node=nt.nodes.new("ShaderNodeOutputAOV"); node.aov_name=name
            nt.links.new(socket,node.inputs["Value"])
        outputs=[n for n in nt.nodes if n.type=="OUTPUT_MATERIAL"]
        need(len(outputs)==1 and outputs[0].is_active_output and outputs[0].target=="ALL",
            "Synthetic active material output must support EEVEE and Cycles")
        self.result["material_output"]=dict(target=outputs[0].target,active=outputs[0].is_active_output)
        s.use_nodes=True; s.render.use_compositing=True
        tree=s.node_tree; tree.nodes.clear()
        layer=tree.nodes.new("CompositorNodeRLayers"); self.render_layer=layer; layer.scene=s
        self.outputs={}
        for name in FIELDS:
            node=tree.nodes.new("CompositorNodeOutputFile"); node.base_path=str(self.out)
            node.format.file_format="OPEN_EXR"; node.format.color_depth="32"; node.format.exr_codec="ZIP"
            node.format.color_mode="RGBA" if name=="Combined" else "BW"
            tree.links.new(layer.outputs["Image" if name=="Combined" else name],node.inputs[0])
            self.outputs[name]=node

    def read_file(self,path,channels):
        need(path.is_file() and 0<path.stat().st_size<=128*1024,"Bounded scalar/Combined EXR missing")
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        before={pointer(i) for i in self.bpy.data.images}
        method=self.reader.read_rgba if channels==4 else self.reader.read_scalar
        value=method(path,(32,32))
        need({pointer(i) for i in self.bpy.data.images}==before,"Existing FILE loader leaked/removed image identities")
        need(hashlib.sha256(path.read_bytes()).hexdigest()==digest,"Temporary EXR changed before removal")
        path.unlink()
        return value

    def run(self):
        self.build()
        for label,width,slope in ARMS:
            self.at("before."+label)
            settings=configure(self.scene,width)
            for v in self.plane.data.vertices: v.co.z = .125*v.co.x if slope else 0
            self.plane.data.update()
            for name,node in self.outputs.items(): node.file_slots[0].path=label+"_"+name+"_"
            with self.bpy.context.temp_override(scene=self.scene,view_layer=self.scene.view_layers[0]):
                self.bpy.context.view_layer.update_render_passes()
            began=time.monotonic(); self.render_job("BLENDER_EEVEE_NEXT")
            elapsed=time.monotonic()-began
            need(settings_readback(self.scene)==settings,"Render changed finite settings")
            fields={}
            for name in FIELDS:
                paths=list(self.out.glob(label+"_"+name+"_*.exr"))
                need(len(paths)==1,"One exact owned EXR per field required")
                fields[name]=self.read_file(paths[0],4 if name=="Combined" else 1)
            need(sum(v.nbytes for v in fields.values())<=32*32*10*4,"Field retention bound exceeded")
            self.arrays[label]=fields
            self.np.savez_compressed(self.out/(label+".npz"),**fields)
            row=dict(label=label,settings=settings,sloped=slope,render_seconds=elapsed,
                source_plane_vertex_z=[float(v.co.z) for v in self.plane.data.vertices],
                camera_z=float(self.camera.location.z),
                source_camera_z_bounds_m=[float(self.camera.location.z)-max(float(v.co.z) for v in self.plane.data.vertices),
                    float(self.camera.location.z)-min(float(v.co.z) for v in self.plane.data.vertices)],
                fields=scalar_report(fields,None if slope else float(self.camera.location.z),self.np))
            self.result["candidate"].append(row); self.at("after."+label)
        self.result["filter_comparison"]=differences(self.arrays["corrected_flat"],self.arrays["inherited_flat"],self.np)
        self.result["repeat"]=differences(self.arrays["corrected_repeat"],self.arrays["corrected_flat"],self.np)
        self.result.update(api_supported=True,temporary_exrs_remaining=len(list(self.out.glob("*.exr"))))
        need(self.result["temporary_exrs_remaining"]==0,"Temporary full-field EXRs retained")

    def close(self):
        layer=getattr(self,"render_layer",None)
        if layer is not None:
            from cycles_readback_probe import ReadbackFixture
            # Reuse the complete source/Main/context/foreign-owner gate before
            # touching even a helper-owned embedded node reference.
            ReadbackFixture.pre_close_guard(self)
            scene=self.scene;tree=scene.node_tree
            need(len(self.owned["scenes"])==1 and pointer(self.owned["scenes"][0])==pointer(scene)
                and pointer(scene) not in self.before["scenes"] and pointer(scene)!=self.context["scene"],
                "Compositor reference is not in the sole owned non-context Scene")
            need(scene.use_nodes and tree is not None and tree.is_embedded_data
                and pointer(layer.id_data)==pointer(tree)
                and [pointer(n) for n in tree.nodes if n.type=="R_LAYERS"]==[pointer(layer)]
                and pointer(layer.scene)==pointer(scene),"Unknown embedded compositor scene reference; preserve IDs")
            owners=self.bpy.data.user_map(subset={scene}).get(scene,set())
            need(owners=={scene} and scene.users==1 and scene.use_extra_user and not scene.use_fake_user,
                "Unknown/foreign compositor Scene owners or user state; preserve references")
            row=dict(scene=pointer(scene),embedded_tree=pointer(tree),layer=pointer(layer),
                before_users=scene.users,before_extra=scene.use_extra_user,
                before_incoming_owners=sorted(pointer(x) for x in owners),preflight_complete=True)
            self.result["owned_compositor_self_reference"]=row
            self.at("cleanup.compositor_self_reference_qualified")
            layer.scene=None  # Public setter on this sole, owned embedded node.
            owners=self.bpy.data.user_map(subset={scene}).get(scene,set())
            row.update(after_users=scene.users,after_extra=scene.use_extra_user,
                after_incoming_owners=sorted(pointer(x) for x in owners),reference_cleared=layer.scene is None)
            need(layer.scene is None and not owners and not scene.use_fake_user
                and ((scene.users==1 and scene.use_extra_user) or (scene.users==0 and not scene.use_extra_user)),
                "Public compositor reference release left unknown Scene state")
            self.at("cleanup.compositor_self_reference_released")
        # Keep the original second preflight, qualified public extra-user
        # handling, zero-user removals and protected-source bookends unchanged.
        super().close()


def main():
    from cycles_readback_probe import main as entry
    entry(fixture_factory=EeveeAPIFixture,extra_sources=(Path(__file__),))


if __name__=="__main__": main()
