"""Tiny owned Mesh replacement under one persistent Cycles session; no assets.

All render/reference/variable-film/check/cleanup loops are the existing fixture.
Only owned synthetic Mesh/Material state changes before separate render jobs.
"""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cycles_readback_probe import ReadbackFixture,main as shared_main
from cycles_callback_probe import need,pointer


class ReplacedPoseFixture(ReadbackFixture):
    def build(self):
        super().build()
        self.material_b=self.own("materials",self.material.copy())
        self.material_b.name="CAT_Pose_API_Blue"
        self.material_b.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.04,.2,.8,1)
        self.pose_object=next(ob for ob in self.owned["objects"] if ob.type=="MESH")
        self.result["pose_transitions"]=[]

    def apply(self,state):
        super().apply(state)
        old=self.pose_object.data
        active=self.manager is not None and not self.manager.stats()["closed"]
        if active:
            need(old in self.owned["meshes"] and old.users==1 and not old.use_fake_user and old.library is None,
                 "Replace only the uniquely owned local pose Mesh")
            users=self.bpy.data.user_map(subset={old}).get(old,set())
            need({pointer(x) for x in users}=={pointer(self.pose_object)},"Pose Mesh acquired foreign owners")
            old_index=next(i for i,m in enumerate(self.owned["meshes"]) if pointer(m)==pointer(old))
            mesh=self.own("meshes",old.copy())
            need(mesh.users==0 and pointer(mesh)!=pointer(old),"New unused native Mesh copy required")
            old_pointer=pointer(old);self.pose_object.data=mesh
            need(pointer(self.pose_object.data)==pointer(mesh) and old.users==0
                and not self.bpy.data.user_map(subset={old}).get(old),"Owned pose assignment/release failed")
            self.bpy.data.meshes.remove(old,do_unlink=False);del self.owned["meshes"][old_index]
            self.result["pose_transitions"].append(dict(state=state,old_mesh=old_pointer,new_mesh=pointer(mesh),
                outer_handles_before_render=self.manager.stats()["live_outer_session_handles"],
                old_mesh_removed=True,new_material=pointer(self.material_b if state=="B" else self.material)))
        else:mesh=old
        # A is the original asymmetric quad; B has a visibly different corner.
        coordinates=((-1,-1,0),(1,-1,0),(.65,.7,0),(-1,.4,0)) if state=="A" else (
            (-1,-1,0),(.7,-1,0),(.2,.9,0),(-1,.4,0))
        for vertex,value in zip(mesh.vertices,coordinates):vertex.co=value
        mesh.materials[0]=self.material_b if state=="B" else self.material
        mesh.update()
        need(len(mesh.vertices)==4 and len(mesh.polygons)==1 and len(mesh.uv_layers)==1
            and all(s.link=="DATA" for s in self.pose_object.material_slots),"Synthetic pose layout/bindings changed")

    def run(self):
        super().run()
        rows=self.result["pose_transitions"]
        need(len(rows)==3 and [r["state"] for r in rows]==["A","B","A"],"Three actual owned pose replacements required")
        need(rows[0]["new_material"]==rows[2]["new_material"]!=rows[1]["new_material"],"Material binding A/B/A was not applied")
        need(len(rows[1]["outer_handles_before_render"])==len(rows[2]["outer_handles_before_render"])==1
            and rows[1]["outer_handles_before_render"]==rows[2]["outer_handles_before_render"],"Pose edits did not preserve live outer session")
        self.result["support_scope"]="Owned synthetic Mesh replacement/material binding/visible shape and film A/B/A between separate jobs; not native actor/Blender animation integration"


def main():
    return shared_main(fixture_factory=ReplacedPoseFixture,extra_sources=(Path(__file__).resolve(),))


if __name__=="__main__":main()
