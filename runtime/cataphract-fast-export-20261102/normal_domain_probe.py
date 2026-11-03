"""Tiny actual mixed-normal-domain join fixture; no actor/assets/render/save.

The public join and original typed corner proof run unchanged on owned copies.
Synthetic source geometry stays untouched. No production fallback is enabled.
"""
import argparse
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CASES=(("point_face","POINT","FACE",False),("point_custom","POINT","CUSTOM",False),
       ("point_control","POINT","POINT",True),("face_control","FACE","FACE",True),
       ("corner_control","CORNER","CUSTOM",True))


def publish(path,value):
    text=json.dumps(value,indent=2,allow_nan=False)
    if len(text.encode())>2**20:raise RuntimeError("Normal fixture receipt exceeds1MiB")
    path.write_text(text,encoding="utf-8")


def run_case(bpy,np,Matrix,join,owner_class,label,left,right,expect_preserved):
    owner=owner_class(bpy);result=dict(label=label,complete=False,expected_preserved=expect_preserved,errors=[])
    try:
        collection=owner.add("collections",bpy.data.collections.new("CAT_Normal_Domain_"+label))
        bpy.context.scene.collection.children.link(collection)
        originals=[]
        for index,kind in enumerate((left,right)):
            mesh=owner.add("meshes",bpy.data.meshes.new("CAT_Normal_Source"))
            if index==0:
                # Two noncoplanar smooth fans meet only at vertex0.
                mesh.from_pydata([(0,0,0),(1,0,0),(0,1,0),(0,0,1),(-1,0,0)],[],[(0,1,2),(0,3,4)])
            else:mesh.from_pydata([(2,0,0),(3,0,0),(2,1,0)],[],[(0,1,2)])
            smooth=np.ones(len(mesh.polygons),np.bool_)
            if kind=="FACE":smooth[:]=False
            elif kind=="CORNER":smooth[0]=False
            mesh.polygons.foreach_set("use_smooth",smooth);mesh.update()
            if kind=="CUSTOM":mesh.normals_split_custom_set([(0,0,1)]*len(mesh.loops))
            ob=owner.add("objects",bpy.data.objects.new("CAT_Normal_Source",mesh));collection.objects.link(ob)
            ob.matrix_world=Matrix.Identity(4);originals.append(ob)
        bpy.context.view_layer.update()
        before=[join.signature(ob) for ob in originals]
        reference=join.CornerRecords([(ob,index) for index,ob in enumerate(originals)],semantic={})
        result["source_features"]=[join.normal_features(ob) for ob in originals]
        expected_domains=["CORNER" if kind=="CUSTOM" else kind for kind in (left,right)]
        if [row["domain"] for row in result["source_features"]]!=expected_domains:
            raise RuntimeError("Synthetic source did not enter its declared native normal domains")
        copies=[]
        for index,original in enumerate(originals):
            ob=owner.add("objects",original.copy());ob.data=owner.add("meshes",original.data.copy());collection.objects.link(ob)
            if join.signature(ob)!=before[index]:raise RuntimeError("Complete owned copy changed source")
            mesh=ob.data
            mesh.attributes.new(name=join.TAGS[0],type="INT",domain="FACE").data.foreach_set("value",np.full(len(mesh.polygons),index,np.int32))
            mesh.attributes.new(name=join.TAGS[1],type="INT",domain="CORNER").data.foreach_set("value",np.arange(len(mesh.loops),dtype=np.int32))
            copies.append(ob)
        adapter=join.OccluderJoin.__new__(join.OccluderJoin)
        adapter.bpy,adapter.owner,adapter.frame,adapter.diagnostic=bpy,owner,0,None
        active=adapter._join_common(copies,dict(group=label))
        result["joined_features"]=join.normal_features(active)
        candidate=join.CornerRecords([(active,None)],semantic={})
        try:
            result["proof"]=join.compare_records(reference,candidate)
            preserved=True
        except join.GeometryMismatch as error:
            result["proof"]=error.diagnostic;preserved=False
        result["source_signatures_unchanged"]=[join.signature(ob) for ob in originals]==before
        result["complete"]=(preserved==expect_preserved and result["source_signatures_unchanged"]
            and (preserved or result["proof"]["maximum_abs_error"]["position"]==0))
        if not result["complete"]:result["errors"].append("Unexpected normal-domain causal/control result")
    except BaseException as error:result["errors"].append(repr(error))
    finally:
        try:result["cleanup"]=owner.close()
        except BaseException as error:result["errors"].append("cleanup: "+repr(error))
        if result["errors"] or result.get("cleanup",{}).get("complete")is not True:result["complete"]=False
    return result


def main():
    parser=argparse.ArgumentParser()
    for name in ("start-token","out","scratch"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--source-ref",required=True);args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0,str(HERE))
    from hybrid_batch_probe import pin_sources
    from material_probe import await_start
    out,scratch=args.out.resolve(),args.scratch.resolve();work=(ROOT/"_work").resolve()
    if (not out.is_relative_to(work) or not scratch.is_relative_to(work) or out==work or scratch==work
            or out.is_relative_to(scratch) or scratch.is_relative_to(out) or out.exists()):raise ValueError("Fresh separate owned work paths required")
    paths=[Path(__file__),HERE/"occluder_join.py",HERE/"join_probe.py",HERE/"material_probe.py",HERE/"hybrid_batch_probe.py",
        HERE.parent/"cataphract-export-speed-20261029/system_probe.py"]
    pins=pin_sources(args.source_ref,paths=paths);await_start(args.start_token)
    budget=json.loads(args.start_token.read_text())["jobCommitLimitBytes"]
    if type(budget)is not int or not 0<budget<=2*2**30:raise RuntimeError("Normal fixture requires at most2GiB hard Job")
    out.mkdir(parents=True);started=time.monotonic()
    result=dict(complete=False,source_ref=args.source_ref,source_files=pins,hard_job_limit_bytes=budget,rows=[])
    try:
        import bpy,numpy as np
        from mathutils import Matrix
        import occluder_join as join
        from join_probe import OwnedIDs
        if tuple(bpy.app.version)!=(4,4,0):raise RuntimeError("Exact Blender4.4.0 fixture required")
        for label,left,right,expected in CASES:
            row=run_case(bpy,np,Matrix,join,OwnedIDs,label,left,right,expected)
            result["rows"].append(row);publish(out/"COMPARISON.json",result)
            if not row["complete"]:raise RuntimeError("Normal-domain fixture failed at "+label)
        if pin_sources(args.source_ref,paths=paths)!=pins:raise RuntimeError("Committed fixture/helper sources changed")
        result["complete"]=True
    except BaseException as error:result.update(complete=False,error=repr(error))
    finally:
        result.update(seconds=time.monotonic()-started,no_actor_assets_or_render=True,production_fallback_enabled=False,
            source_saved=False,quality_equivalence_verified=False)
        publish(out/"COMPARISON.json",result)
    if not result["complete"]:raise RuntimeError("Normal-domain fixture incomplete")


if __name__=="__main__":main()
