"""Finite persistent-arena/action-backend consumer of the shared pool runner.

All original phases, variants, fields and final-quality gates remain required.
This entry measures one full pose; the separate native API fixture covers
96->97->96. The current full-inventory runner forbids a multi-pose render.
"""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))


def compare(out,np):
    from joined_pool_probe import (REFERENCE,REFERENCE_SHA,REFERENCE_SOURCE,manifest_rows,
        read_packet,compare_pair,need)
    reference,old=manifest_rows(REFERENCE,expected_sha=REFERENCE_SHA)
    need(reference["source_ref"]==REFERENCE_SOURCE,"Pinned original baseline source changed")
    path=out/"MANIFEST.json"
    need(path.stat().st_size<=2*1024**2,"Bounded persistent manifest required")
    manifest=json.loads(path.read_bytes())
    passes=manifest.get("passes",())
    need(manifest.get("complete") is True and manifest.get("full_inventory_measured") is True
        and manifest.get("representation")=="pbr2x" and len(passes) in (1,3),
        "Closed full-inventory PBR2x persistent measurement required")
    expected=(96,97,96) if len(passes)==3 else (96,)
    indexed=[];paths=set()
    for item,phase in zip(passes,expected):
        need(item["phase"]==phase and len(item["packets"])==592,"Exact persistent phase/view coverage required")
        rows={}
        for row in item["packets"]:
            key=(row["case"],row["face"]);packet=(out/row["file"]).resolve()
            need(type(key[0]) is str and type(key[1]) is int and key in old and key not in rows and row["phase"]==phase and packet not in paths
                and packet.is_relative_to(out.resolve()) and packet.suffix==".cly","Duplicate/unsafe persistent packet identity")
            rows[key]=(packet,row);paths.add(packet)
        need(set(rows)==set(old),"Persistent case/facing coverage differs from original")
        indexed.append(rows)
    comparisons=[];repeat=[]
    for index,rows in enumerate(indexed):
        measured=[]
        for key in sorted(rows):
            current=read_packet(*rows[key],np)
            if expected[index]==96:
                measured.append(dict(case=key[0],facing=key[1],**compare_pair(current,read_packet(*old[key],np),np)))
            if index==2:
                repeat.append(dict(case=key[0],facing=key[1],**compare_pair(current,read_packet(*indexed[0][key],np),np)))
        comparisons.append(dict(phase=expected[index],validated=len(rows),reference_comparisons=measured,
            exact_stored_fields=sum(row["stored_fields_exact"] for row in measured)))
    return dict(complete=True,passes=comparisons,repeat96=repeat,
        repeat96_exact_stored_fields=sum(row["stored_fields_exact"] for row in repeat),
        reference_source=REFERENCE_SOURCE,reference_manifest_sha256=REFERENCE_SHA,
        candidate_source=manifest["source_ref"],quality_equivalence_verified=False,promoted=False,
        limits=["Phase97 validates every stored packet but has no fresh full592 original-render reference",
            "Original all592 repeat noise is unavailable; no tolerance inferred",
            "Component body8 diagnostics are not actual three-layer C# final composition",
            "No all-animation bank, install, game launch or45-minute qualification"])


def catalog_type(base,record,path):
    from joined_pool_probe import observe_release
    class Recorded(base):
        def prepare_pose(self):
            try:super().prepare_pose()
            except BaseException as error:
                try:record(path,dict(stage="prepare_failed",report=self.report(),error=repr(error)))
                except BaseException as diagnostic:error.add_note("Persistent observation failed: "+repr(diagnostic))
                raise
            record(path,dict(stage="prepared",receipt=self.build_receipt,report=self.report()))
        def close(self):
            # Observe the ENTIRE final arena close. Per-lease publication here
            # would be able to abort that close before native IDs are released.
            return observe_release(self,super().close,path,writer=record)
    return Recorded


def main():
    from joined_pool_probe import need,publish
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument("--out",type=Path,required=True);parser.add_argument("--full-inventory",action="store_true")
    parser.add_argument("--hybrid1x",action="store_true")
    parser.add_argument("--reuse-cycle",action="store_true")
    args,_=parser.parse_known_args(sys.argv[sys.argv.index("--")+1:])
    need(args.full_inventory and not args.hybrid1x,"Persistent measurement requires full-inventory PBR2x")
    need(not args.reuse_cycle,"Full-inventory renderer is currently single-pose; native API reuse is a separate gate")
    out=args.out.resolve();events=[]
    def record(path,value):
        need(len(events)<16,"Finite persistent catalog observation limit exceeded")
        events.append(value);publish(path,dict(events=events,quality_equivalence_verified=False))
    def factory(cap):
        # Shared runner pins helpers and waits for START before this import or
        # any persistent native ownership allocation.
        from persistent_join import PersistentJoinedRenderCatalog
        return catalog_type(PersistentJoinedRenderCatalog,record,out/"PERSISTENT_CATALOG.json")(cap)
    from action_readback_probe import main as run
    extras=tuple(HERE/name for name in ("persistent_pool_probe.py","persistent_join.py","join_layout.py",
        "joined_pool_probe.py","joined_render_catalog.py","occluder_join.py","join_probe.py",
        "native_group_probe.py","native_packet_read.py"))
    run(catalog_factory=factory,extra_sources=extras)
    import numpy as np
    result=compare(out,np)
    from hybrid_batch_probe import pin_sources
    manifest=json.loads((out/"MANIFEST.json").read_bytes())
    need(pin_sources(manifest["source_ref"],paths=[ROOT/path for path in manifest["source_files"]])==manifest["source_files"],
        "Persistent comparison source bookend changed")
    publish(out/"PERSISTENT_COMPARISON.json",result)


if __name__=="__main__":main()
