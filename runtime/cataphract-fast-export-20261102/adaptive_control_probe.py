"""Tiny CPU cooperative-yield control; no actor, GPU, render or bank access.

At most one20MiB buffer, three deterministic chunks and32 bounded hash rounds
per chunk. Each small checkpoint is provisional until the parent proves actual
process exit and Job closure. This worker never mints that parent proof.
"""
import argparse
import gc
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time

ROOT = next(p for p in Path(__file__).resolve().parents
            if (p/"runtime/cataphract-fast-export-20261102/pressure_gate.py").is_file())
HERE = ROOT/"runtime/cataphract-fast-export-20261102"
sys.path.insert(0,str(HERE))
from pressure_gate import PressureGate, CooperativeMemoryYield, _read, _identity, need, WORK

BUFFER_BYTES, CHUNKS, HASH_ROUNDS = 20*1024**2, 3, 32
MAX_SECONDS = 25
JOB_BYTES, RESIDENT_BYTES, ROLE_SECONDS = 128*1024**2, 64*1024**2, 30


def authorize():
    import resource_safety as safety
    hold=safety.require_released_hold()
    worker=Path(__file__).resolve()
    safety.load_work_envelope(hold).validate_pilot(worker.relative_to(ROOT).as_posix(),
        hashlib.sha256(worker.read_bytes()).hexdigest(),budget=JOB_BYTES,resident=RESIDENT_BYTES,
        timeout=ROLE_SECONDS,blender_threads=1,cycles_allocation_log=False,worker_runtime="python")
    authority=hold.get("adaptiveMemory")
    expected={}
    for key,name in (("policySha256","adaptive_memory.py"),("pressureGateSha256","pressure_gate.py")):
        path=HERE/name
        need(path.is_file() and 0<path.stat().st_size<=65536,"Bounded adaptive source required")
        expected[key]=hashlib.sha256(path.read_bytes()).hexdigest()
    need(type(authority) is dict and set(authority)=={"enabled",*expected}
         and authority.get("enabled") is True and all(authority.get(key)==value for key,value in expected.items()),
         "Exact adaptive HOLD source authority required")


def pin(path):
    value, signature = _read(path)
    return value,dict(path=str(path),bytes=path.stat().st_size,sha256=signature)


def owned_file(path):
    path = Path(path).absolute()
    need(path.is_relative_to(WORK.resolve()) and path.resolve() == path,
         "Tiny checkpoint must be inside owned work root")
    for part in path.parents:
        if part == WORK.resolve():break
        value=part.lstat()
        need(not getattr(value,"st_file_attributes",0)&0x400 and not part.is_symlink(),
             "Tiny checkpoint parent cannot be a reparse point")
    return path


def write_new(path,value):
    raw=json.dumps(value,allow_nan=False,separators=(",",":")).encode()
    need(len(raw)<=16384,"Tiny output exceeds16KiB")
    temporary=path.with_suffix(path.suffix+".tmp")
    temporary_identity=None
    try:
        with temporary.open("xb") as stream:
            temporary_identity=_identity(os.fstat(stream.fileno()))
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        if os.name=="nt":os.rename(temporary,path)
        else:os.link(temporary,path)
    finally:
        if temporary_identity is not None and temporary.exists():
            need(_identity(temporary.lstat())==temporary_identity,"Tiny output temporary identity changed")
            temporary.unlink()
    return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def resume_prefix(proof_path,source_ref,worker_sha,*,current_session=None):
    if proof_path is None:return []
    proof,unused=pin(owned_file(proof_path))
    need(proof.get("session")!=current_session,"Resume requires a fresh worker session")
    need(set(proof)=={"schema","session","pid","process_exited","job_closed","source_ref","worker_sha256","checkpoint"}
         and proof["schema"]=="cat-adaptive-closed-checkpoint/1"
         and proof["process_exited"] is True and proof["job_closed"] is True
         and type(proof["session"]) is str and re.fullmatch(r"[0-9a-f]{32}",proof["session"])
         and type(proof["pid"]) is int and proof["pid"]>0
         and proof["source_ref"]==source_ref and proof["worker_sha256"]==worker_sha,
         "Exact parent-verified closed checkpoint proof required")
    record=proof["checkpoint"]
    need(type(record) is dict and set(record)=={"path","bytes","sha256"}
         and type(record["bytes"]) is int and 0<record["bytes"]<=16384
         and type(record["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}",record["sha256"]),
         "Bounded checkpoint pin required")
    checkpoint,actual=pin(owned_file(record["path"]))
    need(actual==record,"Closed checkpoint file changed")
    need(set(checkpoint)=={"schema","session","pid","source_ref","worker_sha256","chunks","provisional"}
         and checkpoint["schema"]=="cat-adaptive-control-checkpoint/1"
         and checkpoint["session"]==proof["session"] and checkpoint["pid"]==proof["pid"]
         and checkpoint["source_ref"]==source_ref and checkpoint["worker_sha256"]==worker_sha
         and checkpoint["provisional"] is True,"Closed checkpoint identity mismatch")
    chunks=checkpoint["chunks"]
    need(type(chunks) is list and 1<=len(chunks)<=CHUNKS,"Bounded closed chunk prefix required")
    for number,chunk in enumerate(chunks,1):
        need(type(chunk) is dict and set(chunk)=={"index","buffer_bytes","hash_rounds","sha256"}
             and type(chunk["index"]) is int and chunk["index"]==number
             and type(chunk["buffer_bytes"]) is int and chunk["buffer_bytes"]==BUFFER_BYTES
             and type(chunk["hash_rounds"]) is int and chunk["hash_rounds"]==HASH_ROUNDS
             and type(chunk["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}",chunk["sha256"]),
             "Closed chunk prefix is not contiguous and bounded")
    return chunks


def run(gate,out,source_ref,worker_sha,*,resume_proof=None):
    need(out.resolve()==gate.runroot,"Tiny control output must be its START run directory")
    chunks=resume_prefix(resume_proof,source_ref,worker_sha,current_session=gate.session)
    result=dict(schema="cat-adaptive-control-result/1",session=gate.session,pid=os.getpid(),
                complete=False,yielded=False,chunks_inherited=len(chunks),chunks_completed=len(chunks),
                checkpoint=None,cleanup_complete=False,errors=[],provisional=True)
    buffer=None;began=time.monotonic()
    try:
        gate.poll("before_buffer")
        buffer=bytearray(BUFFER_BYTES)
        for number in range(len(chunks)+1,CHUNKS+1):
            gate.poll("before_chunk_"+str(number))
            # Hash the same deterministic bytes; no nested copy or numeric array.
            for iteration in range(HASH_ROUNDS):
                digest=hashlib.sha256(buffer).hexdigest()
                need(time.monotonic()-began<=MAX_SECONDS,"Tiny CPU control deadline reached")
                gate.poll("after_hash_"+str(number)+"_"+str(iteration))
            chunks.append(dict(index=number,buffer_bytes=BUFFER_BYTES,hash_rounds=HASH_ROUNDS,sha256=digest))
            checkpoint=dict(schema="cat-adaptive-control-checkpoint/1",session=gate.session,pid=os.getpid(),
                source_ref=source_ref,worker_sha256=worker_sha,chunks=list(chunks),provisional=True)
            result["checkpoint"]=write_new(out/("CHUNK_"+str(number)+".json"),checkpoint)
            result["chunks_completed"]=len(chunks)
            gate.poll("after_chunk_"+str(number))
        result["complete"]=True
    except CooperativeMemoryYield:
        result["yielded"]=True
    except BaseException as error:
        result["errors"].append(repr(error))
    finally:
        with gate.cleanup():
            buffer=None;gc.collect()
            result["cleanup_complete"]=True
        if result["yielded"] and not result["errors"]:
            gate.acknowledge_cleanup(dict(complete=True,remaining_owned_resources=0,errors=[]),result["checkpoint"])
    write_new(out/"ADAPTIVE_CONTROL.json",result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("--start-token",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--source-ref",required=True)
    parser.add_argument("--resume-proof",type=Path)
    args=parser.parse_args(argv)
    need(re.fullmatch(r"[0-9a-f]{40}",args.source_ref),"Committed tiny control source required")
    authorize()  # Refuse before START polling, native Job query or allocation.
    from material_probe import await_start
    await_start(args.start_token)  # Existing native hard-Job gate, before buffer allocation.
    authorize()  # Renew the same exact role and protocol sources after START.
    gate=PressureGate.from_start(args.start_token)
    need(_read(gate.token)[0].get("jobCommitLimitBytes")==JOB_BYTES,"Exact tiny128MiB Job required")
    from hybrid_batch_probe import pin_sources
    sources=[Path(__file__).resolve(),*(HERE/name for name in ("pressure_gate.py","adaptive_memory.py",
        "resource_safety.py","work_envelope.py","material_probe.py","hybrid_batch_probe.py")),
        HERE.parent/"cataphract-export-speed-20261029/system_probe.py"]
    pins=pin_sources(args.source_ref,paths=sources)
    worker_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    result=run(gate,args.out,args.source_ref,worker_sha,resume_proof=args.resume_proof)
    need(pin_sources(args.source_ref,paths=sources)==pins,"Tiny executed source bookend changed")
    need(not result["errors"] and (result["complete"] or result["yielded"]),"Tiny control failed")


if __name__=="__main__":main()
