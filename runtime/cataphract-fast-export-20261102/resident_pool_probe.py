"""Asset-free actual resident-registry API control; Root launches under a Job.

Uses real Mesh.copy, Object.copy, DATA parking, fixed light links and typed slot
handles. Original synthetic A/B/A precedes resident A/B/A. Actual unit rendering
and the45-minute target are not covered by this fixture.
"""
import argparse
from collections import OrderedDict
import hashlib
from pathlib import Path
import sys
import traceback
from types import MethodType, SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

from geometry_keeper_probe import KeeperFixture
from cycles_callback_probe import (need, pointer, save, main_ids, source_state,
    context_state, factory_render_results, cleanup_user_rows, KINDS)
from cycles_readback import official_signature
from resident_pool import ResidentCaptureMixin, ResidentGeometryRegistry


def qualified_registry_instance_references(cap, scene, users, counted):
    """Count the fixed Collection edge; qualify exactly one known weak Scene edge.

    Pinned Blender05377985 scene.cc886 marks ViewLayer Base.object NOP/WEAK;
    collection.cc215 marks CollectionObject.ob USER. user_map's callback in
    python/intern/bpy_rna_id_collection.cc85 adds BOTH owners to a SET.
    """
    if cap is None:
        return {}
    qualified={}
    for p, info in cap.resident_registry.owners.items():
        if info["kind"]!="registry_instance":
            continue
        ob=cap._owned["objects"].get(p)
        collection=cap._slots[info["slot"]]["collection"]
        proof=counted.get(pointer(collection))
        expected={pointer(collection),pointer(scene)}
        if (ob is None or pointer(ob)!=p or ob.type!="MESH" or pointer(ob.data)!=info["mesh"]
                or ob.users!=1 or ob.use_fake_user or ob.use_extra_user or ob.library is not None
                or ob.parent is not None or ob.constraints or ob.modifiers
                or tuple(ob.users_collection)!=(collection,)
                or {pointer(x) for x in users.get(ob,set())}!=expected
                or proof is None or proof["parent_references"]!=1 or proof["light_link_references"]!=4
                or [x["pointer"] for x in proof["parents"]]!=[pointer(scene.collection)]
                or p not in {pointer(x) for x in scene.objects}
                or len(scene.view_layers)!=1 or p not in {pointer(x) for x in scene.view_layers[0].objects}):
            continue
        qualified[p]=dict(strong_collection_reference=pointer(collection),strong_reference_count=1,
            weak_scene_base_reference=pointer(scene),actual_user_map_owner_set=sorted(expected),
            actual_users=ob.users,scene_and_view_layer_containment=True)
    return qualified


def owned_reference_diagnostics(owned, users, extra, counted, *, declared_instances=(), qualified_instances=None):
    """Exact actual observations before the unchanged reference-count refusal."""
    rows=cleanup_user_rows(owned,users)
    by_pointer={pointer(x):x for values in owned.values() for x in values}
    bad=[]
    qualified_instances=qualified_instances or {}
    for row in rows:
        x=by_pointer[row["pointer"]]
        row["qualified_counted_collection"]=pointer(x) in counted
        row["qualified_scene_extra"]=x is extra
        row["accepted_by_existing_predicate"]=(not x.use_fake_user and
            (x.users==len(users.get(x,set())) or x is extra or pointer(x) in counted))
        row["qualified_registry_instance"]=qualified_instances.get(pointer(x))
        row["accepted_by_current_predicate"]=(not x.use_fake_user and pointer(x) in qualified_instances
            if pointer(x) in declared_instances else row["accepted_by_existing_predicate"])
        if not row["accepted_by_current_predicate"]:
            bad.append(row)
    return dict(rows=rows,bad_owned_users=bad,counted_collection_references=counted,
        scope="Actual RNA counts/flags and user_map owner SET; no inferred counted-reference allowance")


def tiny_capture(fixture, *, fail_mesh=False):
    """Controlled constructor boundary; actual maintained pool ownership/API methods."""
    import bpy
    from hybrid_batch import _Pool
    from render_catalog import RenderPiece
    class TinyPool(ResidentCaptureMixin, _Pool):
        pass
    cap = object.__new__(TinyPool)
    cap.phase, cap.s, cap.cam = 96, fixture.scene, NS(cam=fixture.camera)
    cap.sources = cap.clones = dict(A=fixture.first, B=fixture.second)
    cap._closed, cap._parking, cap.render_backend = False, None, None
    cap._slots, cap.tiles, cap.tile_lights, cap.tile_geometry = [], {}, {}, OrderedDict()
    cap._owned = {k:{} for k in ("objects", "meshes", "lights", "collections")}
    cap._protected = {k:{pointer(x) for x in getattr(bpy.data,k)} for k in cap._owned}
    cap._mesh_limit, cap.max_contexts = 8, 1
    cap.source_lights = fixture.lights
    cap.source_light_matrices = [o.matrix_world.copy() for o in fixture.lights]
    cap._cleanup_number, cap._cleanup_records = 0, []
    cap.scratch = fixture.out
    cap.entry_views = dict(A=("A",0),B=("B",0))
    cap.base_cases = dict(A={},B={})
    def own(self, kind, value):
        result = _Pool._own(self, kind, value)
        fixture.own(kind, value)
        return result
    cap._own = MethodType(own, cap)
    def pieces(case, entry):
        ob = cap.sources[case]
        return (RenderPiece(case,ob,case,tuple(ob.data.materials),True,None,((case,()),)),)
    def prepare(piece, mesh, case):
        if fail_mesh:
            raise RuntimeError("injected prepared-mesh failure")
    cap.render_catalog = NS(pieces=pieces,prepare_mesh=prepare,
        borrowed_ids=lambda:dict(objects=set(),meshes=set()),
        close=lambda:dict(complete=True,remaining_owned_ids=0))
    cap.resident_registry = ResidentGeometryRegistry(cap,bpy)
    return cap


def retire_capture(fixture, cap):
    """Save remaining real ID objects before cap.close invalidates its native IDs."""
    ids = {k:set(rows) for k,rows in cap._owned.items()}
    remaining = {k:[x for x in rows if pointer(x) not in ids.get(k,set())] for k,rows in fixture.owned.items()}
    result = cap.close()
    need(result.get("complete") is True,"Actual resident pool cleanup failed")
    fixture.owned = remaining
    need(cap._release_meshes().get("already_released") is True,"Resident release was not idempotent")
    return result


class ResidentFixture(KeeperFixture):
    def __init__(self,*args,device):
        super().__init__(*args,device=device,collect_after_raw_mismatch=True)
        self.cap = None
        self.result.update(mode="resident-registry-api",fixture_only=True,
            actor_rendered=False,actual_unit_quality_verified=False)

    def pre_close_guard(self):
        """Retain the original guard, counting each actual light-link reference.

        user_map values are owner SETs. A Light owning receiver+blocker links to
        one Collection contributes two RNA users and only one set entry.
        """
        if not self.owned["collections"]:
            return super().pre_close_guard()
        b=self.bpy;now=main_ids(b.data)
        owned={k:{pointer(x) for x in rows} for k,rows in self.owned.items()}
        transients=[x for p,x in now["images"].items() if p not in self.before["images"] and p not in owned["images"]]
        need(all(x.type=="RENDER_RESULT" and x.name=="Render Result" and x.users in (0,1)
                 and not x.use_fake_user and x.library is None for x in transients),"Unknown native image before cleanup")
        transient_ids={pointer(x) for x in transients}
        need(all(set(now[k])==set(self.before[k])|owned[k]|(transient_ids if k=="images" else set()) for k in KINDS),
             "Unknown Main IDs before resident engine cleanup")
        need(source_state({k:{p:now[k][p] for p in self.before[k]} for k in KINDS})==self.protected,
             "Protected source changed before resident engine cleanup")
        need(context_state(b)==self.context,"Original context changed before resident engine cleanup")
        allowed=set().union(*owned.values())|{pointer(s.collection) for s in self.owned["scenes"]}
        users=b.data.user_map(subset={x for rows in self.owned.values() for x in rows}|set(transients))
        need(all(pointer(owner) in allowed for rows in users.values() for owner in rows),"Foreign incoming resident owner")
        counted={}
        parents=[*b.data.collections,*[s.collection for s in self.owned["scenes"]]]
        for collection in self.owned["collections"]:
            actual_parents={pointer(p):p for p in parents if collection.name in p.children}
            links=[(ob,field) for ob in b.data.objects for field in ("receiver_collection","blocker_collection")
                   if getattr(getattr(ob,"light_linking",None),field,None)==collection]
            need(all(pointer(p) in allowed for p in actual_parents.values())
                 and all(pointer(ob) in owned["objects"] for ob,_ in links)
                 and all(pointer(ob) in owned["objects"] for ob in collection.objects)
                 and collection.users==len(actual_parents)+len(links) and not collection.use_fake_user,
                 "Collection users do not match complete owned parent/light-link references")
            counted[pointer(collection)]=dict(users=collection.users,parent_references=len(actual_parents),
                light_link_references=len(links),distinct_user_map_owners=len(users.get(collection,set())),
                parents=[dict(pointer=p,name=x.name) for p,x in actual_parents.items()],
                light_links=[dict(object=pointer(ob),name=ob.name,field=field) for ob,field in links])
        extra=self.qualified_scene_extra(now,users)
        if self.cap is not None:
            self.cap.resident_registry.validate()
        declared=({p for p,info in self.cap.resident_registry.owners.items() if info["kind"]=="registry_instance"}
                  if self.cap is not None else set())
        qualified=qualified_registry_instance_references(self.cap,self.scene,users,counted)
        diagnostic=owned_reference_diagnostics(self.owned,users,extra,counted,
            declared_instances=declared,qualified_instances=qualified)
        self.result["owned_reference_diagnostics"]=diagnostic
        self.result["owned_structural_references"]=dict(
            scenes=[dict(pointer=pointer(s),camera=pointer(s.camera),world=pointer(s.world),master_collection=pointer(s.collection))
                    for s in self.owned["scenes"]],
            objects=[dict(pointer=pointer(ob),data=pointer(ob.data),parent=pointer(ob.parent),
                collections=[pointer(c) for c in ob.users_collection]) for ob in self.owned["objects"]],
            meshes=[dict(pointer=pointer(m),materials=[pointer(x) for x in m.materials]) for m in self.owned["meshes"]])
        self.at("manager.owned_references_observed")  # Durable even when the following unchanged guard refuses.
        need(not diagnostic["bad_owned_users"],"Unqualified owned resident reference count")
        need(all(not users.get(x) for x in transients),"Native result acquired Main owners")
        keys=("pointer","name","type","source","users","fake","library")
        before=[tuple(x[k] for k in keys) for x in self.result["factory_render_result_before"]]
        after=[tuple(x[k] for k in keys) for x in factory_render_results(b.data) if x["pointer"] in self.before["images"]]
        need(before==after,"Factory native result metadata changed")
        self.result["pre_close_guard"]=dict(complete=True,protected_main_source_context_exact=True,
            incoming_owners_qualified=True,counted_collection_references=counted,before_global_engine_release=True)
        self.at("manager.pre_close_qualified")

    def activate(self,state):
        if self.cap is None:
            return super().activate(state)
        cap = self.cap
        cap.resident_registry.select([state])
        # The exact slot protocol consumed by the unchanged native renderer.
        for slot in cap._slots:
            for ob in slot["objects"]:
                ob.hide_render = True
                ob.visible_camera = True  # Must not activate while logically hidden.
                ob.hide_render = False
            for light in slot["lights"]:
                light.hide_render = False
        cap.resident_registry.validate()

    def semantic(self):
        value = super().semantic()
        if self.cap is not None and self.cap.resident_registry.frozen:
            cap = self.cap
            value["resident_actual"] = dict(
                objects=[dict(pointer=p,data=pointer(cap._owned["objects"][p].data),
                    hide=bool(cap._owned["objects"][p].hide_render),
                    matrix=[list(r) for r in cap._owned["objects"][p].matrix_world],
                    flags={n:bool(getattr(cap._owned["objects"][p],n)) for n in
                        ("visible_camera","visible_diffuse","visible_glossy","visible_transmission","visible_shadow","visible_volume_scatter")})
                    for p in sorted(cap.resident_registry.owners)],
                lights=[dict(pointer=pointer(h.native),data=pointer(h.native.data),energy=float(h.native.data.energy),
                    receiver=pointer(h.native.light_linking.receiver_collection),blocker=pointer(h.native.light_linking.blocker_collection))
                    for slot in cap._slots for h in slot["lights"]])
        return value

    def run(self):
        from view_batch import BatchPlan
        self.build()
        self.arm("baseline",False)
        self.cap = tiny_capture(self)
        plans=(BatchPlan(32,32,(("A",0,0),)),BatchPlan(32,32,(("B",0,0),)))
        self.result["resident_prepare"] = self.cap.resident_registry.prepare(plans)
        for ob in (self.first,self.second,*self.lights):
            ob.hide_render=True  # Only cold original-fixture retirement, before resident native jobs.
        self.arm("resident",False)
        for row in self.result["candidate"]:
            if row["arm"] == "resident":
                row["expected_native_mesh_object_users"] = dict(first=2+int(row["state"]=="A"),
                    second=2+int(row["state"]=="B"),scope="Registry two-holder geometry inclusion; native debug log is independent proof")
        self.result["resident_final"] = self.cap.resident_registry.validate()
        self.result["resident_timings"] = self.cap.resident_registry.timings
        self.result["resident_close"] = retire_capture(self,self.cap)
        self.cap = None
        partial = tiny_capture(self,fail_mesh=True)
        try:
            partial.resident_registry.prepare(plans)
            raise RuntimeError("Injected failure did not run")
        except RuntimeError as error:
            need(str(error)=="injected prepared-mesh failure","Unexpected partial setup failure")
        self.result["partial_close"] = retire_capture(self,partial)
        self.result.update(api_supported=True,native_jobs=6,
            shipping_pixel_gate="NOT_RUN_EXTERNAL_COMPOSITOR_REQUIRED",
            support_scope="Real two-mesh registry, fixed binding/parking/light protocol/partial and repeated cleanup only")

    def close(self):
        if self.manager is not None:
            self.manager.close()
        if self.cap is not None:
            self.result["resident_close"] = retire_capture(self,self.cap)
            self.cap = None
        super().close()


def main():
    parser=argparse.ArgumentParser()
    for name in ("out","start-token"):
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--device",choices=("cpu","optix"),default="cpu")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    native=sys.argv[:sys.argv.index("--")]
    need("--debug-cycles" in native and any(native[i:i+2]==["--verbose","3"] for i in range(len(native)-1)),
         "Actual named Cycles allocation logging required")
    from hybrid_batch_probe import pin_sources,source_paths
    extra=[HERE/n for n in ("resident_pool.py","resident_pool_probe.py","geometry_keeper_probe.py","camera_geometry_keeper.py",
        "cycles_readback.py","cycles_readback_probe.py","cycles_callback_probe.py")]
    paths=source_paths()+extra
    sources=pin_sources(args.source_ref,paths)
    from assembly_probe import await_budget
    budget=await_budget(args.start_token)
    need(0<budget<=4*2**30,"Resident API requires at most4GiB hard Job")
    out=args.out.resolve();work=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    need(out!=work and out.is_relative_to(work),"Owned numeric output required")
    out.mkdir(parents=True,exist_ok=True);need(not any(out.iterdir()),"Preserve prior native evidence")
    import bpy
    import numpy as np
    import cycles
    official_signature(bpy,cycles)
    fixture=ResidentFixture(bpy,np,cycles,out,device=args.device)
    try:
        fixture.run()
    except BaseException as error:
        fixture.result["errors"].append(dict(stage=fixture.result["stage"],error=repr(error),traceback=traceback.format_exc()[-12000:]))
    finally:
        try:fixture.close()
        except BaseException as error:fixture.result["cleanup_errors"].append(dict(error=repr(error),traceback=traceback.format_exc()[-12000:]))
    try:need(pin_sources(args.source_ref,paths)==sources,"Resident source bookend changed")
    except BaseException as error:fixture.result["errors"].append(dict(stage="source_bookend",error=repr(error)))
    result=fixture.result
    closed=bool(result["api_supported"] and result.get("cleanup",{}).get("complete") and not result["errors"] and not result["cleanup_errors"])
    result.update(source_ref=args.source_ref,source_files=sources,hard_job_bytes=budget,
        observations_complete=closed,complete=closed and not result["strict_raw_float_failures"],
        strict_raw_float_verdict="FAIL" if result["strict_raw_float_failures"] else "PASS")
    save(out/"API_PROBE.json",result)
    if closed:
        save(out/"NATIVE_OBSERVATIONS_CLOSED.json",dict(source_ref=args.source_ref,
            api_probe_sha256=hashlib.sha256((out/"API_PROBE.json").read_bytes()).hexdigest(),native_jobs=6,
            strict_raw_float_verdict=result["strict_raw_float_verdict"],shipping_pixel_gate=result["shipping_pixel_gate"]))
    need(result["complete"],"Resident raw/native fixture incomplete; truthful diagnostics preserved")


if __name__=="__main__":
    main()
