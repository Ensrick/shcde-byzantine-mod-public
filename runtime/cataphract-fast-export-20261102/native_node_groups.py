"""Public background-only native shader grouping and owned retention lifecycle.

No assets, rendering, private flags, windows, UI input or generic RNA copying.
Callers own their Material copies and whole cleanup transaction.
"""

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


def project_ownership(data,materials,groups,trees):
    current=ownership_state(data)
    return dict(materials=[row for row in current["materials"] if row["pointer"] in materials],
                groups=[row for row in current["groups"] if row["pointer"] in groups],
                group_node_refs=[row for row in current["group_node_refs"] if row["tree"] in trees])


def make_group(bpy,carrier,*,graph,tracked_groups,proof,on_stage,observe=lambda *args:None):
    """Move copied processing nodes through public native EXEC, restore context.

    The caller must first prove carrier is its independent zero-user Material.
    New Main groups are registered in tracked_groups even on operator failure.
    """
    data=bpy.data;tree=carrier.node_tree
    if carrier.users!=0 or _p(carrier) not in {_p(m) for m in data.materials}:
        raise RuntimeError("Owned zero-user carrier required")
    win,screen,area,region,space=find_context(bpy);original_editor=editor_state(space)
    original_context=context_state(bpy);original_windows=window_state(bpy)
    original_screens={_p(s) for s in data.screens};original_areas={_p(a):a.type for s in data.screens for a in s.areas}
    protected_mats={_p(m) for m in data.materials if m!=carrier}
    prior_groups={_p(g) for g in data.node_groups}
    protected_trees={_p(m.node_tree) for m in data.materials if m!=carrier and m.node_tree}|prior_groups
    protected=project_ownership(data,protected_mats,prior_groups,protected_trees)
    proof["native_context"]=dict(window=_p(win),screen=screen.name,area=_p(area),region=_p(region),before=original_editor)
    copied_state=graph.tree_state(tree)
    moved=[n for n in tree.nodes if n.type not in ("OUTPUT_MATERIAL","OUTPUT_AOV")]
    moved_ids={_p(n) for n in moved};moved_names={n.name for n in moved}
    exports=[(l.to_socket,_p(l.from_node),l.from_socket.identifier) for l in tree.links
             if l.from_node in moved and l.to_node not in moved]
    if not moved or len(exports)!=3:raise RuntimeError("Exactly closure/team/depth exports required")
    for node in tree.nodes:node.select=node in moved
    tree.nodes.active=moved[0];on_stage("context.native_override")
    try:
        with bpy.context.temp_override(window=win,screen=screen,area=area,region=region):
            observe("bind.before",space)
            space.tree_type="ShaderNodeTree";observe("bind.tree_type",space)
            space.pin=True;observe("bind.pin",space)
            space.node_tree=tree;observe("bind.node_tree",space)
            if space.edit_tree!=tree:raise RuntimeError("Native edit_tree did not bind owned carrier")
            on_stage("group_make.poll")
            if not bpy.ops.node.group_make.poll():raise RuntimeError("Public node.group_make poll refused")
            on_stage("group_make.exec");status=bpy.ops.node.group_make();observe("group_make.after",space)
            new_groups=[g for g in data.node_groups if _p(g) not in prior_groups]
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
            output=next(n for n in group.nodes if n.type=="GROUP_OUTPUT" and n.is_active_output)
            for sink,from_node,identifier in exports:
                outer=graph._from(sink)
                if outer is None or getattr(outer.node,"node_tree",None)!=group:raise RuntimeError("Native group lost an original outward edge")
                inner=next(s for s in output.inputs if s.identifier==outer.identifier);endpoint=graph._from(inner)
                if endpoint is None or (_p(endpoint.node),endpoint.identifier)!=(from_node,identifier):
                    raise RuntimeError("Native group changed exported source socket")
            proof.update(native_group_pointer=_p(group),standalone=True,
                native_moved_node_identity_count=len(moved_ids),moved_node_fields_and_internal_links_exact=True,
                branch_aov_writers=0,original_outward_edges_exact=len(exports),internal_link_count=len(expected_links),
                native_group_interface=[dict(name=s.name,kind=s.socket_type,in_out=s.in_out)
                    for s in group.interface.items_tree if s.item_type=="SOCKET"])
            return group
    finally:
        known={_p(g) for g in tracked_groups}
        tracked_groups.extend(g for g in data.node_groups if _p(g) not in prior_groups|known)
        with bpy.context.temp_override(window=win,screen=screen,area=area,region=region):
            observe("restore.before",space)
            space.tree_type=original_editor["tree_type"];observe("restore.tree_type",space)
            space.path.clear();observe("restore.path_clear",space)
            space.pin=original_editor["pin"];observe("restore.pin",space)
        proof["editor_restored"]=editor_state(space)==original_editor;proof["native_context"]["after"]=editor_state(space)
        proof["context_restored"]=context_state(bpy)==original_context
        proof["window_screen_area_identity_unchanged"]=(original_windows==window_state(bpy)
            and original_screens=={_p(s) for s in data.screens}
            and original_areas=={_p(a):a.type for s in data.screens for a in s.areas})
        proof["protected_main_ownership_exact"]=project_ownership(data,protected_mats,prior_groups,protected_trees)==protected
        if not all(proof[k] for k in ("editor_restored","context_restored","window_screen_area_identity_unchanged","protected_main_ownership_exact")):
            on_stage("editor.restore");raise RuntimeError("Original native editor/context/protected ownership not restored")


def clear_owned_group_retention(data,groups,refs,protected_groups,*,observe=lambda *args:None):
    """Caller whole-transaction preflight first; validate ALL groups before writes."""
    ids={_p(g) for g in groups}
    if (len(ids)!=len(groups) or ids!=set(refs) or ids&protected_groups
            or not ids<={_p(g) for g in data.node_groups}
            or any(g.is_embedded_data or g.use_fake_user or g.users!=refs[_p(g)] for g in groups)):
        raise RuntimeError("Owned group true-user/identity preflight refused retention clear")
    for group in groups:
        observe("cleanup.extra_user_before");group.use_extra_user=False;observe("cleanup.extra_user_after")
        if group.use_extra_user or group.users!=refs[_p(group)]:
            raise RuntimeError("Public extra-user clear changed true group users; preserve remaining IDs")
