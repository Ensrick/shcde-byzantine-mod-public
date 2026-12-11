"""Five tiny stock-Cycles/EXR arithmetic jobs; not a production depth codec.

ObjectIndex+fraction keeps the synthetic depth operand dynamic. Position X adds
a bounded gradient without changing geometry. Writer range/count witnesses are
mandatory; repeats are observations, never old-CLY or actor-cause acceptance.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MAX_JOB_BYTES, RESIDENT_BYTES, MAX_SECONDS = 4*2**30, 5*2**28, 45
MAX_OUTPUT_BYTES, MAX_REPORT_BYTES, MAX_LOG_BYTES = 8*2**20, 512*2**10, 2*2**20
MAX_ANALYSIS_PIXELS = 1024
FIELDS = ("aid", "hi", "lo", "weight", "count", "bad")
PASSES = {name:"CAT_SPLIT_"+name.upper() for name in FIELDS}
SEQUENCE = (("constant",29,0.), ("constant",29,0.), ("gradient",29,.125),
            ("gradient",29,.125), ("out_of_range",80,0.))
GPU_NAME = "NVIDIA GeForce RTX 3080 Ti"


def need(value, message):
    if not value: raise RuntimeError(message)


def analyze(np, fields, *, expected_constant=None, expect_out_of_range=False):
    need(set(fields) == set(FIELDS), "Exactly six matching split fields required")
    shape = fields["weight"].shape
    need(len(shape) == 2 and 0 < math.prod(shape) <= MAX_ANALYSIS_PIXELS
         and all(type(a) is np.ndarray and a.dtype == np.float32 and a.shape == shape
                 and np.isfinite(a).all() for a in fields.values()), "Bounded finite float32 scalar films required")
    w, count = fields["weight"].astype(np.float64), fields["count"]
    need(np.array_equal(fields["weight"].view(np.uint32), count.view(np.uint32)), "W/Count writer mismatch")
    n = w*64.; covered = n > 0
    need((n >= 0).all() and (n <= 2000).all() and np.array_equal(n, np.floor(n)), "Integral0..2000 writes required")
    need(all((a[~covered] == 0).all() for a in fields.values()), "Zero-coverage outputs must all be zero")
    bad = fields["bad"].astype(np.float64)
    need((bad >= 0).all() and (bad <= w).all() and np.array_equal(bad*64., np.floor(bad*64.)), "Invalid range-witness count")
    receipt = dict(covered_pixels=int(covered.sum()), uncovered_pixels=int((~covered).sum()),
        maximum_writes=int(n.max()), writer_counts_match=True, sample_normalizer=64,
        out_of_range_pixels=int((bad > 0).sum()), range_witness_nonzero=bool((bad > 0).any()),
        exact_sum_reconstructed=False, correctly_rounded_float64_mean=False)
    if expect_out_of_range:
        need(covered.any() and np.array_equal(bad[covered], w[covered]), "Out-of-range control was not explicitly detected")
        receipt["reconstruction_refused"] = True
        return receipt, None
    need(not (bad > 0).any(), "Per-writer range witness rejected reconstruction")
    h, low = fields["hi"].astype(np.float64), fields["lo"].astype(np.float64)
    hs, ls = h*64., low*(64.*8192.)
    need(np.array_equal(hs, np.floor(hs)) and np.array_equal(ls, np.floor(ls)), "Split sums violate exact integer lattices")
    need((hs >= 1024.*n).all() and (hs <= 8388.*n).all()
         and (ls >= 0).all() and (ls[covered] < 8192.*n[covered]).all(), "Split sums exceed qualified range")
    mean = np.zeros(shape, np.float64)
    mean[covered] = ((h[covered]+low[covered])/128.)/w[covered]
    need(np.isfinite(mean).all(), "Nonfinite split reconstruction")
    receipt.update(exact_sum_reconstructed=True, correctly_rounded_float64_mean=True,
        reconstruction_scope="Conditional on common unweighted writers/64 normalizer and per-writer range witness; not a retained per-sample oracle.",
        mean_minimum=float(mean[covered].min()) if covered.any() else None,
        mean_maximum=float(mean[covered].max()) if covered.any() else None,
        original_aid_mean_difference_max=float(np.abs(fields["aid"][covered].astype(np.float64)/w[covered]-mean[covered]).max()) if covered.any() else None)
    if expected_constant is not None:
        need((mean[covered] == float(expected_constant)).all(), "Dynamic constant exact-mean mismatch")
        expected_hi=math.floor(float(expected_constant)*128.)
        expected_lo=float(expected_constant)*128.-expected_hi
        need((h[covered]==expected_hi*w[covered]).all() and (low[covered]==expected_lo*w[covered]).all(),
             "Dynamic constant high/low output mismatch")
        receipt["constant_exact_mean"] = float(expected_constant)
    return receipt, mean


def scalar_header(raw):
    """Same bounded FLOAT/BW/ZIP proof as the qualified4x4 fixture, fixed32x32."""
    need(type(raw) is bytes and 8 <= len(raw) <= 128*2**10
         and raw[:8] == b"\x76\x2f\x31\x01\x02\x00\x00\x00", "Bounded single-part EXR2 required")
    offset, fields = 8, {}
    def string():
        nonlocal offset
        end = raw.find(b"\0", offset, min(len(raw), offset+256))
        need(end >= offset, "Bounded EXR string required")
        value = raw[offset:end]; offset = end+1; return value
    for _ in range(32):
        name = string()
        if not name: break
        kind = string(); need(offset+4 <= len(raw), "Truncated EXR header")
        size = struct.unpack_from("<I", raw, offset)[0]; offset += 4
        need(name not in fields and offset+size <= len(raw), "Invalid EXR attribute")
        fields[name] = (kind, raw[offset:offset+size]); offset += size
    else: raise RuntimeError("EXR attribute bound exceeded")
    need(fields.get(b"dataWindow") == (b"box2i", struct.pack("<4i",0,0,31,31))
         and fields.get(b"displayWindow") == fields[b"dataWindow"]
         and fields.get(b"compression") == (b"compression",b"\x03"), "Fixed32x32 ZIP EXR required")
    kind, channels = fields.get(b"channels", (None,b"")); end = channels.find(b"\0")
    need(kind == b"chlist" and 0 < end <= 255 and len(channels) == end+18, "One scalar EXR channel required")
    pixel_type, linear, xs, ys = struct.unpack_from("<iB3xii",channels,end+1)
    need(pixel_type == 2 and xs == ys == 1 and linear in (0,1) and channels[-1] == 0, "Nonsubsampled FLOAT32 EXR required")
    return dict(channel=channels[:end].decode("ascii"), film=[32,32], type="FLOAT32", codec="ZIP")


def parse_log(raw, device, nonce):
    need(type(raw) is bytes and 0 < len(raw) <= MAX_LOG_BYTES and re.fullmatch(r"[0-9]+-[0-9]+",nonce), "Bounded native log scope required")
    lines = raw.decode("utf8",errors="replace").splitlines()
    begin,end = "CAT_AOV_SPLIT_BEGIN "+nonce,"CAT_AOV_SPLIT_END "+nonce
    need(lines.count(begin) == lines.count(end) == 1 and lines.index(begin) < lines.index(end), "Unique native split scope required")
    text = "\n".join(lines[lines.index(begin)+1:lines.index(end)])
    events = re.findall(r"^Path tracing on: ([^\r\n]+)\r?$|^Rendered (\d+) samples in ([0-9.eE+-]+) seconds\s*$",text,re.MULTILINE)
    expected = GPU_NAME+" (OptiX) ["+device+"]"; rows = []
    need(len(events) == 10 and "All OptiX knobs on default." in text and "Buffer allocate: __sbt," in text, "Five actual OptiX jobs required")
    for index in range(5):
        gpu, sampled = events[2*index:2*index+2]
        need(gpu == (expected,"","") and sampled[0] == "" and sampled[1] == "64", "Actual device/fixed64 job mismatch")
        seconds = float(sampled[2]); need(math.isfinite(seconds) and 0 < seconds <= MAX_SECONDS, "Finite native timing required")
        rows.append(dict(index=index,samples=64,seconds=seconds))
    return dict(verified=True,jobs=rows,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def make_fixture(bpy, np, cycles, out, unit):
    from cycles_callback_probe import Fixture, PASSES as OLD_PASSES, pointer, registered_engine
    from shield_frozen_render import DeviceScope
    from gpu_safety_probe import check_output
    from buffers import NativeFieldReader
    from assembly_probe import write_arrays
    class SplitFixture(Fixture):
        def __init__(self):
            super().__init__(bpy,np,cycles,out,separate_jobs_only=True)
            self.started, self.devices, self.rlayers = time.monotonic(), None, None
            self.rows, self.fields_seen = [], []
            self.nonce = str(os.getpid())+"-"+str(time.perf_counter_ns())
            self.result.update(mode="tiny-stock-aov-split",jobs=self.rows,render_calls=0,source_assets_loaded=False,
                old_CLY_identity_qualified=False,actor_cause_qualified=False,arithmetic_checks_passed=False)
            self.result["fixed"]=dict(film=[32,32],samples=64,device="OPTIX",threads=2,sequence=[list(row) for row in SEQUENCE])
        def at(self, stage):
            need(time.monotonic()-self.started <= MAX_SECONDS, "Split fixture deadline reached")
            check_output(out,unit,extra=MAX_REPORT_BYTES)
            self.result["stage"] = stage
            from gpu_safety_probe import save
            save(out/"AOV_SPLIT.json",self.result)
        def build(self):
            super().build(); self.apply("A")
            self.plane, = [obj for obj in self.owned["objects"] if obj.type == "MESH"]
            nt = self.material.node_tree; view = self.scene.view_layers[0]
            old = [node for node in nt.nodes if node.type == "OUTPUT_AOV"]
            need({node.aov_name for node in old} == set(OLD_PASSES[1:]), "Exact base AOV inventory required")
            for node in old: nt.nodes.remove(node)
            for aov in tuple(view.aovs): view.aovs.remove(aov)
            def math_node(operation, left, right=None):
                node = nt.nodes.new("ShaderNodeMath"); node.operation = operation;node.use_clamp=False
                for index,value in enumerate((left,right)):
                    if value is None: continue
                    if isinstance(value,(int,float)): node.inputs[index].default_value = value
                    else: nt.links.new(value,node.inputs[index])
                return node
            info = nt.nodes.new("ShaderNodeObjectInfo")
            geometry = nt.nodes.new("ShaderNodeNewGeometry"); xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(geometry.outputs["Position"],xyz.inputs[0])
            self.fraction = math_node("ADD",info.outputs["Object Index"],.2765)
            self.gradient = math_node("MULTIPLY",xyz.outputs["X"],0.)
            self.z = math_node("ADD",self.fraction.outputs[0],self.gradient.outputs[0])
            scaled = math_node("MULTIPLY",self.z.outputs[0],128.)
            hi = math_node("FLOOR",scaled.outputs[0]); low = math_node("SUBTRACT",scaled.outputs[0],hi.outputs[0])
            below = math_node("LESS_THAN",self.z.outputs[0],8.)
            upper = math_node("LESS_THAN",self.z.outputs[0],float(np.float32(65.534)))
            valid = math_node("MULTIPLY",math_node("SUBTRACT",1.,below.outputs[0]).outputs[0],upper.outputs[0])
            bad = math_node("SUBTRACT",1.,valid.outputs[0])
            self.math_nodes=dict(scaled=scaled,hi=hi,lo=low,below=below,upper=upper,valid=valid,bad=bad)
            sources = dict(aid=self.z.outputs[0],hi=hi.outputs[0],lo=low.outputs[0],bad=bad.outputs[0])
            self.writers = {}
            for name in FIELDS:
                aov = view.aovs.add(); aov.name=PASSES[name]; aov.type="VALUE"
                node=nt.nodes.new("ShaderNodeOutputAOV");node.aov_name=PASSES[name];self.writers[name]=node
                if name in sources: nt.links.new(sources[name],node.inputs["Value"])
                else: node.inputs["Value"].default_value=1.
            self.scene.use_nodes=True; self.scene.render.use_compositing=True
            self.scene.render.compositor_device="CPU"
            tree=self.scene.node_tree;tree.nodes.clear()
            self.rlayers=tree.nodes.new("CompositorNodeRLayers");self.rlayers.scene=self.scene;self.rlayers.layer=view.name
            self.rlayers_name,self.rlayers_pointer=self.rlayers.name,pointer(self.rlayers)
            view.update_render_passes()
            self.output=tree.nodes.new("CompositorNodeOutputFile");self.output.base_path=str(out)
            self.output.format.file_format="OPEN_EXR";self.output.format.color_mode="BW"
            self.output.format.color_depth="32";self.output.format.exr_codec="ZIP";self.output.file_slots.clear()
            for name in FIELDS:
                slot=self.output.file_slots.new(name);tree.links.new(self.rlayers.outputs[PASSES[name]],self.output.inputs[len(self.output.inputs)-1])
            self.scene.cycles.filter_width=.75;self.scene.cycles.pixel_filter_type="BLACKMAN_HARRIS"
            from catalogue_slice_probe import gpu_entry_check
            self.result["gpu_entry"]=gpu_entry_check()
            self.devices=DeviceScope(bpy,tiny=False);self.result["gpu_selection"]=self.devices.apply()
            self.scene.cycles.device="GPU"
        def writer_contract(self):
            nt=self.material.node_tree;view=self.scene.view_layers[0]
            dynamic=list(self.fraction.inputs[0].links)
            need(len(dynamic)==1 and dynamic[0].from_node.bl_idname=="ShaderNodeObjectInfo"
                 and dynamic[0].from_socket.name=="Object Index","Dynamic GPU ObjectIndex source changed")
            need(sorted((a.name,a.type) for a in view.aovs)==sorted((name,"VALUE") for name in PASSES.values()),
                 "Exact six distinct VALUE pass registrations required")
            need(sorted(n.aov_name for n in nt.nodes if n.type=="OUTPUT_AOV")==sorted(PASSES.values()),
                 "Exact six matching unweighted writers required")
            expected=dict(aid=self.z,hi=self.math_nodes["hi"],lo=self.math_nodes["lo"],bad=self.math_nodes["bad"])
            rows={}
            for name,node in self.writers.items():
                value=node.inputs["Value"];links=list(value.links)
                need(node.aov_name==PASSES[name],"Writer name changed")
                if name in expected:
                    need(len(links)==1 and pointer(links[0].from_node)==pointer(expected[name]),"Common split writer operand changed")
                else:need(not links and value.default_value==1.,"Weight/Count must remain unlinked literal1")
                rows[name]=dict(node=pointer(node),pass_name=node.aov_name,source=pointer(links[0].from_node) if links else None,
                    literal=float(value.default_value) if not links else None)
            need(self.math_nodes["scaled"].operation=="MULTIPLY" and self.math_nodes["scaled"].inputs[1].default_value==128.
                and self.math_nodes["hi"].operation=="FLOOR" and self.math_nodes["lo"].operation=="SUBTRACT",
                "Fixed split arithmetic changed")
            for node,index,source in ((self.math_nodes["scaled"],0,self.z),(self.math_nodes["hi"],0,self.math_nodes["scaled"]),
                    (self.math_nodes["lo"],0,self.math_nodes["scaled"]),(self.math_nodes["lo"],1,self.math_nodes["hi"]),
                    (self.math_nodes["below"],0,self.z),(self.math_nodes["upper"],0,self.z)):
                links=list(node.inputs[index].links)
                need(len(links)==1 and pointer(links[0].from_node)==pointer(source),"Shared split/range operand routing changed")
            need(self.output.format.file_format=="OPEN_EXR" and self.output.format.color_mode=="BW"
                and self.output.format.color_depth=="32" and self.output.format.exr_codec=="ZIP","Scalar output format changed")
            return dict(writers=rows,scale=128,dynamic_source=dict(node_type=dynamic[0].from_node.bl_idname,socket=dynamic[0].from_socket.name),
                upper_bound_float32=float(self.math_nodes["upper"].inputs[1].default_value),
                lower_bound=8.,unweighted_common_shader_gate="Pinned stock VALUE AOV kernel; no per-sample values retained")
        def geometry_contract(self):
            return dict(vertices=[[float(v) for v in vertex.co] for vertex in self.plane.data.vertices],
                matrices=[[[float(v) for v in row] for row in obj.matrix_world] for obj in (self.plane,self.camera,*self.lights)],
                lights=[dict(energy=float(obj.data.energy),size=float(obj.data.size)) for obj in self.lights])
        def policy(self):
            s=self.scene;active=[d for d in bpy.context.preferences.addons["cycles"].preferences.devices if d.use]
            need(len(active)==1 and active[0].type=="OPTIX" and active[0].name==GPU_NAME,"Exact RTX3080Ti OptiX device required")
            need(s.render.engine=="CYCLES" and s.render.threads==2 and s.render.threads_mode=="FIXED"
                and s.render.resolution_x==s.render.resolution_y==32 and s.render.resolution_percentage==100
                and s.cycles.device=="GPU" and s.cycles.samples==64 and s.cycles.seed==0
                and not s.cycles.use_adaptive_sampling and not s.cycles.use_denoising and not s.cycles.use_animated_seed
                and not s.cycles.shading_system and not s.render.use_motion_blur and not s.render.use_border
                and not s.render.use_crop_to_border and s.cycles.filter_width==.75
                and s.cycles.pixel_filter_type=="BLACKMAN_HARRIS" and s.render.use_compositing
                and s.render.compositor_device=="CPU" and (s.cycles.max_bounces,s.cycles.diffuse_bounces,s.cycles.glossy_bounces)==(4,2,2),
                "Fixed stock64 policy changed")
            return dict(device=active[0].id,samples=64,threads=2,film=[32,32],seed=0)
        def run(self):
            self.build();self.device_id=self.policy()["device"]
            with bpy.context.temp_override(scene=self.scene,view_layer=self.scene.view_layers[0]):bpy.context.view_layer.update()
            geometry=self.geometry_contract()
            print("CAT_AOV_SPLIT_BEGIN "+self.nonce,file=sys.stderr,flush=True)
            try:
                for index,(label,object_index,gradient) in enumerate(SEQUENCE):
                    self.at("job."+str(index)+".before")
                    self.plane.pass_index=object_index;self.gradient.inputs[1].default_value=gradient
                    with bpy.context.temp_override(scene=self.scene,view_layer=self.scene.view_layers[0]):bpy.context.view_layer.update()
                    for name,slot in zip(FIELDS,self.output.file_slots):slot.path="j"+str(index)+"_"+name+"_"
                    before=self.policy();writers=self.writer_contract()
                    need(registered_engine(bpy,"CYCLES") is self.stock_class,"Stock Cycles registry changed")
                    self.render_job("CYCLES");self.result["render_calls"]+=1
                    need(self.policy()==before,"Stock job changed render policy")
                    need(self.writer_contract()==writers,"Stock job changed split writer contract")
                    need(self.geometry_contract()==geometry,"Fixed fixture geometry/light transforms changed")
                    fields,files={},{}
                    reader=NativeFieldReader(lambda:bpy.data.images,max_pixels=1024,unlink=True)
                    for name in FIELDS:
                        path=out/("j"+str(index)+"_"+name+"_0001.exr")
                        need(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=128*2**10,"Bounded owned scalar file required")
                        with path.open("rb") as stream:raw=stream.read(128*2**10+1)
                        files[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),header=scalar_header(raw))
                        fields[name]=reader.read_scalar(path,(32,32))
                        need(not path.exists(),"Owned scalar EXR was not retired")
                    expected=np.float32(np.float32(object_index)+np.float32(self.fraction.inputs[1].default_value)) if label=="constant" else None
                    proof,mean=analyze(np,fields,expected_constant=expected,expect_out_of_range=label=="out_of_range")
                    if label=="gradient":need(proof["mean_maximum"]-proof["mean_minimum"]>.1,"GPU position gradient did not vary")
                    need(proof["covered_pixels"]>=64 and proof["uncovered_pixels"]>=64
                        and proof["maximum_writes"]==64,"Opaque64 normalization/zero-coverage coverage missing")
                    arrays=dict(fields)
                    if mean is not None:arrays["reconstructed_mean"]=mean
                    archive=write_arrays(out/("job_"+str(index)+".npz"),arrays,maximum_file_bytes=256*2**10)
                    self.fields_seen.append(fields)
                    self.rows.append(dict(index=index,label=label,object_index=self.plane.pass_index,
                        gradient=float(self.gradient.inputs[1].default_value),fraction=float(self.fraction.inputs[1].default_value),
                        policy=before,writer_names=PASSES,weight_literals=[float(self.writers[n].inputs["Value"].default_value) for n in ("weight","count")],
                        writer_contract=writers,files=files,arithmetic=proof,archive=archive))
                    self.at("job."+str(index)+".after")
                self.result["repeats"]={label:{name:dict(bit_identical=bool(np.array_equal(self.fields_seen[a][name].view(np.uint32),self.fields_seen[b][name].view(np.uint32))))
                    for name in FIELDS} for label,a,b in (("constant",0,1),("gradient",2,3))}
                self.result["arithmetic_checks_passed"]=True
            finally:print("CAT_AOV_SPLIT_END "+self.nonce,file=sys.stderr,flush=True)
        def close(self):
            try:
                if self.rlayers is not None:
                    tree=self.scene.node_tree;named=tree.nodes.get(self.rlayers_name)
                    need(named is not None and pointer(named)==self.rlayers_pointer==pointer(self.rlayers)
                         and pointer(self.rlayers.scene)==pointer(self.scene),"Owned RLayers release identity changed")
                    tree.nodes.remove(self.rlayers);self.rlayers=None
                super().close()
            finally:
                if self.devices is not None:self.result["gpu_preferences_restored"]=self.devices.close()
    return SplitFixture()


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ("out","start-token"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    split=sys.argv.index("--");args=parser.parse_args(sys.argv[split+1:])
    import resource_safety as safety
    need(Path(safety.__file__).resolve()==HERE/"resource_safety.py","Exact resource authority required")
    hold=safety.require_released_hold()
    safety.load_work_envelope(hold).validate_pilot(Path(__file__).relative_to(ROOT).as_posix(),
        hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),budget=MAX_JOB_BYTES,resident=RESIDENT_BYTES,
        timeout=MAX_SECONDS,blender_threads=2,cycles_allocation_log=True)
    need(sys.argv[1:split]==["--background","--factory-startup","-t","2","--python-exit-code","1",
        "--debug-cycles","--verbose","3","--python",str(Path(__file__).resolve())],"Exact factory CPU2/log3 command required")
    need(os.environ.get("CYCLES_CONCURRENT_STATES_FACTOR") is None,"Stock default queue required")
    from assembly_probe import await_budget
    need(await_budget(args.start_token)==MAX_JOB_BYTES,"Exact4GiB START Job required")
    from hybrid_batch_probe import pin_sources,current_memory_sampler
    from gpu_safety_probe import allocation_unit,check_output,save
    paths=[HERE/name for name in ("aov_split_probe.py","gpu_safety_probe.py","cycles_callback_probe.py","cycles_readback_probe.py",
        "cycles_readback.py","shield_frozen_render.py","buffers.py","assembly_probe.py","hybrid_batch_probe.py","resource_safety.py","work_envelope.py")]
    pins=pin_sources(args.source_ref,paths=paths);sample,startup=current_memory_sampler()
    need(sample()["job_limit_bytes"]==MAX_JOB_BYTES,"Actual4GiB Job required")
    out=args.out.resolve();work=ROOT/"_work/cataphract-fast-export-20261102"
    need(out!=work and out.is_relative_to(work) and out.name=="numeric"
        and (not out.exists() or out.is_dir() and not any(out.iterdir())),"Fresh owned numeric output required")
    unit=allocation_unit(out);out.mkdir(parents=True,exist_ok=True)
    import bpy,numpy as np,cycles
    from cycles_readback import official_signature
    official=official_signature(bpy,cycles)
    need(bpy.app.background and bpy.app.version==(4,4,0) and bpy.app.build_hash==b"05377985c527" and not bpy.data.filepath,"Pinned factory Blender required")
    fixture=make_fixture(bpy,np,cycles,out,unit)
    try:fixture.run()
    except BaseException as error:fixture.result["errors"].append(repr(error))
    finally:
        try:fixture.close()
        except BaseException as error:fixture.result["cleanup_errors"].append(repr(error))
    result=fixture.result
    try:
        loaded=[Path(m.__file__).resolve() for m in tuple(sys.modules.values()) if isinstance(getattr(m,"__file__",None),str)
            and Path(m.__file__).resolve().is_relative_to(ROOT) and Path(m.__file__).suffix==".py"]
        pins.update(pin_sources(args.source_ref,paths=loaded))
        need(pin_sources(args.source_ref,paths=[ROOT/name for name in pins])==pins,"Executed split sources changed")
        with (out.parent/"stderr.log").open("rb") as stream:raw=stream.read(MAX_LOG_BYTES+1)
        result["native_execution"]=parse_log(raw,fixture.device_id,fixture.nonce)
        result["output_allocated_bytes"]=check_output(out,unit,extra=MAX_REPORT_BYTES)
    except BaseException as error:result["errors"].append("final evidence: "+repr(error))
    result.update(source_ref=args.source_ref,source_files=pins,official_cycles=official,memory_startup=startup,memory_final=sample(),
        hard_job_bytes=MAX_JOB_BYTES,resident_estimate_bytes=RESIDENT_BYTES,
        complete=bool(result["arithmetic_checks_passed"] and len(fixture.rows)==5 and result.get("cleanup",{}).get("complete")
            and result.get("gpu_preferences_restored",{}).get("complete") and result.get("native_execution",{}).get("verified")
            and not result["errors"] and not result["cleanup_errors"]))
    save(out/"AOV_SPLIT.json",result);check_output(out,unit)
    need(result["complete"],"Split arithmetic control incomplete; preserve evidence")


if __name__=="__main__":main()
