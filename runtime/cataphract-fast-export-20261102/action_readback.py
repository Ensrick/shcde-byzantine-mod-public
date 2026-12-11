"""Explicit action lifetime over owned, parked pool pose transitions.

The strict worker entry bundle is validated, not a caller boolean. The same
heavy source/image/execution guard runs once on final close. Per-pose deletion
retains existing pool/clone ownership preflights and requires an idle, hidden,
explicit transition. No source geometry/material/sample changes.
"""
import math
import re
import time

from pool_readback import DirectPoolReadback
from cycles_readback import pointer,require


def validate_entry(proof,cap,main):
    require(isinstance(proof,dict) and proof.get("main_identity")==main,"Actual worker Main identity entry bundle required")
    source=proof.get("source_guard",{});image=proof.get("image_bookend",{});execution=proof.get("execution_inputs",{})
    require(all(isinstance(v,dict) for v in (source,image,execution)),"Structured worker entry receipts required")
    require(source.get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True
        and type(source.get("maximum_snapshot_error_m")) in (int,float)
        and 0<=source["maximum_snapshot_error_m"]<4e-6
        and re.fullmatch("[0-9a-f]{64}",source.get("source",{}).get("sha256","")) is not None,
        "Actual protected source entry receipt required")
    require(all(type(image.get(k)) is int and image[k]>0 for k in (
        "initial_image_count","packed_image_count","node_binding_trees","packed_payload_bytes_hashed"))
        and image.get("unknown_graphs")==[],"Complete protected image/node/packed entry receipt required")
    inventory=image.get("graph_inventory",{})
    require(isinstance(inventory,dict) and inventory.get("inventory_complete") is True
        and inventory.get("overflow_kinds")==[] and inventory.get("binding_trees")==image["node_binding_trees"],
        "Actual complete image graph inventory required")
    require(execution.get("schema")=="cat-execution-inputs/1" and execution.get("source_ref")==proof.get("source_ref")
        and re.fullmatch("[0-9a-f]{40}",proof.get("source_ref","")) is not None
        and execution.get("action")==proof.get("action") and proof.get("action")=="lance_walk",
        "Actual committed action execution entry receipt required")
    files=execution.get("files",[])
    require(isinstance(files,list) and 0<len(files)<=4096 and all(
        isinstance(f,dict) and type(f.get("bytes")) is int and f["bytes"]>0
        and re.fullmatch("[0-9a-f]{64}",f.get("normalized_sha256","")) is not None
        and f["normalized_sha256"]==f.get("committed_normalized_sha256") for f in files),
        "Committed execution entry hashes required")
    canvas=source.get("native_canvas",{})
    require(all(canvas.get(k)==cap.native_cfg["canvas"][k] for k in ("width","height")),"Entry native canvas differs")


class ActionPoolReadback(DirectPoolReadback):
    allows_pose_transition=True

    def __init__(self,cap,mode,pre_close,entry_policy,*,omit_builtin_depth=False):
        super().__init__(cap,mode,pre_close,omit_builtin_depth=omit_builtin_depth)
        validate_entry(entry_policy,cap,self.main)
        self.entry_policy=entry_policy;self.parked=False;self.pending_frame=None;self.transitions=0
        self.source_ids=self._source_ids();self.action_started=None
        self.record.update(lifetime="action",entry_policy=entry_policy,pose_transitions=0,transition_receipts=[])

    def _source_ids(self):
        return tuple(sorted((name,pointer(ob),pointer(ob.data)) for name,ob in self.cap.sources.items()))

    def _current(self):
        if not getattr(self,"parked",False):super()._current()
        else:
            require((self.bpy.data.filepath,tuple((s.name,pointer(s)) for s in self.bpy.data.scenes))==self.main,
                "Parked action cannot cross Main replacement")
        if hasattr(self,"source_ids"):require(self._source_ids()==self.source_ids,"Original source IDs changed during action")

    def __enter__(self):
        self.action_started=time.monotonic()
        return super().__enter__()

    def validate(self,arm):
        require(not self.parked,"Cannot render during parked pose transition")
        super().validate(arm)

    def begin_pose(self,frame):
        self.validate("pbr2x")
        require(type(frame) in (int,float) and math.isfinite(frame),"Finite explicit source frame required")
        self.manager._check()
        require(not self.manager._busy and self.manager._job is None and self.manager._fields is None,
                "Pose deletion requires an idle readback manager")
        require(all(ob.hide_render for slot in self.cap._slots for ob in (*slot["objects"],*slot["lights"])),
                "Pose transition requires hidden parked pool slots")
        self.cap._preflight_parking()
        self.cap._preflight_meshes([v[0] for v in self.cap.tile_geometry.values()],allow_slots=True)
        self.parked=True;self.pending_frame=frame

    def end_pose(self,frame):
        require(self.parked and self.pending_frame==frame and self.cap.phase==frame,
                "Expected completed owned pose transition")
        self._current()
        require(self._live_compositor()==self.signature,"Compositor changed during pose transition")
        self.phase=self.cap.phase;self.parked=False;self.pending_frame=None;self.transitions+=1
        row=dict(frame=frame,outer_handles=self.manager.stats()["live_outer_session_handles"],
                 source_ids_preserved=True)
        self.record["transition_receipts"]=(self.record["transition_receipts"]+[row])[-8:]
        self.record["pose_transitions"]=self.transitions

    def close(self):
        was_closed=self.closed
        result=super().close()
        result["lifecycle_scope"]="One action across owned parked poses; closes before stock controls/final pool deletion"
        if not was_closed and self.action_started is not None:result["action_scope_seconds"]=time.monotonic()-self.action_started
        return result
