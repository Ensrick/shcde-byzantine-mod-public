"""Actual cleanup methods with controlled Main/user edges, never native proof.

ClientMain is the existing owner-test boundary. Object and Mesh deletion updates
realistic data/material user counts; no production ownership guard is replaced.
"""
import ast
from pathlib import Path
import subprocess
from types import MethodType,SimpleNamespace as NS
import unittest
from unittest.mock import patch

from test_join_probe import ClientMain,allocated
from joined_render_catalog import JoinedRenderCatalog
from render_catalog import SourceRenderCatalog
from persistent_join import PersistentJoinedRenderCatalog

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def actual_method(source,classname,name,globals_):
    tree=ast.parse(source)
    cls=next(node for node in tree.body if isinstance(node,ast.ClassDef) and node.name==classname)
    method=next(node for node in cls.body if isinstance(node,ast.FunctionDef) and node.name==name)
    namespace=dict(globals_)
    exec(compile(ast.Module(body=[method],type_ignores=[]),"<actual "+classname+"."+name+">","exec"),namespace)
    return namespace[name]


def fixture(*,fake_user=True,alias=False,foreign=False,failure=None):
    main=ClientMain();bpy=main.bpy;events=[]
    original=main.new("materials",name="original DATA",use_fake_user=fake_user,users=int(fake_user))
    effective=main.new("materials",name="distinct effective case")
    source_mesh=main.new("meshes",materials=[original]);original.users+=1
    source=main.new("objects",data=source_mesh)
    case=dict(role="core",objects={"source"},groups={"source":"core"},slots={"source":[effective]})
    cap=NS(phase=None,clones={},sources={"source":source},base_cases={"core":case},cases={"core":case},
        render_keys=("core",),tile_mats={},tile_geometry={},_slots=[],_parking=None,
        _owned={kind:{} for kind in ("objects","meshes","lights","collections")})
    release=actual_method((HERE/"hybrid_batch.py").read_text(),"_Pool","_release_snapshots",{"bpy":bpy})
    cap._release_snapshots=MethodType(release,cap)
    catalog=PersistentJoinedRenderCatalog(cap,bpy=bpy);cap.render_catalog=catalog
    # A real production owner registry owns these generated IDs. Failed snapshot
    # cleanup must leave this arena intact, not merely leave an empty fake owner.
    arena_items=allocated(bpy,catalog.arena.ids)
    baseline_original_users=original.users
    if alias:
        # Corrupt the snapshot dictionary with the original source Object while
        # users remains1: only protected source identity can reject this case.
        snapshot_mesh=source_mesh;clone=source
    else:
        snapshot_mesh=main.new("meshes",materials=[original]);original.users+=1
        clone=main.new("objects",data=snapshot_mesh)
    cap.clones={"source":clone};cap.phase=96
    if foreign:main.new("objects",data=snapshot_mesh)
    batches=[]
    def batch_remove(*,ids):
        kind=ids[0].kind if ids else "empty";batches.append((kind,len(ids)))
        if kind==failure:raise RuntimeError("controlled snapshot "+kind+" deletion failure")
        for item in ids:getattr(bpy.data,item.kind).remove(item,do_unlink=True)
    bpy.data.batch_remove=batch_remove
    real_close=catalog.arena.close
    def arena_close(clients):events.append("arena.close");return real_close(clients)
    catalog.arena.close=arena_close
    return NS(main=main,bpy=bpy,cap=cap,catalog=catalog,original=original,effective=effective,source=source,
        source_mesh=source_mesh,clone=clone,snapshot_mesh=snapshot_mesh,baseline_users=baseline_original_users,
        arena_items=arena_items,batches=batches,events=events)


class Tests(unittest.TestCase):
    def test_old_dcbb_close_reproduces_original_DATA_material_usercount_failure(self):
        source=subprocess.check_output(["git","-C",str(ROOT),"show",
            "dcbb29:runtime/cataphract-fast-export-20261102/persistent_join.py"],text=True)
        old=actual_method(source,"PersistentJoinedRenderCatalog","close",{})
        current=fixture(fake_user=True)
        self.assertEqual(current.original.users,current.baseline_users+1)
        with self.assertRaisesRegex(RuntimeError,"^Join cleanup changed protected ID identities/users$") as caught:
            old(current.catalog)
        changes=caught.exception.diagnostic["kinds"]["materials"]
        self.assertEqual(changes["counts"]["users_changed"],1)
        row=changes["records"][0]
        self.assertEqual((row["pointer"],row["expected_users"],row["current_users"]),
            (current.original.as_pointer(),current.baseline_users,current.baseline_users+1))
        self.assertTrue(row["original"]["use_fake_user"])
        self.assertEqual(current.batches,[])
        self.assertFalse(current.catalog.closed)

    def test_current_close_releases_exact_last_snapshot_before_owner_proof(self):
        for fake_user in (True,False):
            with self.subTest(fake_user=fake_user):
                current=fixture(fake_user=fake_user)
                original_pointer=current.original.as_pointer();effective_pointer=current.effective.as_pointer()
                source_pointer=current.source.as_pointer();source_mesh_pointer=current.source_mesh.as_pointer()
                result=current.catalog.close()
                self.assertTrue(result["complete"])
                self.assertEqual(current.batches,[("objects",1),("meshes",1)])
                self.assertEqual(current.events,["arena.close"])
                self.assertEqual(current.cap.clones,{})
                self.assertEqual(current.original.users,current.baseline_users)
                self.assertEqual(current.original.use_fake_user,fake_user)
                self.assertFalse(current.effective.use_fake_user)
                self.assertEqual(current.effective.users,0)
                self.assertEqual({m.as_pointer() for m in current.bpy.data.materials},{original_pointer,effective_pointer})
                self.assertEqual([obj.as_pointer() for obj in current.bpy.data.objects],[source_pointer])
                self.assertEqual([mesh.as_pointer() for mesh in current.bpy.data.meshes],[source_mesh_pointer])
                self.assertTrue(current.catalog.arena.closed)
                self.assertEqual(current.catalog.arena.owned_count(),0)

    def test_foreign_snapshot_mesh_or_source_DATA_alias_refuses_before_any_delete(self):
        for options in (dict(foreign=True),dict(alias=True)):
            with self.subTest(options=options):
                current=fixture(**options);owned={kind:set(rows) for kind,rows in current.catalog.arena.ids.owned.items()}
                if options.get("alias"):self.assertEqual(current.snapshot_mesh.users,1)
                with self.assertRaisesRegex(RuntimeError,"snapshot meshes must be uniquely owned"):
                    current.catalog.close()
                self.assertEqual(current.main.deleted,[])
                self.assertEqual(current.batches,[])
                self.assertEqual(current.events,[])
                self.assertEqual(current.catalog.arena.ids.owned,owned)
                self.assertFalse(current.catalog.closed);self.assertFalse(current.catalog.arena.closed)

    def test_snapshot_deletion_failure_preserves_arena_ownership_and_refuses_completion(self):
        for failure in ("objects","meshes"):
            with self.subTest(failure=failure):
                current=fixture(failure=failure);owned={kind:set(rows) for kind,rows in current.catalog.arena.ids.owned.items()}
                with self.assertRaisesRegex(RuntimeError,"controlled snapshot "+failure+" deletion failure"):
                    current.catalog.close()
                self.assertEqual(current.events,[])
                self.assertEqual(current.catalog.arena.ids.owned,owned)
                for kind,rows in owned.items():
                    self.assertTrue(rows<={item.as_pointer() for item in getattr(current.bpy.data,kind)})
                self.assertFalse(current.catalog.closed);self.assertFalse(current.catalog.arena.closed)
                self.assertTrue(current.cap.clones)

    def test_source_and_nonpersistent_joined_catalog_close_do_not_release_caller_snapshots(self):
        for factory in (SourceRenderCatalog,JoinedRenderCatalog):
            with self.subTest(factory=factory.__name__):
                cap=NS(tile_mats={})
                cap._release_snapshots=lambda:(_ for _ in ()).throw(AssertionError("Default catalog deleted snapshots"))
                catalog=factory(cap)
                self.assertTrue(catalog.close()["complete"])

    def test_persistent_close_requires_actual_pool_parking_before_snapshot_deletion(self):
        current=fixture();current.cap.tile_geometry={"still_borrowed":object()}
        with self.assertRaisesRegex(RuntimeError,"cached pool geometry"):
            current.catalog.close()
        self.assertEqual(current.main.deleted,[]);self.assertEqual(current.batches,[]);self.assertEqual(current.events,[])
        self.assertFalse(current.catalog.arena.closed)


if __name__=="__main__":unittest.main()
