"""Fixed experiment scopes; no CLI ranges, repacking or quality changes."""
from dataclasses import dataclass
import hashlib


def need(value, message):
    if not value: raise RuntimeError(message)


@dataclass(frozen=True)
class FilmScope:
    name: str = "first-original-film"

    def __post_init__(self):
        need(self.name in ("first-original-film", "all-original-phase96", "paired-transport-8-20", "same-staged-film8"), "Reviewed fixed film scope required")

    @classmethod
    def first(cls): return cls()

    @classmethod
    def phase(cls): return cls("all-original-phase96")

    @classmethod
    def transport(cls): return cls("paired-transport-8-20")

    @classmethod
    def repeat_control(cls): return cls("same-staged-film8")

    @property
    def full_phase(self): return self.name == "all-original-phase96"

    @property
    def paired_transport(self): return self.name == "paired-transport-8-20"

    @property
    def same_staged(self): return self.name == "same-staged-film8"

    @property
    def extended(self): return self.name != "first-original-film"

    @property
    def indices(self): return (8,) if self.same_staged else (8,20) if self.paired_transport else tuple(range(24)) if self.full_phase else (0,)

    @property
    def repeats(self): return 2 if self.paired_transport else 1

    @property
    def render_count(self): return len(self.indices)*self.repeats

    @property
    def retains_first_hdr(self): return not (self.paired_transport or self.same_staged)

    @property
    def packet_budget(self): return (32 if self.extended else 13)*2**20

    @property
    def output_budget(self): return (96 if self.extended else 64)*2**20

    @property
    def file_budget(self): return 768 if self.extended else 128


def field_receipt(np, plan, fields):
    """Hash borrowed arrays without retaining arrays or copying their payloads."""
    values = dict(zip(("rgba", "aid", "weight", "team"), fields))
    need(len(values) == len(fields) == 4, "Exactly seven native float32 channels required")
    rows = {}
    for key, array in values.items():
        shape = (plan.height, plan.width, 4) if key == "rgba" else (plan.height, plan.width)
        need(type(array) is np.ndarray and array.dtype == np.float32 and array.shape == shape
            and array.flags.c_contiguous and not array.flags.writeable and np.isfinite(array).all(),
            "Actual immutable finite float32 HDR/AOV film required")
        rows[key] = dict(shape=list(shape), dtype=array.dtype.str, bytes=array.nbytes,
            sha256=hashlib.sha256(array).hexdigest(), minimum=float(array.min()), maximum=float(array.max()))
    need(sum(a.nbytes for a in values.values()) <= 28*2**20, "Raw film exceeds seven float32 channels")
    return rows
