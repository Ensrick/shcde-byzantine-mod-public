"""Sequential bank assembly with one shared DDS corpus and bounded proof reads."""
from collections.abc import Mapping
import json
from pathlib import Path
import shutil
import time

from bank import require, sha, within


def write_json(path,value):
    raw=json.dumps(value,indent=2,allow_nan=False).encode("utf-8")
    require(len(raw)<=8*2**20,"Per-page evidence exceeds8MiB")
    path.parent.mkdir(parents=True,exist_ok=True)
    require(not path.exists(),"Preserve existing page proof")
    path.write_bytes(raw)
    return dict(file=str(path),sha256=sha(path),bytes=len(raw))


class PageProofs(Mapping):
    """Keep106 tiny identities; decode only the requested page's proof."""
    def __init__(self):self.files={}
    def __iter__(self):return iter(self.files)
    def __len__(self):return len(self.files)
    def __getitem__(self,key):
        row=self.files[key];path=Path(row["file"])
        require(path.stat().st_size==row["bytes"]<=8*2**20 and sha(path)==row["sha256"],"Page proof changed")
        return json.loads(path.read_bytes())


class FullConverter:
    def __init__(self,bank,core,policy,out,encoder,pilot_factory):
        self.bank,self.core,self.policy,self.out,self.encoder=bank,core,policy,Path(out),encoder
        self.pilot_factory=pilot_factory;self.proofs=PageProofs();self.art=self.out/"art"
        self.art.mkdir();self.rows=[];self.started=time.monotonic();self.published=False

    def summary(self):
        return dict(mode="all",pairs_completed=len(self.proofs),pairs_required=len(self.bank.pages),
            frames_checked=sum(r["frames_checked"] for r in self.rows),pages=self.rows,
            elapsed_seconds=time.monotonic()-self.started,passed=len(self.proofs)==106 and len(self.rows)==106
                and sum(r["frames_checked"] for r in self.rows)==12032,
            native_game_or_Unity_executed=False,bank_published=self.published)

    def run(self):
        require(len(self.bank.pages)==106,"Exact accepted106-pair bank required")
        for index,(key,page) in enumerate(sorted(self.bank.pages.items())):
            self.progress(index,key)
            directory=self.out/"page_work"/page.action/("page"+str(page.number));directory.mkdir(parents=True)
            proof=self.pilot_factory(self.bank,self.core,self.policy,directory,self.encoder,page,candidate=self.art).run()
            row=write_json(self.out/"proofs"/page.action/("page"+str(page.number)+".json"),proof)
            require(proof["passed"] is True,"Native frame gate failed for "+str(key))
            self.proofs.files[key]=row
            self.rows.append(dict(action=page.action,page=page.number,frames_checked=proof["frames_checked"],
                pair_seconds=proof["elapsed_seconds"],proof=row))
            del proof
            print("DDS",index+1,"/106",page.action,page.number,flush=True)
        self.progress(106,None)
        return self.summary()

    def progress(self,completed,current):
        pending=self.out/"PROGRESS.pending"
        pending.write_text(json.dumps(dict(completed=completed,total=106,current=current)) + "\n",encoding="utf-8")
        pending.replace(self.out/"PROGRESS.json")

    def seal(self):
        """Called only after full conversion and source/shader bookends pass."""
        marker=self.bank.marker(self.proofs);expected={};metadata=0
        for relative,digest in self.bank.inventory.items():
            if relative.endswith(".png"):continue
            source=within(self.bank.directory,relative);target=within(self.art,relative)
            require(sha(source)==digest and not target.exists(),"Original metadata changed or destination exists")
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
            expected[relative]=digest;metadata+=1
        require(metadata==19,"Exact19 unchanged catalog/frame/unit-binding files required")
        for key in self.proofs:
            proof=self.proofs[key]
            for row in proof["records"]:
                path=within(self.art,row["target"])
                require(row["target"] not in expected and sha(path)==row["newSHA256"]
                        and self.core.dds_info(path)==row["dds"],"Final DDS payload/header changed")
                expected[row["target"]]=row["newSHA256"]
            del proof
        require(len(expected)==231 and {p.relative_to(self.art).as_posix() for p in self.art.rglob("*") if p.is_file()}==set(expected),
                "Final bank has missing or unlisted content")
        for relative,digest in expected.items():require(sha(within(self.art,relative))==digest,"Final bank file changed")
        marker_path=self.art/"dds-bank.tsv.pending";marker_path.write_bytes(marker)
        expected["dds-bank.tsv"]=sha(marker_path)
        inventory=self.art/"sha256.tsv.pending"
        inventory.write_bytes("".join(digest+"\t"+relative+"\n" for relative,digest in sorted(expected.items())).encode("utf-8"))
        require(sha(marker_path)==expected["dds-bank.tsv"],"Pending marker changed")
        inventory.replace(self.art/"sha256.tsv")
        marker_path.replace(self.art/"dds-bank.tsv")  # Explicit DDS mode becomes visible last.
        self.published=True
        return dict(complete=True,directory=str(self.art),files=233,DDS_pages=212,pairs=106,actions=17,frames=12032,
            marker_sha256=expected["dds-bank.tsv"],inventory_sha256=sha(self.art/"sha256.tsv"),
            payload_bytes=sum(p.stat().st_size for p in self.art.rglob("*") if p.is_file()),
            page_proofs=len(self.proofs),runtime_or_game_quality_verified=False,installed=False)
