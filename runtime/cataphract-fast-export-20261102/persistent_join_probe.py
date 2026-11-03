"""Asset-free real native persistent-join lifecycle gate; no rendering.

Only actor/material preparation is controlled. The actual join, recipe compiler,
arena, catalog, pool copies, RNA facing assignments and cleanup remain active.
"""
import argparse
from collections import OrderedDict
import hashlib
from pathlib import Path
import sys
import time
import traceback

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from joined_catalog_probe import need,publish

FACTORY_KINDS=("objects","meshes","materials","collections","lights","node_groups",
    "images","cameras","worlds","scenes","actions")


def retire_snapshot_ids(owner,expected,current,*,registered_before):
    """Forget only known fixture snapshots proved consumed by pool cleanup."""
    need(type(expected) is dict and set(expected)=={"objects","meshes"}
        and all(type(rows) is tuple for rows in expected.values()),"Exact snapshot retirement identities required")
    need(type(registered_before) is dict and set(registered_before)==set(owner.owned)
        and all(type(rows) is frozenset for rows in registered_before.values())
        and registered_before=={kind:frozenset(rows) for kind,rows in owner.owned.items()},
        "Fixture ownership registration changed during snapshot cleanup")
    need(type(current) is dict and set(current)==set(FACTORY_KINDS)
        and all(type(rows) is dict for rows in current.values()),"Actual complete fixture Main IDs required")
    pointers={};all_expected=set()
    live=set().union(*(set(rows) for rows in current.values()))
    for kind,rows in expected.items():
        pointers[kind]=set()
        for row in rows:
            need(type(row) is dict and set(row)=={"pointer","name","python_type","session_uid"},
                "Primitive captured snapshot identity required")
            value=row["pointer"]
            need(type(value) is int and value>0 and value not in all_expected
                and type(row["name"]) is str and type(row["python_type"]) is str
                and (row["session_uid"] is None or type(row["session_uid"]) is int),
                "Distinct primitive captured snapshot identity required")
            need(value in owner.owned[kind],"Expected snapshot is not registered to fixture owner")
            need(value not in live,"Expected consumed snapshot ID is still live or reused")
            pointers[kind].add(value);all_expected.add(value)
            need(len(all_expected)<=4096,"Bounded fixture snapshot retirement required")
    # Complete preflight precedes ANY ownership mutation. Never infer consumed
    # IDs from arbitrary missing Main entries or sweep unrelated registrations.
    for kind,values in pointers.items():owner.owned[kind].difference_update(values)
    return dict(objects=len(pointers["objects"]),meshes=len(pointers["meshes"]),native_absence_verified=True,
        identities={kind:[dict(row) for row in rows] for kind,rows in expected.items()})


def run_fixture(bpy,np,Matrix,out,*,before_alloc=None):
    from hybrid_batch import _Pool,TRANSFORMS,TILED
    from join_probe import OwnedIDs
    from joined_render_catalog import capture_layout,matrix_values
    from occluder_join import OccluderJoin,RenderDescriptor,TAGS,fetch,signature
    from persistent_join import PersistentJoinedRenderCatalog
    from mathutils import Quaternion

    if before_alloc is not None:before_alloc()
    kinds=FACTORY_KINDS
    def main_ids():return {kind:{value.as_pointer():value.users for value in getattr(bpy.data,kind)} for kind in kinds}
    factory=main_ids();outer=OwnedIDs(bpy);cap=None
    result=dict(complete=False,errors=[],cleanup_errors=[],render_calls=0,source_assets_loaded=False,
        actor_constructor_replaced=True,original_animation_exercised=False,quality_equivalence_verified=False,
        phases=[],cold_native_join_calls=0)

    class ControlledBuilder(OccluderJoin):
        def __init__(self,capture,*,render_keys,bpy,allow_hue,owner,recipe_sink):
            self.capture=capture;self.bpy=bpy;self.owner=owner;self.recipe_sink=recipe_sink
            self.semantic={};self.render_descriptors={};self.case_descriptors={}
            self.frame=capture.phase;self.diagnostic=None

        def build(self):
            cap=self.capture
            collection=self.owner.add("collections",bpy.data.collections.new("CAT_Persistent_Controlled"))
            cap.s.collection.children.link(collection)
            material=self.owner.add("materials",cap.raw_material.copy())
            self.semantic[material.as_pointer()]=cap.raw_material.as_pointer()
            objects=[];meshes=[];ordinals={"hidden_a":0,"hidden_b":1}
            for name,ordinal in ordinals.items():
                source=cap.clones[name];mesh=self.owner.add("meshes",source.data.copy());meshes.append(mesh)
                mesh.materials[0]=material
                for tag,domain,values in ((TAGS[0],"FACE",np.full(len(mesh.polygons),ordinal,np.int32)),
                        (TAGS[1],"CORNER",np.arange(len(mesh.loops),dtype=np.int32))):
                    mesh.attributes.new(tag,"INT",domain).data.foreach_set("value",values)
                obj=self.owner.add("objects",source.copy());obj.data=mesh
                collection.objects.link(obj);obj.hide_render=False;obj.visible_camera=False
                objects.append(obj)
            prototype=self._join_common(objects,dict(scope="Controlled native two-triangle persistent recipe"))
            result["cold_native_join_calls"]+=1
            for mesh in meshes:
                if mesh==prototype.data:continue
                need(mesh.users==0,"Consumed controlled mesh acquired external users")
                pointer=mesh.as_pointer();bpy.data.meshes.remove(mesh,do_unlink=False)
                self.owner.owned["meshes"].remove(pointer)
            assignments=tuple((name,(cap.raw_material.as_pointer(),)) for name in ordinals)
            record=RenderDescriptor("controlled_union",prototype,"hidden_a",assignments,True)
            records={record.key:record}
            # Actual sink hook verifies no native mutation and compiles while
            # real FACE/CORNER tags still exist, exactly as the full builder.
            self._compile_recipe(records,ordinals)
            for tag in TAGS:prototype.data.attributes.remove(prototype.data.attributes[tag])
            self.render_descriptors=records;self.case_descriptors={"horse_Bay":(record.key,)}
            return dict(complete=True,native_geometry_verified=True,geometry_not_duplicated=True,
                source_frame=cap.phase,render_calls=0,scope="Controlled exact triangles, not full actor qualification")

    def retire_snapshots():
        retired_objects=[];retired_meshes=[]
        for obj in tuple(cap.clones.values()):
            mesh=obj.data;object_pointer=obj.as_pointer();mesh_pointer=mesh.as_pointer()
            need(mesh.users==1,"Previous controlled snapshot still borrowed")
            bpy.data.objects.remove(obj,do_unlink=True);outer.owned["objects"].remove(object_pointer)
            need(mesh.users==0,"Previous snapshot mesh retained a native user")
            bpy.data.meshes.remove(mesh,do_unlink=False);outer.owned["meshes"].remove(mesh_pointer)
            retired_objects.append(object_pointer);retired_meshes.append(mesh_pointer)
        need(not set(retired_objects)&{obj.as_pointer() for obj in bpy.data.objects}
            and not set(retired_meshes)&{mesh.as_pointer() for mesh in bpy.data.meshes},
            "Previous snapshot IDs remain in native Main before replacement")
        cap.clones={}
        return dict(objects=len(retired_objects),meshes=len(retired_meshes),native_absence_verified=True)

    def prove_fields(recipe):
        """Independent row-byte comparison, without calling recipe.prove/gather."""
        mesh=recipe.mesh;current=dict(position=fetch(mesh.vertices,"co","f4",3),
            normal=fetch(mesh.corner_normals,"vector","f4",3),
            packed_custom_normal=fetch(mesh.attributes["custom_normal"].data,"value","i2",2),
            uv=fetch(mesh.uv_layers["UVMap"].data,"uv","f4",2))
        for name in ("phase_point","phase_corner","phase_face"):
            current[name]=fetch(mesh.attributes[name].data,"value","f4" if name=="phase_point" else "i4")
        domains=dict(position="POINT",normal="CORNER",packed_custom_normal="CORNER",uv="CORNER",
            phase_point="POINT",phase_corner="CORNER",phase_face="FACE")
        sources={}
        for ordinal,name in recipe.members.items():
            source=cap.clones[name].data
            sources[ordinal]=dict(position=fetch(source.vertices,"co","f4",3),
                normal=fetch(source.corner_normals,"vector","f4",3),
                packed_custom_normal=fetch(source.attributes["custom_normal"].data,"value","i2",2),
                uv=fetch(source.uv_layers["UVMap"].data,"uv","f4",2))
            for field in ("phase_point","phase_corner","phase_face"):
                sources[ordinal][field]=fetch(source.attributes[field].data,"value","f4" if field=="phase_point" else "i4")
        for field,values in current.items():
            for index,(ordinal,source_index) in enumerate(recipe.layout.maps[domains[field]]):
                need(values[index].tobytes()==sources[int(ordinal)][field][int(source_index)].tobytes(),
                    "Persistent actual native field bytes differ: "+field)
        material_indices=fetch(mesh.polygons,"material_index","i4")[:,0]
        need(all(cap.render_catalog.arena.builder.semantic[mesh.materials[int(i)].as_pointer()]==cap.raw_material.as_pointer()
            for i in material_indices),"Persistent semantic face material identity changed")
        return {field:hashlib.sha256(value.tobytes()).hexdigest() for field,value in current.items()}

    try:
        collection=outer.add("collections",bpy.data.collections.new("CAT_Persistent_Sources"))
        bpy.context.scene.collection.children.link(collection)
        material=outer.add("materials",bpy.data.materials.new("CAT_Persistent_Source"));material.use_nodes=True
        sources={}
        for index,name in enumerate(("body","hidden_a","hidden_b")):
            mesh=outer.add("meshes",bpy.data.meshes.new("CAT_Persistent_Source"))
            mesh.from_pydata([(index*.3,0,0),(index*.3+.2,0,0),(index*.3,.2,0)],[],[(0,1,2)])
            mesh.materials.append(material);mesh.uv_layers.new(name="UVMap")
            mesh.polygons[0].use_smooth=True
            mesh.normals_split_custom_set([(.31,.57,.76)]*3)
            for attr,kind,domain in (("phase_point","FLOAT","POINT"),("phase_corner","INT","CORNER"),("phase_face","INT","FACE")):
                mesh.attributes.new(attr,kind,domain)
            obj=outer.add("objects",bpy.data.objects.new("CAT_Persistent_Source",mesh))
            collection.objects.link(obj);obj.hide_render=True;sources[name]=obj
        original={name:signature(obj) for name,obj in sources.items()}
        case=dict(role="horse",objects=set(sources),groups=dict(body="horse",hidden_a="core",hidden_b="core"),
            slots={name:[material] for name in sources},advance=None)
        cap=_Pool.__new__(_Pool);cap.s=bpy.context.scene;cap.sources=sources;cap.clones={};cap.phase=None;cap.face=None
        cap.cases={"horse_Bay":case};cap.base_cases=dict(cap.cases);cap.render_keys=("horse_Bay",)
        cap.entry_views={"horse_Bay__face_"+str(face):("horse_Bay",face) for face in range(8)}
        light=next(obj for obj in bpy.data.objects if obj.type=="LIGHT")
        cap.source_lights=[light,light];cap.source_light_matrices=[light.matrix_world.copy(),light.matrix_world.copy()]
        cap.max_contexts=1;cap.max_pixels=2**20;cap.tile_width=1024;cap.full_source=False
        cap._max_objects=3;cap._mesh_limit=3;cap.scratch=out;cap.stage=lambda *args,**kwargs:None
        cap.tiles={};cap.tile_geometry=OrderedDict();cap.tile_lights={};cap.tile_mats={};cap._slots=[]
        cap._mask_materials={};cap._shader_before={};cap._native_face_matrices={}
        cap._render_calls=cap._reuse_checks=0;cap._reuse_seconds=0.;cap.verify_reuse=True
        cap._owned={kind:{} for kind in ("objects","meshes","lights","collections")}
        cap._protected={kind:{value.as_pointer() for value in getattr(bpy.data,kind)} for kind in cap._owned}
        cap._parking=None;cap._closed=False;cap._cleanup_number=0;cap._cleanup_records=[]
        cap._prototypes={};cap.matrices={};cap.points={};cap.coordinates={};cap.coordinate_matrices={};cap.coordinate_by_copy={}
        cap.facing=TILED.facing.__get__(cap);cap.material=lambda source:source;cap.raw_material=material
        def tile(entry,source):
            key=source.as_pointer()
            if key not in cap.tile_mats:cap.tile_mats[key]=(outer.add("materials",source.copy()),None)
            return cap.tile_mats[key]
        cap.tile_material=tile
        cap.render_catalog=PersistentJoinedRenderCatalog(cap,bpy=bpy,constructor=ControlledBuilder)
        result["arena_precedes_first_snapshot"]=cap.phase is None and not cap.clones
        prototype_ids=[];slot_ids=[];first_fields=None;previous_snapshots=None
        for phase in (96,97,96):
            retired=retire_snapshots();cap.phase=phase;cap.face=None;cap._native_face_matrices.clear()
            rotation=Quaternion((.83,.11,-.29,.43));rotation.normalize()
            for index,(name,source) in enumerate(sources.items()):
                mesh=outer.add("meshes",source.data.copy())
                obj=outer.add("objects",bpy.data.objects.new("CAT_Persistent_Snapshot",mesh))
                collection.objects.link(obj);obj.hide_render=True
                obj.rotation_mode="QUATERNION";obj.rotation_quaternion=rotation
                obj.location=(.17,-.29,.41);obj.scale=(1.17,1.17,1.17)
                offset=.0625 if phase==97 else 0.
                if offset:mesh.vertices[1].co.z=offset
                if phase==97:mesh.normals_split_custom_set([(.52,.36,.77)]*3)
                mesh.uv_layers["UVMap"].data.foreach_set("uv",(np.arange(6,dtype=np.float32)/8+offset))
                mesh.attributes["phase_point"].data.foreach_set("value",np.arange(3,dtype=np.float32)+index+offset)
                mesh.attributes["phase_corner"].data.foreach_set("value",np.arange(3,dtype=np.int32)+phase)
                mesh.attributes["phase_face"].data.foreach_set("value",np.array([phase],np.int32))
                mesh.update();cap.clones[name]=obj
            bpy.context.view_layer.update()
            # Snapshot identities use monotonic session IDs if available; pointer
            # reuse alone does not mean the old native snapshot survived.
            snapshot_ids={name:dict(pointer=obj.as_pointer(),session_uid=getattr(obj,"session_uid",None)) for name,obj in cap.clones.items()}
            cap._prototypes={name:{field:(getattr(obj,field) if field=="rotation_mode" else tuple(getattr(obj,field)))
                for field in TRANSFORMS} for name,obj in cap.clones.items()}
            cap.matrices={name:obj.matrix_world.copy() for name,obj in cap.clones.items()}
            cap.points={name:np.asarray([tuple(vertex.co) for vertex in obj.data.vertices]) for name,obj in cap.clones.items()}
            layout_before=capture_layout(cap);cap.render_catalog.prepare_pose()
            arena=cap.render_catalog.arena;record=arena.records["controlled_union"];recipe=arena.recipes[record.key]
            ids=(record.prototype.as_pointer(),record.prototype.data.as_pointer());prototype_ids.append(ids)
            fields=prove_fields(recipe)
            if first_fields is None:first_fields=fields
            elif phase==97:need(fields!=first_fields,"Warm control did not change actual native fields")
            else:need(fields==first_fields,"Final96 did not recover exact original native fields")
            cap._stage_pool(["horse_Bay__face_0"]);slot_ids.append(tuple(obj.as_pointer() for obj in cap._slots[0]["objects"]))
            readbacks=[]
            for face in range(8):
                matrices=cap._facing_matrices(face);seen={}
                for key,obj in cap.tiles[0].items():
                    piece=cap._slots[0]["pieces"][key]
                    cap._assign(obj,piece,Matrix.Translation((.37,-.19,.13))@matrices[piece.facing_anchor])
                    seen[key]=matrix_values(obj.matrix_world)
                need(seen["body"]==seen["@occluder:controlled_union"],"Native facing readbacks differ")
                readbacks.append(dict(face=face,exact=True))
            for name,obj in cap.clones.items():cap._reset_transform(obj,name)
            bpy.context.view_layer.update();cap.face=None;cap._native_face_matrices.clear()
            need(capture_layout(cap)==layout_before,"Persistent catalog changed protected capture tables")
            cap._release_meshes();lease=cap.render_catalog.release_pose()
            need(all(obj.data==cap._parking for obj in cap._slots[0]["objects"]),"Pool was not parked before pose release")
            result["phases"].append(dict(phase=phase,snapshots=snapshot_ids,previous_snapshots=previous_snapshots,
                retired_previous_snapshots=retired,
                prototype_ids=ids,field_hashes=fields,all_eight_facing_readbacks=readbacks,lease_cleanup=lease))
            previous_snapshots=snapshot_ids
        need(len(set(prototype_ids))==1,"Persistent native Object/Mesh IDs changed")
        need(len(set(slot_ids))==1,"Persistent pool object slots were replaced")
        need(result["cold_native_join_calls"]==1 and arena.refreshes==2,"Expected one cold join and two warm updates")
        result.update(persistent_object_mesh_ids_exact=True,pool_slot_ids_exact=True,warm_refreshes=arena.refreshes,
            current_source_fields_exact=True,packed_and_decoded_custom_normals_exact=True,original96_recovered_exact=True,
            arena_pose_timings=list(arena.timings),numeric_retained_bytes=arena.bytes)
        expected_final_snapshots={kind:tuple(dict(pointer=item.as_pointer(),name=item.name,
            python_type=type(item).__name__,session_uid=getattr(item,"session_uid",None)) for item in items)
            for kind,items in (("objects",tuple(cap.clones.values())),
                ("meshes",tuple(obj.data for obj in cap.clones.values())))}
        registered_before={kind:frozenset(rows) for kind,rows in outer.owned.items()}
        result["pool_close"]=cap.close()
        need(result["pool_close"]["complete"],"Persistent pool close failed")
        result["final_snapshot_ownership_retirement"]=retire_snapshot_ids(outer,expected_final_snapshots,main_ids(),
            registered_before=registered_before)
        need({name:signature(obj) for name,obj in sources.items()}==original,"Original source geometry/material/attributes changed")
        result["original_sources_exact"]=True
    except BaseException as error:
        result["errors"].append(repr(error));result["traceback"]="".join(traceback.format_exception(error))[-24000:]
    finally:
        if cap is not None and not cap._closed:
            try:result["pool_cleanup_retry"]=cap.close()
            except BaseException as error:result["cleanup_errors"].append("pool: "+repr(error))
        try:result["fixture_cleanup"]=outer.close()
        except BaseException as error:result["cleanup_errors"].append("outer: "+repr(error))
        result["factory_main_ids_and_users_exact"]=main_ids()==factory
        result["complete"]=not result["errors"] and not result["cleanup_errors"] and result["factory_main_ids_and_users_exact"]
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("out","start-token"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    from hybrid_batch_probe import pin_sources,source_paths
    extra=[HERE/name for name in ("persistent_join_probe.py","persistent_join.py","join_layout.py","joined_catalog_probe.py")]
    pins=pin_sources(args.source_ref,paths=source_paths()+extra)
    from assembly_probe import await_budget
    budget=await_budget(args.start_token)
    need(0<budget<=2*2**30,"Tiny persistent fixture requires at most2GiB hard Job")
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
    need(result["complete"],"Actual persistent native fixture failed; preserved API_PROBE.json")


if __name__=="__main__":main()
