"""Public operator/context boundaries simulated explicitly; no native claim."""
import ast
import importlib.util
import io
import subprocess
from contextlib import contextmanager,redirect_stdout
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
subject=load("native_group_probe_subject",HERE/"native_group_probe.py")
fake=load("native_group_copy_fakes",HERE/"test_variant_materials.py")
fake.TYPES["ShaderNodeValue"]="VALUE"
graph=fake.subject
def extra_user_get(self):return getattr(self,"_extra_user",False)
def extra_user_set(self,value):
    if value:
        self._extra_user=True
        if self.users<=int(self.use_fake_user):self.users=int(self.use_fake_user)+1;self._extra_set=True
    else:
        if getattr(self,"_extra_set",False):self.users-=1
        self._extra_user=self._extra_set=False
fake.ID.use_extra_user=property(extra_user_get,extra_user_set)
old_node_tree_set=fake.Node.node_tree.fset
def node_tree_set(self,value):
    old=self._node_tree;was_set=bool(getattr(value,"_extra_set",False)) if value else False
    old_node_tree_set(self,value)
    if value and was_set:value.users-=1;value._extra_set=False
    if old and old.use_extra_user and old.users==int(old.use_fake_user):old.use_extra_user=True
fake.Node.node_tree=property(fake.Node.node_tree.fget,node_tree_set)
old_tree_init=fake.Tree.__init__
def tree_init(self,*args):old_tree_init(self,*args);self.name="FakeTree"+str(id(self))
fake.Tree.__init__=tree_init
original_new=fake.Nodes.new
def node_new(self,kind):
    node=original_new(self,kind)
    if node.type=="VALUE":node.outputs.append(fake.Socket(node,"Value",0.))
    return node
fake.Nodes.new=node_new


class Ref(fake.ID):
    def __init__(self,**kwargs):super().__init__();self.__dict__.update(kwargs)


class Space:
    tree_type="ShaderNodeTree";pin=False;id=None;id_from=None
    def __init__(self):self._tree=None;self.edit_tree=None;self.path=PathState(self);self.native=None
    @property
    def node_tree(self):return self._tree
    @node_tree.setter
    def node_tree(self,value):
        self._tree=self.edit_tree=value;self.path[:]=[NS(node_tree=value)] if value else []
        if value is not None and self.native and self.native.native_lifecycle:value.use_extra_user=True


class PathState(list):
    def __init__(self,space):super().__init__();self.space=space
    def clear(self):
        super().clear();self.space._tree=self.space.edit_tree=None
        native=self.space.native
        # Exact ED_node_tree_start(NULL) followed by tree_update/snode_set_context:
        # an empty root repopulates from context even while pinned.
        if native and native.repopulate and self.space.tree_type=="ShaderNodeTree":
            self.space.node_tree=native.context_material.node_tree


class Native:
    def __init__(self,*,native_lifecycle=False,geometry=False,repopulate=False):
        self.native_lifecycle,self.repopulate=native_lifecycle,repopulate
        self.data=fake.Data();space=Space();region=Ref(type="WINDOW")
        space.native=self
        if geometry:space.tree_type="GeometryNodeTree"
        if repopulate:
            self.context_material=self.data.materials.new("ProtectedContextMaterial");self.context_material.use_nodes=True
        area=Ref(type="NODE_EDITOR",spaces=NS(active=space),regions=[region])
        layout=Ref(name="Layout",areas=[Ref(type="VIEW_3D")]);shading=Ref(name="Shading",areas=[area])
        win=Ref(screen=layout,workspace=Ref());self.data.screens=[layout,shading]
        self.context=NS(window=win,screen=layout,area=None,region=None,window_manager=NS(windows=[win]))
        self.context.temp_override=self.override;self.app=NS(background=True)
        self.operator=Operator(self,space);self.ops=NS(node=NS(group_make=self.operator))
    @contextmanager
    def override(self,**kwargs):
        before={key:getattr(self.context,key) for key in kwargs}
        try:
            for key,value in kwargs.items():setattr(self.context,key,value)
            yield
        finally:
            for key,value in before.items():setattr(self.context,key,value)


class Operator:
    def __init__(self,bpy,space):self.bpy,self.space=bpy,space;self.allowed=True;self.fail=None;self.calls=0
    def poll(self):return self.allowed and self.space.edit_tree is not None
    def __call__(self):
        self.calls+=1;tree=self.space.edit_tree;data=self.bpy.data
        group=fake.Tree(data,False);data.node_groups.append(group)
        moved=[n for n in tree.nodes if n.select]
        for node in moved:list.remove(tree.nodes,node);group.nodes.append(node);node.tree=group
        for link in list(tree.links):
            if link.from_node in moved and link.to_node in moved:
                list.remove(tree.links,link);group.links.append(link)
        # Boundary fake models native move identity/fields, Main registration and
        # external reconnection. It cannot qualify actual operator poll/context.
        output_links=[l for l in tree.links if l.from_node in moved]
        for i,link in enumerate(output_links):
            socket=group.interface.new_socket(name="Out"+str(i),in_out="OUTPUT",
                socket_type="NodeSocketShader" if link.to_node.type=="OUTPUT_MATERIAL" else "NodeSocketFloat")
            socket.item_type="SOCKET";socket.in_out="OUTPUT"
        output=group.nodes.new("NodeGroupOutput")
        node=tree.nodes.new("ShaderNodeGroup");node.node_tree=group
        for i,link in enumerate(output_links):
            destination=link.to_socket;original=link.from_socket
            tree.links.remove(link);tree.links.new(node.outputs[i],destination);group.links.new(original,output.inputs[i])
        self.space.edit_tree=group;self.space.path.append(NS(node_tree=group))
        if self.bpy.native_lifecycle:group.use_extra_user=True
        if self.fail:self.fail(self.bpy,tree,group)
        return {"FINISHED"}


class Tests(unittest.TestCase):
    def run_quiet(self,bpy):
        with redirect_stdout(io.StringIO()):return subject.run_probe(bpy,graph)

    def frozen_probe(self,ref):
        relative="runtime/cataphract-fast-export-20261102/native_group_probe.py"
        raw=subprocess.check_output(["git","-C",str(HERE.parents[1]),"show",ref+":"+relative])
        namespace={"__file__":str(HERE/"native_group_probe.py"),"__name__":"frozen_native_group_control"}
        exec(compile(raw,"frozen_native_group_probe.py","exec"),namespace)
        return namespace["run_probe"]

    def test_native_operator_boundary_and_full_owned_cleanup(self):
        bpy=Native();before=subject.context_state(bpy);result=self.run_quiet(bpy)
        self.assertTrue(result["native_api_supported"],result)
        self.assertEqual(result["native_context"]["screen"],"Shading")
        self.assertTrue(result["editor_restored"] and result["context_restored"])
        self.assertTrue(result["standalone"] and result["assignable"])
        self.assertEqual(result["native_moved_node_identity_count"],4)
        self.assertEqual(result["original_outward_edges_exact"],3);self.assertEqual(result["internal_link_count"],1)
        self.assertTrue(result["moved_node_fields_and_internal_links_exact"])
        self.assertEqual(result["cleanup"],dict(removed_materials=3,removed_groups=1,whole_preflight=True,
            protected_main_ids_exact=True,protected_main_ownership_exact=True,owned_public_extra_user_cleared=1))
        self.assertEqual(subject.context_state(bpy),before);self.assertEqual(bpy.data.materials,[]);self.assertEqual(bpy.data.node_groups,[])
        self.assertLessEqual(len(result["lifecycle_actions"]),24)
        actions={row["action"]:row for row in result["lifecycle_actions"]}
        self.assertEqual(actions["restore.path_clear"]["editor"]["path"],[])

    def test_frozen_embedded_copy_control_causal_RED(self):
        data=fake.Data();data.embedded_copy=True;data.unregistered_copy=True;values=fake.sources(data)
        raw=subprocess.check_output(['git','-C',str(HERE.parents[1]),'show',
            'bcabf16d0bc6a7f015d299b327d8d1541951a7ab:runtime/cataphract-fast-export-20261102/variant_materials.py'])
        namespace={'__file__':str(HERE/'variant_materials.py'),'__name__':'frozen_bcab_copy_control'}
        exec(compile(raw,'frozen_bcab_copy_control.py','exec'),namespace)
        owner=namespace['VariantMaterials'](data,[(values[0],),(values[1],)])
        with self.assertRaisesRegex(RuntimeError,"not standalone in BlendData"):owner.build()
        self.assertEqual(owner.stage,"branch_0.native_tree_copy")
        # Only the public operator path above is candidate GREEN; this simulated
        # old-copy RED supplements the actual preserved native bcab failure.

    def test_background_window_and_existing_unused_editor_required_before_alloc(self):
        for change,message in ((lambda b:setattr(b.app,"background",False),"Background"),
            (lambda b:b.context.window_manager.windows.clear(),"wmWindow"),
            (lambda b:setattr(b.data.screens[1].areas[0],"type","VIEW_3D"),"NodeEditor"),
            (lambda b:setattr(b.data.screens[1].areas[0].spaces.active,"id",Ref()),"NodeEditor")):
            bpy=Native();change(bpy);result=self.run_quiet(bpy)
            self.assertFalse(result["native_api_supported"]);self.assertIn(message,result["error"])
            self.assertEqual(bpy.data.deletions,[]);self.assertEqual(bpy.operator.calls,0)

    def test_poll_refusal_restores_and_cleans_owned_materials(self):
        bpy=Native();bpy.operator.allowed=False;result=self.run_quiet(bpy)
        self.assertEqual(result["failing_stage"],"group_make.poll")
        self.assertTrue(result["editor_restored"]);self.assertEqual(result["cleanup"]["removed_materials"],2)
        self.assertEqual(bpy.operator.calls,0)

    def test_operator_throw_after_group_allocation_still_classifies_and_cleans(self):
        bpy=Native()
        def fail(*args):raise RuntimeError("operator partial allocation")
        bpy.operator.fail=fail;result=self.run_quiet(bpy)
        self.assertEqual(result["failing_stage"],"group_make.exec");self.assertIn("partial allocation",result["error"])
        self.assertTrue(result["editor_restored"]);self.assertEqual(result["cleanup"]["removed_groups"],1)

    def test_external_users_refuse_before_any_delete(self):
        bpy=Native();bpy.operator.fail=lambda b,t,g:setattr(g,"users",g.users+1)
        result=self.run_quiet(bpy)
        self.assertFalse(result["native_api_supported"]);self.assertIn("external users",result["cleanup_error"])
        self.assertEqual(bpy.data.deletions,[])

    def test_source_mutation_refuses_before_any_delete(self):
        bpy=Native()
        def change(b,t,g):
            n=next(n for n in b.data.materials[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            n.inputs["Alpha"].default_value=.5
        bpy.operator.fail=change;result=self.run_quiet(bpy)
        self.assertFalse(result["native_api_supported"]);self.assertIn("bookend",result["cleanup_error"])
        self.assertEqual(bpy.data.deletions,[])

    def test_unknown_material_and_context_delta_preserved(self):
        bpy=Native();bpy.operator.fail=lambda b,t,g:b.data.materials.new("foreign")
        result=self.run_quiet(bpy)
        self.assertIn("Unclassified",result["cleanup_error"]);self.assertEqual(bpy.data.deletions,[])
        bpy=Native();bpy.operator.fail=lambda b,t,g:setattr(b.data.screens[0].areas[0],"type","TEXT_EDITOR")
        result=self.run_quiet(bpy);self.assertFalse(result["window_screen_area_identity_unchanged"])
        self.assertEqual(bpy.data.deletions,[])

    def test_copy_alias_refuses_before_original_node_mutation(self):
        bpy=Native();bpy.data.alias_material_tree=True;result=self.run_quiet(bpy)
        self.assertEqual(result["failing_stage"],"carrier.native_material_copy")
        self.assertIn("aliased",result["error"]);self.assertEqual(bpy.operator.calls,0);self.assertEqual(bpy.data.deletions,[])

    def test_native_field_or_internal_link_change_fails_before_assignment(self):
        for change in (lambda b,t,g:setattr(g.nodes[0].inputs["Alpha"],"default_value",.5),):
            bpy=Native();bpy.operator.fail=change;result=self.run_quiet(bpy)
            self.assertEqual(result["failing_stage"],"group_make.exec")
            self.assertIn("changed moved node",result["error"]);self.assertEqual(result["cleanup"]["removed_materials"],2)

    def test_lost_original_outward_edge_fails_before_assignment(self):
        bpy=Native()
        def break_edge(b,tree,group):
            tree.links.remove(next(link for link in tree.links if link.to_node.type=="OUTPUT_MATERIAL"))
        bpy.operator.fail=break_edge;result=self.run_quiet(bpy)
        self.assertFalse(result["native_api_supported"]);self.assertIn("outward edge",result["error"])
        self.assertEqual(result["cleanup"]["removed_materials"],2)

    def test_native_window_workspace_delta_refuses_all_cleanup(self):
        bpy=Native();bpy.operator.fail=lambda b,t,g:setattr(b.context.window,"workspace",Ref())
        result=self.run_quiet(bpy)
        self.assertFalse(result["window_screen_area_identity_unchanged"]);self.assertEqual(bpy.data.deletions,[])

    def test_exact_native_geometry_same_fixture_frozen2f3c_RED_candidate_GREEN(self):
        old=Native(native_lifecycle=True,geometry=True,repopulate=True)
        with redirect_stdout(io.StringIO()):red=self.frozen_probe("2f3c4bcd534eedf53f59f6722dffe9c892858d4b")(old,graph)
        self.assertTrue(red["standalone"] and red["assignable"])
        self.assertEqual(red["failing_stage"],"editor.restore");self.assertFalse(red["editor_restored"])
        self.assertEqual(old.data.deletions,[])
        actions={row["action"]:row for row in red["lifecycle_actions"]}
        state=actions["restore.path_clear"]["editor"]
        self.assertEqual(state["tree"],old.context_material.node_tree.as_pointer())
        self.assertEqual(state["tree_type"],"ShaderNodeTree")
        self.assertEqual(actions["restore.tree_type"]["editor"]["tree"],state["tree"])
        self.assertTrue(actions["group_make.after"]["ownership"]["groups"][0]["extra_user"])
        self.assertIn("external users/context",red["cleanup_error"])
        bpy=Native(native_lifecycle=True,geometry=True,repopulate=True)
        protected=subject.ownership_state(bpy.data);result=self.run_quiet(bpy)
        self.assertTrue(result["native_api_supported"],result)
        self.assertTrue(result["editor_restored"] and result["context_restored"])
        self.assertEqual(subject.ownership_state(bpy.data),protected)
        names=[row["action"] for row in result["lifecycle_actions"]]
        self.assertLess(names.index("restore.tree_type"),names.index("restore.path_clear"))
        self.assertFalse(bpy.context_material.node_tree.use_extra_user)

    def test_preserved_be31_same_fixture_RED_partial_cleanup_then_candidate_refuses(self):
        old=Native(native_lifecycle=True,geometry=True,repopulate=True)
        with redirect_stdout(io.StringIO()):red=self.frozen_probe("be31ae05f6c465ebb6fb28c8cea0cfa3e4997323")(old,graph)
        self.assertFalse(red["editor_restored"]);self.assertIn("retained users",red["cleanup_error"])
        self.assertEqual([kind for kind,pointer in old.data.deletions],["material"]*3)
        candidate=Native(native_lifecycle=True,geometry=True,repopulate=True);observed=self.run_quiet(candidate)
        self.assertTrue(observed["editor_restored"]);self.assertTrue(observed["cleanup"]["protected_main_ownership_exact"])

    def test_exact_native_extra_user_same_fixture_frozen2f3c_RED_candidate_GREEN(self):
        old=Native(native_lifecycle=True)
        with redirect_stdout(io.StringIO()):red=self.frozen_probe("2f3c4bcd534eedf53f59f6722dffe9c892858d4b")(old,graph)
        self.assertTrue(red["editor_restored"])
        self.assertFalse(red["native_api_supported"]);self.assertIn("retained users",red["cleanup_error"])
        final=red["lifecycle_actions"][-1]["ownership"]
        self.assertEqual(final["materials"],[]);self.assertEqual(final["group_node_refs"],[])
        self.assertEqual(final["groups"][0]["users"],1);self.assertTrue(final["groups"][0]["extra_user"])
        bpy=Native(native_lifecycle=True);result=self.run_quiet(bpy)
        self.assertTrue(result["native_api_supported"],result)
        actions={row["action"]:row for row in result["lifecycle_actions"]}
        before=actions["cleanup.extra_user_before"]["ownership"]["groups"][0]
        after=actions["cleanup.extra_user_after"]["ownership"]["groups"][0]
        self.assertTrue(before["extra_user"]);self.assertFalse(after["extra_user"])
        self.assertEqual(before["users"],2);self.assertEqual(after["users"],2)
        self.assertEqual(bpy.data.node_groups,[])

    def test_external_user_or_protected_main_delta_refuses_even_extra_user_clear(self):
        for change in (lambda b,t,g:setattr(g,"users",g.users+1),
                       lambda b,t,g:setattr(b.context_material.node_tree,"use_extra_user",True)):
            bpy=Native(native_lifecycle=True,geometry=True,repopulate=True);bpy.operator.fail=change
            result=self.run_quiet(bpy)
            self.assertFalse(result["native_api_supported"]);self.assertEqual(bpy.data.deletions,[])
            self.assertNotIn("cleanup.extra_user_after",[row["action"] for row in result["lifecycle_actions"]])
            self.assertTrue(bpy.data.node_groups[0].use_extra_user)

    def test_main_gates_before_bpy_and_no_UI_or_render_calls(self):
        tree=ast.parse(Path(subject.__file__).read_text());main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="main")
        text=ast.get_source_segment(Path(subject.__file__).read_text(),main)
        self.assertLess(text.index("committed_sources"),text.index("await_budget"));self.assertLess(text.index("await_budget"),text.index("import bpy"))
        self.assertLess(text.index("API_PROBE.json"),text.index('if not result["native_api_supported"]'))
        helper=ast.parse((HERE/'native_node_groups.py').read_text())
        calls=[ast.unparse(n.func) for n in ast.walk(helper) if isinstance(n,ast.Call)]
        self.assertCountEqual([c for c in calls if c.startswith("bpy.ops.")],["bpy.ops.node.group_make.poll","bpy.ops.node.group_make"])
        self.assertFalse(any(isinstance(n,ast.Import) and any(a.name=="bpy" for a in n.names) for n in tree.body))
        self.assertEqual([n for n in ast.walk(tree) if isinstance(n,ast.Attribute) and n.attr in ("pixels","save_as_mainfile","window_new","draw_handler_add")],[])


if __name__=="__main__":unittest.main()
