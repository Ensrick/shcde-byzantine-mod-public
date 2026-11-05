"""Small source-only controls; no exporter/native activation or pressure files."""
from pathlib import Path
import os
import stat
import tempfile
from types import SimpleNamespace as NS
import unittest

import ast
import hashlib
import subprocess


def load_baseline():
    root = Path(__file__).resolve().parents[2]
    reference = "401b5f35e05ed7805d43d3fd801ec1d82dd58891"
    relative = "runtime/cataphract-fast-export-20261102/catalogue_slice_probe.py"
    scope_path = "runtime/cataphract-fast-export-20261102/catalogue_film_scope.py"
    def read(path):
        return subprocess.check_output(["git", "-C", str(root), "show", reference+":"+path],
            timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    raw, scope_raw = read(relative), read(scope_path)
    chosen = []
    for node in ast.parse(raw).body:
        if isinstance(node, ast.FunctionDef) and node.name in ("need", "check_output"):
            chosen.append(node)
        elif isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Tuple) and any(isinstance(e, ast.Name) and e.id == "MAX_OUTPUT_BYTES" for e in t.elts)
                for t in node.targets):
            chosen.append(node)
    namespace = {"Path": Path}
    exec(compile(scope_raw, scope_path, "exec"), namespace)
    exec(compile(ast.Module(body=chosen, type_ignores=[]), relative, "exec"), namespace)
    return namespace, dict(source_ref=reference, source_sha256=hashlib.sha256(raw).hexdigest())

from output_census import FreshOutputCensus, OutputLimits

HERE = Path(__file__).resolve().parent


def metadata(size=1, kind=stat.S_IFREG, attributes=0):
    return NS(st_mode=kind, st_size=size, st_file_attributes=attributes, st_reparse_tag=0)


class Stream:
    def __init__(self, entries):
        self.entries, self.closed = entries, False
    def __enter__(self):
        return iter(self.entries)
    def __exit__(self, *ignored):
        self.closed = True


class CensusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline, cls.pin = load_baseline()

    def setUp(self):
        fixture = HERE.parents[1]/"_work/cataphract-fast-export-20261102/output_census_source/fixtures"
        fixture.mkdir(exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix="test-", dir=fixture)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.out, self.scratch = self.root/"out", self.root/"scratch"
        self.out.mkdir(); self.scratch.mkdir()

    def census(self, **options):
        return FreshOutputCensus(self.out, self.scratch, options.pop("unit", 4096),
            options.pop("limits", OutputLimits(768, 96*2**20)), **options)

    def test_exact_historical_function_equality_on_nested_unicode_and_cluster_boundaries(self):
        sub = self.out/"nested-é"
        sub.mkdir()
        for ordinal, size in enumerate((0, 1, 4095, 4096, 4097)):
            (sub/str(ordinal)).write_bytes(b"x"*size)
        (self.scratch/"zero").write_bytes(b"")
        (self.root/"stdout.log").write_bytes(b"one")
        (self.root/"stderr.log").write_bytes(b"")
        for unit in (1, 4096, 2**20):
            old = self.baseline["check_output"](self.out, self.scratch, unit,
                reserve=0, scope=self.baseline["FilmScope"].phase())
            new = self.census(unit=unit).check(reserve=0)
            self.assertEqual(new.allocated_bytes, old)
            self.assertEqual((new.entries, new.files, new.directories), (7, 6, 1))

    def test_reusable_instance_reopens_after_append_create_truncate_and_delete(self):
        path = self.out/"one"
        path.write_bytes(b"x")
        census = self.census(unit=1)
        self.assertEqual(census.check(reserve=0).allocated_bytes, 1)
        with path.open("ab") as stream: stream.write(b"more")
        extra = self.scratch/"two"; extra.write_bytes(b"new")
        self.assertEqual(census.check(reserve=0).allocated_bytes, 8)
        path.write_bytes(b""); extra.unlink()
        self.assertEqual(census.check(reserve=0).allocated_bytes, 0)

    def test_same_pass_growth_uses_current_by_name_size(self):
        path = self.out/"grew"
        path.write_bytes(b"x"*4097)
        stale_entry = NS(path=str(path), stat=lambda **ignored: metadata(size=0))
        def scan(directory):
            return Stream([stale_entry] if directory == str(self.out) else [])
        limits = OutputLimits(128, 4096)
        with self.assertRaisesRegex(RuntimeError, "allocated"):
            self.census(limits=limits, scandir=scan).check(reserve=0)

    def test_real_new_find_iterator_observes_growth_while_old_entry_can_be_cached(self):
        path = self.out/"changing"; path.write_bytes(b"x")
        with os.scandir(self.out) as stream:
            old_entry = next(stream)
            before = old_entry.stat(follow_symlinks=False).st_size
        path.write_bytes(b"updated")
        self.assertEqual(old_entry.stat(follow_symlinks=False).st_size, before)
        new = self.census(unit=1).check(reserve=0)
        self.assertEqual(new.allocated_bytes, len(b"updated"))

    def test_128_and_768_limits_include_directories_and_stop_before_over_budget_metadata(self):
        for limit in (128, 768):
            calls, requested = [], limit
            def rows():
                for i in range(requested):
                    calls.append(i)
                    yield NS(path=str(self.out/str(i)), stat=lambda **ignored: metadata())
            def scan(directory):
                return Stream(rows() if directory == str(self.out) else [])
            def fresh(path, **ignored):
                if path in (str(self.out), str(self.scratch)):
                    return metadata(kind=stat.S_IFDIR)
                if path.endswith(".log"): raise FileNotFoundError(path)
                return metadata()
            census = self.census(unit=1, limits=OutputLimits(limit, 96*2**20),
                scandir=scan, fresh_stat=fresh)
            exact = census.check(reserve=0)
            self.assertEqual((exact.entries, exact.files, exact.allocated_bytes), (limit, limit, limit))
            self.assertEqual(len(calls), limit)
            calls.clear(); requested = limit+1
            with self.assertRaisesRegex(RuntimeError, "file count"):
                census.check(reserve=0)
            self.assertEqual(len(calls), limit+1)
        (self.out/"counts-as-entry").mkdir()
        self.assertEqual(self.census().check(reserve=0).entries, 1)

    def test_log_and_allocated_reserve_caps_without_large_files(self):
        (self.out/"onebyte").write_bytes(b"x")
        with self.assertRaisesRegex(RuntimeError, "allocated"):
            self.census(unit=2**20, limits=OutputLimits(128, 2**19)).check(reserve=0)
        with self.assertRaisesRegex(RuntimeError, "allocated"):
            self.census(limits=OutputLimits(128, 4096)).check(reserve=1)
        def fresh(path, **options):
            if path.endswith("stdout.log"):
                return metadata(size=8*2**20+1)
            return os.stat(path, **options)
        with self.assertRaisesRegex(RuntimeError, "native log"):
            self.census(fresh_stat=fresh).check(reserve=0)

    def test_bad_policy_units_and_reserves_refuse(self):
        for unit in (False, 0, -1, 2**20+1, 4096.):
            with self.assertRaises(RuntimeError): self.census(unit=unit)
        for reserve in (False, -1, 1.):
            with self.assertRaises(RuntimeError): self.census().check(reserve=reserve)

    def test_reparse_or_symlink_metadata_refuses_before_recursion(self):
        for kind, attributes in ((stat.S_IFDIR, 0x400), (stat.S_IFREG, 0x400), (stat.S_IFLNK, 0)):
            scans = []
            entry = NS(path=str(self.out/"link"), stat=lambda **ignored: metadata(kind=kind, attributes=attributes))
            def scan(directory):
                scans.append(directory)
                return Stream([entry] if directory == str(self.out) else [])
            with self.assertRaisesRegex(RuntimeError, "links or reparse"):
                self.census(scandir=scan).check(reserve=0)
            self.assertNotIn(entry.path, scans)

    def test_root_and_log_reparse_errors_or_wrong_kind_are_not_ignored(self):
        for selected in (str(self.out), str(self.root/"stdout.log")):
            def fresh(path, **options):
                if path == selected:
                    return metadata(kind=stat.S_IFDIR if path == str(self.out) else stat.S_IFREG, attributes=0x400)
                return os.stat(path, **options)
            with self.assertRaisesRegex(RuntimeError, "links or reparse"):
                self.census(fresh_stat=fresh).check(reserve=0)
        self.scratch.rmdir()
        with self.assertRaises(FileNotFoundError): self.census().check(reserve=0)
        self.scratch.write_bytes(b"x")
        with self.assertRaisesRegex(RuntimeError, "root or directory"):
            self.census().check(reserve=0)

    def test_open_iteration_and_entry_stat_errors_propagate_and_close_iterators(self):
        def cannot_open(path): raise PermissionError("open refused")
        with self.assertRaisesRegex(PermissionError, "open refused"):
            self.census(scandir=cannot_open).check(reserve=0)
        def broken_rows():
            raise OSError("enumeration refused")
            yield
        stream = Stream(broken_rows())
        with self.assertRaisesRegex(OSError, "enumeration refused"):
            self.census(scandir=lambda path: stream).check(reserve=0)
        self.assertTrue(stream.closed)
        def broken_stat(**ignored): raise FileNotFoundError("entry vanished")
        stream = Stream([NS(path="vanished", stat=broken_stat)])
        with self.assertRaisesRegex(FileNotFoundError, "entry vanished"):
            self.census(scandir=lambda path: stream).check(reserve=0)
        self.assertTrue(stream.closed)


if __name__ == "__main__":
    unittest.main()
