"""Bounded non-rendering pristine shield cache equivalence experiment.

Run baseline and cached arms in separate supervised Blender processes. Packed
payload SHA metadata is complete; no image pixels are read or assets saved.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAX_JOB = 7*2**29


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def packed_inventory(images):
    rows, total = [], 0
    for image in images:
        if len(rows) >= 4096:
            raise RuntimeError("Packed image inventory exceeds4096 IDs")
        entries = []
        packed = list(image.packed_files)
        payloads = [(entry.packed_file, entry.filepath) for entry in packed]
        if not payloads and image.packed_file:
            payloads = [(image.packed_file, image.filepath)]
        if len(payloads)>8:raise RuntimeError("Packed image entry count exceeds8")
        for blob, path in payloads:
            size=blob.size
            if type(size)is not int or not 0<=size<=256*2**20 or total+size>2*2**30:
                raise RuntimeError("Packed encoded byte budget exceeded")
            data = blob.data
            if len(data)!=size:raise RuntimeError("Packed payload size changed")
            entries.append(dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), path=path))
            total+=size
            del data
        rows.append(dict(pointer=image.as_pointer(), name=image.name, source=image.source,
            image_type=image.type, colorspace=image.colorspace_settings.name, alpha_mode=image.alpha_mode,
            use_view_as_render=image.use_view_as_render, use_multiview=image.use_multiview, packed=entries))
    return rows


def image_semantic(image, memo=None):
    if not image:
        return None
    if memo is not None and image.as_pointer() in memo:return memo[image.as_pointer()]
    if image.packed_file and image.packed_file.size>256*2**20:raise RuntimeError("Packed shader image exceeds256MiB")
    data = image.packed_file.data if image.packed_file else None
    result=dict(source=image.source, image_type=image.type, colorspace=image.colorspace_settings.name,
        alpha_mode=image.alpha_mode, use_view_as_render=image.use_view_as_render,
        packed_sha256=hashlib.sha256(data).hexdigest() if data is not None else None)
    if memo is not None:memo[image.as_pointer()]=result
    return result


def material_record(cap, material, image_memo=None):
    if material is None:
        return None
    rendered = cap.material(material)
    def fields(source, *, derived=False):
        coordinates, images = [], []
        reverse = {copy.as_pointer(): original for original, copy in cap.coordinates.values()}
        for node in source.node_tree.nodes if source.node_tree else []:
            if node.type == "TEX_COORD" and node.object:
                ob = reverse.get(node.object.as_pointer(), node.object) if derived else node.object
                coordinates.append(dict(node=node.name, world=[list(row) for row in ob.matrix_world]))
            if node.type == "TEX_IMAGE" and node.image:
                user = node.image_user
                images.append(dict(node=node.name, image=image_semantic(node.image,image_memo),
                    user={name:getattr(user,name) for name in
                          ("frame_duration","frame_offset","frame_start","use_cyclic","tile") if hasattr(user,name)}))
        return dict(graph=cap.session.select.__func__.__globals__["n"].graph(source), coordinates=coordinates, images=images,
            diffuse=list(source.diffuse_color), metallic=source.metallic, roughness=source.roughness,
            team_colour=bool(source.get("team_colour")), team_color_region=bool(source.get("team_color_region")))
    return dict(appearance=fields(material), native_AOV=fields(rendered, derived=True))


def mesh_record(mesh, world_points, triangles, np, arrays, key):
    def retain(label, result):
        # Raw fields are evidence for a failed exact digest, never a tolerance.
        if result.nbytes > 64*2**20 or sum(a.nbytes for a in arrays.values())+result.nbytes > 384*2**20:
            raise RuntimeError("Raw geometry proof exceeds64MiB field/384MiB phase")
        arrays[key+"_"+label] = result
    def field(label, collection, property, columns, dtype):
        size = len(collection)*columns*np.dtype(dtype).itemsize
        if size > 64*2**20 or sum(a.nbytes for a in arrays.values())+size > 384*2**20:
            raise RuntimeError("Raw geometry proof exceeds64MiB field/384MiB phase")
        result = np.empty(len(collection)*columns, dtype=dtype)
        collection.foreach_get(property, result)
        result = result.reshape(len(collection), columns) if columns != 1 else result
        retain(label, result)
        return dict(shape=list(result.shape), dtype=str(result.dtype), sha256=hashlib.sha256(result.tobytes()).hexdigest())
    points = np.asarray(world_points, dtype=np.float64)
    retain("world", points)
    retain("triangles", triangles)
    return dict(world=dict(shape=list(points.shape), sha256=hashlib.sha256(points.tobytes()).hexdigest()),
        triangles=dict(shape=list(triangles.shape), sha256=hashlib.sha256(triangles.tobytes()).hexdigest()),
        positions=field("positions",mesh.vertices,"co",3,np.float32), loops=field("loops",mesh.loops,"vertex_index",1,np.int32),
        edges=field("edges",mesh.edges,"vertices",2,np.int32),
        material_indices=field("material_indices",mesh.polygons,"material_index",1,np.int32),
        smooth=field("smooth",mesh.polygons,"use_smooth",1,np.bool_),
        corner_normals=field("corner_normals",mesh.corner_normals,"vector",3,np.float32),
        sharp_edges=field("sharp_edges",mesh.attributes["sharp_edge"].data,"value",1,np.bool_) if "sharp_edge" in mesh.attributes else None,
        sharp_faces=field("sharp_faces",mesh.attributes["sharp_face"].data,"value",1,np.bool_) if "sharp_face" in mesh.attributes else None,
        uvs=[dict(name=uv.name,active_render=uv.active_render,active_clone=uv.active_clone,
                  data=field("uv"+str(index),uv.data,"uv",2,np.float32)) for index,uv in enumerate(mesh.uv_layers)],
        texspace=dict(auto=mesh.use_auto_texspace,location=list(mesh.texspace_location),size=list(mesh.texspace_size)),
        sprite_team=field("sprite_team",mesh.attributes["sprite_team"].data,"value",1,np.float32) if "sprite_team" in mesh.attributes else None)


def source_tokens(cap):
    cache = cap.shield_cache
    memberships = {name:[] for name in cap.sources}
    originals = {ob.as_pointer():ob.name for ob in cap.session.objects}
    for key, case in sorted(cap.cases.items()):
        for name in sorted(case["objects"]):
            ob=cap.sources[name]
            origin = ["library",*cache.origins[ob.as_pointer()]] if ob.as_pointer() in cache.origins else ["native",originals[ob.as_pointer()]]
            memberships[name].append([key,case["groups"][name],origin])
    tokens={name:digest(items) for name,items in memberships.items()}
    if len(set(tokens.values()))!=len(tokens):
        raise RuntimeError("Logical library/source origin is ambiguous")
    return tokens


def clear_snapshot(cap, bpy):
    objects = tuple(cap.clones.values())
    meshes = tuple(ob.data for ob in objects)
    protected={ob.data.as_pointer() for ob in cap.sources.values() if ob.data}
    protected_objects={ob.as_pointer() for ob in cap.sources.values()}
    if (len({m.as_pointer() for m in meshes})!=len(meshes)
            or len({ob.as_pointer() for ob in objects})!=len(objects)
            or any(ob.as_pointer() in protected_objects for ob in objects)
            or any(m.users!=1 or m.as_pointer() in protected for m in meshes)):
        raise RuntimeError("Probe snapshot ownership is not exclusive")
    cap.shield_cache._remove((*objects,*meshes))
    cap.clones={};cap.tiles={};cap.tile_geometry={}


def collect(cap, staged, bpy, np, out):
    tokens=source_tokens(cap)
    result=dict(cases={}, phases={})
    aliases,image_memo={},{}
    for key,case in sorted(cap.cases.items()):
        result["cases"][key]=dict(role=case["role"],palette=case["palette"],shield=case["shield"],
            objects=sorted(tokens[name] for name in case["objects"]),
            groups={tokens[name]:group for name,group in case["groups"].items()})
    for phase in (0,96):
        clear_snapshot(cap,bpy)
        staged.StagedNativeCapture.snapshot(cap,phase)
        arrays, meshes, materials = {}, {}, {}
        for index,(name,token) in enumerate(sorted(tokens.items(),key=lambda item:item[1])):
            meshes[token]=mesh_record(cap.clones[name].data,cap.points[name],cap.triangles[name],np,arrays,"s"+str(index))
        for key,case in sorted(cap.cases.items()):
            rows={}
            for name,slots in sorted(case["slots"].items(),key=lambda item:tokens[item[0]]):
                entries=[]
                for material in slots:
                    pointer=material.as_pointer() if material else 0
                    if pointer not in materials:materials[pointer]=material_record(cap,material,image_memo)
                    if pointer not in aliases:aliases[pointer]=len(aliases)
                    entries.append(dict(alias=aliases[pointer],value=materials[pointer]))
                rows[tokens[name]]=entries
            result["cases"][key]["phase"+str(phase)]=rows
        np.savez_compressed(out/("phase"+str(phase)+".npz"),**arrays)
        result["phases"][str(phase)]=meshes
    clear_snapshot(cap,bpy)
    return result


def compare(expected, actual):
    missing=sorted(set(expected.get("cases",{}))^set(actual.get("cases",{})))
    different=[key for key in sorted(set(expected.get("cases",{}))&set(actual.get("cases",{})))
               if expected["cases"][key]!=actual["cases"][key]]
    geometry=[]
    for phase in sorted(set(expected.get("phases",{}))|set(actual.get("phases",{}))):
        a,b=expected.get("phases",{}).get(phase,{}),actual.get("phases",{}).get(phase,{})
        geometry += [dict(phase=phase,source=key) for key in sorted(set(a)|set(b)) if a.get(key)!=b.get(key)]
    return dict(exact=not(missing or different or geometry),missing_cases=missing,
                differing_cases=different,differing_geometry=geometry)


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--cache",type=Path,default=ROOT/"_work/cataphract-fast-export-20261102/prepared/references.cpr")
    parser.add_argument("--arm",choices=("baseline","cached"),default="baseline")
    parser.add_argument("--baseline-oracle",type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import current_memory_sampler,pin_sources,validate_paths,failure_traceback
    from material_probe import await_start
    out,scratch,cache=validate_paths(args.out,args.scratch,args.cache)
    pins=pin_sources(args.source_ref)
    pins.update(pin_sources(args.source_ref,paths=[Path(__file__),HERE/"shield_library_cache.py",HERE/"execution_inputs.py"]))
    await_start(args.start_token)
    budget=json.loads(args.start_token.read_text())["jobCommitLimitBytes"]
    if type(budget)is not int or not 0<budget<=MAX_JOB:raise RuntimeError("Shield cache probe requires <=3.5GiB hard Job")
    out.mkdir(parents=True,exist_ok=True)
    sample,startup=current_memory_sampler();started=time.monotonic()
    result=dict(complete=False,arm=args.arm,source_ref=args.source_ref,source_files=pins,memory_startup=startup)
    cap,images,begun,execution=None,None,False,None
    try:
        from execution_inputs import ExecutionInputs
        execution=ExecutionInputs(ROOT,args.source_ref,"lance_walk")
        import bpy,numpy as np
        from selective import staged
        from assembly_probe import full_capture_class
        from shield_library_cache import capture_class
        from image_residency import ImageResidency
        from source_refs import load_prepared
        from view_probe import verified_preparation
        native=staged.efficient.speed_capture.cache
        loadout=sys.modules["loadout"]
        identity=lambda:(bpy.data.filepath,tuple((s.name,s.as_pointer()) for s in bpy.data.scenes))
        def cached_only(path,root,loadout,**kwargs):
            def refuse():raise RuntimeError("Existing verified prepared cache required")
            return load_prepared(path,root,loadout,discovery_context_factory=kwargs.get("discovery_context_factory",refuse))
        prepared,preparation=verified_preparation(cached_only,cache,ROOT,loadout,identity)
        if preparation["first"]["hit"]is not True:raise RuntimeError("Prepared cache hit required")
        item=next(row for row in json.loads((HERE.parents[1]/"art/cataphract/production/full_variants_20261028/inputs.json").read_text())["actions"] if row["action"]=="lance_walk")
        factory=capture_class(full_capture_class(staged),bpy,enabled=args.arm=="cached",observe=args.arm=="baseline")
        loaded_paths=lambda:[Path(module.__file__) for module in list(sys.modules.values())
            if isinstance(getattr(module,"__file__",None),str) and Path(module.__file__).is_relative_to(ROOT)
            and Path(module.__file__).suffix==".py"]
        pins.update(pin_sources(args.source_ref,paths=loaded_paths()))
        result["before_constructor"]=sample();before=time.monotonic()
        with native.policy.ScopedImageBuffers(native.frozen.n,native.Images):
            cap=factory(item,scratch,prepared=prepared)
            result["execution_after_constructor"]=execution.verify("after_constructor")
            result["constructor_seconds"]=time.monotonic()-before
            result["after_constructor"]=sample()
            if len(cap.sources)!=170 or len(cap.cases)!=78:raise RuntimeError("Native170-source/78-case semantics changed")
            result["source_guard_before"]=cap.verify()
            images=ImageResidency(lambda:bpy.data.images,lambda:cap.images.keys,lambda:bpy.context.scene,
                materials_getter=lambda:bpy.data.materials,main_identity=identity)
            result["image_bookend_before"]=images.begin_bookend();begun=True
            inventory=packed_inventory(bpy.data.images)
            (out/"PACKED_IMAGES.json").write_text(json.dumps(inventory,indent=2),encoding="utf-8")
            oracle=collect(cap,staged,bpy,np,out)
            raw=json.dumps(oracle,sort_keys=True,allow_nan=False)
            if len(raw.encode())>64*2**20:raise RuntimeError("Numeric oracle exceeds64MiB")
            (out/"ORACLE.json").write_text(raw,encoding="utf-8")
            result["oracle_sha256"]=hashlib.sha256(raw.encode()).hexdigest()
            result["cache_before_close"]=cap.shield_cache.verify()
            result["source_guard_after"]=cap.verify()
            result["image_bookend_after"]=images.finish_bookend();begun=False
            if result["image_bookend_after"].get("preserved")is not True:raise RuntimeError("Packed/image/node source preservation failed")
            result["cache_close"]=cap.shield_cache.close()
            result["source_guard_after_cache_close"]=cap.verify()
        result["execution_after_close"]=execution.verify("after_close")
        if args.baseline_oracle:
            path=args.baseline_oracle.resolve(strict=True)
            if not path.is_relative_to(ROOT/"_work") or path.stat().st_size>64*2**20:raise RuntimeError("Owned bounded baseline oracle required")
            result["comparison"]=compare(json.loads(path.read_text()),oracle)
            if result["comparison"].get("exact") is not True:
                raise RuntimeError("Pristine shield numeric equivalence failed; inspect comparison")
        result["packed_ids"]=len(inventory)
        result["packed_encoded_bytes"]=sum(entry["bytes"] for row in inventory for entry in row["packed"])
        result["preparation"]=preparation
        pins.update(pin_sources(args.source_ref,paths=loaded_paths()))
        if pin_sources(args.source_ref,paths=[ROOT/path for path in pins])!=pins:
            raise RuntimeError("Probe/helper sources changed during experiment")
        result["complete"]=True
    except Exception as error:
        result["complete"]=False
        result["error"]=repr(error)
        try:failure_traceback(out,error)
        except Exception as log_error:result["traceback_error"]=repr(log_error)
    finally:
        if cap is not None and "source_guard_after"not in result:
            try:result["source_guard_after_failure"]=cap.verify()
            except Exception as error:result["guard_error"]=repr(error)
        if begun:
            try:result["image_bookend_after_failure"]=images.finish_bookend()
            except Exception as error:result["image_guard_error"]=repr(error)
        if cap is not None:
            try:
                clear_snapshot(cap,bpy)
                result["snapshot_cleanup"]=dict(complete=True,remaining_clones=len(cap.clones))
            except Exception as error:
                result["complete"]=False
                result["snapshot_cleanup"]=dict(complete=False,error=repr(error))
            try:
                result["cache_cleanup"]=cap.shield_cache.close()
            except Exception as error:
                result["complete"]=False
                result["cache_cleanup"]=dict(complete=False,error=repr(error))
        if execution is not None:
            try:execution.verify("final_exit")
            except Exception as error:result["complete"]=False;result["execution_error"]=repr(error)
            result["execution_inputs"]=execution.receipt()
        result["source_files"]=pins
        result.update(total_seconds=time.monotonic()-started,quality_verified=False,no_render=True,installed=False,
                      full_budget_qualified=False,hard_job_limit_bytes=budget)
        (out/"RESULT.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    if not result["complete"]:raise RuntimeError("Shield cache numeric experiment incomplete; inspect preserved results")


if __name__=="__main__":main()
