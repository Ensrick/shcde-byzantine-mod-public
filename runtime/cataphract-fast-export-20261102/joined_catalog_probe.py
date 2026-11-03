"""Asset-free real-pool/descriptor ID lifecycle gate; no rendering or assets.

Controlled triangles replace only the expensive actor/occluder constructor.
Actual _Pool staging, complete Mesh.copy, DATA slots, RNA assignment, parking,
OwnedIDs client preservation and final cleanup run in installed Blender.
"""
import argparse
from collections import OrderedDict
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))


def need(value,message):
    if not value:raise RuntimeError(message)


def publish(path,value):
    raw=json.dumps(value,indent=2,allow_nan=False)+"\n"
    need(len(raw.encode())<=256*1024,"Bounded catalog fixture receipt exceeded")
    path.write_text(raw,encoding="utf-8")


def expected_rejection(error, prefix, label):
    """A refusal at an earlier admission stage cannot prove a later negative."""
    if not isinstance(error, RuntimeError) or not str(error).startswith(prefix):
        raise RuntimeError(label+" was not rejected at its intended stage: "+repr(error)) from error
    return dict(error=repr(error), diagnostic=getattr(error,"diagnostic",None), intended_stage_verified=True)


def rejection_probe(call, prefix, label, verify, cleanup):
    """Always release this fixture's injection; preserve its original failure."""
    primary=None;receipt=None
    try:
        caught=None
        try:call()
        except RuntimeError as error:caught=error
        receipt=expected_rejection(caught,prefix,label)
        verify()
    except BaseException as error:primary=error
    try:cleanup()
    except BaseException as secondary:
        if primary is not None:raise BaseExceptionGroup("Fixture negative and injection cleanup failed",[primary,secondary])
        raise
    if primary is not None:raise primary
    return receipt


def run_fixture(bpy,np,Matrix,out,*,before_alloc=None):
    from hybrid_batch import _Pool,TRANSFORMS,TILED
    from joined_render_catalog import JoinedRenderCatalog,capture_layout,matrix_values,matrix_delta
    from join_probe import OwnedIDs
    from occluder_join import OccluderJoin,RenderDescriptor,signature

    if before_alloc is not None:before_alloc()

    kinds=("objects","meshes","materials","collections","lights","node_groups","images","cameras","worlds","scenes","actions")
    def main():return {kind:{value.as_pointer():value.users for value in getattr(bpy.data,kind)} for kind in kinds}
    factory=main()
    outer=OwnedIDs(bpy)
    cap=None
    result=dict(complete=False,errors=[],cleanup_errors=[],render_calls=0,
        actor_constructor_replaced=True,original_animation_exercised=False,
        source_assets_loaded=False,quality_equivalence_verified=False)
    owners=[]

    class DescriptorOwner:
        def __init__(self,capture,*,preserved_ids):
            self.cap=capture;self.ids=OwnedIDs(bpy,preserved_ids=preserved_ids)
            self.render_descriptors={};self.case_descriptors={}
            self.material=self.prototype=None
            self.close_receipts=[];owners.append(self)

        def build(self):
            collection=self.ids.add("collections",bpy.data.collections.new("CAT_Catalog_Descriptors"))
            cap.s.collection.children.link(collection)
            material=self.ids.add("materials",cap.raw_material.copy())
            objects=[];meshes=[];local_before=[]
            for name in ("hidden_a","hidden_b"):
                source=cap.clones[name]
                mesh=self.ids.add("meshes",source.data.copy());meshes.append(mesh)
                mesh.materials[0]=material
                attr=mesh.attributes.new("CAT_Native_Coord_fixture","FLOAT_VECTOR","POINT")
                values=np.arange(len(mesh.vertices)*3,dtype=np.float32)/32
                attr.data.foreach_set("vector",values)
                local_before.extend(tuple(vertex.co) for vertex in mesh.vertices)
                obj=self.ids.add("objects",source.copy());obj.data=mesh
                collection.objects.link(obj);obj.visible_shadow=False;obj.hide_render=False
                objects.append(obj)
            # Exercise the ACTUAL constructor's identity/join/restoration RNA
            # history, replacing only its expensive actor/material preparation.
            joiner=OccluderJoin.__new__(OccluderJoin)
            joiner.owner=self.ids;joiner.bpy=bpy;joiner.frame=cap.phase
            events=[];joiner.diagnostic=events.append
            input_objects=[dict(pointer=item.as_pointer(),name=item.name,
                type=type(item).__name__,session_uid=getattr(item,"session_uid",None)) for item in objects]
            obj=joiner._join_common(objects,dict(scope="Controlled nonidentity two-triangle frame history",
                input_objects=input_objects))
            retired=events[-1]["retired_consumed_object_pointers"]
            need(len(retired)==1 and not set(retired)&self.ids.owned["objects"]
                and self.ids.owned["objects"]=={obj.as_pointer()},
                "Native join did not retire exactly its consumed input Object registration")
            mesh=obj.data
            need(sorted(tuple(vertex.co) for vertex in mesh.vertices)==sorted(local_before),
                "Native identity-local join changed controlled local vertices")
            for orphan in meshes:
                if orphan==mesh:continue
                need(orphan.users==0,"Consumed controlled join mesh retains users")
                pointer=orphan.as_pointer();bpy.data.meshes.remove(orphan,do_unlink=False)
                self.ids.owned["meshes"].remove(pointer)
            assignments=tuple((name,(cap.raw_material.as_pointer(),)) for name in ("hidden_a","hidden_b"))
            record=RenderDescriptor("controlled_union",obj,"hidden_a",assignments,True)
            self.render_descriptors={record.key:record}
            self.case_descriptors={"horse_Bay":(record.key,)}
            self.material,self.prototype=material,obj
            need(len(mesh.vertices)==6 and len(mesh.polygons)==2,"Controlled complete triangle union changed")
            anchor=matrix_values(cap.clones["hidden_a"].matrix_world)
            restored=matrix_values(obj.matrix_world)
            result.setdefault("native_join_frame_history",[]).append(dict(phase=cap.phase,
                input_objects=input_objects,active_object=dict(pointer=obj.as_pointer(),name=obj.name,
                    type=type(obj).__name__,session_uid=getattr(obj,"session_uid",None)),
                retired_consumed_object_count=len(retired),retired_consumed_object_pointers=retired,
                live_owned_object_count=len(self.ids.owned["objects"]),
                prototype_matrix=restored,anchor_current_matrix=anchor,
                anchor_snapshot_matrix=matrix_values(cap.matrices["hidden_a"]),
                prototype_anchor_max_abs_delta=matrix_delta(restored,anchor),
                old_exact_guard_would_refuse=restored!=anchor,events=events,
                local_geometry_exact=True))
            return dict(complete=True,native_geometry_verified=True,geometry_not_duplicated=True,
                render_calls=0,source_frame=cap.phase,scope="Controlled two-triangle protocol fixture; not actor join proof")

        def close(self,*,preserved_ids=None):
            try:receipt=self.ids.close(preserved_ids=preserved_ids)
            except BaseException as error:
                attempts=result.setdefault("owner_close_failures",[])
                if len(attempts)<8:
                    attempts.append(dict(phase=self.cap.phase,error=repr(error),
                        diagnostic=getattr(error,"diagnostic",None)))
                raise
            self.close_receipts.append(receipt)
            self.render_descriptors.clear();self.case_descriptors.clear()
            self.prototype=self.material=None
            return receipt

    try:
        collection=outer.add("collections",bpy.data.collections.new("CAT_Catalog_Sources"))
        bpy.context.scene.collection.children.link(collection)
        material=outer.add("materials",bpy.data.materials.new("CAT_Catalog_Source"));material.use_nodes=True
        sources,clones={},{}
        for index,name in enumerate(("body","hidden_a","hidden_b")):
            mesh=outer.add("meshes",bpy.data.meshes.new("CAT_Catalog_Source"))
            mesh.from_pydata([(index*.3,0,0),(index*.3+.2,0,0),(index*.3,.2,0)],[],[(0,1,2)])
            mesh.materials.append(material)
            obj=outer.add("objects",bpy.data.objects.new("CAT_Catalog_Source",mesh))
            collection.objects.link(obj);obj.hide_render=True;sources[name]=obj
            copy_mesh=outer.add("meshes",mesh.copy())
            clone=outer.add("objects",bpy.data.objects.new("CAT_Catalog_Snapshot",copy_mesh))
            collection.objects.link(clone);clone.hide_render=True;clones[name]=clone
        # Nontrivial native TRS is essential: identity alone hid the production
        # constructor's second matrix decomposition from the original fixture.
        from mathutils import Quaternion
        rotation=Quaternion((.83,.11,-.29,.43));rotation.normalize()
        for obj in (*sources.values(),*clones.values()):
            obj.rotation_mode="QUATERNION";obj.rotation_quaternion=rotation
            obj.location=(.17,-.29,.41);obj.scale=(1.17,1.17,1.17)
        bpy.context.view_layer.update()
        light=next(obj for obj in bpy.data.objects if obj.type=="LIGHT")
        case=dict(role="horse",objects=set(sources),groups=dict(body="horse",hidden_a="core",hidden_b="core"),
            slots={name:[material] for name in sources},advance=None)
        cap=_Pool.__new__(_Pool)
        cap.s=bpy.context.scene;cap.sources=sources;cap.clones=clones
        cap.cases={"horse_Bay":case};cap.base_cases=dict(cap.cases);cap.render_keys=("horse_Bay",)
        cap.entry_views={"horse_Bay__face_"+str(face):("horse_Bay",face) for face in range(8)}
        cap.source_lights=[light,light];cap.source_light_matrices=[light.matrix_world.copy(),light.matrix_world.copy()]
        cap.max_contexts=1;cap.max_pixels=2**20;cap.tile_width=1024;cap.full_source=False
        cap._max_objects=3;cap._mesh_limit=3;cap.phase=96;cap.face=None;cap.scratch=out
        cap.stage=lambda *args,**kwargs:None
        cap.tiles={};cap.tile_geometry=OrderedDict();cap.tile_lights={};cap.tile_mats={}
        cap._slots=[];cap._mask_materials={};cap._shader_before={};cap._native_face_matrices={}
        cap._render_calls=cap._reuse_checks=0;cap._reuse_seconds=0.;cap.verify_reuse=True
        cap._owned={kind:{} for kind in ("objects","meshes","lights","collections")}
        cap._protected={kind:{value.as_pointer() for value in getattr(bpy.data,kind)} for kind in cap._owned}
        cap._parking=None;cap._closed=False;cap._cleanup_number=0;cap._cleanup_records=[]
        cap._prototypes={name:{field:(getattr(obj,field) if field=="rotation_mode" else tuple(getattr(obj,field)))
            for field in TRANSFORMS} for name,obj in clones.items()}
        cap.matrices={name:obj.matrix_world.copy() for name,obj in clones.items()}
        cap.facing=TILED.facing.__get__(cap)
        cap.points={name:np.asarray([tuple(vertex.co) for vertex in obj.data.vertices]) for name,obj in clones.items()}
        cap.coordinates={};cap.coordinate_matrices={};cap.coordinate_by_copy={}
        cap.material=lambda source:source;cap.raw_material=material
        def tile(entry,source):
            key=source.as_pointer()
            if key not in cap.tile_mats:
                cap.tile_mats[key]=(outer.add("materials",source.copy()),None)
            return cap.tile_mats[key]
        cap.tile_material=tile
        cap.render_catalog=JoinedRenderCatalog(cap,owner_factory=DescriptorOwner)
        before_layout=capture_layout(cap)
        before_geometry={name:signature(obj) for name,obj in (*sources.items(), *[("clone_"+n,o) for n,o in clones.items()])}
        cap.render_catalog.prepare_pose()
        need(result["native_join_frame_history"][0]["old_exact_guard_would_refuse"],
            "Nonidentity fixture did not reproduce old exact-matrix refusal")
        need(not cap.tile_mats,"Primary tile material was eagerly prepared")
        cap._stage_pool(["horse_Bay__face_0"])
        need(len(cap._slots[0]["objects"])==2 and len(cap.tile_mats)==1,"Actual pool did not consume joined hidden pieces lazily")
        facing_receipts=[]
        for face in range(8):
            matrices=cap._facing_matrices(face)
            readbacks={}
            for key,obj in cap.tiles[0].items():
                piece=cap._slots[0]["pieces"][key]
                obj.visible_shadow=not piece.camera_visible
                target=Matrix.Translation((.37,-.19,.13))@matrices[piece.facing_anchor]
                cap._assign(obj,piece,target)
                need(obj.visible_shadow==piece.camera_visible,"Reused native ray state was not reset")
                readbacks[key]=matrix_values(obj.matrix_world)
            need(readbacks["body"]==readbacks["@occluder:controlled_union"],
                "Source and joined pool pieces differ at actual native facing assignment")
            facing_receipts.append(dict(facing=face,source_readback=readbacks["body"],
                joined_readback=readbacks["@occluder:controlled_union"],exact=True))
        result["all_eight_native_facing_assignments"]=facing_receipts
        for name,obj in clones.items():cap._reset_transform(obj,name)
        bpy.context.view_layer.update();cap.face=None;cap._native_face_matrices.clear()
        hidden=cap.tiles[0]["@occluder:controlled_union"]
        before_users=owners[0].material.users
        hidden.material_slots[0].link="OBJECT";hidden.material_slots[0].material=owners[0].material
        hidden.material_slots[0].link="DATA"
        result["hidden_override_users"]=dict(before=before_users,after_data_link=owners[0].material.users)
        cap._release_meshes(97)
        result["hidden_override_users"]["after_parking"]=owners[0].material.users
        need(owners[0].material.users==1,"Parking retained hidden Object.mat reference to joined material")
        need(all(obj.data==cap._parking for obj in cap._slots[0]["objects"]),"Native pool failed to park every piece")

        # Unknown new IDs must fail before the join owner's first deletion.
        unknown=outer.add("materials",bpy.data.materials.new("CAT_Catalog_Unknown_Negative"))
        # The operator already consumed some constructor input IDs. Preserve
        # exactly the owned IDs that are LIVE at this control's entry, without
        # reclassifying any caller or changing the owner's own admission rules.
        owner_ids=set(owners[0].ids.owned["objects"])&{obj.as_pointer() for obj in bpy.data.objects}
        def preserved():
            need(owner_ids<={obj.as_pointer() for obj in bpy.data.objects},"Negative rejection deleted live owned prototypes")
        def remove_unknown():
            pointer=unknown.as_pointer();need(unknown.users==0,"Unknown fixture material acquired users")
            bpy.data.materials.remove(unknown,do_unlink=False);outer.owned["materials"].remove(pointer)
        result["unknown_new_id_rejection"]=rejection_probe(cap.render_catalog.release_pose,
            "Unexpected/missing native ID;", "Unknown new material",preserved,remove_unknown)
        result["unknown_new_id_rejected"]=True

        # Even a registered primary material may not retain a joined prototype.
        primary=next(iter(cap.tile_mats.values()))[0]
        node=primary.node_tree.nodes.new("ShaderNodeTexCoord");node.object=owners[0].prototype
        result["registered_client_foreign_owner_rejection"]=rejection_probe(cap.render_catalog.release_pose,
            "Owned join object has foreign data/users", "Registered client retaining a prototype",preserved,
            lambda:primary.node_tree.nodes.remove(node))
        result["registered_client_foreign_owner_rejected"]=True
        cap.render_catalog.release_pose()
        cap.phase=97;cap.render_catalog.prepare_pose()
        cap._stage_pool(["horse_Bay__face_4"])
        need(len(owners)==2,"Second pose did not create a fresh scoped descriptor owner")
        result["second_pose_pool_objects"]=len(cap._slots[0]["objects"])
        result["catalog_before_close"]=cap.render_catalog.report()
        result["pool_close"]=cap.close()
        result["owner_close_receipts"]=[owner.close_receipts for owner in owners]
        need(result["pool_close"]["complete"],"Actual pool/catalog close incomplete")
        need(capture_layout(cap)==before_layout,"Protected source/case/clone dictionaries changed")
        after_geometry={name:signature(obj) for name,obj in (*sources.items(), *[("clone_"+n,o) for n,o in clones.items()])}
        need(after_geometry==before_geometry,"Original native geometry/UV/material/ray transforms changed")
        result["original_geometry_and_capture_tables_exact"]=True
        result["fresh_native_assignment_checks"]=cap._reuse_checks
    except BaseException as error:
        result["errors"].append(repr(error))
    finally:
        if cap is not None and not cap._closed:
            try:result["pool_cleanup_retry"]=cap.close()
            except BaseException as error:result["cleanup_errors"].append("pool: "+repr(error))
        try:result["fixture_cleanup"]=outer.close()
        except BaseException as error:result["cleanup_errors"].append("outer: "+repr(error))
        result["factory_main_ids_and_users_exact"]=main()==factory
        result["complete"]=not result["errors"] and not result["cleanup_errors"] and result["factory_main_ids_and_users_exact"]
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("out","start-token"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    from hybrid_batch_probe import pin_sources,source_paths
    extra=[HERE/name for name in ("joined_catalog_probe.py","joined_render_catalog.py","occluder_join.py","join_probe.py","native_group_probe.py")]
    pins=pin_sources(args.source_ref,paths=source_paths()+extra)
    from assembly_probe import await_budget
    budget=await_budget(args.start_token)
    need(0<budget<=2*2**30,"Tiny catalog fixture requires at most2GiB hard Job")
    out=args.out.resolve();root=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out!=root and out.is_relative_to(root),"Owned numeric fixture output required")
    out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),"Preserve previous fixture evidence")
    import bpy
    import numpy as np
    from mathutils import Matrix
    need(bpy.app.background and bpy.app.version==(4,4,0) and bpy.app.build_hash==b"05377985c527",
        "Exact background Blender4.4.0/05377985c527 required")
    def pin_loaded():
        paths=[Path(module.__file__) for module in tuple(sys.modules.values())
            if isinstance(getattr(module,"__file__",None),str) and Path(module.__file__).is_relative_to(ROOT)
            and Path(module.__file__).suffix==".py"]
        pins.update(pin_sources(args.source_ref,paths=paths))
    began=time.monotonic();result=run_fixture(bpy,np,Matrix,out,before_alloc=pin_loaded)
    try:need(pin_sources(args.source_ref,paths=[ROOT/path for path in pins])==pins,"Native fixture source bookend changed")
    except BaseException as error:result["errors"].append(repr(error));result["complete"]=False
    result.update(source_ref=args.source_ref,source_files=pins,hard_job_bytes=budget,seconds=time.monotonic()-began,
        runtime=dict(background=bpy.app.background,version=list(bpy.app.version),build_hash=bpy.app.build_hash.decode("ascii")))
    publish(out/"API_PROBE.json",result)
    need(result["complete"],"Actual catalog lifecycle fixture failed; preserved API_PROBE.json")


if __name__=="__main__":main()
