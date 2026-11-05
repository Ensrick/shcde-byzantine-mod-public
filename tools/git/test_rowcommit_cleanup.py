"""Real-Git temporary-index cleanup and shared-owner preservation regressions.

Only new tiny repositories below the explicit owned work directory are used.
Git identity/configuration and TEMP/TMP are child environment values only.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "_work/cataphract-fast-export-20261102/rowcommit_cleanup_source"
TOOL = Path(os.environ.get("ROWCOMMIT_TEST_TOOL", Path(__file__).with_name("rowcommit.py"))).resolve()


class RowcommitCleanupTests(unittest.TestCase):
    def setUp(self):
        WORK.mkdir(parents=True, exist_ok=True)
        self.sandbox = tempfile.TemporaryDirectory(prefix="case-", dir=WORK)
        self.root = Path(self.sandbox.name).resolve()
        self.assertTrue(self.root.is_relative_to(WORK.resolve()))
        self.addCleanup(self.sandbox.cleanup)
        self.repo, self.temp = self.root / "repo", self.root / "temp"
        self.repo.mkdir()
        self.temp.mkdir()
        hooks = self.root / "empty-hooks"
        hooks.mkdir()
        config = self.root / "empty-gitconfig"
        config.write_bytes(b"")
        self.env = os.environ.copy()
        for key in list(self.env):
            if key in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
                       "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES") or key.startswith(
                           ("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
                self.env.pop(key)
        self.env.update(TEMP=str(self.temp), TMP=str(self.temp),
            GIT_AUTHOR_NAME="Rowcommit regression", GIT_AUTHOR_EMAIL="rowcommit@example.invalid",
            GIT_COMMITTER_NAME="Rowcommit regression", GIT_COMMITTER_EMAIL="rowcommit@example.invalid",
            GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_COUNT="3",
            GIT_CONFIG_KEY_0="core.autocrlf", GIT_CONFIG_VALUE_0="false",
            GIT_CONFIG_KEY_1="commit.gpgsign", GIT_CONFIG_VALUE_1="false",
            GIT_CONFIG_KEY_2="core.hooksPath", GIT_CONFIG_VALUE_2=str(hooks), GIT_TERMINAL_PROMPT="0")
        self.git("init", "-q", "-b", "main")
        (self.repo / "LEDGER.md").write_bytes(b"base\n")
        (self.repo / "FOREIGN.md").write_bytes(b"foreign base\n")
        self.git("add", "LEDGER.md", "FOREIGN.md")
        self.git("commit", "-q", "-m", "base")
        (self.repo / "LEDGER.md").write_bytes(b"base\nforeign staged\n")
        (self.repo / "FOREIGN.md").write_bytes(b"foreign staged\n")
        self.git("add", "LEDGER.md", "FOREIGN.md")
        (self.repo / "LEDGER.md").write_bytes(b"base\nforeign staged\nforeign working\n")
        (self.repo / "FOREIGN.md").write_bytes(b"foreign working\n")
        (self.repo / "OWNED.md").write_bytes(b"owned\r\n")
        self.spec, self.message = self.root / "spec.json", self.root / "message.txt"
        self.message.write_text("isolated regression\n", encoding="utf-8")

    def git(self, *args):
        result = subprocess.run(["git", "-C", str(self.repo), *args], env=self.env,
            capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        return result.stdout

    def snapshot(self):
        return (self.git("rev-parse", "HEAD"), (self.repo / ".git/index").read_bytes(),
            {name: (self.repo / name).read_bytes() for name in ("LEDGER.md", "FOREIGN.md", "OWNED.md")})

    def invoke(self, rows, *, missing_message=False):
        self.spec.write_text(json.dumps(dict(whole=["OWNED.md"], rows=rows)), encoding="utf-8")
        return subprocess.run([sys.executable, "-I", "-B", str(TOOL), str(self.repo), str(self.spec),
            str(self.root / "absent-message.txt" if missing_message else self.message)],
            env=self.env, capture_output=True, timeout=15)

    def assert_no_private_index(self):
        self.assertEqual(list(self.temp.iterdir()), [], "Temporary private index directory leaked")

    def test_success_removes_index_and_preserves_foreign_staged_and_working_bytes(self):
        before = self.snapshot()
        result = self.invoke([dict(path="LEDGER.md", after=None, text="owned row")])
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
        self.assertEqual(self.git("rev-parse", "HEAD~1"), before[0])
        self.assertEqual(self.git("diff", "--name-only", "HEAD~1", "HEAD").splitlines(),
            [b"LEDGER.md", b"OWNED.md"])
        self.assertEqual(self.git("show", "HEAD:LEDGER.md"), b"base\nowned row\n")
        self.assertEqual(self.git("show", "HEAD:OWNED.md"), b"owned\n")
        self.assertEqual(self.git("show", "HEAD:FOREIGN.md"), b"foreign base\n")
        self.assertEqual(self.git("show", ":FOREIGN.md"), b"foreign staged\n")
        self.assertEqual((self.repo / "FOREIGN.md").read_bytes(), before[2]["FOREIGN.md"])
        self.assertEqual(self.git("show", ":LEDGER.md"), b"base\nforeign staged\nowned row\n")
        self.assertEqual((self.repo / "LEDGER.md").read_bytes(), before[2]["LEDGER.md"] + b"owned row\n")
        self.assert_no_private_index()

    def test_missing_anchor_system_exit_removes_index_without_mutating_shared_state(self):
        before = self.snapshot()
        result = self.invoke([dict(path="LEDGER.md", after="absent anchor", text="owned row")])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"anchor found 0 times", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_private_index()

    def test_git_failure_system_exit_removes_index_without_mutating_shared_state(self):
        before = self.snapshot()
        result = self.invoke([dict(path="LEDGER.md", after=None, text="owned row")], missing_message=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"git commit-tree", result.stderr)
        self.assertEqual(self.snapshot(), before)
        self.assert_no_private_index()


if __name__ == "__main__":
    unittest.main()
