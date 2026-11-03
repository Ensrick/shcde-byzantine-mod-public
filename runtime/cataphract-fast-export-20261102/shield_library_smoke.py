"""Three actual shield libraries, twice each; no actor/fit/render/save.

Explicit <=2GiB hard-Job experiment. Original library append and SHA checks
remain intact; full source/animation/renderer equivalence is not established.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FROZEN = ROOT/"art/cataphract/production/full_variants_20261028"
KEYS = ("sentinel_round/flower_border", "almond_kite/chevrons_white", "long_kite/chevrons_white")
KINDS = ("objects", "meshes", "materials")


def publish(path, result):
    payload = json.dumps(result, indent=2, allow_nan=False)
    if len(payload.encode()) > 8*2**20:
        raise RuntimeError("Library smoke receipt exceeds8MiB")
    path.write_text(payload, encoding="utf-8")


def ids(bpy):
    return {kind:{item.as_pointer():item for item in getattr(bpy.data,kind)} for kind in KINDS}


def semantic(root, parts, native, bpy, np, mesh_record, image_semantic):
    """Pointer-independent complete numeric fields plus explicit image-ID sharing."""
    members = {root, *parts}
    for ob in bpy.data.objects:
        parent, count = ob.parent, 0
        while parent and count <= 64:
            if parent == root:
                members.add(ob); break
            parent = parent.parent; count += 1
    if len(members) > 64 or any(ob.type not in ("MESH","EMPTY") for ob in members):
        raise RuntimeError("Unexpected smoke graph")
    labels = {root:"root", **{ob:"part"+str(index) for index,ob in enumerate(parts)}}
    for index,ob in enumerate(sorted(members-set(labels),key=lambda ob:ob.name)):
        labels[ob] = "anchor"+str(index)
    aliases, result = {}, []
    for ob in sorted(members,key=lambda ob:labels[ob]):
        material_rows=[]
        for slot in ob.material_slots:
            material=slot.material
            if material is None:
                material_rows.append(None); continue
            aliases.setdefault(material.as_pointer(),len(aliases))
            coords,images=[],[]
            for node in material.node_tree.nodes if material.node_tree else []:
                if node.type == "TEX_COORD" and node.object:
                    if node.object not in labels:
                        raise RuntimeError("External clone coordinate anchor")
                    coords.append(dict(node=node.name,target=labels[node.object]))
                if node.type == "TEX_IMAGE" and node.image:
                    images.append(dict(node=node.name,pointer=node.image.as_pointer(),value=image_semantic(node.image)))
            material_rows.append(dict(link=slot.link,alias=aliases[material.as_pointer()],graph=native.graph(material),
                metallic=material.metallic,roughness=material.roughness,coordinates=coords,images=images))
        geometry=None
        if ob.type == "MESH":
            points,triangles=native.gk.world_mesh(ob)
            geometry=mesh_record(ob.data,points,triangles,np,{},"mesh")
        result.append(dict(object=labels[ob],type=ob.type,parent=labels.get(ob.parent,"holder"),
            basis=[list(row) for row in ob.matrix_basis],world=[list(row) for row in ob.matrix_world],
            parent_inverse=[list(row) for row in ob.matrix_parent_inverse],geometry=geometry,
            mesh_hash=native.c.mesh_hash(ob) if ob.type=="MESH" else None,materials=material_rows))
    return result


def run_smoke(bpy, np, selector, helper, mesh_record, image_semantic, packed_inventory, checkpoint):
    baseline=ids(bpy); allocated={}; cache=None; controls=[]
    result=dict(complete=False,keys=list(KEYS),rows=[],errors=[])
    def remember():
        for kind,items in ids(bpy).items():
            allocated.update({pointer:item for pointer,item in items.items() if pointer not in baseline[kind]})
    try:
        cache=helper.PristineShieldCache(bpy,selector.select,selector.append,enabled=True)
        for key in KEYS:
            views=[]; before=time.monotonic()
            for repeat in range(2):
                holder=bpy.data.objects.new("CAT_Shield_Smoke_Holder",None)
                allocated[holder.as_pointer()]=holder
                bpy.context.scene.collection.objects.link(holder)
                try:
                    root,parts,entry=cache.append(key,holder)
                finally:
                    remember()
                views.append((root,parts,entry))
            first=semantic(*views[0][:2],selector.n,bpy,np,mesh_record,image_semantic)
            second=semantic(*views[1][:2],selector.n,bpy,np,mesh_record,image_semantic)
            entry=cache.entries.get(key)
            raw=(semantic(entry["raw"]["root"],entry["raw"]["parts"],selector.n,bpy,np,mesh_record,image_semantic)
                 if entry else None)
            fresh=(views[0][0] != views[1][0]
                and not ({ob.data.as_pointer() for ob in views[0][1]} & {ob.data.as_pointer() for ob in views[1][1]}))
            material_ids=lambda parts:{slot.material.as_pointer() for ob in parts for slot in ob.material_slots if slot.material}
            fresh_materials=not (material_ids(views[0][1]) & material_ids(views[1][1]))
            row=dict(key=key,seconds=time.monotonic()-before,fresh_objects_and_meshes=fresh,
                fresh_material_IDs=fresh_materials,
                two_instances_exact=first==second,original_raw_exact=first==raw,cache=cache.verify(),
                first=first,second=second,raw=raw)
            controls.extend(((views[0],first),(views[1],second)))
            result["rows"].append(row); checkpoint(result)
        result["cache_before_close"]=cache.verify()
        result["images_before_close"]=packed_inventory(bpy.data.images)
        result["cache_close"]=cache.close()
        # Closing masters must leave all live case meshes/materials/anchors intact.
        result["cases_preserved_after_close"]=all(
            semantic(*views[:2],selector.n,bpy,np,mesh_record,image_semantic)==expected
            for views,expected in controls)
        report=result["cache_before_close"]
        if (report["native_library_loads"]!=3 or report["cache_hits"]!=3 or report["keys"]!=3
                or report["fallback_reasons"] or report["logical_appends"]!=6
                or any(not all(row.get(key) is True for key in
                    ("fresh_objects_and_meshes","fresh_material_IDs","two_instances_exact","original_raw_exact")) for row in result["rows"])
                or not result["cases_preserved_after_close"]):
            raise RuntimeError("Actual library cache smoke failed; inspect counts/fallbacks/field comparisons")
    except Exception as error:
        result["errors"].append(repr(error))
    finally:
        if cache is not None:
            try:
                if "cache_before_close" not in result: result["cache_before_close"]=cache.report()
                result["cache_cleanup"]=cache.close()
                current=ids(bpy)
                live={pointer:item for items in current.values() for pointer,item in items.items()}
                cleanup=[live[pointer] for pointer in allocated if pointer in live]
                cache._remove(cleanup)
                result["cleanup"]=dict(complete=True,
                    remaining_owned_IDs=sum(pointer in {p for values in ids(bpy).values() for p in values} for pointer in allocated),
                    factory_IDs_preserved=all(set(values)==set(ids(bpy)[kind]) for kind,values in baseline.items()))
                after=packed_inventory(bpy.data.images)
                result["images_after_cleanup"]=after
                result["images_preserved"]=result.get("images_before_close")==after
                result["retained_image_IDs"]=len(after)
            except Exception as error:
                result["errors"].append("cleanup: "+repr(error))
                result["cache_after_cleanup_failure"]=cache.report()
        result["complete"]=(not result["errors"] and result.get("images_preserved") is True
            and result.get("cleanup",{}).get("factory_IDs_preserved") is True
            and result.get("cleanup",{}).get("remaining_owned_IDs")==0)
        checkpoint(result)
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE))
    from material_probe import await_start
    from hybrid_batch_probe import pin_sources
    out,scratch=args.out.resolve(),args.scratch.resolve()
    work=(ROOT/"_work").resolve()
    if (not out.is_relative_to(work) or not scratch.is_relative_to(work) or out==work or scratch==work
            or out.is_relative_to(scratch) or scratch.is_relative_to(out) or out.exists()):
        raise ValueError("Fresh separate owned work output required")
    paths=[Path(__file__),HERE/"shield_library_cache.py",HERE/"shield_cache_probe.py",HERE/"material_probe.py",
        HERE/"hybrid_batch_probe.py",HERE.parent/"cataphract-export-speed-20261029/system_probe.py"]
    # Imports of original definitions below have no actor preparation or asset I/O.
    paths+=sorted(FROZEN.glob("*.py"))+[FROZEN/"inputs.json"]
    pins=pin_sources(args.source_ref,paths=paths)
    await_start(args.start_token)
    budget=json.loads(args.start_token.read_text())["jobCommitLimitBytes"]
    if type(budget)is not int or not 0<budget<=2*2**30:
        raise RuntimeError("Library smoke requires at most2GiB hard Job")
    out.mkdir(parents=True); started=time.monotonic()
    result=dict(complete=False,source_ref=args.source_ref,source_files=pins,hard_job_limit_bytes=budget)
    try:
        import bpy,numpy as np
        if tuple(bpy.app.version)!=(4,4,0): raise RuntimeError("Exact Blender4.4.0 required")
        import shield_library_cache as helper
        from shield_cache_probe import mesh_record,image_semantic,packed_inventory
        spec=importlib.util.spec_from_file_location("cat_pristine_smoke_original_selector",FROZEN/"shield_select.py")
        selector=importlib.util.module_from_spec(spec); spec.loader.exec_module(selector)
        loaded=lambda:[Path(module.__file__) for module in list(sys.modules.values())
            if isinstance(getattr(module,"__file__",None),str) and Path(module.__file__).is_relative_to(ROOT)
            and Path(module.__file__).suffix==".py"]
        pins.update(pin_sources(args.source_ref,paths=loaded()))
        entries={entry["key"]:entry for entry in selector.n.read(FROZEN/"inputs.json")["shields"]}
        def library_inputs():
            rows=[]
            for key in KEYS:
                entry=entries[key]; actual=selector.n.sha(ROOT/entry["library"])
                if actual!=entry["sha256"]:raise RuntimeError("Approved smoke library SHA mismatch: "+key)
                rows.append(dict(key=key,path=entry["library"],sha256=actual))
            return rows
        result["library_inputs_before"]=library_inputs()
        result["smoke"]=run_smoke(bpy,np,selector,helper,mesh_record,image_semantic,packed_inventory,
            lambda row:publish(out/"PROGRESS.json",row))
        result["library_inputs_after"]=library_inputs()
        if pin_sources(args.source_ref,paths=[ROOT/path for path in pins])!=pins:
            raise RuntimeError("Pinned smoke helpers changed")
        result["complete"]=result["smoke"]["complete"]
    except Exception as error:
        result.update(complete=False,error=repr(error))
    finally:
        result.update(total_seconds=time.monotonic()-started,source_files=pins,no_actor_fit_render_or_save=True,
            quality_verified=False,installed=False,full_cache_qualified=False)
        publish(out/"RESULT.json",result)
    if not result["complete"]:raise RuntimeError("Actual shield library smoke incomplete")


if __name__=="__main__":main()
