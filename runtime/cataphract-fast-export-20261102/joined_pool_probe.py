"""Finite full592 joined-pool consumer of the existing shared native runner.

No production bank or source asset changes. Compare every output packet against
the pinned closed original-source pose. Differences are measured, never silently
qualified against a guessed noise tolerance. This baseline has no all592 repeat.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
REFERENCE=ROOT/"_work/cataphract-fast-export-20261102/full_cached_bookend_20261103T112801Z/numeric/MANIFEST.json"
REFERENCE_SHA="4b028da94a8bad9846abfe50c1dc5629ace6db12cfba8c209c7f49f5a005c5fb"
REFERENCE_SOURCE="454b077a571e915fb1e4200425713848c84a22d3"


def need(value,message):
    if not value:raise RuntimeError(message)


def publish(path,value):
    raw=json.dumps(value,indent=2,allow_nan=False)+"\n"
    need(len(raw.encode())<=4*2**20,"Joined comparison receipt exceeds4MiB")
    pending=path.with_suffix(".pending");pending.write_text(raw,encoding="utf-8");pending.replace(path)


def manifest_rows(path,*,expected_sha=None):
    need(path.stat().st_size<=1024*1024,"Bounded manifest required")
    raw=path.read_bytes();need(len(raw)<=1024*1024,"Bounded manifest required")
    if expected_sha is not None:need(hashlib.sha256(raw).hexdigest()==expected_sha,"Pinned reference manifest changed")
    manifest=json.loads(raw)
    need(manifest.get("complete") is True and manifest.get("representation")=="pbr2x"
        and manifest.get("full_inventory_measured") is True and len(manifest.get("passes",()))==1,
        "Closed original one-pose full-inventory PBR2x manifest required")
    need(manifest["passes"][0]["phase"]==96,"Exact phase96 required")
    rows=manifest["passes"][0]["packets"]
    need(len(rows)==592,"Every74-by8 packet is required")
    indexed={};files=set()
    for row in rows:
        key=(row["case"],row["face"])
        need(key not in indexed and type(key[0]) is str and type(key[1]) is int and 0<=key[1]<8
            and row.get("phase")==96,"Unique phase96 native case/facing required")
        packet=(path.parent/row["file"]).resolve()
        need(packet.is_relative_to(path.parent.resolve()) and packet.suffix==".cly",
            "Packet path escapes the owned manifest directory")
        need(packet not in files,"Manifest reused a packet path for different identities")
        files.add(packet)
        indexed[key]=(packet,row)
    cases={key[0] for key in indexed}
    need(len(cases)==74 and set(indexed)=={(case,face) for case in cases for face in range(8)},
        "Manifest omitted a case/facing combination")
    return manifest,indexed


def read_packet(path,row,np):
    from native_packet_read import decode
    need(path.is_file() and path.stat().st_size==row["bytes"] and row["bytes"]<=64*2**20,"Packet file extent changed")
    packet=path.read_bytes();need(hashlib.sha256(packet).hexdigest()==row["sha256"],"Packet SHA changed")
    header,raw=decode(packet)
    _,width,height,left,top,_,_=struct.unpack("<4s6H",header)
    need(left+width<=768 and top+height<=768,"Packet exceeds frozen lance_walk2x canvas")
    pixels=np.frombuffer(raw,dtype=np.dtype([("values","<f2",(5,)),("depth","<u2")])).reshape(height,width)
    values=pixels["values"].astype(np.float32);depth=pixels["depth"].copy()
    alpha=values[:,:,3];team=values[:,:,4];active=alpha>0
    need(np.isfinite(values).all() and (values>=0).all() and values[:,:,:3].max()<=64
        and alpha.max()<=1.001 and np.all(team-alpha<=.002) and active.any()
        and np.all((depth[active]>0)&(depth[active]<65535)),"Stored native fields violate original range/coverage/depth contract")
    return values,depth,(left,top),header


def body8(values,origin,np):
    """Diagnostic component conversion only; not actual three-layer C# composition."""
    rgba=values[:,:,:4];left,top=origin;h,w=rgba.shape[:2]
    padded=np.pad(rgba,((top%2,(h+top)%2),(left%2,(w+left)%2),(0,0)))
    h,w=padded.shape[:2]
    small=padded.reshape(h//2,2,w//2,2,4).mean((1,3),dtype=np.float64)
    rgb=np.divide(small[:,:,:3],small[:,:,3:4],out=np.zeros_like(small[:,:,:3]),where=small[:,:,3:4]>0)
    rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
    return np.rint(np.clip(np.concatenate((rgb,small[:,:,3:4]),2),0,1)*255).astype(np.uint8)


def compare_pair(candidate,reference,np):
    a,az,ao,ah=candidate;b,bz,bo,bh=reference
    strict_payload_equal=(ah==bh and a.shape==b.shape
        and np.array_equal(a.view(np.uint32),b.view(np.uint32)) and np.array_equal(az,bz))
    left,top=min(ao[0],bo[0]),min(ao[1],bo[1])
    right=max(ao[0]+a.shape[1],bo[0]+b.shape[1]);bottom=max(ao[1]+a.shape[0],bo[1]+b.shape[0])
    need((right-left)*(bottom-top)<=1024*1024,"Aligned comparison exceeds native pixel budget")
    def align(values,depth,origin):
        out=np.zeros((bottom-top,right-left,5),np.float32)
        codes=np.full(out.shape[:2],65535,np.uint16)
        x,y=origin[0]-left,origin[1]-top;h,w=values.shape[:2]
        out[y:y+h,x:x+w]=values;codes[y:y+h,x:x+w]=depth
        return out,codes
    a,az=align(a,az,ao);b,bz=align(b,bz,bo)
    active=(a[:,:,3]>0)|(b[:,:,3]>0);common=(a[:,:,3]>0)&(b[:,:,3]>0)
    result=dict(header_equal=ah==bh,occupancy_changes=int(np.count_nonzero((a[:,:,3]>0)!=(b[:,:,3]>0))))
    for name,index in (("rgb",slice(0,3)),("alpha",3),("team",4)):
        av,bv=a[:,:,index][active],b[:,:,index][active]
        delta=np.abs(av.astype(np.float64)-bv.astype(np.float64))
        result[name]=dict(stored_half_changes=int(np.count_nonzero(av.view(np.uint32)!=bv.view(np.uint32))),
            maximum_abs=float(delta.max()) if delta.size else 0.,mean_abs=float(delta.mean()) if delta.size else 0.)
    delta=np.abs(az[common].astype(np.int32)-bz[common].astype(np.int32))
    result["depth"]=dict(common_covered=int(common.sum()),millimetre_code_changes=int(np.count_nonzero(delta)),
        maximum_mm=int(delta.max()) if delta.size else 0)
    code=np.abs(body8(a,(left,top),np).astype(np.int16)-body8(b,(left,top),np).astype(np.int16))
    result["body8_diagnostic"]=dict(rgb_changed_pixels=int(np.count_nonzero(code[:,:,:3].max(2))),
        rgb_maximum=int(code[:,:,:3].max()),alpha_changed_pixels=int(np.count_nonzero(code[:,:,3])),alpha_maximum=int(code[:,:,3].max()))
    result["active_fields_exact"]=(result["occupancy_changes"]==0 and result["depth"]["millimetre_code_changes"]==0
        and all(result[name]["stored_half_changes"]==0 for name in ("rgb","alpha","team")))
    result["stored_fields_exact"]=bool(strict_payload_equal)
    return result


def compare_manifest(out,np):
    reference,old=manifest_rows(REFERENCE,expected_sha=REFERENCE_SHA)
    need(reference["source_ref"]==REFERENCE_SOURCE,"Original reference source changed")
    current,new=manifest_rows(out/"MANIFEST.json")
    need(set(new)==set(old),"Candidate/reference case coverage differs")
    rows=[]
    for key in sorted(new):
        candidate=read_packet(*new[key],np);original=read_packet(*old[key],np)
        rows.append(dict(case=key[0],facing=key[1],**compare_pair(candidate,original,np)))
    return dict(complete=True,compared=len(rows),rows=rows,
        exact_stored_fields=sum(row["stored_fields_exact"] for row in rows),
        reference_manifest_sha256=REFERENCE_SHA,reference_source=REFERENCE_SOURCE,
        candidate_source=current["source_ref"],quality_equivalence_verified=False,promoted=False,
        baseline_repeat_noise_available=False,
        limits=["All592 stored packet comparisons, not original float32 fields",
            "A single complete original baseline cannot establish every view's repeat noise",
            "body8 is a component diagnostic; actual C# three-layer final composition remains pending",
            "No complete action/bank/runtime/install/45-minute qualification"])


def observe_release(catalog,release,path,*,writer=publish):
    """Receipt errors never prevent cleanup or replace its original exception."""
    failures=[];report={};result=None;primary=None
    try:
        report=catalog.report()
        report.update(pool_render_calls=catalog.capture._render_calls,
            source_case_dictionary_id=id(catalog.capture.cases),source_clone_dictionary_id=id(catalog.capture.clones))
    except BaseException as error:
        failures.append(error);report=dict(observation_error=repr(error))
    try:result=release()
    except BaseException as error:primary=error
    report.update(complete=primary is None and not failures,cleanup=result)
    if primary is not None:report["error"]=repr(primary)
    try:writer(path,report)
    except BaseException as error:failures.append(error)
    if primary is not None:failures.insert(0,primary)
    if len(failures)==1:raise failures[0]
    if failures:raise BaseExceptionGroup("Catalog cleanup and observation errors",failures)
    return result


def main():
    from hybrid_batch_probe import main as run_pool
    from joined_render_catalog import JoinedRenderCatalog
    parser=argparse.ArgumentParser(add_help=False);parser.add_argument("--out",type=Path,required=True)
    args,_=parser.parse_known_args(sys.argv[sys.argv.index("--")+1:])
    out=args.out.resolve()
    # Read-only frozen evidence validation precedes the shared worker's START.
    reference,_=manifest_rows(REFERENCE,expected_sha=REFERENCE_SHA)
    need(reference["source_ref"]==REFERENCE_SOURCE,"Unexpected original reference")

    class RecordingCatalog(JoinedRenderCatalog):
        def prepare_pose(self):
            super().prepare_pose()
            publish(out/"JOINED_BUILD.json",self.build_receipt)

        def release_pose(self):
            if self.owner is None:return super().release_pose()
            return observe_release(self,super().release_pose,out/"JOINED_CLOSE.json")

    extras=[HERE/name for name in ("joined_pool_probe.py","joined_render_catalog.py","occluder_join.py",
        "join_probe.py","native_group_probe.py","native_packet_read.py")]
    run_pool(catalog_factory=RecordingCatalog,extra_sources=extras)
    import numpy as np
    result=compare_manifest(out,np)
    from hybrid_batch_probe import pin_sources
    manifest=json.loads((out/"MANIFEST.json").read_text())
    need(pin_sources(manifest["source_ref"],paths=[ROOT/path for path in manifest["source_files"]])==manifest["source_files"],
        "Executed joined worker/helper source changed during packet comparison")
    publish(out/"JOINED_COMPARISON.json",result)


if __name__=="__main__":main()
