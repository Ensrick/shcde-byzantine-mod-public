"""Asset-free actual RNA qualification; supervisor owns <=1GiB Job/timeout.

No library, source scene, image pixels, render, save or production bank is used.
This checks API/ownership boundaries only, never full shield equivalence.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAILED_REF = "0f5a6cd754bf307b922f0fe2a1c7f0d02af05823"
FAILED_CLONE_REF = "591aafd222478b1b3f00fbad60e3bd5e4b31b0b0"
HELPER = "runtime/cataphract-fast-export-20261102/shield_library_cache.py"
KINDS = ("objects", "meshes", "materials", "images", "node_groups", "collections", "scenes")


def publish(path, result):
    payload = json.dumps(result, indent=2, allow_nan=False)
    if len(payload.encode()) > 2**20:
        raise RuntimeError("RNA fixture receipt exceeds1MiB")
    path.write_text(payload, encoding="utf-8")


def historical_pointers(source, helper):
    """Execute just the failed committed function, with current same dependencies."""
    nodes = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == "_pointers"]
    if len(nodes) != 1:
        raise RuntimeError("Failed pointer function is ambiguous")
    namespace = dict(UnsupportedLibrary=helper.UnsupportedLibrary, _properties=helper._properties)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "failed-committed-pointer-gate", "exec"), namespace)
    return namespace["_pointers"]


def historical_clone(source, helper):
    classes=[node for node in ast.parse(source).body if isinstance(node,ast.ClassDef) and node.name=="PristineShieldCache"]
    nodes=[node for cls in classes for node in cls.body if isinstance(node,ast.FunctionDef) and node.name=="_clone"]
    if len(classes)!=1 or len(nodes)!=1:raise RuntimeError("Failed clone method is ambiguous")
    namespace=dict(UnsupportedLibrary=helper.UnsupportedLibrary)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"failed-committed-clone","exec"),namespace)
    return namespace["_clone"]


def schema_record(owner, bpy):
    prop = owner.bl_rna.properties["rna_type"]
    item = owner.rna_type
    return dict(owner_type=type(owner).__name__, value_type=type(item).__name__,
        value_is_ID=isinstance(item, bpy.types.ID), readonly=prop.is_readonly,
        fixed_type=prop.fixed_type.identifier, same_schema_pointer=item.as_pointer() == owner.bl_rna.as_pointer(),
        id_data_is_self=owner.id_data == owner,
        id_data_type=type(owner.id_data).__name__)


def main_ids(bpy):
    return {kind: {item.as_pointer() for item in getattr(bpy.data, kind)} for kind in KINDS}


def run_fixture(bpy, Matrix, helper, old_source, checkpoint):
    """Small real bpy graph; exact owned-ID cleanup even when a gate fails."""
    baseline, owned = main_ids(bpy), []
    result = dict(complete=False, checks={}, errors=[], no_assets_or_render=True)
    def own(item):
        owned.append(item)
        return item
    def empty(name):
        ob = own(bpy.data.objects.new(name, None))
        bpy.context.scene.collection.objects.link(ob)
        return ob
    namespace = dict(n=None, H=HERE, R=ROOT, Matrix=Matrix, is_paint=lambda material: False)
    exec("def append(*args, **kwargs): raise AssertionError('No asset append allowed')\n"
         "def select(*args, **kwargs): raise AssertionError('No selection allowed')", namespace)
    cache = helper.PristineShieldCache(bpy, namespace["select"], namespace["append"], stamp=lambda graph: ())
    try:
        holder = empty("CAT_RNA_Fixture_Holder")
        root = empty("CAT_RNA_Fixture_Root"); root.parent = holder
        mesh = own(bpy.data.meshes.new("CAT_RNA_Fixture_Mesh"))
        mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
        mesh.uv_layers.new(name="FixtureUV")
        material = own(bpy.data.materials.new("CAT_RNA_Fixture_Material")); material.use_nodes = True
        coord = material.node_tree.nodes.new("ShaderNodeTexCoord"); coord.object = root
        material.node_tree.nodes.new("ShaderNodeTexImage")
        mesh.materials.append(material)
        part = own(bpy.data.objects.new("CAT_RNA_Fixture_Part", mesh)); part.parent = root
        bpy.context.scene.collection.objects.link(part)
        bpy.context.view_layer.update()
        graph = dict(objects=(root, part), root=root, parts=(part,), materials=(material,))
        result["schema"] = [schema_record(item, bpy) for item in
            (part, mesh, material, material.node_tree, coord, coord.outputs[0])]
        result["embedded_tree"] = dict(is_embedded=material.node_tree.is_embedded_data,
            node_id_data_is_tree=coord.id_data == material.node_tree)
        old_gate = helper.private_function(helper.qualify_graph, _pointers=historical_pointers(old_source, helper))
        try:
            old_gate(graph["objects"], root, holder, bpy)
        except helper.UnsupportedLibrary as error:
            result["old_error"] = str(error)
            result["checks"]["old_metadata_RED"] = str(error) == "Unknown ID dependency: rna_type"
        else:
            result["checks"]["old_metadata_RED"] = False
        helper.qualify_graph(graph["objects"], root, holder, bpy)
        result["checks"]["new_graph_GREEN"] = True
        checkpoint(result)
        # Real external coordinate ID and custom-property ID remain rejected.
        foreign = empty("CAT_RNA_Fixture_Foreign")
        coord.object = foreign
        try:
            helper.qualify_graph(graph["objects"], root, holder, bpy)
        except helper.UnsupportedLibrary:
            result["checks"]["foreign_coordinate_refused"] = True
        finally:
            coord.object = root
        material["fixture_foreign_ID"] = foreign
        try:
            helper.qualify_graph(graph["objects"], root, holder, bpy)
        except helper.UnsupportedLibrary:
            result["checks"]["custom_ID_refused"] = True
        finally:
            del material["fixture_foreign_ID"]
        first, first_ids = cache._clone(graph, empty("CAT_RNA_Fixture_CopyHolder1")); owned.extend(first_ids)
        second, second_ids = cache._clone(graph, empty("CAT_RNA_Fixture_CopyHolder2")); owned.extend(second_ids)
        first_part, second_part = first["parts"][0], second["parts"][0]
        first_mat, second_mat = first_part.material_slots[0].material, second_part.material_slots[0].material
        result["checks"]["fresh_complete_IDs"] = (len({part.as_pointer(), first_part.as_pointer(), second_part.as_pointer()}) == 3
            and len({mesh.as_pointer(), first_part.data.as_pointer(), second_part.data.as_pointer()}) == 3
            and len({material.as_pointer(), first_mat.as_pointer(), second_mat.as_pointer()}) == 3)
        result["checks"]["coordinate_remapped"] = all(node.object == first["root"]
            for node in first_mat.node_tree.nodes if node.type == "TEX_COORD")
        first_part.data.vertices[0].co.x = 7
        first_mat.diffuse_color = (0.125, 0.25, 0.5, 1)
        result["checks"]["mutations_isolated"] = (mesh.vertices[0].co.x == 0 and second_part.data.vertices[0].co.x == 0
            and tuple(material.diffuse_color) == tuple(second_mat.diffuse_color)
            and tuple(first_mat.diffuse_color) != tuple(material.diffuse_color))
        # Incoming user is real, owned by fixture but outside the proposed deletion set.
        user = own(bpy.data.objects.new("CAT_RNA_Fixture_MeshUser", first_part.data))
        bpy.context.scene.collection.objects.link(user)
        before = main_ids(bpy)
        try:
            cache._remove(first_ids)
        except RuntimeError as error:
            result["checks"]["foreign_user_refused_atomically"] = ("foreign" in str(error) and main_ids(bpy) == before)
        owned.remove(user); bpy.data.batch_remove(ids=(user,))
        cache._remove(first_ids)
        removed = {id(item) for item in first_ids}
        owned[:] = [item for item in owned if id(item) not in removed]
        result["checks"]["valid_owned_remove"] = True
        checkpoint(result)
    except Exception as error:
        result["errors"].append(repr(error))
    finally:
        try:
            cache._remove(owned)
            owned.clear()
            result["cleanup"] = dict(complete=True, factory_IDs_preserved=main_ids(bpy) == baseline)
        except Exception as error:
            result["errors"].append("owned cleanup: " + repr(error))
            result["cleanup"] = dict(complete=False)
        required = ("old_metadata_RED", "new_graph_GREEN", "foreign_coordinate_refused", "custom_ID_refused",
            "fresh_complete_IDs", "coordinate_remapped", "mutations_isolated", "foreign_user_refused_atomically", "valid_owned_remove")
        result["complete"] = (not result["errors"] and all(result["checks"].get(key) is True for key in required)
            and result["cleanup"].get("factory_IDs_preserved") is True)
        checkpoint(result)
    return result


def run_slot_history(bpy, Matrix, helper, old_source, checkpoint):
    """Real inactive Object.mat edge: historical RED, remapped copy GREEN."""
    baseline,owned=main_ids(bpy),[]
    result=dict(complete=False,checks={},errors=[])
    def own(item):owned.append(item);return item
    def empty(name):
        ob=own(bpy.data.objects.new(name,None));bpy.context.scene.collection.objects.link(ob);return ob
    namespace=dict(n=None,H=HERE,R=ROOT,Matrix=Matrix,is_paint=lambda material:False)
    exec("def append(*a,**k): raise AssertionError('No asset append')\n"
         "def select(*a,**k): raise AssertionError('No source selection')",namespace)
    cache=helper.PristineShieldCache(bpy,namespace["select"],namespace["append"],stamp=lambda graph:())
    def storage(part):
        rows=[]
        for slot in part.material_slots:
            link,visible=slot.link,slot.material
            slot.link="OBJECT"
            try:hidden=slot.material
            finally:slot.link=link
            rows.append((link,visible,hidden))
        return rows
    def visible(part):
        return dict(vertices=[list(v.co) for v in part.data.vertices],
            slots=[dict(link=s.link,color=list(s.material.diffuse_color) if s.material else None) for s in part.material_slots])
    def forget(items):
        removed={id(item) for item in items};owned[:]=[item for item in owned if id(item) not in removed]
    try:
        holder=empty("CAT_Slot_SourceHolder");root=empty("CAT_Slot_Root");root.parent=holder
        mesh=own(bpy.data.meshes.new("CAT_Slot_Mesh"));mesh.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)])
        materials=[]
        for index in range(3):
            material=own(bpy.data.materials.new("CAT_Slot_Material"+str(index)))
            material.diffuse_color=(.125*(index+1),.25,.5,1);materials.append(material);mesh.materials.append(material)
        part=own(bpy.data.objects.new("CAT_Slot_SourcePart",mesh));part.parent=root;bpy.context.scene.collection.objects.link(part)
        part.material_slots[0].link="OBJECT";part.material_slots[0].material=materials[1];part.material_slots[0].link="DATA"
        part.material_slots[1].link="OBJECT";part.material_slots[1].material=materials[1]
        bpy.context.view_layer.update()
        source_ids=tuple(owned);before=visible(part);source_storage=storage(part)
        graph=dict(objects=(root,part),root=root,parts=(part,),materials=tuple(materials))
        helper.qualify_graph(graph["objects"],root,holder,bpy)
        old_graph,old_ids=historical_clone(old_source,helper)(cache,graph,empty("CAT_Slot_OldHolder"));owned.extend(old_ids)
        old_part=old_graph["parts"][0]
        result["checks"]["history_has_different_hidden_material"]=source_storage[0]==("DATA",materials[0],materials[1])
        result["checks"]["old_copy_retains_source_hidden_ID"]=storage(old_part)[0][2]==materials[1]
        result["checks"]["old_visible_fields_exact"]=visible(old_part)==before
        result["checks"]["old_user_map_RED"]=old_part in bpy.data.user_map(subset=(materials[1],))[materials[1]]
        if not result["checks"]["old_user_map_RED"]:raise RuntimeError("Historical hidden edge was not reproduced")
        main_before=main_ids(bpy)
        try:cache._remove(source_ids)
        except RuntimeError as error:
            result["old_cleanup_error"]=str(error)
            result["checks"]["old_cleanup_refuses_atomically"]="foreign ID users" in str(error) and main_ids(bpy)==main_before
        else:raise RuntimeError("Historical source deletion unexpectedly succeeded")
        new_graph,new_ids=cache._clone(graph,empty("CAT_Slot_NewHolder"));owned.extend(new_ids)
        new_part=new_graph["parts"][0];actual=storage(new_part)
        result["checks"]["hidden_maps_to_corresponding_fresh_material"]=(actual[0][0]=="DATA" and
            actual[0][2]==new_part.data.materials[1] and actual[0][2]!=materials[1] and actual[0][2]!=actual[0][1])
        result["checks"]["OBJECT_and_NULL_storage_preserved"]=(actual[1][0]=="OBJECT" and
            actual[1][1]==new_part.data.materials[1] and actual[2][0]=="DATA" and actual[2][2] is None)
        result["checks"]["new_visible_fields_exact"]=visible(new_part)==before
        result["checks"]["source_untouched"]=visible(part)==before and storage(part)==source_storage
        result["checks"]["new_user_map_GREEN"]=new_part not in bpy.data.user_map(subset=tuple(materials))[materials[1]]
        checkpoint(result)
        cache._remove(old_ids);forget(old_ids)
        cache._remove(source_ids);forget(source_ids)
        result["checks"]["source_cleanup_preserves_new_case"]=(visible(new_part)==before and
            storage(new_part)[0][2]==new_part.data.materials[1])
    except Exception as error:
        result["errors"].append(repr(error))
    finally:
        try:
            cache._remove(owned);owned.clear()
            result["cleanup"]=dict(complete=True,factory_IDs_preserved=main_ids(bpy)==baseline)
        except Exception as error:
            result["errors"].append("owned cleanup: "+repr(error));result["cleanup"]=dict(complete=False)
        required=("history_has_different_hidden_material","old_copy_retains_source_hidden_ID","old_visible_fields_exact",
            "old_user_map_RED","old_cleanup_refuses_atomically","hidden_maps_to_corresponding_fresh_material",
            "OBJECT_and_NULL_storage_preserved","new_visible_fields_exact","source_untouched","new_user_map_GREEN",
            "source_cleanup_preserves_new_case")
        result["complete"]=(not result["errors"] and all(result["checks"].get(key)is True for key in required)
            and result["cleanup"].get("factory_IDs_preserved")is True)
        checkpoint(result)
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ("start-token", "out", "scratch"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--source-ref", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(HERE))
    from material_probe import await_start
    from hybrid_batch_probe import pin_sources
    out, scratch = args.out.resolve(), args.scratch.resolve()
    if (not out.is_relative_to((ROOT/"_work").resolve()) or not scratch.is_relative_to((ROOT/"_work").resolve())
            or out == scratch or out.is_relative_to(scratch) or scratch.is_relative_to(out)
            or out.exists()):
        raise ValueError("Fresh separate owned project work directories required")
    paths = [Path(__file__), HERE/"shield_library_cache.py", HERE/"material_probe.py", HERE/"hybrid_batch_probe.py",
             HERE.parent/"cataphract-export-speed-20261029/system_probe.py"]
    pins = pin_sources(args.source_ref, paths=paths)
    await_start(args.start_token)
    budget = json.loads(args.start_token.read_text())["jobCommitLimitBytes"]
    if type(budget) is not int or not 0 < budget <= 2**30:
        raise RuntimeError("RNA fixture requires at most1GiB hard Job")
    out.mkdir(parents=True); started = time.monotonic()
    result = dict(complete=False, source_ref=args.source_ref, source_files=pins, hard_job_limit_bytes=budget)
    try:
        import bpy
        from mathutils import Matrix
        import shield_library_cache as helper
        if tuple(bpy.app.version) != (4, 4, 0):
            raise RuntimeError("Exact Blender4.4.0 fixture required")
        historical = subprocess.run(["git", "-C", str(ROOT), "show", FAILED_REF+":"+HELPER],
            check=True, capture_output=True, timeout=15).stdout
        result.update(blender=bpy.app.version_string, failed_ref=FAILED_REF,
            failed_helper_sha256=hashlib.sha256(historical).hexdigest())
        result["fixture"] = run_fixture(bpy, Matrix, helper, historical.decode(),
            lambda current: publish(out/"PROGRESS.json", current))
        if not result["fixture"]["complete"]:raise RuntimeError("Initial RNA fixture incomplete")
        old_clone_source=subprocess.run(["git","-C",str(ROOT),"show",FAILED_CLONE_REF+":"+HELPER],
            check=True,capture_output=True,timeout=15).stdout
        result.update(failed_clone_ref=FAILED_CLONE_REF,failed_clone_sha256=hashlib.sha256(old_clone_source).hexdigest())
        result["slot_history"]=run_slot_history(bpy,Matrix,helper,old_clone_source.decode(),
            lambda current:publish(out/"SLOT_PROGRESS.json",current))
        if pin_sources(args.source_ref, paths=paths) != pins:
            raise RuntimeError("Pinned fixture/helper changed")
        result["complete"] = result["fixture"]["complete"] and result["slot_history"]["complete"]
    except Exception as error:
        result.update(complete=False, error=repr(error))
    finally:
        result.update(total_seconds=time.monotonic()-started, installed=False, quality_verified=False, no_asset_or_render=True)
        publish(out/"RESULT.json", result)
    if not result["complete"]:
        raise RuntimeError("Actual RNA fixture failed; inspect preserved receipts")


if __name__ == "__main__":
    main()
