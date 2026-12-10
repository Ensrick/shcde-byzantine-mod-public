"""Scoped official-Cycles pass transport across separate background render jobs.

No renderer loop, source shader edits, graph edits, or retained RenderResult/
RenderPass RNA. The diagnostic-only opt-in lets the caller's existing compositor
write its existing outputs after the owned pass copy. Default transport has no
compositor output. Returned top-down float32 arrays are caller-owned.
Default films are bounded to1Mi pixels; the exact original-facing role permits
2Mi pixels (28 retained NumPy bytes/pixel,44 peak while
copying the final scalar). Blender/GPU buffers are additional, not measured here.
"""
import hashlib
from pathlib import Path
import threading
import time

ENGINE_ID="CAT_CYCLES_READBACK"
MAX_PIXELS=1024*1024
PASS_LAYOUT=(("rgba","Combined",4),("aid","CAT_NATIVE_Z",1),
             ("weight","CAT_NATIVE_WEIGHT",1),("team","CAT_NATIVE_TEAM",1))
FLAGS=("bl_use_eevee_viewport","bl_use_preview","bl_use_exclude_layers",
       "bl_use_spherical_stereo","bl_use_custom_freestyle","bl_use_alembic_procedural")
SAVED_FLAGS=("use_compositing","use_sequencer","use_persistent_data")
ADDON=Path("C:/Program Files/Blender Foundation/Blender 4.4/4.4/scripts/addons_core/cycles")
ADDON_SHA={"__init__.py":"8457411094a72d5932f094a58fa51728a1e30881845f0df5bede24eb211f497e",
           "engine.py":"a3f3681d3eb0c31cfaf243a4b0fde0f2b2abc331707a8798d63cfef05071d913"}


def require(condition,message):
    if not condition:raise RuntimeError(message)


def pointer(value):return value.as_pointer() if value is not None else 0


def registered_engine(bpy,identifier):return bpy.types.RenderEngine.bl_rna_get_subclass_py(identifier,None)


def official_signature(bpy,cycles):
    require(bpy.app.background and bpy.app.version==(4,4,0) and bpy.app.build_hash==b"05377985c527",
            "Pinned background Blender4.4.0 required")
    require(Path(cycles.__file__).resolve()==(ADDON/"__init__.py").resolve() and
            Path(cycles.engine.__file__).resolve()==(ADDON/"engine.py").resolve(),"Unexpected official Cycles module path")
    for name,digest in ADDON_SHA.items():require(hashlib.sha256((ADDON/name).read_bytes()).hexdigest()==digest,"Official Cycles source changed")
    return dict(build_hash="05377985c527",addon_sha256=dict(ADDON_SHA))


def diagnostic_postprocess_proof(cycles,*,postprocess_capability=None):
    """Describe the actual public flag without registering/creating an engine.

    This pure evidence helper does not infer a value from the RNA default. The
    caller must separately qualify the installed build before relying on it.
    """
    import inspect
    capability_record=None
    if postprocess_capability is not None:
        from postprocess_capability import require_capability
        capability_record=require_capability(postprocess_capability).record()
    missing=object();stock=getattr(cycles,"CyclesRender",None)
    def type_name(value):
        return (type(value).__module__+"."+type(value).__qualname__)[:192]
    proof=dict(schema="cycles-public-postprocess-proof/1",attribute="bl_use_postprocess",
        qualified=False,actual_type=None,actual_value=None,actual_value_repr=None,
        declared_descriptor_type=None,read_error_type=None,
        stock_attribute_absent=False,postprocess_capability=capability_record,
        registration_source_ref="05377985c527e36f04c241610e7332b7828e0cdf",
        registration_source="source/blender/makesrna/intern/rna_render.cc:938-941",
        registration_mapping="Public true clears RE_USE_POSTPROCESS; no default fallback is used")
    declared=inspect.getattr_static(stock,"bl_use_postprocess",missing)
    if declared is not missing:proof["declared_descriptor_type"]=type_name(declared)
    try:value=getattr(stock,"bl_use_postprocess")
    except AttributeError as error:
        if declared is missing and stock is not None:
            proof["stock_attribute_absent"]=True
            proof["qualified"]=capability_record is not None
        else:proof["read_error_type"]=type_name(error)
        return proof
    except Exception as error:
        proof["read_error_type"]=type_name(error);return proof
    if value is missing:return proof
    proof["actual_type"]=type_name(value)
    proof["actual_value"]=value if type(value) is bool else None
    if type(value) is str:description=repr(value[:96])
    elif type(value) is int and value.bit_length()>128:description="<builtins.int outside128bitbound>"
    elif type(value) in (bool,int,float,type(None)):description=repr(value)
    else:description="<"+type_name(value)+">"
    proof["actual_value_repr"]=description[:192]
    proof["qualified"]=type(value) is bool and value
    return proof


def read_native_passes(result,extent,layer_name,np,*,max_pixels=MAX_PIXELS):
    """Copy exact native values and flip every field from bottom-up to top-down."""
    from buffers import NativeFields
    require(type(max_pixels) is int and 0<max_pixels<=2*MAX_PIXELS,"Native pass bound must be1..2Mi pixels")
    width,height=extent
    require(type(width) is int and type(height) is int and min(width,height)>0 and width*height<=max_pixels,
            "Finite native film within its explicit pixel bound required")
    require(result is not None and (result.resolution_x,result.resolution_y)==extent,"Native RenderResult extent changed")
    require(len(result.layers)==1 and result.layers[0].name==layer_name,"Exactly the selected result layer required")
    arrays={}
    for field,name,channels in PASS_LAYOUT:
        value=result.layers[0].passes.get(name)
        require(value is not None and value.channels==channels,"Missing/wrong native pass: "+name)
        raw=np.empty(width*height*channels,np.float32);value.rect.foreach_get(raw)
        require(np.isfinite(raw).all(),"Nonfinite native pass: "+name)
        shape=(height,width,4) if channels==4 else (height,width)
        array=raw.reshape(shape)[::-1].copy();array.flags.writeable=False
        arrays[field]=array
        del raw,array
    return NativeFields(**arrays)


class CyclesReadback:
    """Caller owns scene/layer; this scope owns only its temporary engine class.

    Select the engine once on enter. Shader/light/camera/film changes happen
    BEFORE each render(), outside engine callbacks. One native render per job.
    A caller must close before replacing the scene or opening another .blend.
    """
    engine_id=ENGINE_ID

    def __init__(self,bpy,np,cycles,scene,view_layer,*,max_pixels=MAX_PIXELS,stage=None,pre_close=None,
                 diagnostic_compositor=False,postprocess_capability=None,original_facing_groups=False,
                 omit_builtin_depth=False, fixed_threads=2):
        require(type(diagnostic_compositor) is bool,"diagnostic_compositor must be an exact bool")
        require(type(omit_builtin_depth) is bool and not (omit_builtin_depth and diagnostic_compositor),
                "Omitting built-in Depth requires direct readback without a compositor")
        require(type(fixed_threads) is int and (fixed_threads == 2 or fixed_threads == 1
                and not (original_facing_groups or diagnostic_compositor) and scene.cycles.device == "CPU"),
                "One thread is limited to a bounded direct CPU control")
        require(diagnostic_compositor or postprocess_capability is None,"Capability is diagnostic-only")
        if postprocess_capability is not None:
            from postprocess_capability import require_capability
            require_capability(postprocess_capability)
        require(type(original_facing_groups) is bool,"original_facing_groups must be an exact bool")
        if original_facing_groups:
            require(type(max_pixels) is int and max_pixels==2*MAX_PIXELS,"Original-facing readback requires exactly2Mi pixels")
        else:
            require(type(max_pixels) is int and 0<max_pixels<=MAX_PIXELS,"Readback film bound must be1..1Mi pixels")
        require(pre_close is None or callable(pre_close),"Caller pre-close guard must be callable")
        self.bpy,self.np,self.cycles,self.scene,self.layer=bpy,np,cycles,scene,view_layer
        self.max_pixels,self.stage=max_pixels,stage or (lambda name,**details:None)
        self._original_facing_groups=original_facing_groups
        self.pre_close=pre_close;self._preclose_checked=False
        self.signature=official_signature(bpy,cycles);self.stock=cycles.CyclesRender
        self._diagnostic_compositor=diagnostic_compositor
        self._omit_builtin_depth=omit_builtin_depth
        self._fixed_threads=fixed_threads
        self._postprocess_capability=postprocess_capability
        if postprocess_capability is not None:postprocess_capability.recheck(self.signature)
        if diagnostic_compositor:self._postprocess_flag()
        self._thread=threading.get_ident();self._entered=self._closed=self._busy=False
        self._type=None;self._job=None;self._fields=None;self._sequence=0
        self._constructors=self._updates=self._renders=self._finishes=self._creates=self._frees=0
        self._live=set();self._cleanup_errors=[];self._recent=[];self._closed_receipt=None
        self._scene_pointer=pointer(scene);self._layer_pointer=pointer(view_layer)
        self._context_pointer=pointer(bpy.context.scene)
        self._context_layer_pointer=pointer(bpy.context.view_layer)

    def _postprocess_flag(self):
        require(self.cycles.CyclesRender is self.stock,"Diagnostic stock Cycles class changed")
        proof=diagnostic_postprocess_proof(self.cycles,postprocess_capability=self._postprocess_capability)
        require(proof["qualified"],"Diagnostic requires public stock bl_use_postprocess bool True: "+
                str({key:proof[key] for key in ("actual_type","actual_value_repr","read_error_type")}))
        return True  # Explicit owned-class declaration; absent stock is never labelled an observed bool.

    def _check(self):
        require(threading.get_ident()==self._thread,"Readback manager belongs to its constructing thread")
        require(not self._closed,"Closed readback manager")
        require(any(pointer(s)==self._scene_pointer for s in self.bpy.data.scenes),"Owned readback scene was replaced")
        require(any(pointer(v)==self._layer_pointer for v in self.scene.view_layers),"Owned readback layer was replaced")
        require(registered_engine(self.bpy,"CYCLES") is self.stock,"Stock Cycles registry identity changed")
        if self._diagnostic_compositor:
            if self._postprocess_capability is not None:
                self._postprocess_capability.recheck(official_signature(self.bpy,self.cycles))
            self._postprocess_flag()
            if self._type is not None:
                require(getattr(self._type,"bl_use_postprocess",None) is True,
                        "Diagnostic custom postprocess flag changed")
        require(pointer(self.bpy.context.scene)==self._context_pointer,"Original active context scene changed")
        require(pointer(self.bpy.context.view_layer)==self._context_layer_pointer,"Original active context layer changed")
        require(self.bpy.app.background and not self.bpy.app.is_job_running("RENDER"),"Background separate render jobs required")

    def _instance_postprocess(self,engine,phase):
        if not self._diagnostic_compositor:return
        require(self._job is not None and type(engine) is self._type
                and registered_engine(self.bpy,ENGINE_ID) is self._type
                and registered_engine(self.bpy,"CYCLES") is self.stock,
                "Diagnostic actual instance/registry identity changed")
        value=engine.bl_use_postprocess
        require(type(value) is bool and value and engine.bl_rna.identifier==ENGINE_ID,
                "Diagnostic actual instance postprocess bool True required")
        rows=self._job.setdefault("postprocess_observations",[])
        require(len(rows)<16,"Bounded instance postprocess observations exceeded")
        rows.append(dict(phase=phase,actual_type="bool",actual_value=value,
            class_id=id(type(engine)),registered_class_id=id(self._type),rna_identifier=engine.bl_rna.identifier))

    def _release(self,engine):
        handle=getattr(engine,"session",None)
        if handle:
            self.cycles.engine.free(engine)
            require(not getattr(engine,"session",None),"Official free did not release native session")
            self._live.discard(int(handle));self._frees+=1
        engine.session=None

    def _record_error(self,stage,error):
        if self._job is not None:self._job["errors"].append(dict(stage=stage,error=repr(error)))
        else:self._cleanup_errors.append(stage+": "+repr(error))

    def _make_type(self):
        owner=self;official=self.stock
        class Engine(owner.bpy.types.RenderEngine):
            bl_idname=ENGINE_ID;bl_label="Owned Cycles direct pass readback"
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs);self.session=None;owner._constructors+=1
                self._cat_generation=owner._constructors
            def __del__(self):
                try:owner._release(self)
                except Exception as error:owner._cleanup_errors.append("engine free: "+repr(error))
            def update(self,data,dg):
                before=getattr(self,"session",None)
                try:
                    owner._instance_postprocess(self,"update")
                    official.update(self,data,dg);owner._updates+=1
                    if not before and self.session:owner._creates+=1;owner._live.add(int(self.session))
                except BaseException as error:owner._record_error("official.update",error);raise
            def render(self,dg):
                try:
                    owner._instance_postprocess(self,"render")
                    require(owner._job is not None and dg.mode=="RENDER" and pointer(dg.scene)==owner._scene_pointer,
                            "Expected owned separate render job/depsgraph")
                    official.render(self,dg);owner._renders+=1;owner._job["render_calls"]+=1
                except BaseException as error:owner._record_error("official.render",error);raise
            def render_frame_finish(self):
                try:
                    owner._instance_postprocess(self,"finish")
                    require(owner._job is not None,"Unexpected render frame-finish callback")
                    official.render_frame_finish(self);owner._finishes+=1;owner._job["finish_calls"]+=1
                    require(owner._fields is None,"Duplicate native pass delivery")
                    options={} if not owner._original_facing_groups else dict(max_pixels=owner.max_pixels)
                    result=self.get_result()
                    owner._fields=read_native_passes(result,owner._job["extent"],owner.layer.name,owner.np,**options)
                    if owner._omit_builtin_depth:
                        require(result.layers[0].passes.get("Depth") is None,
                                "Native result retained the unused built-in Depth pass")
                        owner._job["builtin_depth_omitted"]=True
                    owner._job.update(engine_pointer=pointer(self),outer_session_handle=int(self.session),
                        constructor_generation=self._cat_generation,constructors=owner._constructors,
                        inner_session_reuse_directly_observed=False)
                except BaseException as error:owner._record_error("official.finish/readback",error);raise
            def update_render_passes(self,scene,layer):official.update_render_passes(self,scene,layer)
        Engine.__name__="CAT_CyclesReadback"
        for name in FLAGS:setattr(Engine,name,getattr(official,name))
        if self._diagnostic_compositor:Engine.bl_use_postprocess=self._postprocess_flag()
        return Engine

    def __enter__(self):
        self._check();require(not self._entered,"Readback manager cannot re-enter")
        require(registered_engine(self.bpy,ENGINE_ID) is None,"Readback engine identifier already registered")
        render=self.scene.render
        require(render.engine=="CYCLES" and render.threads_mode=="FIXED" and render.threads==self._fixed_threads,
                "Owned stock-Cycles scene with the requested fixed thread count required")
        if self._omit_builtin_depth:
            require(self.layer.use_pass_z is True, "Original enabled built-in Depth required before omission")
        self._saved=dict(engine=render.engine,**{name:getattr(render,name) for name in SAVED_FLAGS})
        self._type=self._make_type()
        try:
            self.bpy.utils.register_class(self._type)
            if self._omit_builtin_depth:self.layer.use_pass_z=False
            render.use_compositing=self._diagnostic_compositor;render.use_sequencer=False;render.use_persistent_data=True
            render.engine=ENGINE_ID  # Never repeat this setter between render jobs.
            self._entered=True
            self.stage("readback.open",engine=ENGINE_ID,max_pixels=self.max_pixels,
                       diagnostic_compositor=self._diagnostic_compositor)
            return self
        except BaseException as primary:
            try:self.close()
            except BaseException as cleanup:raise BaseExceptionGroup("Readback entry and cleanup failed",[primary,cleanup])
            raise

    def render(self):
        self._check();require(self._entered and not self._busy,"One nonreentrant separate readback job required")
        require(registered_engine(self.bpy,ENGINE_ID) is self._type,"Owned readback registry identity changed")
        r=self.scene.render
        require(r.engine==ENGINE_ID and r.use_persistent_data
                and r.use_compositing is self._diagnostic_compositor and not r.use_sequencer,
                "Owned readback scene flags changed")
        if self._omit_builtin_depth:
            require(self.layer.use_pass_z is False, "Built-in Depth setting changed during direct readback")
        require(r.threads_mode=="FIXED" and r.threads==self._fixed_threads and r.resolution_percentage==100
                and not r.use_border and not r.use_crop_to_border,
                "Uncropped film with the requested fixed thread count required")
        extent=(r.resolution_x,r.resolution_y)
        require(all(type(x) is int and x>0 for x in extent) and extent[0]*extent[1]<=self.max_pixels,"Readback film exceeds bound")
        self._busy=True;self._sequence+=1;self._fields=None
        self._job=dict(sequence=self._sequence,extent=extent,render_calls=0,finish_calls=0,errors=[])
        began=time.monotonic()
        try:
            self.stage("readback.before_job",sequence=self._sequence,width=extent[0],height=extent[1])
            with self.bpy.context.temp_override(scene=self.scene,view_layer=self.layer):
                result=self.bpy.ops.render.render(scene=self.scene.name,layer=self.layer.name,write_still=False)
            require(result=={"FINISHED"} and not self._job["errors"],"Native readback job failed: "+repr(self._job["errors"]))
            require(self._job["render_calls"]==self._job["finish_calls"]==1 and self._fields is not None,
                    "Exactly one native render/finish/pass delivery required")
            fields=self._fields;self._fields=None
            receipt=dict(self._job,seconds=time.monotonic()-began,orientation="top-down",dtype="float32",
                array_bytes=sum(value.nbytes for value in fields),stock_engine_untouched=True,
                diagnostic_compositor=self._diagnostic_compositor)
            self._recent=(self._recent+[receipt])[-8:]
            self.stage("readback.after_job",sequence=self._sequence,width=extent[0],height=extent[1],seconds=receipt["seconds"])
            return fields,receipt
        finally:self._job=None;self._fields=None;self._busy=False

    def stats(self):
        result=dict(diagnostic_compositor=self._diagnostic_compositor,
            constructors=self._constructors,official_updates=self._updates,native_renders=self._renders,
            official_finishes=self._finishes,created_outer_sessions=self._creates,freed_outer_sessions=self._frees,
            live_outer_session_handles=sorted(self._live),recent_jobs=list(self._recent),cleanup_errors=list(self._cleanup_errors),
            inner_session_reuse_directly_observed=False,closed=self._closed)
        if self._postprocess_capability is not None:result["postprocess_capability"]=self._postprocess_capability.record()
        return result

    def close(self):
        if self._closed:return dict(self._closed_receipt)
        self._check();require(not self._busy,"Cannot close an active render job")
        if self._type is None:
            self._closed=True;self._closed_receipt=dict(complete=True,registered=False);return dict(self._closed_receipt)
        current=registered_engine(self.bpy,ENGINE_ID)
        require(current in (None,self._type),"Refuse unregistering a foreign readback engine")
        r=self.scene.render
        require(r.engine in (ENGINE_ID,self._saved["engine"]),"Refuse overwriting a foreign scene engine")
        # Engine restoration and class unregister free persistent data globally.
        # A caller with source/Main ownership policy must qualify it FIRST.
        if self.pre_close is not None:self.pre_close();self._preclose_checked=True
        # Restore the scene before unregister, whose RNA implementation frees
        # persistent render data. Stock __del__/official.free owns native release.
        r.engine=self._saved["engine"]
        for name in SAVED_FLAGS:setattr(r,name,self._saved[name])
        if self._omit_builtin_depth:
            self.layer.use_pass_z=True
            require(self.layer.use_pass_z is True,"Built-in Depth setting did not restore")
        if current is self._type:self.bpy.utils.unregister_class(self._type)
        require(registered_engine(self.bpy,ENGINE_ID) is None and registered_engine(self.bpy,"CYCLES") is self.stock,
                "Readback/stock engine registry cleanup failed")
        require(not self._live and not self._cleanup_errors,"Native readback session release incomplete")
        require(r.engine==self._saved["engine"] and all(getattr(r,k)==self._saved[k] for k in SAVED_FLAGS),"Readback flags not restored")
        self._closed=True;self._closed_receipt=dict(complete=True,registered=True,scene_flags_restored=True,
            stock_registration_preserved=True,owned_class_unregistered=True,
            caller_pre_close_guard_checked=self._preclose_checked,stats=self.stats())
        return dict(self._closed_receipt)

    def __exit__(self,kind,error,traceback):
        try:self.close()
        except BaseException as cleanup:
            if error is not None:raise BaseExceptionGroup("Readback operation and cleanup failed",[error,cleanup])
            raise
        return False
