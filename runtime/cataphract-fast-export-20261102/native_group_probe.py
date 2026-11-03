"""Asset-free, background-only public node.group_make API qualification.

No native window creation, input, draws, render, library file or private flags.
The failed embedded NodeTree.copy control is preserved at immutable bcab baseline.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))


from native_node_groups import (_p,context_state,editor_state,window_state,ownership_state,
    find_context,make_group,clear_owned_group_retention)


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
        proof={}
        group=make_group(bpy,carrier,graph=graph,tracked_groups=groups,proof=proof,
                         on_stage=at,observe=observe)
        result.update(proof)
        at("group.assignable")
        assignment=data.materials.new("CAT_Group_API_Assignment");mats.append(assignment);assignment.use_nodes=True
        node=assignment.node_tree.nodes.new("ShaderNodeGroup");node.node_tree=group
        if node.node_tree!=group:raise RuntimeError("Native standalone group assignment failed")
        observe("assignment.after")
        result.update(native_material_copy_equal=True,assignable=True)
        source_guard();result.update(native_api_supported=True,source_bookend_unchanged=True)
    except BaseException as error:
        if "proof" in locals():result.update(proof)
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
            clear_owned_group_retention(data,groups,refs,protected_groups,observe=observe)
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
    for path in (Path(__file__).resolve(),HERE/"variant_materials.py",HERE/"native_node_groups.py"):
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
