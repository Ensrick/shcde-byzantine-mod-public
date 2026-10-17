"""Pure metadata regressions for the production fixed PG MSBuild globals guard.

Run this file with Python, or use unittest discovery. The production module is
loaded from this file's directory; no copied helper or private capture fixture is
used. Windows paths below are synthetic strings interpreted by ntpath, so these
cases also run on other hosts. The document callback is an in-memory spy: actual
bounded document transport, full build/source admission, compilers and binaries
are separate integration boundaries.
"""
import base64
import copy
import hashlib
import importlib.util
import ntpath
from pathlib import Path
import sys
import unittest


SOURCE = Path(__file__).with_name("validate_owning_source_scope.py")
MODULE_SPEC = importlib.util.spec_from_file_location("dds_scope_rsp_test_subject", SOURCE)
SCOPE = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(SCOPE)


class FixedPgGlobalsTests(unittest.TestCase):
    def fixture(self):
        root = r"X:\pg-scope-fixture\capture"
        obj = r"X:\pg-scope-fixture\build\obj"
        output = r"X:\pg-scope-fixture\build\bin"
        project = "tools/abi/ParityGate/ParityGate.csproj"
        properties = [
            "-p:Configuration=Release",
            "-p:BaseIntermediateOutputPath=" + obj + "/",
            "-p:MSBuildProjectExtensionsPath=" + obj + "/",
            "-p:IntermediateOutputPath=" + ntpath.join(obj, "Release", "net9.0") + "/",
            "-p:BaseOutputPath=" + output + "/",
            "-p:OutputPath=" + ntpath.join(output, "Release", "net9.0") + "/",
            "-p:Deterministic=true",
            "-p:ContinuousIntegrationBuild=true",
            "-p:DebugType=portable",
            "-p:DebugSymbols=true",
            "-p:UseSharedCompilation=false",
            "-p:EnableNETAnalyzers=false",
            "-p:DdsParityGateCaptureNoAnalyzers=true",
            "-p:SourceRevisionId=" + "a" * 40,
        ]
        spec = {
            "ownedIntermediateRoot": obj,
            "ownedOutputRoot": output,
            "project": project,
            "sourcePaths": {project: r"X:\pg-scope-fixture\export\ParityGate.csproj"},
            "host": {"path": r"X:\pg-scope-fixture\tools\dotnet.exe"},
            "msbuild": {"path": r"X:\pg-scope-fixture\tools\MSBuild.dll"},
            "globalProperties": properties[:],
            "msbuildGlobalsResponse": {
                "source": "proof/globals.json", "sha256": "f" * 64, "bytes": 1
            },
            "argv": {},
        }
        path = ntpath.join(root, "globals.rsp")
        for tag in ("capture", "build1", "build2"):
            spec["argv"][tag] = [
                spec["host"]["path"], spec["msbuild"]["path"], spec["sourcePaths"][project],
                "-nologo", "-m:1", "-nr:false", "-v:quiet", "@" + path,
                "-p:CustomAfterMicrosoftCSharpTargets=" + ntpath.join(root, "OwnedCapture.targets"),
                "-p:ProvideCommandLineArgs=true", "-p:UseSharedCompilation=false",
                "-p:DdsCaptureRoot=" + root, "-t:PrepareResources,Compile",
                "-p:SkipCompilerExecution=" + ("true" if tag == "capture" else "false"),
                "-p:DdsCaptureTag=" + tag, "-getItem:Analyzer,EmbeddedResource",
            ]
        state = {
            "spec": spec,
            "policy": {"producerSourceCommit": "a" * 40},
            "mechanism": {"namespace": {"innerRoot": root}},
            "response": {
                "schema": "pg2_fixed_msbuild_globals_response/1",
                "path": path, "sha256": "", "bytes": 0, "base64": "",
                "properties": properties[:],
            },
            "before": {},
        }
        self.set_raw(state, ("\n".join(properties) + "\n").encode("utf-8"))
        return state

    def set_raw(self, state, raw):
        response = state["response"]
        response.update(
            sha256=hashlib.sha256(raw).hexdigest(),
            bytes=len(raw), base64=base64.b64encode(raw).decode("ascii"),
        )
        state["before"][response["path"]] = {
            "sha256": response["sha256"], "bytes": response["bytes"]
        }

    def append_raw(self, state, suffix):
        self.set_raw(state, base64.b64decode(state["response"]["base64"]) + suffix)

    def invoke(self, state):
        calls = []

        def document(declaration):
            self.assertEqual(declaration, state["spec"]["msbuildGlobalsResponse"])
            calls.append(declaration)
            return state["response"]

        SCOPE.verify_pg_msbuild_opt_ins(
            state["spec"], state["policy"], state["mechanism"], state["before"], document
        )
        return calls

    def test_exact_held_fourteen_properties_and_three_phase_argv(self):
        state = self.fixture()
        original = copy.deepcopy(state)
        self.assertEqual(len(self.invoke(state)), 1)
        self.assertEqual(state, original)

    def test_utf8_bom_is_hashed_as_held_raw_evidence(self):
        state = self.fixture()
        self.set_raw(state, b"\xef\xbb\xbf" + base64.b64decode(state["response"]["base64"]))
        self.assertEqual(len(self.invoke(state)), 1)

    def test_existing_inline_route_does_not_read_a_response(self):
        spec = {"argv": {tag: [
            "-p:DdsParityGateCaptureNoAnalyzers=true", "-p:EnableNETAnalyzers=false"
        ] for tag in ("capture", "build1", "build2")}}

        def forbidden_document(_):
            self.fail("The preserved literal-inline route must not read response evidence")

        SCOPE.verify_pg_msbuild_opt_ins(spec, {}, {}, {}, forbidden_document)

    def test_tampering_is_refused(self):
        cases = [
            ("unheld_response", lambda s: s["before"].clear()),
            ("wrong_response_path", lambda s: s["response"].__setitem__(
                "path", s["response"]["path"] + "-other")),
            ("stale_response_sha", lambda s: s["response"].__setitem__("sha256", "0" * 64)),
            ("wrong_response_length", lambda s: s["response"].__setitem__(
                "bytes", s["response"]["bytes"] + 1)),
            ("boolean_response_length", lambda s: s["response"].__setitem__("bytes", True)),
            ("oversize_response_length", lambda s: s["response"].__setitem__(
                "bytes", 2 * 1024 * 1024 + 1)),
            ("extra_response_field", lambda s: s["response"].__setitem__("extra", False)),
            ("noncanonical_base64", lambda s: s["response"].__setitem__(
                "base64", s["response"]["base64"] + "\n")),
            ("false_projection", lambda s: s["response"]["properties"].__setitem__(
                0, "-p:Configuration=Debug")),
            ("false_recipe_properties", lambda s: s["spec"]["globalProperties"].__setitem__(
                0, "-p:Configuration=Debug")),
            ("duplicate_property", lambda s: self.append_raw(s, b"-p:EnableNETAnalyzers=false\n")),
            ("override_property", lambda s: self.append_raw(s, b"-p:EnableNETAnalyzers=true\n")),
            ("extra_raw_response", lambda s: self.append_raw(s, b"@other.rsp\n")),
            ("duplicate_argv_response", lambda s: s["spec"]["argv"]["build1"].append(
                "@" + s["response"]["path"])),
            ("extra_argv_response", lambda s: s["spec"]["argv"]["build1"].append("@other.rsp")),
            ("inline_override", lambda s: s["spec"]["argv"]["build1"].append(
                "-p:EnableNETAnalyzers=true")),
            ("partial_inline", lambda s: s["spec"]["argv"]["capture"].append(
                "-p:EnableNETAnalyzers=false")),
            ("changed_response_operand", lambda s: s["spec"]["argv"]["build2"].__setitem__(
                7, "@other.rsp")),
            ("missing_phase", lambda s: s["spec"]["argv"].pop("build2")),
            ("wrong_output_root", lambda s: s["spec"].__setitem__(
                "ownedOutputRoot", r"X:\pg-scope-fixture\elsewhere\bin")),
            ("different_revision", lambda s: s["policy"].__setitem__(
                "producerSourceCommit", "b" * 40)),
        ]
        for name, mutate in cases:
            with self.subTest(name=name):
                state = self.fixture()
                mutate(state)
                with self.assertRaises(ValueError):
                    self.invoke(state)

    def test_same_count_property_reordering_is_refused(self):
        state = self.fixture()
        lines = base64.b64decode(state["response"]["base64"]).splitlines()
        lines[0], lines[1] = lines[1], lines[0]
        self.set_raw(state, b"\n".join(lines) + b"\n")
        with self.assertRaises(ValueError):
            self.invoke(state)


if __name__ == "__main__":
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout))
