"""Actual actor96->97->96 persistent-field gate through the shared bootstrap.

No rendering or banks. Three fresh existing native joins are references only;
their work is timed separately from persistent cold/warm snapshot preparation.
"""
import argparse
import hashlib
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))

from actor_material_diagnostics import material_state,changed_materials


def need(value,message):
    if not value:raise RuntimeError(message)


def local_signatures(records,semantic,signature):
    result={}
    for record in records.values():
        key=tuple(sorted(record.logical_assignments))
        need(key not in result,"Duplicate descriptor logical assignments")
        value=signature(record.prototype,semantic=semantic)
        # This world matrix is not consumed by the pool: original anchor TRS
        # and native facing readback supply its render frame. Local fields,
        # original frame equality and actual pool assignment are separate gates.
        frame=value.pop("matrix")
        result[key]=dict(fields=value,unused_prototype_matrix=frame)
    return result


def compare_local(left,right):
    need(set(left)==set(right),"Fresh and persistent descriptor coverage differs")
    changed=[]
    for key in left:
        if left[key]["fields"]!=right[key]["fields"]:
            differences=[name for name in set(left[key]["fields"])|set(right[key]["fields"])
                if left[key]["fields"].get(name)!=right[key]["fields"].get(name)]
            changed.append(dict(assignments=[(name,list(mats)) for name,mats in key],fields=sorted(differences)))
    need(not changed,"Persistent versus fresh native local fields differ: "+repr(changed[:8]))
    return dict(descriptors=len(left),all_local_topology_position_corner_normal_UV_attribute_material_fields_exact=True,
        unused_matrix_digest_differences=sum(left[key]["unused_prototype_matrix"]!=right[key]["unused_prototype_matrix"] for key in left))


def source_receipt(cap,signature,transforms,np):
    """Immutable pose data/channels, separate from recomputed RNA world caches."""
    result={}
    for name,obj in cap.clones.items():
        fields=signature(obj);fields.pop("matrix")
        channels=tuple((key,getattr(obj,key) if key=="rotation_mode" else tuple(getattr(obj,key))) for key in transforms)
        slots=tuple((slot.link,slot.material.as_pointer() if slot.material else 0) for slot in obj.material_slots)
        result[name]=(obj.as_pointer(),obj.data.as_pointer(),fields,channels,slots,
            hashlib.sha256(np.ascontiguousarray(cap.points[name])).hexdigest(),
            tuple(tuple(float(value) for value in row) for row in cap.matrices[name]))
    return result


def close_reference(owner,primary=None):
    """A failed comparison never skips the reference owner's native cleanup."""
    try:
        receipt=owner.close()
        need(receipt.get("complete") is True and receipt.get("remaining_owned_ids")==0,"Fresh reference cleanup incomplete")
    except BaseException as cleanup:
        if primary is not None:raise BaseExceptionGroup("Actor comparison and reference cleanup failed",[primary,cleanup])
        raise
    if primary is not None:raise primary
    return receipt


class WarmExperiment:
    def __init__(self,cap,out,cases,frames,np,native,quantize,stage,*,mode,reuse_cycle=False,
                 geometry_controls=False,backend_scope_factory=None,backend_pre_close=None,**options):
        need(mode=="pbr2x" and cap.full_source and len(cases)==74 and len(cap.sources)==170
            and len(cap.cases)==78 and not reuse_cycle and not geometry_controls and backend_scope_factory is None,
            "Exact full actor no-render warm gate required")
        need(not options,"Unknown warm experiment options")
        self.cap,self.out,self.frames,self.stage,self.np=cap,Path(out),frames,stage,np

    def run(self):
        import bpy
        from hybrid_batch import TRANSFORMS
        from occluder_join import OccluderJoin,signature
        from joined_render_catalog import capture_layout,matrix_values
        from joined_pool_probe import publish
        from persistent_join import fields
        from actor_field_diagnostics import ActorFieldHistory
        cap=self.cap;result=dict(complete=False,errors=[],poses=[],render_calls=0,native_pixels_verified=False,
            quality_equivalence_verified=False,complete_bank=False,installed=False,passes=[])
        first_ids=None;first_local=None;material_before=None
        field_history=ActorFieldHistory(self.np,fields)
        try:
            material_before=material_state(cap,bpy)
            publish(self.out/"SOURCE_MATERIALS_BEFORE.json",material_before)
            for index,phase in enumerate((96,97,96)):
                row=dict(phase=phase,source_frame=self.frames[phase]);result["poses"].append(row)
                self.stage("before_actor_warm_snapshot",phase=phase)
                began=time.monotonic();cap.snapshot(self.frames[phase]);row["snapshot_prepare_seconds"]=time.monotonic()-began
                arena=cap.render_catalog.arena
                row["arena_prepare"]=dict(arena.timings[-1]);row["numeric_retained_bytes"]=arena.bytes
                self.stage("after_actor_warm_snapshot",phase=phase)
                ids=tuple(sorted((key,record.prototype.as_pointer(),record.prototype.data.as_pointer())
                    for key,record in arena.records.items()))
                if first_ids is None:first_ids=ids
                else:need(ids==first_ids,"Persistent actor Object/Mesh IDs changed")
                row["persistent_descriptor_count"]=len(ids)
                frozen_layout=capture_layout(cap);frozen_source=source_receipt(cap,signature,TRANSFORMS,self.np)
                persistent=local_signatures(arena.records,arena.builder.semantic,signature)
                label=str(index)+"_"+str(phase)
                row["incident_fields"]=field_history.capture(label,cap,arena.records)
                if index:row["incident_repeat_fields"]=field_history.compare(label,"0_96")
                repeat_error=None
                if first_local is None:first_local=persistent
                elif phase==96:
                    try:row["recovered96"]=compare_local(persistent,first_local)
                    except BaseException as error:
                        # Preserve the exact failure, but finish the current
                        # independent reference to identify the changed input.
                        repeat_error=error;row["recovered96_error"]=repr(error)
                # Validate original frames again immediately before reference
                # construction, without comparing unused prototype world caches.
                try:
                    for record in arena.records.values():
                        anchor=record.facing_anchor
                        for name,_ in record.logical_assignments:
                            need(matrix_values(cap.clones[name].matrix_world)==matrix_values(cap.clones[anchor].matrix_world)
                                and matrix_values(cap.matrices[name])==matrix_values(cap.matrices[anchor]),"Original descriptor member frame differs")
                except BaseException as error:
                    if repeat_error is not None:raise BaseExceptionGroup("Repeat and original-frame validation failed",[repeat_error,error])
                    raise
                reference=None;primary=None
                try:
                    self.stage("before_actor_fresh_reference",phase=phase);began=time.monotonic()
                    reference=OccluderJoin(cap,render_keys=cap.render_keys,bpy=bpy,allow_hue=True)
                    build=reference.build();row["fresh_reference_seconds"]=time.monotonic()-began
                    need(build.get("complete") and build.get("native_geometry_verified") and build.get("render_calls")==0,
                        "Fresh native reference construction failed")
                    row["fresh_reference_geometry"]=dict(before=build["geometry_before"],after=build["geometry_after"])
                    row["incident_fresh_fields"]=field_history.capture(label+"_reference",cap,reference.render_descriptors)
                    row["incident_fresh_comparison"]=field_history.compare(label+"_reference",label)
                    row["comparison"]=compare_local(persistent,local_signatures(reference.render_descriptors,reference.semantic,signature))
                except BaseException as error:
                    primary=error if repeat_error is None else BaseExceptionGroup("Repeat and fresh-reference comparison failed",[repeat_error,error])
                finally:
                    if reference is not None:
                        try:row["fresh_reference_cleanup"]=close_reference(reference,primary)
                        except BaseException as error:
                            if repeat_error is not None and primary is None:
                                raise BaseExceptionGroup("Repeat and fresh-reference cleanup failed",[repeat_error,error])
                            raise
                    elif primary is not None:raise primary
                try:
                    self.stage("after_actor_fresh_reference",phase=phase)
                    need(capture_layout(cap)==frozen_layout and source_receipt(cap,signature,TRANSFORMS,self.np)==frozen_source,
                        "Fresh reference changed current source snapshots/capture tables/channels")
                    row["source_snapshot_fields_channels_frames_exact"]=True
                    publish(self.out/"ACTOR_WARM.json",result)
                except BaseException as error:
                    if repeat_error is not None:raise BaseExceptionGroup("Repeat and post-reference validation failed",[repeat_error,error])
                    raise
                if repeat_error is not None:raise repeat_error
            need(arena.refreshes==2 and len(arena.timings)==3,"Exactly one cold and two warm preparations required")
            result.update(persistent_ids_exact=True,warm_refreshes=2,arena_timings=list(arena.timings),numeric_retained_bytes=arena.bytes)
        except BaseException as error:
            import traceback
            result["errors"].append(repr(error));result["traceback"]="".join(traceback.format_exception(error))[-32000:]
            try:result["persistent_catalog_failure"]=cap.render_catalog.report()
            except BaseException as diagnostic:result["failure_observation_error"]=repr(diagnostic)
        try:
            result["incident_field_history"]=field_history.receipt()
            if material_before is not None:
                current=material_state(cap,bpy)
                publish(self.out/"SOURCE_MATERIALS_AFTER.json",current)
                changes=changed_materials(material_before,current)
                publish(self.out/"SOURCE_MATERIAL_CHANGES.json",changes)
                result["source_material_borrowing"]=dict(changed=changes["changed"],material_domain=changes["material_domain"],
                    files={name:hashlib.sha256((self.out/name).read_bytes()).hexdigest() for name in
                        ("SOURCE_MATERIALS_BEFORE.json","SOURCE_MATERIALS_AFTER.json","SOURCE_MATERIAL_CHANGES.json")},
                    ownership_policy_changed=False)
        except BaseException as diagnostic:result["errors"].append("incident diagnostics: "+repr(diagnostic))
        # One action-boundary original-source guard is required even after a
        # failed snapshot/comparison. Never infer preservation from cleanup.
        try:
            result["source_guard"]=cap.verify()
            need(result["source_guard"].get("original_geometry_UVs_skin_shader_graphs_actions_fists_and_source_unchanged") is True,
                "Original action-boundary source guard did not establish preservation")
        except BaseException as error:result["errors"].append("source guard: "+repr(error))
        result["complete"]=len(result["poses"])==3 and not result["errors"]
        result["limits"]=["Actual current lance_walk96/97 only; all17 actions remain unverified",
            "Three existing native joins are QA references, excluded from warm cost",
            "No raster/pixel/team-mask/shadow/final C# or45-minute qualification",
            "Numeric128MiB budget is retained-size postcheck; Job cap is the hard process ceiling"]
        publish(self.out/"ACTOR_WARM.json",result)
        return result


def main():
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument("--full-inventory",action="store_true");parser.add_argument("--allocator-cache",default="off")
    parser.add_argument("--hybrid1x",action="store_true");parser.add_argument("--reuse-cycle",action="store_true")
    parser.add_argument("--geometry-controls",action="store_true")
    args,_=parser.parse_known_args(sys.argv[sys.argv.index("--")+1:])
    need(args.full_inventory and args.allocator_cache=="off" and not args.hybrid1x and not args.reuse_cycle
        and not args.geometry_controls,"Explicit full-inventory no-render gate requires allocator-cache off and no render controls")
    def factory(cap):
        from persistent_join import PersistentJoinedRenderCatalog
        return PersistentJoinedRenderCatalog(cap)
    from hybrid_batch_probe import main as run
    extras=tuple(HERE/name for name in ("actor_warm_probe.py","persistent_join.py","join_layout.py",
        "joined_render_catalog.py","joined_pool_probe.py","occluder_join.py","join_probe.py","native_group_probe.py",
        "actor_material_diagnostics.py","actor_field_diagnostics.py"))
    return run(catalog_factory=factory,experiment_factory=WarmExperiment,extra_sources=extras)


if __name__=="__main__":main()
