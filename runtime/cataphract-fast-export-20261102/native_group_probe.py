"""Asset-free, background-only public node.group_make API qualification.

No native window creation, input, draws, render, library file or private flags.
The failed embedded NodeTree.copy control remains frozen in variant_materials.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def _p(value):
    return value.as_pointer() if value is not None else None


def context_state(bpy):
    """Only the native background editor context fields this probe can touch."""
    return dict(window=_p(bpy.context.window),screen=_p(bpy.context.screen),
                area=_p(bpy.context.area),region=_p(bpy.context.region))


def editor_state(space):
    return dict(tree_type=space.tree_type,pin=bool(space.pin),tree=_p(space.node_tree),
                edit_tree=_p(space.edit_tree),id=_p(space.id),id_from=_p(space.id_from),
                path=[_p(item.node_tree) for item in space.path])


def window_state(bpy):
    return {_p(w):dict(screen=_p(w.screen),workspace=_p(w.workspace))
            for w in bpy.context.window_manager.windows}


def ownership_state(data):
    """Read actual Main IDs, public extra-user state and every group-node owner."""
    materials=list(data.materials);groups=list(data.node_groups)
    trees=[m.node_tree for m in materials if m.node_tree]+groups
    return dict(materials=[dict(pointer=_p(m),name=m.name,users=m.users,
        fake_user=bool(m.use_fake_user),extra_user=bool(m.use_extra_user),tree=_p(m.node_tree),
        tree_users=m.node_tree.users if m.node_tree else None,
        tree_extra_user=bool(m.node_tree.use_extra_user) if m.node_tree else None) for m in materials],
        groups=[dict(pointer=_p(g),name=g.name,users=g.users,fake_user=bool(g.use_fake_user),
                     extra_user=bool(g.use_extra_user),embedded=bool(g.is_embedded_data)) for g in groups],
        group_node_refs=[dict(tree=_p(t),node=_p(n),group=_p(n.node_tree))
            for t in trees for n in t.nodes if getattr(n,"node_tree",None) is not None])


def find_context(bpy):
    """Use an existing unused node editor, including the factory Shading screen."""
    if not bpy.app.background:raise RuntimeError("Background process required; no UI automation")
    windows=list(bpy.context.window_manager.windows)
    if not windows:raise RuntimeError("No existing background native wmWindow")
    screens=sorted(bpy.data.screens,key=lambda s:("Shading" not in s.name,s.name))
    for screen in screens:
        for area in screen.areas:
            if area.type!="NODE_EDITOR":continue
            space=area.spaces.active
            if (space.node_tree is not None or space.id is not None or space.id_from is not None
                    or len(space.path)):continue
            region=next((r for r in area.regions if r.type=="WINDOW"),None)
            if region is not None:return windows[0],screen,area,region,space
    raise RuntimeError("No unused existing native NodeEditor context; no windows or areas created")


def run_probe(bpy,graph):
    """One synthetic source/copy/group/assignment, with durable partial evidence."""
    data=bpy.data;stage="context.preflight";result=dict(native_api_supported=False,no_assets=True,
        no_render=True,render_calls=0,no_window_creation=True,no_area_type_changes=True)
    mats=[];groups=[];unknown=False;source=None;before_source=None
    protected_mats={_p(m) for m in data.materials};protected_groups={_p(g) for g in data.node_groups}
    protected_trees={_p(m.node_tree) for m in data.materials if m.node_tree}|protected_groups
    protected_nodes={_p(n) for m in data.materials if m.node_tree for n in m.node_tree.nodes}
    protected_nodes|={_p(n) for g in data.node_groups for n in g.nodes}
    original_context=context_state(bpy);original_windows=window_state(bpy)
    original_screens={_p(s) for s in data.screens};original_areas={_p(a):a.type for s in data.screens for a in s.areas}
    initial_ownership=ownership_state(data)
    def protected_ownership():
        current=ownership_state(data)
        return dict(materials=[row for row in current["materials"] if row["pointer"] in protected_mats],
                    groups=[row for row in current["groups"] if row["pointer"] in protected_groups],
                    group_node_refs=[row for row in current["group_node_refs"] if row["tree"] in protected_trees])
    result["lifecycle_actions"]=[]
    def observe(action,space=None):
        if len(result["lifecycle_actions"])>=24:raise RuntimeError("Bounded lifecycle diagnostic capacity")
        item=dict(action=action,ownership=ownership_state(data))
        if space is not None:item["editor"]=editor_state(space)
        result["lifecycle_actions"].append(item)
    def at(value):
        nonlocal stage
        stage=value;print(json.dumps(dict(stage=value)),flush=True)
    def source_guard():
        if before_source is not None and graph.material_state(source)!=before_source:
            raise RuntimeError("Synthetic original material graph/image bookend changed")
    try:
        win,screen,area,region,space=find_context(bpy);original_editor=editor_state(space)
        result["native_context"]=dict(window=_p(win),screen=screen.name,area=_p(area),region=_p(region),
                                      before=original_editor)
        observe("context.original",space)
        at("source.synthetic")
        source=data.materials.new("CAT_Group_API_Source");mats.append(source);source.use_nodes=True
        nt=source.node_tree;camera=nt.nodes.new("ShaderNodeCameraData")
        team=nt.nodes.new("ShaderNodeValue");team.outputs[0].default_value=.625
        scale=nt.nodes.new("ShaderNodeMath");scale.operation="MULTIPLY";scale.inputs[1].default_value=.75
        nt.links.new(team.outputs[0],scale.inputs[0])
        for name in graph.AOVS:
            aov=nt.nodes.new("ShaderNodeOutputAOV");aov.aov_name=name
            if name==graph.AOVS[0]:nt.links.new(camera.outputs["View Z Depth"],aov.inputs["Value"])
            elif name==graph.AOVS[1]:nt.links.new(scale.outputs[0],aov.inputs["Value"])
            else:aov.inputs["Value"].default_value=1
        before_source=graph.material_state(source);graph.eligibility(source)
        result["image_references_qualified"]=0
        at("carrier.native_material_copy")
        carrier=source.copy()
        if _p(carrier) in protected_mats|{_p(source)} or _p(carrier) not in {_p(m) for m in data.materials}:
            unknown=True;raise RuntimeError("Material.copy returned unowned identity")
        mats.append(carrier);carrier.use_fake_user=False;tree=carrier.node_tree
        if (_p(tree) in protected_trees|{_p(source.node_tree)} or
                {_p(n) for n in tree.nodes}&(protected_nodes|{_p(n) for n in source.node_tree.nodes})):
            unknown=True;raise RuntimeError("Material.copy aliased protected tree/nodes")
        if graph.material_state(carrier)!=before_source:raise RuntimeError("Native material copy graph differs")
        copied_state=graph.tree_state(tree)
        moved=[n for n in tree.nodes if n.type not in ("OUTPUT_MATERIAL","OUTPUT_AOV")]
        moved_ids={_p(n) for n in moved};moved_names={n.name for n in moved}
        exports=[(l.to_socket,_p(l.from_node),l.from_socket.identifier) for l in tree.links
                 if l.from_node in moved and l.to_node not in moved]
        for node in tree.nodes:node.select=node in moved
        tree.nodes.active=moved[0]
        prior_groups={_p(g) for g in data.node_groups}
        at("context.native_override")
        try:
            with bpy.context.temp_override(window=win,screen=screen,area=area,region=region):
                observe("bind.before",space)
                space.tree_type="ShaderNodeTree";observe("bind.tree_type",space)
                space.pin=True;observe("bind.pin",space)
                space.node_tree=tree;observe("bind.node_tree",space)
                if space.edit_tree!=tree:raise RuntimeError("Native edit_tree did not bind owned carrier")
                at("group_make.poll")
                if not bpy.ops.node.group_make.poll():raise RuntimeError("Public node.group_make poll refused")
                at("group_make.exec")
                status=bpy.ops.node.group_make()
                observe("group_make.after",space)
                new_groups=[g for g in data.node_groups if _p(g) not in prior_groups]
                groups.extend(new_groups)
                if status!={"FINISHED"} or len(new_groups)!=1:raise RuntimeError("Native group operator did not create exactly one group")
                group=new_groups[0]
                if group.is_embedded_data or group.bl_idname!="ShaderNodeTree":raise RuntimeError("Group is not standalone ShaderNodeTree")
                if not moved_ids<={_p(n) for n in group.nodes}:raise RuntimeError("Native group did not move all selected node identities")
                moved_state=graph.tree_state(group)
                expected_nodes=[n for n in copied_state["nodes"] if n["name"] in moved_names]
                actual_nodes=[n for n in moved_state["nodes"] if n["name"] in moved_names]
                expected_links=[l for l in copied_state["links"] if l[0] in moved_names and l[2] in moved_names]
                actual_links=[l for l in moved_state["links"] if l[0] in moved_names and l[2] in moved_names]
                if actual_nodes!=expected_nodes or actual_links!=expected_links:raise RuntimeError("Native group changed moved node fields/internal links")
                if any(n.type=="OUTPUT_AOV" for n in group.nodes):raise RuntimeError("Branch AOV writer moved into group")
                # Follow every original outward edge through native interface
                # identifiers back to the exact moved node/socket identity.
                group_output=next(n for n in group.nodes if n.type=="GROUP_OUTPUT" and n.is_active_output)
                if len(exports)!=3:raise RuntimeError("Synthetic closure/team/depth exports missing")
                for sink,from_node,from_identifier in exports:
                    outer=graph._from(sink)
                    if outer is None or getattr(outer.node,"node_tree",None)!=group:
                        raise RuntimeError("Native group lost an original outward edge")
                    inner=next(s for s in group_output.inputs if s.identifier==outer.identifier)
                    endpoint=graph._from(inner)
                    if endpoint is None or (_p(endpoint.node),endpoint.identifier)!=(from_node,from_identifier):
                        raise RuntimeError("Native group changed exported source socket")
                at("group.assignable")
                assignment=data.materials.new("CAT_Group_API_Assignment");mats.append(assignment);assignment.use_nodes=True
                node=assignment.node_tree.nodes.new("ShaderNodeGroup");node.node_tree=group
                if node.node_tree!=group:raise RuntimeError("Native standalone group assignment failed")
                observe("assignment.after",space)
                result.update(native_group_pointer=_p(group),standalone=True,assignable=True,
                    native_material_copy_equal=True,native_moved_node_identity_count=len(moved_ids),
                    moved_node_fields_and_internal_links_exact=True,branch_aov_writers=0,
                    original_outward_edges_exact=len(exports),internal_link_count=len(expected_links),
                    native_group_interface=[dict(name=s.name,kind=s.socket_type,in_out=s.in_out)
                        for s in group.interface.items_tree if s.item_type=="SOCKET"])
        finally:
            # If the operator threw after allocation, classify the exact Main delta
            # before cleanup. The synchronous operator is the only group creator.
            groups[:]=[g for g in data.node_groups if _p(g) not in prior_groups]
            with bpy.context.temp_override(window=win,screen=screen,area=area,region=region):
                observe("restore.before",space)
                # path.clear invokes tree_update and context re-query. Restore
                # its original tree type first, so it cannot repopulate a shader
                # Material into the originally empty Geometry editor.
                space.tree_type=original_editor["tree_type"];observe("restore.tree_type",space)
                space.path.clear();observe("restore.path_clear",space)
                space.pin=original_editor["pin"];observe("restore.pin",space)
            result["editor_restored"]=editor_state(space)==original_editor
            result["native_context"]["after"]=editor_state(space)
            if not result["editor_restored"]:
                at("editor.restore");raise RuntimeError("Original unused native editor state not restored")
        source_guard();result.update(native_api_supported=True,source_bookend_unchanged=True)
    except BaseException as error:
        result.update(failing_stage=stage,error=repr(error),native_api_supported=False)
    finally:
        result["context_restored"]=context_state(bpy)==original_context
        result["window_screen_area_identity_unchanged"]=(original_windows==window_state(bpy)
            and original_screens=={_p(s) for s in data.screens}
            and original_areas=={_p(a):a.type for s in data.screens for a in s.areas})
        try:
            at("cleanup.preflight");observe("cleanup.before");source_guard()
            mids={_p(m) for m in mats};gids={_p(g) for g in groups}
            if (unknown or len(mids)!=len(mats) or len(gids)!=len(groups) or mids&protected_mats or gids&protected_groups
                    or {_p(m) for m in data.materials}!=protected_mats|mids
                    or {_p(g) for g in data.node_groups}!=protected_groups|gids
                    or any(_p(t) in protected_trees or {_p(n) for n in t.nodes}&protected_nodes
                        for t in [m.node_tree for m in mats if m.node_tree]+groups)):
                raise RuntimeError("Unclassified/protected native ownership; preserve IDs")
            refs={pointer:0 for pointer in gids}
            for tree in [m.node_tree for m in mats if m.node_tree]+groups:
                for node in tree.nodes:
                    if _p(getattr(node,"node_tree",None)) in refs:refs[_p(node.node_tree)]+=1
            if (any(m.users!=0 for m in mats) or any(g.is_embedded_data or g.users!=refs[_p(g)] for g in groups)
                    or not result.get("editor_restored",source is None)
                    or not result["context_restored"] or not result["window_screen_area_identity_unchanged"]):
                raise RuntimeError("Native probe retained external users/context; preserve IDs")
            if protected_ownership()!=initial_ownership:
                raise RuntimeError("Protected Main ID users/extra-user/node owners changed; preserve IDs")
            # Native ED_node_tree_push sets extra-user retention intent. It
            # recreates one user when the last real node ref drops. Clear only
            # this owned group's public retention property after ALL identities,
            # real node-owner counts, protected IDs and editor state passed.
            # Never use user_clear, which would erase true reference counts.
            for group in groups:
                observe("cleanup.extra_user_before")
                expected=refs[_p(group)];group.use_extra_user=False
                observe("cleanup.extra_user_after")
                if group.use_extra_user or group.users!=expected:
                    raise RuntimeError("Public extra-user clear changed true group users; preserve remaining IDs")
            for material in mats:
                name=material.name;data.materials.remove(material,do_unlink=False)
                observe("cleanup.material_removed."+name)
            for group in groups:
                if group.users!=0:raise RuntimeError("Owned group retained users after carrier deletion")
                data.node_groups.remove(group,do_unlink=False)
                observe("cleanup.group_removed")
            if ({_p(m) for m in data.materials}!=protected_mats or {_p(g) for g in data.node_groups}!=protected_groups):
                raise RuntimeError("Unexpected protected Main ID delta after cleanup")
            if ownership_state(data)!=initial_ownership:
                raise RuntimeError("Protected Main ownership lifecycle changed after cleanup")
            result["cleanup"]=dict(removed_materials=len(mids),removed_groups=len(gids),whole_preflight=True,
                                    protected_main_ids_exact=True,protected_main_ownership_exact=True,
                                    owned_public_extra_user_cleared=len(gids))
        except BaseException as error:
            result.update(cleanup_error=repr(error),native_api_supported=False)
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out"):parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:]);sys.path.insert(0,str(HERE))
    import assembly_probe
    sources=assembly_probe.committed_sources(args.source_ref);initial_sources=dict(sources);own={}
    for path in (Path(__file__).resolve(),HERE/"variant_materials.py"):
        relative=path.relative_to(ROOT).as_posix();raw=path.read_bytes()
        canonical=subprocess.check_output(["git","-C",str(ROOT),"show",args.source_ref+":"+relative],creationflags=subprocess.CREATE_NO_WINDOW)
        if raw.replace(b"\r\n",b"\n")!=canonical:raise RuntimeError("Uncommitted native group probe dependency: "+relative)
        own[path]=raw;sources[relative]=dict(sha256=hashlib.sha256(raw).hexdigest(),canonical_sha256=hashlib.sha256(canonical).hexdigest())
    from variant_materials import validate_probe_budget
    budget=validate_probe_budget(assembly_probe.await_budget(args.start_token))
    import bpy
    import variant_materials as graph
    out=args.out.resolve();root=(ROOT/"_work/cataphract-fast-export-20261102").resolve()
    if not out.is_relative_to(root) or out==root:raise ValueError("Owned API probe output required")
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise ValueError("Preserve existing evidence; choose empty output")
    result=run_probe(bpy,graph);result.update(source_ref=args.source_ref,source_files=sources,job_limit_bytes=budget)
    receipt=out/"API_PROBE.json";receipt.write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(dict(probe=str(receipt),native_api_supported=result["native_api_supported"])),flush=True)
    if not result["native_api_supported"]:raise RuntimeError("Public native group API failed; see durable failing stage")
    if assembly_probe.committed_sources(args.source_ref)!=initial_sources or any(p.read_bytes()!=raw for p,raw in own.items()):
        raise RuntimeError("Source binding changed; API receipt remains unqualified")
    (out/"NATIVE_COMPLETE.json").write_text(json.dumps(dict(source_ref=args.source_ref,job_limit_bytes=budget,
        api_probe_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),native_api_supported=True,
        source_inputs_unchanged=True,render_calls=0,pool_integrated=False),indent=2),encoding="utf-8")


if __name__=="__main__":main()
