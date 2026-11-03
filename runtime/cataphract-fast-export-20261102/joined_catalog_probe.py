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


def run_fixture(bpy,np,Matrix,out,*,before_alloc=None):
    from hybrid_batch import _Pool,TRANSFORMS
    from joined_render_catalog import JoinedRenderCatalog,capture_layout
    from join_probe import OwnedIDs
    from occluder_join import RenderDescriptor,signature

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
            mesh=self.ids.add("meshes",bpy.data.meshes.new("CAT_Catalog_Union"))
            vertices=[];faces=[]
            for name in ("hidden_a","hidden_b"):
                source=cap.clones[name].data;offset=len(vertices)
                vertices.extend(tuple(v.co) for v in source.vertices)
                faces.extend(tuple(offset+index for index in face.vertices) for face in source.polygons)
            mesh.from_pydata(vertices,[],faces);mesh.materials.append(material)
            attr=mesh.attributes.new("CAT_Native_Coord_fixture","FLOAT_VECTOR","POINT")
            values=np.arange(len(vertices)*3,dtype=np.float32)/32
            attr.data.foreach_set("vector",values)
            obj=self.ids.add("objects",bpy.data.objects.new("CAT_Catalog_Union",mesh))
            collection.objects.link(obj);obj.visible_shadow=False
            assignments=tuple((name,(cap.raw_material.as_pointer(),)) for name in ("hidden_a","hidden_b"))
            record=RenderDescriptor("controlled_union",obj,"hidden_a",assignments,True)
            self.render_descriptors={record.key:record}
            self.case_descriptors={"horse_Bay":(record.key,)}
            self.material,self.prototype=material,obj
            need(len(mesh.vertices)==6 and len(mesh.polygons)==2,"Controlled complete triangle union changed")
            return dict(complete=True,native_geometry_verified=True,geometry_not_duplicated=True,
                render_calls=0,source_frame=cap.phase,scope="Controlled two-triangle protocol fixture; not actor join proof")

        def close(self,*,preserved_ids=None):
            receipt=self.ids.close(preserved_ids=preserved_ids)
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
        need(not cap.tile_mats,"Primary tile material was eagerly prepared")
        cap._stage_pool(["horse_Bay__face_0"])
        need(len(cap._slots[0]["objects"])==2 and len(cap.tile_mats)==1,"Actual pool did not consume joined hidden pieces lazily")
        for key,obj in cap.tiles[0].items():
            piece=cap._slots[0]["pieces"][key]
            obj.visible_shadow=not piece.camera_visible
            cap._assign(obj,piece,Matrix.Rotation(.31,4,"Z"))
            need(obj.visible_shadow==piece.camera_visible,"Reused native ray state was not reset")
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
        owner_ids=set(owners[0].ids.owned["objects"])
        try:cap.render_catalog.release_pose()
        except RuntimeError:result["unknown_new_id_rejected"]=True
        else:raise RuntimeError("Unknown new material was admitted as a client")
        need(owner_ids<={obj.as_pointer() for obj in bpy.data.objects},"Unknown-ID rejection deleted owned prototypes")
        pointer=unknown.as_pointer();need(unknown.users==0,"Unknown fixture material acquired users")
        bpy.data.materials.remove(unknown,do_unlink=False);outer.owned["materials"].remove(pointer)

        # Even a registered primary material may not retain a joined prototype.
        primary=next(iter(cap.tile_mats.values()))[0]
        node=primary.node_tree.nodes.new("ShaderNodeTexCoord");node.object=owners[0].prototype
        try:cap.render_catalog.release_pose()
        except RuntimeError:result["registered_client_foreign_owner_rejected"]=True
        else:raise RuntimeError("Registered client retaining a prototype was admitted")
        need(owner_ids<={obj.as_pointer() for obj in bpy.data.objects},"Foreign-owner rejection deleted owned prototypes")
        primary.node_tree.nodes.remove(node)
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
