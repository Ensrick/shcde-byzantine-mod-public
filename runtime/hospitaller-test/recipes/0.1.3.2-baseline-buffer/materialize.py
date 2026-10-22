"""Materialize only this historical Hospitaller recipe; never build or install it."""
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess


RECIPE_DIR = "runtime/hospitaller-test/recipes/0.1.3.2-baseline-buffer"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class SourceLeaf:
    path: str
    baseBlob: str
    baseLfSha256: str
    candidateLfSha256: str
    bytes: int
    changed: bool


class Materializer:
    def __init__(self, repo, commit, output):
        self.repo = repo.resolve(strict=True)
        self.commit = commit
        self.output = output.resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}

    def git(self, *args, data=None):
        result = subprocess.run(["git", "-C", str(self.repo), *args], input=data,
                                capture_output=True, env=self.env, timeout=30)
        require(result.returncode == 0, "git " + args[0] + ": " + result.stderr.decode(errors="replace"))
        return result.stdout

    def committed(self, path):
        return self.git("cat-file", "blob", self.commit + ":" + path)

    def run(self):
        require(re.fullmatch(r"[0-9a-f]{40}", self.commit), "Use the full recipe commit ID")
        require(self.git("cat-file", "-t", self.commit).strip() == b"commit", "Not a commit")
        require(self.output.is_relative_to(self.repo / "_work"), "Output must be inside this repo's _work")
        require(not self.output.exists(), "Output must be a fresh owned directory")
        recipe_bytes = self.committed(RECIPE_DIR + "/recipe.json")
        recipe = json.loads(recipe_bytes)
        script = self.committed(RECIPE_DIR + "/materialize.py")
        invoked_script = Path(__file__).read_bytes()
        require(invoked_script.replace(b"\r\n", b"\n") == script.replace(b"\r\n", b"\n"),
                "Executed materializer differs from the selected committed script")
        patch = self.committed(RECIPE_DIR + "/candidate.patch")
        require(len(patch) == recipe["patch"]["bytes"] and sha(patch) == recipe["patch"]["sha256"],
                "Patch pin mismatch")
        leaves = [SourceLeaf(**item) for item in recipe["files"]]
        paths = [leaf.path for leaf in leaves]
        require(len(paths) == len(set(paths)) == 13, "Expected exactly 13 distinct leaves")
        require(all(p.startswith("runtime/hospitaller-test/") and ".." not in Path(p).parts for p in paths),
                "Source path outside the selected project")
        cs_paths = sorted(p for p in paths if p.endswith(".cs"))
        require(len(cs_paths) == 10 and all("/src/" in p for p in cs_paths), "Expected original 10 C# sources")
        expected_changes = sorted(leaf.path for leaf in leaves if leaf.changed)
        require(len(expected_changes) == 6 and expected_changes == sorted(recipe["changedPaths"]),
                "Expected exactly the reviewed six changes")
        base_atlas = None
        for leaf in leaves:
            blob = self.git("rev-parse", recipe["baseCommit"] + ":" + leaf.path).decode().strip()
            before = self.git("cat-file", "blob", blob)
            require(blob == leaf.baseBlob and sha(before) == leaf.baseLfSha256, "Base pin: " + leaf.path)
            if leaf.path.endswith("/src/Atlas.cs"):
                base_atlas = before
        index_path = Path(self.git("rev-parse", "--git-path", "index").decode().strip())
        if not index_path.is_absolute():
            index_path = self.repo / index_path
        shared_before = index_path.read_bytes()
        self.output.mkdir(parents=True)
        private_index = self.output / ".private.index"
        self.env["GIT_INDEX_FILE"] = str(private_index)
        rows = []
        try:
            self.git("read-tree", recipe["baseCommit"])
            self.git("apply", "--cached", "--check", "-", data=patch)
            self.git("apply", "--cached", "-", data=patch)
            actual_changes = sorted(p.decode() for p in self.git(
                "diff", "--cached", "--name-only", "-z", recipe["baseCommit"]).split(b"\0") if p)
            require(actual_changes == expected_changes, "Patch changed paths outside the reviewed six")
            # Check all derived bytes before writing any production source leaf.
            selected = []
            for leaf in leaves:
                derived_blob = self.git("rev-parse", ":" + leaf.path).decode().strip()
                content = self.git("cat-file", "blob", derived_blob)
                require(len(content) == leaf.bytes and sha(content) == leaf.candidateLfSha256,
                        "Post-patch pin: " + leaf.path)
                selected.append((leaf.path, content))
                rows.append({"path": leaf.path, "bytes": len(content), "sha256": sha(content),
                             "baseBlob": leaf.baseBlob, "derivedBlob": derived_blob,
                             "sourceRole": "historical-base-plus-committed-patch"})
            for path, content in selected:
                target = self.output / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            control_spec = recipe["baselineControl"]
            marker = b"namespace HospitallerTest"
            require(base_atlas.count(marker) == 1, "Baseline namespace marker count")
            control = base_atlas.replace(marker, b"using HospitallerTest;\n\nnamespace Hospitaller0132Control")
            require(sha(control) == control_spec["sha256"] and len(control) == control_spec["bytes"],
                    "Baseline control pin")
            control_path = self.output / "controls/BaselineAtlasControl.cs"
            control_path.parent.mkdir()
            control_path.write_bytes(control)
            fixture_rows = []
            for item in recipe["fixtureFiles"]:
                content = self.committed(RECIPE_DIR + "/tests/" + item["name"])
                require(sha(content) == item["sha256"] and len(content) == item["bytes"], "Fixture pin")
                target = self.output / "fixture" / item["name"]
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(content)
                fixture_rows.append({"path": "fixture/" + item["name"], **item})
        finally:
            private_index.unlink(missing_ok=True)
            require(not private_index.with_suffix(".index.lock").exists(), "Private Git index lock remains")
            require(index_path.read_bytes() == shared_before, "Shared index changed; preserved without restoring")
        report = {
            "schema": "hospitaller_historical_source_export/1", "state": "SOURCE_ONLY_NOT_BUILT_OR_INSTALLED",
            "recipeCommit": self.commit, "historicalBaseCommit": recipe["baseCommit"],
            "recipeSha256": sha(recipe_bytes), "patch": recipe["patch"],
            "materializerCommittedSha256": sha(script), "materializerExecutedSha256": sha(invoked_script),
            "materializerRelation": "exact" if script == invoked_script else "LF-CRLF-only",
            "files": rows, "changedPaths": actual_changes, "productionCSharpSources": cs_paths,
            "baselineControl": {"path": "controls/BaselineAtlasControl.cs", **control_spec},
            "fixtureFiles": fixture_rows,
            "fixtureArguments": {"CandidateSource": "runtime/hospitaller-test",
                                 "BaselineControlSource": "controls/BaselineAtlasControl.cs"},
            "sharedIndex": {"sha256Before": sha(shared_before), "sha256After": sha(index_path.read_bytes()),
                            "unchanged": True}, "privateIndexRemoved": not private_index.exists(),
            "scope": "Derived production bytes are not raw blobs at recipeCommit. No build/install/native action."
        }
        (self.output / "SOURCE_EXPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({"passed": True, "files": len(rows), "changed": len(actual_changes),
                          "csharp": len(cs_paths), "sharedIndexUnchanged": True, "recipeCommit": self.commit}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--recipe-commit", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    Materializer(args.repo, args.recipe_commit, args.out).run()
