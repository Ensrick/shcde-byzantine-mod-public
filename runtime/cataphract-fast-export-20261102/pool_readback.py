"""Opt-in direct field transport for the existing PBR2x pool, one pose scope.

Staging, lighting, cropping, normalization and encoding remain in _render_arm.
The caller supplies its existing source/image pre-close guard. No Main IDs are
allocated here; the scoped manager owns only an official-Cycles delegate class.
"""
from contextlib import contextmanager
import time

from cycles_readback import CyclesReadback,ENGINE_ID,pointer,require

AOVS=("CAT_NATIVE_Z","CAT_NATIVE_TEAM","CAT_NATIVE_WEIGHT")


def compositor_signature(cap, *, detached_builtin_depth=False):
    """Qualify the actual identity transport, never socket names alone."""
    tree=cap.s.node_tree
    require(cap.s.use_nodes and tree is not None,"Native compositor required")
    nodes=list(tree.nodes)
    require(cap.out in nodes and cap.fields in nodes and cap.out.type==cap.fields.type=="OUTPUT_FILE",
            "Actual native output nodes required")
    layer=cap.s.view_layers[0]
    require(len(cap.s.view_layers)==1,"One native view layer required")
    for name in AOVS:
        choices=[a for a in layer.aovs if a.name==name]
        require(len(choices)==1 and choices[0].type=="VALUE","Unique native VALUE AOV required: "+name)
    expected=((cap.out,{"rgba":"Image"},"RGBA"),
              (cap.fields,{"zaid":AOVS[0],"team":AOVS[1],"weight":AOVS[2]},"BW"))
    sources=set();routes=[]
    for node,mapping,color in expected:
        require(node.format.file_format=="OPEN_EXR" and node.format.color_depth=="32" and node.format.color_mode==color,
                "Unchanged native32-bit field transport required")
        names={socket.name for socket in node.inputs}
        fields=node==cap.fields
        allowed=set(mapping)|({"z"} if fields else set())
        require(set(mapping)<=names<=allowed and len(names)==len(node.inputs),"Unexpected native compositor inputs")
        for socket in node.inputs:
            if socket.name=="z" and detached_builtin_depth:
                require(len(socket.links)==0,"Detached original Depth slot has an unexpected link")
                continue
            target=mapping.get(socket.name,"Depth")
            require(len(socket.links)==1,"One identity compositor link required")
            link=socket.links[0];source=link.from_node
            require(source.type=="R_LAYERS" and link.from_socket==source.outputs.get(target)
                    and source.scene in (None,cap.s) and source.layer in ("",layer.name),
                    "Native compositor field is not a raw selected RenderLayers pass")
            sources.add(pointer(source))
            if socket.name!="z":routes.append((pointer(node),socket.name,target))
    require(len(sources)==1,"One common native RenderLayers source required")
    return dict(tree=pointer(tree),out=pointer(cap.out),fields=pointer(cap.fields),
                render_layer=next(iter(sources)),routes=sorted(routes),
                z_present=any(s.name=="z" for s in cap.fields.inputs))


@contextmanager
def detached_depth_route(cap):
    """Keep the original z slot but detach its link while the pass is disabled."""
    original=compositor_signature(cap)
    layer=cap.s.view_layers[0]
    require(original["z_present"] and layer.use_pass_z is True,"Original linked and enabled Depth required")
    tree=cap.s.node_tree
    tree.links.remove(cap.fields.inputs["z"].links[0])
    try:
        require(compositor_signature(cap,detached_builtin_depth=True)==original,
                "Detaching built-in Depth changed another compositor route")
        yield original
    finally:
        require(layer.use_pass_z is True,"Restore the built-in Depth pass before reconnecting its original link")
        require(compositor_signature(cap,detached_builtin_depth=True)==original,
                "Detached compositor changed before Depth route restoration")
        # Blender may replace its output socket when the pass flag changes.
        render_layers=next(node for node in tree.nodes if pointer(node)==original["render_layer"])
        depth=render_layers.outputs.get("Depth")
        require(depth is not None,"Restored Render Layers node has no built-in Depth output")
        tree.links.new(depth,cap.fields.inputs["z"])
        require(compositor_signature(cap)==original,"Original compositor Depth link did not restore")


class DirectPoolReadback:
    engine_id=ENGINE_ID

    def __init__(self,cap,mode,pre_close,*,diagnostic_compositor=False,postprocess_capability=None,
                 omit_builtin_depth=False):
        began=time.monotonic()
        require(type(diagnostic_compositor) is bool,"diagnostic_compositor must be an exact bool")
        require(type(omit_builtin_depth) is bool and not (omit_builtin_depth and diagnostic_compositor),
                "Depth omission requires owned direct readback with no compositor execution")
        require(postprocess_capability is None or diagnostic_compositor,
                "Postprocess capability requires explicit diagnostic compositor mode")
        require(mode=="pbr2x" and callable(pre_close),"PBR2x with existing source/image pre-close guard required")
        require(getattr(cap,"render_backend",None) is None,"Pool already has an active backend")
        original_facing_groups=getattr(cap,"plan_policy",None) is not None
        if original_facing_groups:
            from original_facing_group import OriginalFacingGroupPlanner
            from render_catalog import SourceRenderCatalog
            require(cap.plan_policy is OriginalFacingGroupPlanner and getattr(cap,"full_source",None) is True
                    and type(getattr(cap,"max_contexts",None)) is int and cap.max_contexts==30
                    and type(cap.max_pixels) is int and cap.max_pixels==2**21
                    and type(getattr(cap,"render_catalog",None)) is SourceRenderCatalog,
                    "Exact original-facing full-source30-context2Mi-pixel catalogue required")
        else:
            require(type(cap.max_pixels) is int and 0<cap.max_pixels<=2**20,
                    "Default direct readback film bound must be1..1Mi pixels")
        self.cap,self.guard=cap,pre_close;self.phase=cap.phase
        require(self.phase is not None,"Snapshot must precede direct backend entry")
        import bpy
        import numpy as np
        import cycles
        self.bpy,self.np=bpy,np
        self.main=(bpy.data.filepath,tuple((s.name,pointer(s)) for s in bpy.data.scenes))
        self.signature=compositor_signature(cap)
        self._detach_depth=omit_builtin_depth
        self._depth_route=None
        manager_started=time.monotonic()
        options={} if not diagnostic_compositor else {"diagnostic_compositor":True}
        if postprocess_capability is not None:options["postprocess_capability"]=postprocess_capability
        if original_facing_groups:options["original_facing_groups"]=True
        if omit_builtin_depth:options["omit_builtin_depth"]=True
        self.manager=CyclesReadback(bpy,np,cycles,cap.s,cap.s.view_layers[0],max_pixels=cap.max_pixels,
            pre_close=self._pre_close,**options)
        manager_constructor_seconds=time.monotonic()-manager_started
        self.entered=self.closed=False;self.calls=0;self.seconds=0.;self.open_seconds=0.;self.close_seconds=0.
        self.record=dict(mode="direct",phase=self.phase,complete=False,quality_equivalence_verified=False,
            constructor_seconds=time.monotonic()-began,manager_constructor_seconds=manager_constructor_seconds)
        if diagnostic_compositor:self.record["diagnostic_compositor"]=True

    def _current(self):
        require(self.cap.phase==self.phase,"Readback scope cannot cross a snapshot boundary")
        require((self.bpy.data.filepath,tuple((s.name,pointer(s)) for s in self.bpy.data.scenes))==self.main,
                "Readback cannot cross a replaced Main/scene")

    def _pre_close(self):
        began=time.monotonic()
        self._current()
        require(self._live_compositor()==self.signature,"Native compositor identity/routes changed")
        self.cap._preflight_parking()
        self.cap._preflight_meshes([v[0] for v in self.cap.tile_geometry.values()],allow_slots=True)
        proof=self.guard()  # Existing source, image/node/payload, execution and owner policy.
        if isinstance(proof,dict):self.record["pre_close_policy"]=proof
        self.record["pre_close_guard_passed"]=True
        self.record["pre_close_policy_seconds"]=time.monotonic()-began

    def __enter__(self):
        self._current();require(not self.entered,"Direct pool scope cannot re-enter")
        require(compositor_signature(self.cap)==self.signature,"Native compositor changed before backend entry")
        began=time.monotonic()
        if self._detach_depth:
            route=detached_depth_route(self.cap)
            route.__enter__()
            self._depth_route=route
        try:
            self.manager.__enter__()
        except BaseException as primary:
            try:self._restore_depth_route()
            except BaseException as cleanup:
                raise BaseExceptionGroup("Direct readback entry and Depth restoration failed",[primary,cleanup])
            raise
        self.open_seconds=time.monotonic()-began
        self.cap.render_backend=self;self.entered=True
        self.record["open_seconds"]=self.open_seconds
        return self

    def _live_compositor(self):
        return compositor_signature(self.cap,detached_builtin_depth=self._depth_route is not None)

    def _restore_depth_route(self):
        if self._depth_route is not None:
            route,self._depth_route=self._depth_route,None
            route.__exit__(None,None,None)
            self.record["builtin_depth_route_restored"]=True

    def validate(self,arm):
        self._current()
        require(self.entered and not self.closed and self.cap.render_backend is self and arm=="pbr2x",
                "Exact active PBR2x readback backend required")
        current=self._live_compositor();before=dict(self.signature)
        current.pop("z_present");before.pop("z_present")
        require(current==before,"Native mandatory compositor routes changed during stream")

    def render(self,arm,extent):
        self.validate(arm)
        require((self.cap.s.render.resolution_x,self.cap.s.render.resolution_y)==extent,"Actual pool film changed")
        began=time.monotonic();fields,receipt=self.manager.render();self.seconds+=time.monotonic()-began;self.calls+=1
        self.record["last_job"]=receipt
        return fields,receipt

    def close(self):
        if self.closed:return self.record
        require(not self.entered or self.cap.render_backend is self,"Refuse replacing a foreign pool backend")
        began=time.monotonic();cleanup=self.manager.close();self.close_seconds=time.monotonic()-began
        self._restore_depth_route()
        require(not (self.entered and self._detach_depth) or self.record.get("builtin_depth_route_restored") is True,
                "Original Depth route restoration is required before closing readback")
        if self.entered:self.cap.render_backend=None
        self.closed=True
        self.record.update(complete=True,calls=self.calls,render_read_seconds=self.seconds,
            close_seconds=self.close_seconds,manager_cleanup=cleanup,manager_stats=self.manager.stats(),
            close_release_seconds=max(0.,self.close_seconds-self.record.get("pre_close_policy_seconds",0.)),
            lifecycle_scope="One phase, all stream groups; closes before stock controls/next snapshot/pool deletion")
        return self.record

    def __exit__(self,kind,error,traceback):
        try:self.close()
        except BaseException as cleanup:
            if error is not None:raise BaseExceptionGroup("Pool render and readback cleanup failed",[error,cleanup])
            raise
        return False
