"""Tiny source/package guard fixtures; no builds, conversion, install or native launch."""
from pathlib import Path
import ast
import copy
from contextlib import ExitStack, contextmanager, redirect_stdout
import errno
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock


HERE = Path(__file__).resolve().parent
REF = "1" * 40
EXTERNAL = (
    "runtime/troop-dds-20261012/loader/DdsHeader.cs",
    "runtime/troop-dds-20261012/loader/DdsTexture.cs",
    "runtime/troop-dds-20261012/loader/ArtEvidence.cs",
    "runtime/troop-dds-20261012/loader/ArtTimeCapability.cs",
    "runtime/startup-hash-20261012/FastHash.cs",
)
REJECTED = (ValueError, AssertionError, RuntimeError)


def load_release():
    spec = importlib.util.spec_from_file_location("cat_first_test_release_guard_tests", HERE / "release.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def project(links=EXTERNAL, *, dds=True):
    definitions = "<DefineConstants>$(DefineConstants);CAT_DDS</DefineConstants>" if dds else ""
    items = ['<Compile Include="src\\*.cs" />']
    for relative in links:
        include = "../" + relative.removeprefix("runtime/")
        items.append('<Compile Include="' + include + '" Link="qualified/' + Path(relative).name + '" />')
    return ("<Project><PropertyGroup><Version>" + ("0.1.1" if dds else "0.1.0")
            + "</Version>" + definitions + "</PropertyGroup><ItemGroup>"
            + "".join(items) + "</ItemGroup></Project>").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_file(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def source_contract():
    path = HERE.parent / "cataphract-dds-20261103/bank.py"
    name = "_cat_dds_release_test_original_bank"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class TinyConversion:
    """Real marker/frame-identity methods; fake source admission and codec bytes.

    All 106 proofs and 12032 identities are small metadata. No accepted art is
    copied, and the fake payloads make no header, codec or visual-quality claim.
    """
    ACTIONS = (
        ("mace_walk", 128), ("lance_walk", 128), ("mace_canter", 128), ("lance_canter", 128),
        ("mace_rest", 72), ("lance_rest", 72), ("mace_rare_rest", 72), ("lance_rare_rest", 72),
        ("medium_lance", 50), ("downward_lance", 50), ("mace_melee", 36),
        ("mace_cheer", 90), ("lance_cheer", 90), ("mace_death", 97),
        ("mace_arrow_death", 97), ("lance_death", 97), ("lance_arrow_death", 97),
    )

    def __init__(self, root, subject):
        self.root, self.subject = Path(root), subject
        self.art = self.root / "art"
        self.art.mkdir(parents=True)
        contract = source_contract()
        self.bank = contract.SourceBank.__new__(contract.SourceBank)
        bank = self.bank
        bank.directory = self.root / "fake-original"
        bank.inventory, bank.actions, bank.pages = {}, {}, {}
        bank.baseline = {key: {"sha256": value} for key, value in (
            ("inventory", subject.SOURCE_INVENTORY), ("release", "2" * 64), ("frozen", "3" * 64))}
        self.proofs, self.page_rows, self.output_rows = {}, [], {}
        for ordinal, (action, phases) in enumerate(self.ACTIONS):
            count = 7 if ordinal < 4 else 6
            table = "slot\talt\tpage\tx\ty\tw\th\tpivot_x\tpivot_y\tppu\n" + "".join(
                f"{slot}\t0\t{slot % count}\t0\t0\t1\t1\t0\t0\t64\n" for slot in range(phases * 8))
            name = action + "/frames.tsv"
            bank.inventory[name] = self.payload(bank.directory / name, table.encode())
            self.output_rows[name] = self.payload(self.art / name, table.encode())
            bank.actions[action] = {"frames_sha256": bank.inventory[name], "receipt": {
                "source": {"phases": phases}, "pages": [{"page": number} for number in range(count)]}}
            for number in range(count):
                page = contract.Page(action, number, 4, 4,
                    digest(f"original:{action}:{number}".encode()), digest(f"original-mask:{action}:{number}".encode()))
                key = action, number
                bank.pages[key] = page
                records = []
                for mask, old in ((False, page.colour_sha), (True, page.mask_sha)):
                    source = page.relative(mask)
                    bank.inventory[source] = old
                    target = source.replace(".png", ".dds")
                    new = self.payload(self.art / target, b"fake-codec-boundary:" + target.encode())
                    self.output_rows[target] = new
                    records.append(dict(source=source, target=target, oldSHA256=old, newSHA256=new,
                        format="BC7_UNORM", width=4, height=4))
                frames = [dict(passed=True, slot=slot, alternate=alternate, page=number)
                          for slot, alternate in sorted(bank.page_slots(page))]
                proof = dict(passed=True, selected_page=dict(action=action, page=number, width=4, height=4),
                    records=records, frames=frames, frames_checked=len(frames))
                self.proofs[key] = proof
                path = self.root / "proofs" / action / f"page{number}.json"
                json_file(path, proof)
                self.page_rows.append(dict(action=action, page=number, frames_checked=len(frames),
                    pair_seconds=0, proof=dict(file=str(path), sha256=subject.sha(path), bytes=path.stat().st_size)))
        for name in ("catalog.tsv", "units.sha256"):
            raw = ("fake-accepted-metadata:" + name).encode()
            bank.inventory[name] = self.payload(bank.directory / name, raw)
            self.output_rows[name] = self.payload(self.art / name, raw)
        source = dict(files=231, PNGs=212, actions=17, frames=12032, pairs=106,
            bytes=0, source_inventory_sha256=subject.SOURCE_INVENTORY)
        bank.verify = lambda: dict(source)  # Explicit accepted-source boundary; marker() is real.
        self.shader = dict(proof_file="controlled-shader-proof", proof_sha256="4" * 64,
            asset=dict(path="controlled-native-asset", bytes=1, sha256="5" * 64), program_sha256=contract.Q[3])
        self.result = dict(schema="cat-first-test-dds-pair-pilot/1", complete=True, errors=[], source_ref=REF,
            source_bank_before=source, source_bank_after=copy.deepcopy(source),
            native_shader_before=copy.deepcopy(self.shader), native_shader_after=copy.deepcopy(self.shader),
            full=dict(mode="all", passed=True, bank_published=True, pairs_completed=106, pairs_required=106,
                frames_checked=12032, pages=self.page_rows), bank=dict(complete=True, directory=str(self.art),
                files=233, DDS_pages=212, pairs=106, actions=17, frames=12032, page_proofs=106))
        self.path = self.root / "RESULT.json"
        self.seal()

    @staticmethod
    def payload(path, raw):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return digest(raw)

    def seal(self):
        marker = self.bank.marker(self.proofs)
        self.output_rows["dds-bank.tsv"] = self.payload(self.art / "dds-bank.tsv", marker)
        inventory = "".join(value + "\t" + name + "\n" for name, value in sorted(self.output_rows.items()))
        inventory_sha = self.payload(self.art / "sha256.tsv", inventory.encode())
        self.result["bank"].update(marker_sha256=digest(marker), inventory_sha256=inventory_sha,
            payload_bytes=sum(path.stat().st_size for path in self.art.rglob("*") if path.is_file()))
        self.save()

    def save(self):
        json_file(self.path, self.result)

    def changed_proof(self, mutate):
        row = self.page_rows[0]["proof"]
        path = Path(row["file"])
        proof = json.loads(path.read_text())
        mutate(proof)
        json_file(path, proof)
        row.update(sha256=self.subject.sha(path), bytes=path.stat().st_size)
        self.save()

    def verify(self):
        module = SimpleNamespace(SourceBank=lambda root, baseline: self.bank)
        with mock.patch.object(self.subject, "load_dds_contract", return_value=(module, {})), \
                mock.patch.object(self.subject, "verify_conversion_sources"), \
                mock.patch.object(self.subject, "native_shader", return_value=self.shader):
            return self.subject.verify_dds_conversion(self.path)


class CompilerSourceGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def links(self, content):
        with mock.patch.object(self.subject, "git", return_value=content) as git:
            result = self.subject.compiler_links(REF)
        git.assert_called_once_with("show", REF + ":runtime/cataphract-test/CataphractTest.csproj")
        return result

    def test_import_does_not_parse_cli_or_run_a_child(self):
        with mock.patch("argparse.ArgumentParser.parse_args", side_effect=AssertionError("CLI ran on import")), \
                mock.patch("subprocess.run", side_effect=AssertionError("Child ran on import")), \
                mock.patch("subprocess.check_output", side_effect=AssertionError("Child ran on import")):
            load_release()

    def test_exact_dds_compile_sources_are_closed(self):
        self.assertEqual(tuple(self.subject.QUALIFIED_EXTERNAL), EXTERNAL)
        self.assertEqual(self.links(project()), EXTERNAL)

    def test_legacy_project_without_external_links_stays_empty(self):
        self.assertEqual(self.links(project((), dds=False)), ())

    def test_missing_qualified_link_refuses(self):
        with self.assertRaises(REJECTED):
            self.links(project(EXTERNAL[:-1]))

    def test_duplicate_qualified_link_refuses(self):
        with self.assertRaises(REJECTED):
            self.links(project(EXTERNAL + EXTERNAL[:1]))

    def test_external_link_without_feature_refuses(self):
        with self.assertRaises(REJECTED):
            self.links(project(dds=False))

    def test_unapproved_external_paths_refuse(self):
        for relative in ("runtime/troop-dds-20261012/loader/Other.cs", "runtime/startup-hash-20261012/*.cs",
                         "runtime/../../outside.cs", "runtime/$(OtherSource)/Code.cs"):
            with self.subTest(relative=relative), self.assertRaises(REJECTED):
                self.links(project(EXTERNAL + (relative,)))

    def test_binary_inputs_pin_shipping_and_each_exact_link(self):
        with mock.patch.object(self.subject, "compiler_links", return_value=EXTERNAL) as links, \
                mock.patch.object(self.subject, "committed") as committed:
            self.subject.binary_inputs(REF)
        links.assert_called_once_with(REF)
        self.assertEqual(committed.call_args_list, [mock.call(path, REF) for path in (
            "runtime/cataphract-test/src", "runtime/cataphract-test/CataphractTest.csproj",
            "runtime/cataphract-test/info.json", *EXTERNAL)])

    def test_legacy_binary_inputs_keep_original_shipping_domain(self):
        with mock.patch.object(self.subject, "compiler_links", return_value=()), \
                mock.patch.object(self.subject, "committed") as committed:
            self.subject.binary_inputs(REF)
        self.assertEqual(committed.call_args_list, [mock.call(path, REF) for path in (
            "runtime/cataphract-test/src", "runtime/cataphract-test/CataphractTest.csproj",
            "runtime/cataphract-test/info.json")])


class ConversionGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-dds-test-")
        self.addCleanup(self.temporary.cleanup)
        self.fixture = TinyConversion(Path(self.temporary.name), self.subject)

    def test_complete_tiny_bank_reuses_real_original_marker(self):
        bank, result, rows, receipt = self.fixture.verify()
        self.assertIs(bank, self.fixture.bank)
        self.assertEqual(result["full"]["frames_checked"], 12032)
        self.assertEqual(len(bank.pages), 106)
        self.assertEqual(len(rows), 233)
        self.assertEqual(sum(name.endswith(".dds") for name in rows), 212)
        self.assertEqual(receipt["source_inventory_sha256"], self.subject.SOURCE_INVENTORY)
        self.assertFalse(receipt["actual_game_or_Unity_verified"])
        self.assertEqual(receipt["result_sha256"], self.subject.sha(self.fixture.path))
        self.assertLess(sum(p.stat().st_size for p in self.fixture.root.rglob("*") if p.is_file()), 4 * 2**20)

    def test_partial_and_failed_conversion_refuse(self):
        original = copy.deepcopy(self.fixture.result)
        for key, value in (("complete", False), ("errors", ["controlled failure"])):
            with self.subTest(field=key):
                self.fixture.result = copy.deepcopy(original)
                self.fixture.result[key] = value
                self.fixture.save()
                with self.assertRaises(REJECTED):
                    self.fixture.verify()

    def test_every_full_coverage_count_is_required(self):
        original = copy.deepcopy(self.fixture.result)
        for section, field in (("full", "pairs_completed"), ("full", "pairs_required"),
                               ("full", "frames_checked"), ("bank", "files"), ("bank", "DDS_pages"),
                               ("bank", "pairs"), ("bank", "actions"), ("bank", "frames"), ("bank", "page_proofs")):
            with self.subTest(section=section, field=field):
                self.fixture.result = copy.deepcopy(original)
                self.fixture.result[section][field] -= 1
                self.fixture.save()
                with self.assertRaises(REJECTED):
                    self.fixture.verify()

    def test_source_bank_and_shader_bookend_drift_refuse(self):
        original = copy.deepcopy(self.fixture.result)
        for section, field in (("source_bank_after", "frames"), ("native_shader_after", "program_sha256")):
            with self.subTest(section=section):
                self.fixture.result = copy.deepcopy(original)
                self.fixture.result[section][field] = "changed"
                self.fixture.save()
                with self.assertRaises(REJECTED):
                    self.fixture.verify()

    def test_changed_current_shader_refuses_even_when_recorded_bookends_agree(self):
        self.fixture.shader["program_sha256"] = "6" * 64
        with self.assertRaises(REJECTED):
            self.fixture.verify()

    def test_changed_proof_payload_refuses_before_marker(self):
        path = Path(self.fixture.page_rows[0]["proof"]["file"])
        path.write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "proof changed"):
            self.fixture.verify()

    def test_resealed_proof_with_missing_original_frame_identity_refuses(self):
        def remove_frame(proof):
            proof["frames"].pop()
            proof["frames_checked"] -= 1
        self.fixture.changed_proof(remove_frame)
        with self.assertRaisesRegex(ValueError, "slot/alternate"):
            self.fixture.verify()

    def test_resealed_proof_with_changed_original_source_digest_refuses(self):
        self.fixture.changed_proof(lambda proof: proof["records"][0].update(oldSHA256="9" * 64))
        with self.assertRaisesRegex(ValueError, "record source"):
            self.fixture.verify()

    def test_duplicate_page_identity_refuses(self):
        self.fixture.result["full"]["pages"][-1] = copy.deepcopy(self.fixture.page_rows[0])
        self.fixture.save()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.fixture.verify()

    def test_proof_cannot_point_outside_owned_proof_root(self):
        row = self.fixture.page_rows[0]["proof"]
        outside = self.fixture.root / "outside-proof.json"
        outside.write_bytes(Path(row["file"]).read_bytes())
        row["file"] = str(outside)
        self.fixture.save()
        with self.assertRaisesRegex(ValueError, "escaped root"):
            self.fixture.verify()

    def test_bank_directory_cannot_escape_result_sibling(self):
        self.fixture.result["bank"]["directory"] = str(self.fixture.root / "other-art")
        self.fixture.save()
        with self.assertRaisesRegex(ValueError, "escaped"):
            self.fixture.verify()

    def test_changed_payload_or_unlisted_file_refuses(self):
        path = self.fixture.art / self.fixture.proofs[next(iter(self.fixture.proofs))]["records"][0]["target"]
        original = path.read_bytes()
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "payload changed"):
            self.fixture.verify()
        path.write_bytes(original)
        (self.fixture.art / "undeclared.txt").write_bytes(b"extra")
        with self.assertRaisesRegex(ValueError, "Unknown or missing"):
            self.fixture.verify()

    def test_inventory_cannot_substitute_accepted_metadata(self):
        self.fixture.output_rows["units.sha256"] = self.fixture.payload(self.fixture.art / "units.sha256", b"other-unit")
        self.fixture.seal()
        with self.assertRaisesRegex(ValueError, "domain differs"):
            self.fixture.verify()

    def test_inventory_cannot_escape_art(self):
        inventory = self.fixture.art / "sha256.tsv"
        raw = inventory.read_text()
        name = next(iter(self.fixture.output_rows))
        raw = raw.replace("\t" + name + "\n", "\t../outside.bin\n", 1)
        inventory.write_text(raw)
        self.fixture.result["bank"]["inventory_sha256"] = self.subject.sha(inventory)
        self.fixture.save()
        with self.assertRaisesRegex(ValueError, "Unsafe relative"):
            self.fixture.verify()


class NativeShaderGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-shader-test-")
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.asset = root / "controlled-native-asset"
        self.asset.write_bytes(b"controlled-native-shader-boundary")
        asset = dict(path=str(self.asset), bytes=self.asset.stat().st_size, sha256=self.subject.sha(self.asset))
        self.proof = dict(passed=True, selectedShaderName="Unlit/TeamColour", matchingShaderCount=1,
            completeTypetreeEqualsPreserved=True, decompressedProgramEqualsPreserved=True,
            assetBefore=asset, assetEnd=copy.deepcopy(asset),
            decompressedProgramSHA256="0f57fdd37ba17c4f729fc3342ba8719e625e544a3728cf487b33b20c1994e78a")
        self.path = root / "proof.json"
        self.bank = SimpleNamespace(baseline={"shader_proof": {}}, pinned=lambda row: self.path)

    def test_exact_current_asset_and_shader_proof_bind(self):
        json_file(self.path, self.proof)
        row = self.subject.native_shader(self.bank)
        self.assertEqual(row["asset"], self.proof["assetBefore"])
        self.assertEqual(row["proof_sha256"], self.subject.sha(self.path))

    def test_replaced_asset_refuses_without_rewriting_accepted_proof(self):
        json_file(self.path, self.proof)
        self.asset.write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "asset changed"):
            self.subject.native_shader(self.bank)

    def test_unpassed_nonunique_or_changed_program_proof_refuses(self):
        for field, value in (("passed", False), ("matchingShaderCount", 2),
                             ("decompressedProgramSHA256", "0" * 64), ("completeTypetreeEqualsPreserved", False)):
            with self.subTest(field=field):
                proof = copy.deepcopy(self.proof)
                proof[field] = value
                json_file(self.path, proof)
                with self.assertRaisesRegex(ValueError, "program proof failed"):
                    self.subject.native_shader(self.bank)


class ConversionSourceGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-source-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        prefix = self.subject.DDS_SOURCE
        baseline = {"core": {"controlled": {"path": "runtime/troop-dds-20261012/conversion/controlled.py"}}}
        names = [prefix + "/" + name for name in ("convert.py", "bank.py", "full.py", "baseline.json")]
        names += ["runtime/cataphract-fast-export-20261102/assembly_probe.py",
                  "runtime/cataphract-fast-export-20261102/material_probe.py",
                  "runtime/cataphract-export-speed-20261029/system_probe.py",
                  baseline["core"]["controlled"]["path"]]
        self.sources = {name: (json.dumps(baseline).encode() if name.endswith("baseline.json")
                              else ("controlled-committed-source:" + name).encode()) for name in names}
        rows = {}
        for name, raw in self.sources.items():
            TinyConversion.payload(self.root / name, raw)
            rows[name] = dict(sha256=digest(raw), bytes=len(raw))
        self.result = dict(source_ref=REF, source_before=rows,
            source_after=copy.deepcopy(rows), source_after_seal=copy.deepcopy(rows))

    def git(self, *args):
        self.assertEqual(args[0], "show")
        self.assertTrue(args[1].startswith(REF + ":"))
        return self.sources[args[1].split(":", 1)[1]]

    def verify(self):
        with mock.patch.object(self.subject, "R", self.root), mock.patch.object(self.subject, "git", side_effect=self.git):
            self.subject.verify_conversion_sources(self.result)

    def test_exact_execution_source_domain_and_commit_bytes_bind(self):
        self.verify()

    def test_changed_source_seal_refuses(self):
        next(iter(self.result["source_after_seal"].values()))["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "bookends differ"):
            self.verify()

    def test_unlisted_execution_source_refuses(self):
        for key in ("source_before", "source_after", "source_after_seal"):
            self.result[key]["runtime/unknown.py"] = dict(sha256="0" * 64, bytes=1)
        with self.assertRaisesRegex(ValueError, "domain changed"):
            self.verify()

    def test_current_bytes_and_committed_bytes_are_both_required(self):
        name = next(name for name in self.sources if name.endswith("convert.py"))
        (self.root / name).write_bytes(b"changed-current")
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.verify()
        (self.root / name).write_bytes(self.sources[name])
        self.sources[name] = b"different-commit"
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.verify()


class ManagedResultGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-managed-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.export = self.root / "export"
        self.assembly = self.root / "controlled-fixture.dll"
        self.assembly.write_bytes(b"not-an-executable-managed-fixture-boundary")
        own = ("CataphractTest.csproj", "info.json", "src/ArtBank.cs", "src/CatDdsBank.cs", "src/Plugin.cs")
        self.sources = {name: ("controlled-committed-source:" + name).encode()
                        for name in (*EXTERNAL, *("runtime/cataphract-test/" + name for name in own))}
        self.other_sources = dict(self.sources)
        for name, raw in self.sources.items():
            TinyConversion.payload(self.export / name, raw)
        assembly_sha = digest(self.assembly.read_bytes())
        self.proof = dict(complete=True, managed_fixture_executed=True, exported_sources_preserved=True,
            persistent_environment_unchanged=True, source_inventory_sha256=self.subject.SOURCE_INVENTORY,
            source_ref=REF, shipping_contract=dict(shipping_CAT_DDS=True, shipping_assembly_version="0.1.1",
                shipping_package_metadata_version="0.1.1", qualified_compile_links=list(EXTERNAL)),
            source_sha256={name: digest(raw) for name, raw in self.sources.items()},
            commands=[dict(exit_code=0, command=["dotnet", "build", "controlled.csproj"]),
                      dict(exit_code=0, command=["dotnet", str(self.assembly)])],
            fixture=dict(complete=True, assemblySha256=assembly_sha), fixture_assembly_sha256=assembly_sha)
        self.path = self.root / "RESULT.json"

    def git(self, *args):
        self.assertEqual(args[0], "show")
        reference, name = args[1].split(":", 1)
        self.assertIn(reference, (REF, "2" * 40))
        return (self.sources if reference == REF else self.other_sources)[name]

    def verify(self):
        json_file(self.path, self.proof)
        with mock.patch.object(self.subject, "git", side_effect=self.git):
            return self.subject.verify_managed_result(self.path, REF, self.export)

    def test_source_bound_complete_result_preserves_native_limit(self):
        row = self.verify()
        self.assertEqual(row["source_ref"], REF)
        self.assertEqual(row["fixture_sha256"], self.subject.sha(self.assembly))
        self.assertFalse(row["actual_game_or_Unity_verified"])

    def test_different_commit_with_identical_compiler_closure_can_be_reused(self):
        self.proof["source_ref"] = "2" * 40
        row = self.verify()
        self.assertEqual(row["source_ref"], "2" * 40)
        self.assertEqual(row["shipping_source_ref"], REF)

    def test_different_recorded_commit_bytes_refuse(self):
        self.proof["source_ref"] = "2" * 40
        self.other_sources[EXTERNAL[0]] = b"other-committed-compiler-source"
        with self.assertRaises(REJECTED):
            self.verify()

    def test_failed_fixture_or_legacy_version_refuses(self):
        original = copy.deepcopy(self.proof)
        for section, field, value in ((None, "managed_fixture_executed", False),
                                      (None, "persistent_environment_unchanged", False),
                                      ("shipping_contract", "shipping_assembly_version", "0.1.0"),
                                      ("fixture", "complete", False)):
            with self.subTest(section=section, field=field):
                self.proof = copy.deepcopy(original)
                (self.proof if section is None else self.proof[section])[field] = value
                with self.assertRaises(REJECTED):
                    self.verify()

    def test_missing_external_source_and_mutated_executed_assembly_refuse(self):
        saved = self.proof["source_sha256"].pop(EXTERNAL[0])
        with self.assertRaisesRegex(ValueError, "closure incomplete"):
            self.verify()
        self.proof["source_sha256"][EXTERNAL[0]] = saved
        self.assembly.write_bytes(b"replacement")
        with self.assertRaisesRegex(ValueError, "assembly changed"):
            self.verify()


class ExplicitFormatCli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def test_qualify_defaults_to_legacy_png(self):
        with mock.patch.object(self.subject, "qualify") as qualify:
            self.subject.main(["qualify", "--ref", REF, "--out", "controlled-output"])
        self.assertEqual(qualify.call_args.args[0].art_format, "png")

    def test_dds_qualification_requires_explicit_format_selection(self):
        with mock.patch.object(self.subject, "qualify") as qualify:
            self.subject.main(["qualify", "--ref", REF, "--out", "controlled-output",
                               "--format", "dds", "--dds-check", "controlled-managed-RESULT.json"])
        options = qualify.call_args.args[0]
        self.assertEqual(options.art_format, "dds")
        self.assertEqual(str(options.dds_check), "controlled-managed-RESULT.json")

    def test_package_png_default_and_explicit_dds_are_distinct(self):
        common = ["package", "--qualification", "controlled-qualification.json", "--art", "controlled-art",
                  "--out", "controlled-output"]
        with mock.patch.object(self.subject, "package") as package:
            self.subject.main(common)
            self.assertEqual(package.call_args.args[0].art_format, "png")
            self.subject.main(common + ["--format", "dds", "--dds-result", "controlled-conversion-RESULT.json"])
        options = package.call_args.args[0]
        self.assertEqual(options.art_format, "dds")
        self.assertEqual(str(options.dds_result), "controlled-conversion-RESULT.json")


class PackageAndInstallGuards(unittest.TestCase):
    """Exercise real new release branches; stub validation/process/lock boundaries.

    All candidate bytes, sentinels and receipts live in one temporary tree.
    The hardlink syscall is an explicit recorded tiny-copy boundary: Windows'
    sandbox refuses real links. This tests link requests, not OS link behavior.
    A fake install_lock never acquires the real game lock or starts a process.
    """
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-package-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.conversion = TinyConversion(self.root / "conversion", self.subject)
        self.inventory = dict(self.conversion.output_rows)
        self.inventory["sha256.tsv"] = self.subject.sha(self.conversion.art / "sha256.tsv")
        self.conversion_receipt = dict(result_file=str(self.conversion.path), result_sha256=self.subject.sha(self.conversion.path))
        self.closed = (self.conversion.bank, self.conversion.result, self.inventory, self.conversion_receipt)
        self.export = self.root / "qualified-source"
        self.dll = self.export / "runtime/cataphract-test/bin/Release/net481/ByzantineCataphractTest.dll"
        TinyConversion.payload(self.dll, b"controlled-qualified-DLL-not-executed")
        self.info = self.export / "runtime/cataphract-test/info.json"
        json_file(self.info, {"Version": "0.1.1"})
        self.managed = dict(file="controlled-managed-RESULT.json", source_ref=REF, shipping_source_ref=REF)
        self.dependencies = {"controlled.dll": "a" * 64}
        self.qualification = dict(passed=True, artFormat="dds", version="0.1.1", sourceCommit=REF,
            dll=str(self.dll), dll_sha256=self.subject.sha(self.dll), info=str(self.info),
            info_sha256=self.subject.sha(self.info), managedDDS=self.managed, dependencyPins=self.dependencies,
            currency={"installedSha256": "b" * 64})
        self.game = self.root / "controlled-game"
        self.accepted = self.game / "BepInEx/plugins/ByzantineCataphractTest/art/preserved.png"
        self.config = self.game / "BepInEx/config/user.cfg"
        TinyConversion.payload(self.accepted, b"accepted-PNG-sentinel")
        TinyConversion.payload(self.config, b"user-configuration-sentinel")
        self.baseline = dict(files={"ByzantineCataphractTest.dll": "c" * 64, "info.json": "d" * 64,
            "art/preserved.png": self.subject.sha(self.accepted)}, configs={"user.cfg": self.subject.sha(self.config)},
            dependencyPins=self.dependencies, source_inventory_sha256=self.subject.SOURCE_INVENTORY)
        self.bundle = self.root / "bundle"
        self.options = SimpleNamespace(out=self.bundle, art=self.conversion.art, dds_result=self.conversion.path)
        self.link_calls = []
        self.link_error = None

    def link_boundary(self, source, target):
        self.link_calls.append((Path(source), Path(target)))
        if self.link_error is not None:
            raise self.link_error
        Path(target).write_bytes(Path(source).read_bytes())

    @contextmanager
    def boundaries(self, *, baseline=None):
        with ExitStack() as stack:
            stack.enter_context(mock.patch.object(self.subject, "binary_inputs"))
            stack.enter_context(mock.patch.object(self.subject, "storage"))
            stack.enter_context(mock.patch.object(self.subject.os, "link", side_effect=self.link_boundary))
            stack.enter_context(mock.patch.object(self.subject, "qualification_export", return_value=self.export))
            stack.enter_context(mock.patch.object(self.subject, "verify_managed_result", return_value=self.managed))
            stack.enter_context(mock.patch.object(self.subject, "verify_dds_conversion", return_value=self.closed))
            installed = stack.enter_context(mock.patch.object(self.subject, "installed_baseline",
                **({"return_value": self.baseline} if baseline is None else {"side_effect": baseline})))
            stack.enter_context(mock.patch.object(self.subject, "GAME", self.game))
            stack.enter_context(mock.patch.object(self.subject, "git", return_value=(REF + "\n").encode()))
            stack.enter_context(mock.patch.object(self.subject, "committed"))
            yield installed

    def package(self):
        with self.boundaries(), redirect_stdout(io.StringIO()):
            self.subject.package_dds(self.options, self.qualification)
        return self.subject.read(self.bundle / "release.json")

    def fake_lock(self, *, released=True):
        return SimpleNamespace(__file__=str(self.subject.R / "tools/game_install/install_lock.py"),
            acquire=mock.Mock(return_value="nested:controlled-token"), release=mock.Mock(return_value=released))

    def install(self, release, *, baseline=None, installer_error=None, released=True):
        lock = self.fake_lock(released=released)
        calls = []
        options = SimpleNamespace(evidence=self.root / "install-evidence", dry_run=True)
        def currency(out):
            json_file(out / "currency.json", self.qualification["currency"])
        def run(command, out, **kwargs):
            calls.append((command, Path(out), kwargs))
            if "--json" in command:
                json_file(Path(command[command.index("--json") + 1]), {"Summary": {"Broken": 0, "Errors": 0}})
            else:
                if installer_error is not None:
                    raise installer_error
                Path(out).write_text("controlled installer boundary; not executed")
        with self.boundaries(baseline=baseline), mock.patch.dict(sys.modules, {"install_lock": lock}), \
                mock.patch.object(sys, "path", list(sys.path)), \
                mock.patch.object(self.subject, "currency", side_effect=currency), \
                mock.patch.object(self.subject, "run", side_effect=run):
            try:
                self.subject.install_dds(options, self.bundle, release)
            except BaseException as error:
                return lock, calls, error
        return lock, calls, None

    def test_package_requests_exact235_links_and_replaces_only_dll_info(self):
        release = self.package()
        rows = self.subject.bundle_files(self.bundle, release)
        self.assertEqual(len(rows), 235)
        self.assertEqual({row["source"] for row in rows if "replaces" in row}, {
            "ByzantineCataphractTest/ByzantineCataphractTest.dll", "ByzantineCataphractTest/info.json"})
        self.assertEqual(sum("/art_dds/" in row["source"] for row in rows), 233)
        self.assertFalse((self.bundle / "ByzantineCataphractTest/art").exists())
        self.assertEqual(len(self.link_calls), 235)
        for row in rows:
            target = self.bundle / row["source"]
            original = (self.conversion.art / row["source"].split("/art_dds/", 1)[1]
                        if "/art_dds/" in row["source"] else self.dll if target.suffix == ".dll" else self.info)
            self.assertIn((original, target), self.link_calls)
            self.assertEqual(self.subject.sha(target), self.subject.sha(original))
            self.assertEqual(row["package"], dict(mode="hardlink", bytes=target.stat().st_size,
                sha256=row["sha256"], hardlink_failure=None))
        self.assertEqual(self.accepted.read_bytes(), b"accepted-PNG-sentinel")
        self.assertEqual(self.config.read_bytes(), b"user-configuration-sentinel")

    def test_known_link_refusal_packages_one_exact_copy_with_per_file_receipts(self):
        self.link_error = OSError(errno.EACCES, "controlled hardlink capability refusal")
        release = self.package()
        rows = self.subject.bundle_files(self.bundle, release)
        self.assertEqual(len(rows), 235)
        self.assertEqual(len(self.link_calls), 235)
        for row in rows:
            path = self.bundle / row["source"]
            proof = row["package"]
            self.assertEqual((proof["mode"], proof["bytes"], proof["sha256"]),
                             ("copy", path.stat().st_size, row["sha256"]))
            self.assertEqual(proof["hardlink_failure"]["errno"], errno.EACCES)
        self.assertFalse((self.bundle / "ByzantineCataphractTest/art").exists())

    def test_candidate_unlisted_file_and_changed_payload_refuse(self):
        release = self.package()
        extra = self.bundle / "ByzantineCataphractTest/extra.bin"
        extra.write_bytes(b"unlisted")
        with self.assertRaisesRegex(ValueError, "domain changed"):
            self.subject.bundle_files(self.bundle, release)
        extra.unlink()
        (self.bundle / "ByzantineCataphractTest/info.json").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "source changed"):
            self.subject.bundle_files(self.bundle, release)

    def test_packaging_baseline_drift_refuses_before_a_sealed_plan(self):
        changed = copy.deepcopy(self.baseline)
        changed["configs"]["user.cfg"] = "0" * 64
        with self.boundaries(baseline=[self.baseline, changed]), redirect_stdout(io.StringIO()), \
                self.assertRaisesRegex(ValueError, "changed during packaging"):
            self.subject.package_dds(self.options, self.qualification)
        self.assertFalse((self.bundle / "new-files.json").exists())

    def test_current_file_config_or_dependency_drift_prevents_installer(self):
        release = self.package()
        for key in ("files", "configs", "dependencyPins"):
            with self.subTest(domain=key):
                changed = copy.deepcopy(self.baseline)
                changed[key]["changed"] = "0" * 64
                lock, calls, error = self.install(release, baseline=[changed])
                self.assertIsInstance(error, ValueError)
                self.assertEqual(calls, [])
                lock.release.assert_called_once_with(str(self.game), "nested:controlled-token")

    def test_nested_lock_token_and_safe_child_environment_preserve_parent(self):
        release = self.package()
        before = dict(os.environ)
        lock, calls, error = self.install(release)
        self.assertIsNone(error)
        self.assertEqual(len(calls), 2)
        command, _, options = calls[-1]
        self.assertIn(str(self.subject.R / "tools/abi/install_abi_migration.py"), command)
        self.assertIn("--dry-run", command)
        child = options["env"]
        self.assertEqual(child["BYZANTINE_INSTALL_LOCK_TOKEN"], "controlled-token")
        self.assertEqual(child["DOTNET_ADD_GLOBAL_TOOLS_TO_PATH"], "false")
        self.assertEqual(child["DOTNET_GENERATE_ASPNET_CERTIFICATE"], "false")
        self.assertIsNot(child, self.subject.ENV)
        self.assertEqual(dict(os.environ), before)
        self.assertEqual(self.accepted.read_bytes(), b"accepted-PNG-sentinel")
        self.assertEqual(self.config.read_bytes(), b"user-configuration-sentinel")
        lock.release.assert_called_once_with(str(self.game), "nested:controlled-token")
        result = self.subject.read(self.root / "install-evidence/RESULT.json")
        self.assertEqual(result["state"], "DRY_RUN_ONLY")
        self.assertFalse(result["actual_startup_verified"])

    def test_installer_failure_releases_lock_and_preserves_primary(self):
        release = self.package()
        primary = RuntimeError("controlled primary installer failure")
        lock, calls, error = self.install(release, installer_error=primary)
        self.assertIs(error, primary)
        self.assertEqual(len(calls), 2)
        lock.release.assert_called_once_with(str(self.game), "nested:controlled-token")
        self.assertFalse((self.root / "install-evidence/RESULT.json").exists())

    def test_dual_installer_and_lock_release_failure_preserves_both_errors(self):
        release = self.package()
        primary = RuntimeError("controlled primary installer failure")
        _, _, error = self.install(release, installer_error=primary, released=False)
        self.assertIsInstance(error, BaseExceptionGroup)
        self.assertIs(error.exceptions[0], primary)
        self.assertIn("lock release failed", str(error.exceptions[1]))


class StageFileFallbackGuards(unittest.TestCase):
    """Real bounded copies, controlled link syscall; no Windows link-success claim."""
    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-stage-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source, self.target = self.root / "source.bin", self.root / "target.bin"
        self.source.write_bytes(b"controlled-small-release-input")
        self.digest = self.subject.sha(self.source)

    def test_successful_link_request_is_verified_and_receipted(self):
        def controlled_link(source, target):
            Path(target).write_bytes(Path(source).read_bytes())
        with mock.patch.object(self.subject.os, "link", side_effect=controlled_link) as link:
            proof = self.subject.stage_file(self.source, self.target, self.digest)
        link.assert_called_once_with(self.source, self.target)
        self.assertEqual(proof, dict(mode="hardlink", bytes=self.source.stat().st_size,
            sha256=self.digest, hardlink_failure=None))

    def test_only_declared_errno_capability_failures_allow_exact_copy(self):
        for number in {errno.EPERM, errno.EACCES, errno.EXDEV, errno.ENOTSUP}:
            with self.subTest(errno=number), mock.patch.object(self.subject.os, "link", side_effect=OSError(number, "controlled")):
                target = self.root / f"errno-{number}.bin"
                proof = self.subject.stage_file(self.source, target, self.digest)
                self.assertEqual(proof["mode"], "copy")
                self.assertEqual(proof["hardlink_failure"]["errno"], number)
                self.assertEqual(proof["sha256"], self.subject.sha(target))
                self.assertEqual(target.read_bytes(), self.source.read_bytes())

    def test_declared_windows_capability_failures_allow_exact_copy(self):
        for number in (5, 50, 1314):
            error = OSError(999, "controlled Windows capability failure")
            error.winerror = number
            with self.subTest(winerror=number), mock.patch.object(self.subject.os, "link", side_effect=error):
                target = self.root / f"winerror-{number}.bin"
                proof = self.subject.stage_file(self.source, target, self.digest)
                self.assertEqual(proof["mode"], "copy")
                self.assertEqual(proof["hardlink_failure"]["winerror"], number)
                self.assertEqual(target.read_bytes(), self.source.read_bytes())

    def test_disk_full_existing_file_and_unknown_errors_never_copy(self):
        for number in (errno.ENOSPC, errno.EEXIST, errno.EIO):
            error = OSError(number, "controlled non-capability failure")
            with self.subTest(errno=number), mock.patch.object(self.subject.os, "link", side_effect=error):
                with self.assertRaises(OSError) as raised:
                    self.subject.stage_file(self.source, self.target, self.digest)
                self.assertIs(raised.exception, error)
                self.assertFalse(self.target.exists())

    def test_existing_destination_is_preserved_before_link_attempt(self):
        self.target.write_bytes(b"preserve-existing")
        with mock.patch.object(self.subject.os, "link") as link, self.assertRaisesRegex(ValueError, "Preserve existing"):
            self.subject.stage_file(self.source, self.target, self.digest)
        link.assert_not_called()
        self.assertEqual(self.target.read_bytes(), b"preserve-existing")

    def test_copy_creation_race_cannot_overwrite_new_destination(self):
        def race(source, target):
            Path(target).write_bytes(b"preserve-concurrent-destination")
            raise OSError(errno.EACCES, "controlled link refusal")
        with mock.patch.object(self.subject.os, "link", side_effect=race), self.assertRaises(FileExistsError):
            self.subject.stage_file(self.source, self.target, self.digest)
        self.assertEqual(self.target.read_bytes(), b"preserve-concurrent-destination")

    def test_copy_refuses_expected_digest_drift(self):
        with mock.patch.object(self.subject.os, "link", side_effect=OSError(errno.EXDEV, "controlled cross-device")), \
                self.assertRaisesRegex(ValueError, "bytes/hash changed"):
            self.subject.stage_file(self.source, self.target, "0" * 64)


class QualificationExportRegression(unittest.TestCase):
    """Actual old/candidate qualify functions; controlled compiler/ABI boundaries."""
    OLD_REF = "6d47b67089a12225de64fbc80c5809bbec15f115"
    receipt = None

    @classmethod
    def setUpClass(cls):
        cls.subject = load_release()
        cls.old_source = subprocess.check_output(["git", "show",
            cls.OLD_REF + ":runtime/cataphract-test/release.py"], cwd=HERE.parents[1])
        cls.old_node = next(node for node in ast.parse(cls.old_source).body
                            if isinstance(node, ast.FunctionDef) and node.name == "qualify")

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cat-release-qualify-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def execute(self, *, original=False, dds=True, art_format="dds", label="candidate"):
        version = "0.1.1" if dds else "0.1.0"
        source = {
            "runtime/cataphract-test/CataphractTest.csproj": project(EXTERNAL if dds else (), dds=dds),
            "runtime/cataphract-test/info.json": json.dumps({"Version": version}).encode(),
            "runtime/cataphract-test/src/Plugin.cs": b"controlled shipping compiler input, not compiled",
            "runtime/cataphract-test/build_check.py": b"controlled runner boundary, not executed",
        }
        source.update({name: ("controlled external compiler input:" + name).encode() for name in EXTERNAL})
        shipping = tuple(name for name in source if name.startswith("runtime/cataphract-test/"))
        out = self.root / label
        options = SimpleNamespace(ref=REF, out=out, art_format=art_format, dds_check="controlled-managed-RESULT.json")
        dependencies = {"controlled-dependency.dll": "a" * 64}
        managed = {"source_ref": REF, "controlled_boundary": True}
        events, missing = [], []

        def git(*args):
            if args == ("rev-parse", REF + "^{commit}"):
                return (REF + "\n").encode()
            self.assertEqual(args[0], "show")
            self.assertTrue(args[1].startswith(REF + ":"))
            return source[args[1].split(":", 1)[1]]

        def committed(prefix, reference):
            self.assertEqual(reference, REF)
            if prefix == "runtime/cataphract-test":
                return list(shipping)
            self.assertIn(prefix, EXTERNAL)
            return [prefix]

        def currency(directory):
            json_file(directory / "currency.json", {"current": True, "installedSha256": "b" * 64})

        def run(command, log, *, cwd=None, **kwargs):
            events.append(list(command))
            if command[0] == "py":
                export = Path(cwd)
                missing.extend(name for name in EXTERNAL if dds and not (export / name).is_file())
                if missing:
                    raise ValueError("CONTROLLED_BUILD_MISSING_LINKED_SOURCES:" + ",".join(missing))
                TinyConversion.payload(export / "runtime/cataphract-test/bin/Release/net481/ByzantineCataphractTest.dll",
                                       b"controlled-fake-shipping-DLL-no-compiler-executed")
            else:
                self.assertEqual(command[0], "dotnet")
                dll = Path(command[command.index("--plugin") + 1])
                json_file(Path(command[command.index("--json") + 1]), {"Plugins": [{
                    "Assembly": "ByzantineCataphractTest " + version + ".0", "Status": "OK",
                    "Sha256": self.subject.sha(dll)}]})
            Path(log).write_text("controlled process boundary; no child executed")

        with mock.patch.object(self.subject, "git", side_effect=git), \
                mock.patch.object(self.subject, "committed", side_effect=committed) as exports, \
                mock.patch.object(self.subject, "pins", return_value=dependencies) as pins, \
                mock.patch.object(self.subject, "currency", side_effect=currency), \
                mock.patch.object(self.subject, "verify_managed_result", return_value=managed) as checks, \
                mock.patch.object(self.subject, "run", side_effect=run):
            if original:
                namespace = dict(vars(self.subject))
                exec(compile(ast.Module(body=[copy.deepcopy(self.old_node)], type_ignores=[]),
                             "actual_old_committed_qualify", "exec"), namespace)
                qualifier = namespace["qualify"]
            else:
                qualifier = self.subject.qualify
            try:
                qualifier(options)
            except BaseException as error:
                return dict(error=error, missing=list(missing), events=events,
                    exported_prefixes=[call.args[0] for call in exports.call_args_list], out=out)
            return dict(result=self.subject.read(out / "qualification.json"), missing=list(missing),
                events=events, exported_prefixes=[call.args[0] for call in exports.call_args_list],
                dependency_bookends=pins.call_count, managed_bookends=checks.call_count, out=out)

    def test_actual_old_export_red_and_candidate_dds_export_green(self):
        old = self.execute(original=True, label="old")
        self.assertIsInstance(old["error"], ValueError)
        self.assertTrue(str(old["error"]).startswith("CONTROLLED_BUILD_MISSING_LINKED_SOURCES:"))
        self.assertEqual(old["missing"], list(EXTERNAL))
        self.assertEqual(old["exported_prefixes"], ["runtime/cataphract-test"])
        self.assertEqual(len(old["events"]), 1)
        self.assertFalse((old["out"] / "qualification.json").exists())
        new = self.execute(label="new")
        self.assertNotIn("error", new)
        result = new["result"]
        self.assertEqual(new["missing"], [])
        self.assertEqual(new["exported_prefixes"], ["runtime/cataphract-test", *EXTERNAL])
        self.assertTrue(set(EXTERNAL) <= result["sourceExport"].keys())
        self.assertEqual((result["artFormat"], result["version"]), ("dds", "0.1.1"))
        self.assertGreaterEqual(new["dependency_bookends"], 3)
        self.assertEqual(new["managed_bookends"], 2)
        self.assertEqual(len(new["events"]), 2)
        type(self).receipt = dict(schema="cat-dds-qualification-export-regression/1",
            old_source_ref=self.OLD_REF, old_release_sha256=digest(self.old_source),
            old_qualify_ast_sha256=digest(ast.dump(self.old_node, include_attributes=False).encode()),
            candidate_release_sha256=self.subject.sha(HERE / "release.py"),
            old=dict(result="RED", precise_failure="missing all five external compile sources in source export",
                     missing_sources=old["missing"], exported_prefixes=old["exported_prefixes"]),
            candidate=dict(result="GREEN", exported_sources=sorted(result["sourceExport"]),
                dependency_bookends=new["dependency_bookends"], managed_bookends=new["managed_bookends"],
                art_format=result["artFormat"], metadata_version=result["version"]),
            boundaries="Fake committed files, dependency pins, currency, managed proof, compiler and ABI runner; actual qualify control flow and file export/bookend code",
            actual_compiler_executed=False, actual_native_or_Unity_executed=False, installed=False)

    def test_new_dds_project_refuses_default_png_before_compiler_boundary(self):
        result = self.execute(art_format="png", label="wrong-default")
        self.assertIsInstance(result["error"], ValueError)
        self.assertIn("explicit --format dds", str(result["error"]))
        self.assertEqual(result["events"], [])
        self.assertFalse((result["out"] / "qualification.json").exists())

    def test_original_nolink_project_retains_legacy_png_qualification(self):
        result = self.execute(dds=False, art_format="png", label="legacy")
        self.assertNotIn("error", result)
        self.assertTrue(result["result"]["passed"])
        self.assertNotIn("artFormat", result["result"])
        self.assertEqual(result["exported_prefixes"], ["runtime/cataphract-test"])
        self.assertEqual(result["managed_bookends"], 0)
        self.assertEqual(len(result["events"]), 2)


if __name__ == "__main__":
    unittest.main()
