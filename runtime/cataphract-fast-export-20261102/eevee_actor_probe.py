"""Finite corrected-filter/RT actor matrix through the existing four-view pool.

The --settings-api route first roundtrips new RNA on the existing factory
fixture. Normal mode retains the original two cases, two facings, full PBR2x
staging/reader, and six stock render calls. No custom renderer, depth repair,
bank, source-art edit or quality/performance promotion is performed.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eevee_batch_probe as batch
from eevee_api_probe import EeveeAPIFixture

ARMS=("cycles_first","cycles_repeat","eevee_filter_only","eevee_trace",
      "eevee_trace_repeat","cycles_bookend")
RENDER=("engine","filter_size","use_motion_blur")
EEVEE=("taa_render_samples","use_raytracing","use_fast_gi","use_shadows",
       "shadow_ray_count","shadow_step_count","ray_tracing_method","fast_gi_method",
       "fast_gi_resolution","fast_gi_quality","fast_gi_step_count","fast_gi_ray_count")
RAY=("resolution_scale","screen_trace_quality","screen_trace_thickness","trace_max_roughness",
     "use_denoise","denoise_spatial","denoise_temporal","denoise_bilateral")
MATERIAL=("surface_render_method","use_transparency_overlap","use_backface_culling",
          "use_backface_culling_shadow","use_transparent_shadow","alpha_threshold")
MAX_JOB=5*2**30


def need(value,message):
    if not value:raise RuntimeError(message)


def read(owner,names):
    values={name:getattr(owner,name) for name in names}
    need(all(type(v) in (bool,int,float,str) for v in values.values()),"Scalar-only RNA readback required")
    need(all(type(v) is not float or math.isfinite(v) for v in values.values()),"Nonfinite RNA setting")
    return values


class Settings:
    """Explicit owned-scene setters with unchanged Cycles controls/bookends."""
    def __init__(self,scene,*,require_gpu=True):
        self.scene=scene
        self.owners=dict(render=scene.render,eevee=scene.eevee,ray=scene.eevee.ray_tracing_options)
        self.names=dict(render=RENDER,eevee=EEVEE,ray=RAY)
        self.saved=self.snapshot()
        self.fixed=read(scene.cycles,("device","samples","filter_width","pixel_filter_type",
            "use_denoising","use_adaptive_sampling","seed","use_animated_seed"))
        need(self.saved["render"]["engine"]=="CYCLES" and not self.saved["render"]["use_motion_blur"]
            and self.fixed["samples"]==64 and self.fixed["filter_width"]==.75
            and not self.fixed["use_denoising"] and not self.fixed["use_adaptive_sampling"]
            and (not require_gpu or self.fixed["device"]=="GPU"),"Original Cycles64/filter.75/no-blur controls required")

    def snapshot(self):return {k:read(owner,self.names[k]) for k,owner in self.owners.items()}

    def assign(self,desired):
        for namespace in ("eevee","ray","render"):
            owner=self.owners[namespace]
            for name,value in desired[namespace].items():
                if getattr(owner,name)!=value:setattr(owner,name,value)
                need(getattr(owner,name)==value,"RNA setter did not read back: "+namespace+"."+name)

    def configure(self,label):
        need(label in ARMS,"Unknown finite actor arm")
        desired={k:dict(v) for k,v in self.saved.items()}
        if label.startswith("eevee"):
            desired["render"].update(engine="BLENDER_EEVEE_NEXT",filter_size=.75)
            desired["eevee"].update(taa_render_samples=64)
            if label.startswith("eevee_trace"):
                desired["eevee"].update(use_raytracing=True,use_fast_gi=True,
                    ray_tracing_method="SCREEN",fast_gi_method="GLOBAL_ILLUMINATION",
                    fast_gi_resolution="1",fast_gi_quality=1.,fast_gi_step_count=16,fast_gi_ray_count=4)
                desired["ray"].update(resolution_scale="1",screen_trace_quality=1.,
                    trace_max_roughness=1.,use_denoise=False,denoise_spatial=False,
                    denoise_temporal=False,denoise_bilateral=False)
        self.assign(desired)
        need(read(self.scene.cycles,tuple(self.fixed))==self.fixed,"Protected Cycles controls changed")
        return dict(label=label,settings=self.snapshot(),cycles=dict(self.fixed),
            scope="Same lights/materials; trace arm changes only explicit EEVEE RT/GI scalars. Kernel/sample parity is unproven")

    def assert_current(self,receipt):
        need(self.snapshot()==receipt["settings"] and read(self.scene.cycles,tuple(self.fixed))==self.fixed,
            "Render changed explicit engine/filter/RT/GI/Cycles settings")

    def restore(self):
        failures=[]
        for namespace in ("eevee","ray","render"):
            for name,value in self.saved[namespace].items():
                try:
                    owner=self.owners[namespace]
                    if getattr(owner,name)!=value:setattr(owner,name,value)
                    need(getattr(owner,name)==value,"Setting restore readback differs")
                except Exception as error:failures.append(namespace+"."+name+": "+repr(error))
        need(not failures,"Settings restoration failed: "+repr(failures))
        need(self.snapshot()==self.saved and read(self.scene.cycles,tuple(self.fixed))==self.fixed,
            "Complete settings restoration/Cycles bookend differs")
        return dict(exact=True,settings=self.snapshot(),cycles=dict(self.fixed))


def color_metrics(left,right,np):
    a,b=left["rgba"],right["rgba"]
    need(a.shape==b.shape and tuple(left["origin"])==tuple(right["origin"]),"Fixed film/crop origin changed")
    need(a.dtype==b.dtype==np.float32 and np.isfinite(a).all() and np.isfinite(b).all(),"Finite float32 colors required")
    occupied=(a[:,:,3]>0)|(b[:,:,3]>0)
    opaque=(a[:,:,3]>=254.5/255)&(b[:,:,3]>=254.5/255)
    delta=np.abs(a.astype(np.float64)-b.astype(np.float64))
    row=dict(occupancy_changes=int(np.count_nonzero((a[:,:,3]>0)!=(b[:,:,3]>0))),
        alpha_changed_values=int(np.count_nonzero(a[:,:,3].view(np.uint32)!=b[:,:,3].view(np.uint32))),
        alpha_maximum=float(delta[:,:,3].max()),alpha_mean_occupied=float(delta[:,:,3][occupied].mean()) if occupied.any() else 0.,
        rgb_maximum=float(delta[:,:,:3].max()),rgb_mean_occupied=float(delta[:,:,:3][occupied].mean()) if occupied.any() else 0.,
        rgb_maximum_opaque=float(delta[:,:,:3][opaque].max()) if opaque.any() else None,
        rgb_mean_opaque=float(delta[:,:,:3][opaque].mean()) if opaque.any() else None,
        quality_equivalence_verified=False,scope="Scene-linear premultiplied RGBA; no native team-color/shadow/composition/visual verdict")
    return row


class Adapter(batch.NativeBatchAdapter):
    def signature(self):
        base=batch.scene_signature(self.cap,self.shader_signature,include_eevee_settings=False)
        materials={}
        for ob in self.cap.s.objects:
            if ob.hide_render:continue
            for slot in ob.material_slots:
                m=slot.material
                if m is None or m.as_pointer() in materials:continue
                nodes=list(m.node_tree.nodes) if m.use_nodes and m.node_tree else []
                need(not any(n.type in ("GROUP","SCRIPT") for n in nodes),"Unsupported nested/script shader in finite actor matrix")
                outputs=[(n.name,n.target,n.is_active_output) for n in nodes if n.type=="OUTPUT_MATERIAL"]
                need(not nodes or len(outputs)==1 and outputs[0][1:]==("ALL",True),
                    "Exactly one active ALL-target output required for compared actor material")
                materials[m.as_pointer()]=dict(outputs=outputs,transparency={k:getattr(m,k) for k in MATERIAL if hasattr(m,k)})
        return batch.digest(dict(structural=base,material_policy=materials))

    def compare(self,records,reference):
        return {key:dict(color_alpha=color_metrics(value,reference[key],self.np),
            native_fields=batch.compare_fields(value,reference[key],self.np),
            native_depth_equivalence_verified=False) for key,value in records.items()}

    def archive(self,label,records):
        report=super().archive(label,records)
        report["pins"]={}
        for name in report["files"]:
            path=self.out/name;raw=path.read_bytes();entry=name[len(label)+1:-4]
            report["pins"][name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                arrays={key:dict(shape=list(value.shape),dtype=str(value.dtype),sha256=hashlib.sha256(value.tobytes()).hexdigest())
                    for key,value in records[entry].items() if hasattr(value,"dtype")})
        return report


class Experiment:
    def __init__(self,adapter,configure,out,stage,*,sequence="matched"):
        need(sequence=="matched","Actor matrix requires its original Cycles controls")
        self.adapter,self.out,self.stage=adapter,Path(out),stage

    def run(self):
        a=self.adapter;settings=None;reference=None;signature=None
        result=dict(complete=False,passes=[],errors=[],restoration_errors=[],quality_equivalence_verified=False,
            experiment="corrected-filter-rt-actor-matrix",arms=list(ARMS),
            native_depth_equivalence_verified=False,complete_bank=False,promoted=False,
            matrix_scope="Six stock renders, exactly four unchanged contexts; no whole-actor extras",
            depth_scope="Original Z/TEAM/WEIGHT preserved as diagnostics; R16F depth is not repaired/qualified",
            filter_scope="EEVEE.75 versus original Cycles.75; Gaussian fit and BH kernels/jitter differ")
        try:
            settings=Settings(a.scene)
            for index,label in enumerate(ARMS):
                receipt=settings.configure(label);a.update_passes()
                self.stage("before_actor_arm",label=label)
                records,report=a.render(first=index==0)
                need(len(records)==4 and report["entries"]==4,"Exactly four native contexts required per arm")
                settings.assert_current(receipt)
                current=a.signature()
                if index==0:signature,reference=current,records
                else:
                    need(set(records)==set(reference),"Four-context identities changed")
                    need(current==signature,"Fixed actor geometry/material/camera/light/AOV scene changed")
                row=dict(label=label,engine=a.scene.render.engine,configuration=receipt,
                    fixed_scene_sha256=current,report=report,archive=a.archive(label,records),
                    comparisons={} if index==0 else a.compare(records,reference))
                if label=="eevee_trace":trace=records
                elif label=="eevee_trace_repeat":row["same_engine_repeat"]=a.compare(records,trace)
                result["passes"].append(row);batch.publish(self.out,result)
                self.stage("after_actor_arm",label=label)
            a.finish_packed();result["complete"]=True
        except Exception as error:
            result["errors"].append(repr(error));(self.out/"FAILED.log").write_text(traceback.format_exc())
        finally:
            reference=None
            if settings is not None:
                try:result["settings_restored"]=settings.restore()
                except Exception as error:result["restoration_errors"].append(repr(error))
            try:a.close()
            except Exception as error:result["restoration_errors"].append("adapter: "+repr(error))
            try:result["source_guard"]=a.verify()
            except Exception as error:result["source_guard_error"]=repr(error)
            if result["restoration_errors"] or "source_guard_error" in result:result["complete"]=False
            result["renderer_attempt_order"]=list(a.renderer_attempts)
            result["completed_context_renders"]=sum(row["report"]["entries"] for row in result["passes"])
            batch.publish(self.out,result)
        return result


class SettingsAPIFixture(EeveeAPIFixture):
    def build(self):
        super().build()
        self.scene.cycles.filter_width=.75
        settings=Settings(self.scene,require_gpu=False)
        try:
            self.result["actor_settings_api"]=[settings.configure(label) for label in
                ("cycles_first","eevee_filter_only","eevee_trace","eevee_trace_repeat","cycles_bookend")]
        finally:self.result["actor_settings_api_restored"]=settings.restore()
        self.result["actor_trace_rendered"]=False


def main():
    if "--settings-api" in sys.argv:
        need(sys.argv.count("--settings-api")==1,"Exactly one API mode flag required")
        sys.argv.remove("--settings-api")
        from cycles_readback_probe import main as api_entry
        api_entry(fixture_factory=SettingsAPIFixture,extra_sources=(Path(__file__),HERE/"eevee_api_probe.py",HERE/"eevee_batch_probe.py"))
    else:
        batch.main(experiment_factory=Experiment,adapter_factory=Adapter,
            extra_sources=(Path(__file__),HERE/"eevee_api_probe.py"),maximum_job_bytes=MAX_JOB)


if __name__=="__main__":main()
