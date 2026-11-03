"""The accepted Cataphract atlas bank and its source-bound DDS metadata."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct

Q = ("5e218c49d970e7aee298c7443ffbb0bbec5ebc7d56e5224353a72634db6843c3",
     "161ba8f3f42b999c1faae6159e06b560911088724f626a3e75036a6b155f7a1a",
     "96034e2b1995ef3e6e30e38db428faadf4750014c5513168b3eafa9d71fd9df9",
     "0f57fdd37ba17c4f729fc3342ba8719e625e544a3728cf487b33b20c1994e78a")


def require(value, message):
    if not value: raise ValueError(message)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def within(root, relative):
    require(isinstance(relative, str) and relative and "\\" not in relative
            and re.fullmatch(r"[A-Za-z0-9_./-]+", relative), "Invalid relative path")
    pure = PurePosixPath(relative)
    require(not pure.is_absolute() and all(p not in (".", "..") for p in pure.parts)
            and str(pure) == relative, "Noncanonical relative path")
    result = (root / relative).resolve()
    require(result.is_relative_to(root.resolve()), "Path escapes declared root")
    return result


def read_json(path):
    require(path.stat().st_size <= 1024*1024, "Metadata exceeds1MiB")
    return json.loads(path.read_text(encoding="utf-8-sig"))


@dataclass(frozen=True)
class Page:
    action: str
    number: int
    width: int
    height: int
    colour_sha: str
    mask_sha: str

    def relative(self, mask=False):
        return f"{self.action}/page{self.number}{'_m' if mask else ''}.png"


class SourceBank:
    """Verify the historical accepted bank without copying or decoding it."""

    def __init__(self, root, baseline):
        self.root, self.baseline = Path(root).resolve(), baseline
        require(baseline["schema"] == "cat-first-test-dds-baseline/1", "Unknown baseline")
        require(baseline["expected"] == dict(actions=17, frames=12032, pairs=106, source_files=231),
                "Accepted bank coverage changed")
        self.directory = within(self.root, baseline["source"])
        for key in ("inventory", "release", "installation", "frozen", "shader_proof"):
            self.pinned(baseline[key])
        raw = self.pinned(baseline["inventory"]).read_text(encoding="utf-8")
        self.inventory = {}
        for line in raw.splitlines():
            fields = line.split("\t")
            require(len(fields) == 2 and re.fullmatch("[0-9a-f]{64}", fields[0])
                    and fields[1] not in self.inventory, "Malformed/duplicate source inventory")
            within(self.directory, fields[1]); self.inventory[fields[1]] = fields[0]
        require(len(self.inventory) == 231, "Source inventory coverage changed")
        release = read_json(self.pinned(baseline["release"]))
        frozen = read_json(self.pinned(baseline["frozen"]))
        installed = read_json(self.pinned(baseline["installation"]))
        install = {r["target"]:r["sha256"].lower() for r in installed["newFiles"]}
        self.actions = {r["action"]:r for r in release["actions"]}
        require(len(self.actions) == len(frozen["actions"]) == 17, "All17 actions required")
        self.pages = {}
        for source in frozen["actions"]:
            action = source["action"]; saved = self.actions[action]; receipt = saved["receipt"]
            require(receipt["source"] == source and not receipt["partial"]
                    and receipt["frames"] == source["phases"]*8
                    and receipt["original_actions_unchanged"] and receipt["source_fists_unchanged"],
                    "Accepted source/motion declaration changed")
            require(self.inventory[action+"/frames.tsv"] == saved["frames_sha256"], "Frame table binding changed")
            for number, item in enumerate(receipt["pages"]):
                require(item["page"] == number and item["width"] % 4 == item["height"] % 4 == 0,
                        "Continuous block-aligned original pages required")
                page = Page(action, number, item["width"], item["height"], item["image_sha256"], item["mask_sha256"])
                self.pages[action, number] = page
                for mask, digest in ((False,page.colour_sha),(True,page.mask_sha)):
                    name = page.relative(mask)
                    require(self.inventory[name] == digest == install["BepInEx/plugins/ByzantineCataphractTest/art/"+name],
                            "Page source/bundle/install binding changed")
        require(len(self.pages) == 106 and sum(r["receipt"]["frames"] for r in self.actions.values()) == 12032,
                "Complete first-test bank required")

    def pinned(self, row):
        path = within(self.root, row["path"])
        require(path.is_file() and path.stat().st_size == row["bytes"] and sha(path) == row["sha256"],
                "Pinned input changed: "+row["path"])
        return path

    def verify(self):
        for key in ("inventory", "release", "installation", "frozen", "shader_proof"):
            self.pinned(self.baseline[key])
        actual = {p.relative_to(self.directory).as_posix() for p in self.directory.rglob("*") if p.is_file()}
        require(actual == set(self.inventory) | {"sha256.tsv"}, "Missing or undeclared source files")
        total = 0
        for relative, digest in self.inventory.items():
            path = within(self.directory, relative)
            require(sha(path) == digest, "Accepted source payload changed: "+relative)
            total += path.stat().st_size
        for page in self.pages.values():
            for mask in (False, True):
                with within(self.directory, page.relative(mask)).open("rb") as stream: header = stream.read(24)
                require(header[:8] == b"\x89PNG\r\n\x1a\n" and header[12:16] == b"IHDR"
                        and struct.unpack(">2I", header[16:24]) == (page.width,page.height), "Original page extent changed")
        self.pinned(self.baseline["inventory"])
        return dict(files=231, PNGs=212, actions=17, frames=12032, pairs=106, bytes=total,
                    source_inventory_sha256=self.baseline["inventory"]["sha256"])

    def marker(self, conversions):
        """Only a complete future conversion can emit the runtime marker."""
        require(set(conversions) == set(self.pages), "A partial pilot cannot become a DDS bank")
        lines = ["CATDDS1", "\t".join(("S", self.baseline["inventory"]["sha256"],
            self.baseline["release"]["sha256"], self.baseline["frozen"]["sha256"], self.inventory["catalog.tsv"])),
            "\t".join(("Q", *Q))]
        for action in sorted(self.actions):
            saved = self.actions[action]; source = saved["receipt"]["source"]
            lines.append("\t".join(map(str,("A",action,source["phases"],saved["frames_sha256"],len(saved["receipt"]["pages"])))))
        for key,page in sorted(self.pages.items()):
            proof=conversions[key]
            expected=self.page_slots(page)
            reports=proof.get("frames",())
            actual={(r.get("slot"),r.get("alternate")) for r in reports}
            require(proof.get("passed") is True and type(proof.get("frames_checked")) is int
                    and proof["frames_checked"]==len(reports)==len(expected) and actual==expected
                    and all(r.get("passed") is True and r.get("page")==page.number
                            and all(type(r.get(field)) is int for field in ("slot","alternate","page")) for r in reports),
                    "Every original page slot/alternate needs a passing frame gate")
            selected=proof.get("selected_page",{})
            require(selected==dict(action=page.action,page=page.number,width=page.width,height=page.height),
                    "Page qualification identity changed")
            colour,mask = proof["records"]
            require(all(r["format"] == "BC7_UNORM" and (r["width"],r["height"]) == (page.width,page.height)
                        and re.fullmatch("[0-9a-f]{64}",r["newSHA256"])
                        for r in (colour,mask)), "DDS format/extent changed")
            require(colour["oldSHA256"] == page.colour_sha and mask["oldSHA256"] == page.mask_sha,
                    "DDS record source changed")
            lines.append("\t".join(map(str,("P",page.action,page.number,page.width,page.height,page.width,page.height,
                f"page{page.number}.dds",colour["newSHA256"],f"page{page.number}_m.dds",mask["newSHA256"],page.colour_sha,page.mask_sha))))
        return ("\n".join(lines)+"\n").encode("utf-8")

    def page_slots(self,page):
        table=within(self.directory,page.action+"/frames.tsv")
        require(sha(table)==self.actions[page.action]["frames_sha256"],"Original frame table changed")
        lines=table.read_text(encoding="utf-8").splitlines()
        require(lines[0]=="slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu","Original frame header changed")
        result=set()
        for line in lines[1:]:
            row=line.split("\t");require(len(row)==10,"Original frame shape changed")
            if int(row[2])==page.number:
                identity=(int(row[0]),int(row[1]));require(identity not in result,"Duplicate original slot")
                result.add(identity)
        require(bool(result),"Original page has no slots")
        return result
