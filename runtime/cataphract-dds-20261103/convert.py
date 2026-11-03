"""Finite one-pair DDS qualification using the unchanged owned troop converter.

No Blender, game, installation, full-bank conversion, PNG mutation or new codec.
Run only in the Root-serialized GPU window and a supervised hard Job.
"""
import argparse
import ctypes
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from bank import Q, SourceBank, read_json, require, sha, within


def source_pins(reference):
    require(len(reference)==40 and all(c in "0123456789abcdef" for c in reference), "Full committed source ref required")
    names=("runtime/cataphract-dds-20261103/convert.py","runtime/cataphract-dds-20261103/bank.py",
        "runtime/cataphract-dds-20261103/full.py",
        "runtime/cataphract-dds-20261103/baseline.json",
        "runtime/cataphract-fast-export-20261102/assembly_probe.py",
        "runtime/cataphract-fast-export-20261102/material_probe.py",
        "runtime/cataphract-export-speed-20261029/system_probe.py")
    baseline=read_json(HERE/"baseline.json")
    rows={}
    for name in (*names,*(r["path"] for r in baseline["core"].values())):
        path=ROOT/name; raw=path.read_bytes()
        saved=subprocess.run(["git","show",reference+":"+name],cwd=ROOT,capture_output=True,check=True).stdout
        require(raw.replace(b"\r\n",b"\n")==saved,"Uncommitted source: "+name)
        rows[name]=dict(sha256=sha(path),bytes=len(raw))
    return rows


def output_path(value):
    path=Path(value).resolve();work=(ROOT/"_work/cataphract-dds-20261103").resolve()
    require(path.drive.lower()=="c:" and path!=work and path.is_relative_to(work),"Fresh owned C: DDS work child required")
    require(not path.exists(),"Preserve existing pilot evidence; choose a fresh output")
    return path


def free_space(out,full=False):
    script=ROOT.parent/".storage-maintenance/Invoke-AIStorageMaintenance.ps1"
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-ExecutionPolicy","Bypass","-File",str(script),
        "-Mode","FreeSpace","-ProtectPath",str(out),"-RequiredGiB","2" if full else "0.25"],check=True)


def allocation_estimate(root):
    require(os.name=="nt","Windows allocation-unit measurement required")
    sectors,unit,free,total=(ctypes.c_ulong() for _ in range(4))
    require(ctypes.windll.kernel32.GetDiskFreeSpaceW(str(root.anchor),ctypes.byref(sectors),ctypes.byref(unit),
        ctypes.byref(free),ctypes.byref(total)),"Cannot query output volume allocation unit")
    cluster=sectors.value*unit.value;require(cluster>0,"Invalid allocation unit")
    count=logical=allocated=0
    for path in (root,*root.rglob("*")):
        meta=path.lstat();require(not (getattr(meta,"st_file_attributes",0)&1024),"Unknown output reparse point")
        if path.is_dir():allocated+=cluster
        else:
            count+=1;logical+=meta.st_size;allocated+=((meta.st_size+cluster-1)//cluster)*cluster
    return dict(cluster_bytes=cluster,files=count,logical_bytes=logical,allocated_estimate_bytes=allocated,
        scope="Conservative actual-volume allocation-unit rounding including directories; not driver/GPU/process memory")


def shader_bookend(bank):
    proof_path=bank.pinned(bank.baseline["shader_proof"]);proof=read_json(proof_path)
    require(proof["passed"] is True and proof["selectedShaderName"]=="Unlit/TeamColour"
            and proof["matchingShaderCount"]==1 and proof["decompressedProgramSHA256"]==Q[3]
            and proof["completeTypetreeEqualsPreserved"] and proof["decompressedProgramEqualsPreserved"]
            and proof["assetBefore"]==proof["assetEnd"],"Exact native TeamColour proof required")
    source=proof["assetBefore"];asset=Path(source["path"])
    require(asset.stat().st_size==source["bytes"] and sha(asset)==source["sha256"],"Current game shader asset differs from proven native program")
    return dict(asset=source,program_sha256=Q[3],proof_sha256=sha(proof_path),
        scope="Current serialized native shader asset identity; no live Shader.Find/third-party override/pixel observation")


def load_core(bank):
    for row in bank.baseline["core"].values():bank.pinned(row)
    path=bank.pinned(bank.baseline["core"]["pipeline.py"]).parent
    sys.path.insert(0,str(path))
    for name in ("pipeline","quality","mask_policy"):
        require(name not in sys.modules,"Refuse a preloaded foreign converter module: "+name)
    core=importlib.import_module("pipeline")
    require(Path(core.__file__).resolve()==path/"pipeline.py" and core.GATE_SHA==Q[0],"Converter identity changed")
    policy=importlib.import_module("mask_policy")
    require(Path(policy.__file__).resolve()==path/"mask_policy.py" and policy.policy_source()["sha256"]==Q[1],"Mask policy source changed")
    return core,policy.shader_policy(bank.pinned(bank.baseline["shader_proof"]))


class Pilot:
    def __init__(self,bank,core,policy,out,encoder,page,*,candidate=None):
        self.bank,self.core,self.policy,self.out,self.encoder,self.page=bank,core,policy,out,encoder,page
        self.stages=[]
        self.candidate=Path(candidate) if candidate is not None else None

    def stage(self,name):
        self.stages.append(dict(name=name,seconds=time.monotonic()-self.started,
            current_process=self.core.process_memory(SimpleNamespace(_handle=-1))))

    def run(self):
        self.started=time.monotonic();self.stage("before_pair")
        candidate=self.candidate or self.out/"candidate";candidate.mkdir(exist_ok=self.candidate is not None)
        records=[]
        for mask,digest in ((False,self.page.colour_sha),(True,self.page.mask_sha)):
            row=dict(source=self.page.relative(mask),oldSHA256=digest,width=self.page.width,height=self.page.height,
                role="mask" if mask else "colour",blockAligned=True)
            work=self.out/("mask_work" if mask else "colour_work")
            converted=self.core.convert_one(self.bank.directory,work,self.encoder,row,"gpu",32,
                timing_probe=True,mask_policy=self.policy)
            source=work/"encoder"/(Path(row["source"]).stem+".dds")
            target=within(candidate,converted["target"]);target.parent.mkdir(parents=True,exist_ok=True)
            require(not target.exists(),"Preserve existing encoded page")
            shutil.copyfile(source,target);require(sha(target)==converted["newSHA256"],"Candidate payload copy differs")
            self.core.require_encoding(converted,self.policy) if mask else None
            source.unlink();(work/"padded-input"/Path(row["source"]).name).unlink()
            records.append(converted);self.stage("after_mask" if mask else "after_colour")
        table=self.bank.directory/self.page.action/"frames.tsv"
        sizes={p.number:(p.width,p.height) for p in self.bank.pages.values() if p.action==self.page.action}
        entries=[r for r in self.core.validate_frames(table,sizes) if r["page"]==self.page.number]
        require(entries,"Selected native page has no frame bounds")
        reports=self.core.gated_page(self.bank.directory,candidate,*records,entries,self.out,self.encoder,"gpu",32)
        self.stage("after_all_native_frame_gates")
        passed=all(r["passed"] for r in reports)
        payload=sum(r["payloadBytes"] for r in records)
        return dict(passed=passed,selected_page=dict(action=self.page.action,page=self.page.number,
            width=self.page.width,height=self.page.height),records=records,frames=reports,frames_checked=len(reports),
            before_RGBA32_payload_bytes=self.page.width*self.page.height*8,after_native_compressed_payload_bytes=payload,
            elapsed_seconds=time.monotonic()-self.started,stages=self.stages,
            storage=allocation_estimate(self.out),
            bank_complete=False,installable=False,actual_shader_rendering=False,
            quality_scope="Unchanged original frame alpha/matte/native R/G and palette/cutaway CPU gates, independent Pillow DDS decoding; native GPU/game acceptance pending")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True);parser.add_argument("--source-ref",required=True)
    parser.add_argument("--start-token",type=Path,required=True);parser.add_argument("--encoder",type=Path,required=True)
    parser.add_argument("--action",default="lance_rest");parser.add_argument("--page",type=int,default=0)
    parser.add_argument("--all",action="store_true",help="Sequentially convert the complete accepted106-pair bank")
    args=parser.parse_args();pins=source_pins(args.source_ref)
    sys.path.insert(0,str(ROOT/"runtime/cataphract-fast-export-20261102"))
    from assembly_probe import await_budget
    require(await_budget(args.start_token)<=3*2**30,"DDS pilot hard Job must be <=3GiB")
    out=output_path(args.out);free_space(out,args.all);out.mkdir(parents=True)
    result=dict(schema="cat-first-test-dds-pair-pilot/1",complete=False,errors=[],source_ref=args.source_ref,source_before=pins)
    bank=full=None
    try:
        bank=SourceBank(ROOT,read_json(HERE/"baseline.json"));result["source_bank_before"]=bank.verify()
        result["native_shader_before"]=shader_bookend(bank)
        core,policy=load_core(bank);encoder=args.encoder.resolve()
        require(sha(encoder)==read_json(bank.pinned(bank.baseline["core"]["encoder-pin.json"]))["sha256"],"Official encoder pin differs")
        if args.all:
            from full import FullConverter
            full=FullConverter(bank,core,policy,out,encoder,Pilot)
            result["full"]=full.run()
        else:
            require((args.action,args.page) in bank.pages,"Page is outside accepted complete bank")
            result["pilot"]=Pilot(bank,core,policy,out,encoder,bank.pages[args.action,args.page]).run()
            require(result["pilot"]["passed"],"Original native frame quality gate failed")
    except BaseException as error:result["errors"].append(repr(error))
    finally:
        try:
            if bank is not None:
                result["source_bank_after"]=bank.verify();result["native_shader_after"]=shader_bookend(bank)
                require(result["source_bank_before"]==result["source_bank_after"],"Source bank changed during pilot")
                require(result["native_shader_before"]==result["native_shader_after"],"Native shader changed during pilot")
            result["source_after"]=source_pins(args.source_ref)
            require(result["source_before"]==result["source_after"],"Pilot/converter sources changed")
            if full is not None and not result["errors"]:
                result["bank"]=full.seal()
                result["source_after_seal"]=source_pins(args.source_ref)
                require(result["source_before"]==result["source_after_seal"],"Sources changed during bank seal")
        except BaseException as error:result["errors"].append("bookend: "+repr(error))
        if full is not None:result["full"]=full.summary()
        result["complete"]=not result["errors"] and (result.get("bank",{}).get("complete") is True if args.all else result.get("pilot",{}).get("passed") is True)
        raw=json.dumps(result,indent=2,allow_nan=False);require(len(raw.encode())<=8*2**20,"Finite pilot evidence exceeds8MiB")
        (out/"RESULT.json").write_text(raw,encoding="utf-8")
    return 0 if result["complete"] else 1


if __name__=="__main__":raise SystemExit(main())
