"""Fresh bounded output census; no directory/stat cache survives a check.

Callers retain their existing owned/disjoint/protected-input path validation.
Each entry receives a current-by-name no-follow stat, not just cached Find
metadata. The census is not an atomic snapshot or hostile-race guarantee.
Returned bytes preserve the existing cluster-rounded logical-length estimate;
they do not measure filesystem metadata, alternate streams or sparse allocation.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import stat


def need(value, message):
    if not value:
        raise RuntimeError(message)


@dataclass(frozen=True)
class OutputLimits:
    file_budget: int
    output_budget: int
    log_budget: int = 8*2**20
    extended: bool = False

    def __post_init__(self):
        need(type(self.file_budget) is int and 0 < self.file_budget <= 768,
             "Reviewed bounded entry budget required")
        need(type(self.output_budget) is int and 0 < self.output_budget <= 96*2**20,
             "Reviewed bounded output budget required")
        need(type(self.log_budget) is int and 0 < self.log_budget <= 8*2**20
             and type(self.extended) is bool, "Reviewed bounded native log/scope policy required")


@dataclass(frozen=True)
class Census:
    allocated_bytes: int
    entries: int
    files: int
    directories: int
    scans: int


class FreshOutputCensus:
    """Reusable fixed inputs; local counters and a complete traversal each call."""
    def __init__(self, out, scratch, unit, limits, *, scandir=None, fresh_stat=None):
        need(type(unit) is int and 0 < unit <= 2**20,
             "Actual bounded allocation unit required")
        need(type(limits) is OutputLimits, "Explicit reviewed census policy required")
        self.roots = tuple(os.fspath(Path(path)) for path in (out, scratch))
        need(all(Path(path).is_absolute() for path in self.roots),
             "Caller-validated absolute output roots required")
        self.logs = tuple(os.fspath(Path(out).parent/name) for name in ("stdout.log", "stderr.log"))
        self.unit, self.limits = unit, limits
        self.scandir = os.scandir if scandir is None else scandir
        self.fresh_stat = os.stat if fresh_stat is None else fresh_stat

    @staticmethod
    def _classify(value):
        need(not stat.S_ISLNK(value.st_mode)
             and not getattr(value, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
             and not getattr(value, "st_reparse_tag", 0),
             "Owned output cannot contain links or reparse points")
        if stat.S_ISDIR(value.st_mode):
            return "directory"
        need(stat.S_ISREG(value.st_mode), "Owned output has an unsupported entry kind")
        need(type(value.st_size) is int and value.st_size >= 0, "Nonnegative file size required")
        return "file"

    def _rounded(self, size):
        return ((size+self.unit-1)//self.unit)*self.unit

    def check(self, *, reserve=2*2**20):
        need(type(reserve) is int and reserve >= 0, "Nonnegative exact report reserve required")
        total = entries = files = directories = scans = 0
        pending = list(self.roots)
        while pending:
            directory = pending.pop()
            need(self._classify(self.fresh_stat(directory, follow_symlinks=False)) == "directory",
                 "Owned output root or directory is missing or changed kind")
            scans += 1
            with self.scandir(directory) as stream:
                for entry in stream:
                    entries += 1
                    need(entries <= self.limits.file_budget, "Fixed-film output file count exceeded"
                         if self.limits.extended else "Single-film output file count exceeded")
                    kind = self._classify(entry.stat(follow_symlinks=False))
                    current = self.fresh_stat(entry.path, follow_symlinks=False)
                    need(self._classify(current) == kind, "Output entry changed kind during census")
                    if kind == "directory":
                        directories += 1
                        pending.append(entry.path)
                    else:
                        files += 1
                        total += self._rounded(current.st_size)
        for log in self.logs:
            try:
                current = self.fresh_stat(log, follow_symlinks=False)
            except FileNotFoundError:
                continue
            need(self._classify(current) == "file" and current.st_size <= self.limits.log_budget,
                 "Owned single-film native log exceeds8MiB")
            total += self._rounded(current.st_size)
        need(total+reserve <= self.limits.output_budget, "Fixed-film allocated output exceeds reviewed bound"
             if self.limits.extended else "Single-film allocated output exceeds64MiB")
        return Census(total, entries, files, directories, scans)
