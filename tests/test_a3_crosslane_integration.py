"""Independent actual CLI/provider/tool/static-workspace acceptance, no live service.

All selected project files and the provider are local synthetic fixtures. The
generated JavaScript, build command and asset metadata are never executed,
downloaded, installed or interpreted as a real game/device/art test.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import struct
import sys
import tempfile
import unittest
import urllib.request
import xml.etree.ElementTree as ET
import zlib
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pixelforge import (
    animation_handoff,
    animation_handoff_diff,
    animation_handoff_svg,
    asset_integrity,
    asset_manifest_draft,
    config,
    sprite_alignment,
)
from pixelforge.cli import main
from pixelforge.provider import OpenAICompatibleProvider
from pixelforge.review_evidence import ReviewEvidence
from pixelforge.runtime import AgentRuntime
from pixelforge.tools import build_registry, build_review_registry
from pixelforge.workspace import Workspace
from pixelforge.workspace_change_review import create_selected_workspace_review_tool

MODEL = "a3-scripted-pixel-model"
ENDPOINT = "https://local-fixture.invalid/v1"
KEY = "SYNTHETIC-fixed-pixel-token-03"
PROMPT = "Plan a fictional pixel puzzle. " "Only write the selected artist handoff; never build or run."
CANARY = "A3_SYNTHETIC_PRIVATE_MARKER_7349"
ARTIST = {
    "asset_id": "fictional-river-stone",
    "source": "original synthetic metadata only",
    "permission_confirmed": True,
    "notes": "No sprite image, license certificate or gameplay verification is supplied.",
}
MANIFEST = {
    "name": "a3-fixture",
    "version": "0.0.0",
    "private": True,
    # A deliberately non-executable placeholder; verification only checks declaration.
    "scripts": {"build": "this-must-never-execute"},
    "dependencies": {"phaser": "^3.90.0"},
}
SOURCE = "// Synthetic source preserved byte-for-byte. " + CANARY + "\n"
FINAL = "Synthetic metadata recorded and static verification observed. No build or gameplay was run."


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")


def synthetic_rgba_sheet(*, changed=False):
    """Original trivial test bytes: 48x16 RGBA, three 16-pixel color blocks."""
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    colors = (
        b"\x32\xa4\xc5\xff" if changed else b"\x31\xa4\xc5\xff",
        b"\x97\x6c\xd8\xff", b"\xf0\xbf\x54\xff",
    )
    row = b"".join(colors[x // 16] for x in range(48))
    ihdr = struct.pack(">IIBBBBB", 48, 16, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress((b"\x00" + row) * 16))
            + chunk(b"IEND", b""))


def tool(name, call_id, arguments=None, *, raw_arguments=None):
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": name,
            "arguments": (json_bytes(arguments).decode("utf-8")
                          if raw_arguments is None else raw_arguments),
        },
    }


def results(messages):
    """Fetch actual decoded tool reply messages keyed by exact synthetic call ID."""
    return {message["tool_call_id"]: json.loads(message["content"])
            for message in messages if message["role"] == "tool"}


class FakeResponse(io.BytesIO):
    def __init__(self, message, *, reason="stop"):
        encoded = json_bytes({"choices": [{"message": message, "finish_reason": reason}]})
        super().__init__(encoded)
        self.status = 200
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"
        self.headers["Content-Length"] = str(len(encoded))


class ScriptedTransport:
    """Intercept only the actual provider's exact HTTP request, never a socket."""

    def __init__(self, responder, *, key=KEY, endpoint=ENDPOINT):
        self.responder = responder
        self.key = key
        self.endpoint = endpoint
        self.calls = []

    def __call__(self, request, *, timeout):
        assert request.full_url == self.endpoint + "/chat/completions"
        assert request.get_method() == "POST"
        assert timeout == 5
        assert request.get_header("Authorization") == (
            f"Bearer {self.key}" if self.key else None
        )
        assert request.get_header("Content-type") == "application/json"
        payload = json.loads(request.data)
        assert payload["model"] == MODEL
        assert payload["messages"][1] == {"role": "user", "content": PROMPT}
        assert payload["tool_choice"] == "auto"
        self.calls.append(payload)
        reply = self.responder(payload, len(self.calls))
        if isinstance(reply, tuple):
            message, reason = reply
        else:
            message = reply
            reason = "tool_calls" if message.get("tool_calls") else "stop"
        return FakeResponse(message, reason=reason)


class CrossLaneIntegrationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="pf-a3-crosslane-fixtures-")
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.project = self.temp / "project"
        self.project.mkdir()
        for directory in ("src", "docs", "assets"):
            (self.project / directory).mkdir()
        (self.project / "package.json").write_bytes(json_bytes(MANIFEST))
        (self.project / "package-lock.json").write_text('{"lockfileVersion":3}\n', encoding="utf-8")
        (self.project / "src/main.js").write_text(SOURCE, encoding="utf-8")
        (self.project / "index.html").write_text(
            '<!doctype html><script type="module" src="/src/main.js"></script>', encoding="utf-8"
        )
        (self.project / "docs/PROJECT_NOTES.md").write_text(
            "Fictional puzzle, 16x16 original pixel art. " + CANARY, encoding="utf-8"
        )
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        # No real resolver, connection, process, browser, package manager, or code execution.
        for target in ("socket.socket", "socket.getaddrinfo", "socket.create_connection",
                       "subprocess.Popen", "subprocess.run", "os.system"):
            self.stack.enter_context(patch(target, side_effect=AssertionError("Forbidden external I/O.")))
        self.stack.enter_context(patch.dict(os.environ, {
            "PIXELFORGE_BASE_URL": ENDPOINT,
            "PIXELFORGE_MODEL": MODEL,
            "PIXELFORGE_API_KEY": KEY,
            "PIXELFORGE_TIMEOUT": "5",
            "PIXELFORGE_MAX_STEPS": "10",
        }, clear=True))

    def invoke(self, argv, *, transport=None):
        out, err = io.StringIO(), io.StringIO()
        with (patch.object(sys, "argv", ["pixelforge", *argv]),
              patch.object(urllib.request, "urlopen", side_effect=(
                  transport if transport is not None
                  else AssertionError("Unexpected provider request."))),
              redirect_stdout(out), redirect_stderr(err)):
            try:
                main()
            except SystemExit as failure:
                return failure.code, out.getvalue(), err.getvalue()
        return 0, out.getvalue(), err.getvalue()

    def ask(self, responder, *, read_only=False, workspace=None, key=KEY, endpoint=ENDPOINT):
        fake = ScriptedTransport(responder, key=key, endpoint=endpoint)
        argv = ["ask", "--workspace", str(self.project if workspace is None else workspace),
                "--prompt", PROMPT]
        if read_only:
            argv += ["--read-only", "--review-evidence"]
        code, out, err = self.invoke(argv, transport=fake)
        return fake, code, out, err

    def files(self, workspace=None):
        path = self.project if workspace is None else workspace
        return {p.relative_to(path).as_posix(): p.read_bytes() for p in path.rglob("*")
                if p.is_file() and not p.is_symlink()}

    def symlink(self, link, target, *, directory=False):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError):
            self.skipTest("Local symlink fixture unavailable on this platform.")

    def hardlink(self, source, link):
        try:
            os.link(source, link)
        except (OSError, NotImplementedError):
            self.skipTest("Local hardlink fixture unavailable on this platform.")

    def trace(self):
        path = self.project / ".pixelforge/traces.jsonl"
        raw = path.read_text(encoding="utf-8")
        for key in (KEY, PROMPT, CANARY):
            self.assertNotIn(key, raw)
        return [json.loads(line) for line in raw.splitlines()]

    def test_actual_provider_agent_artist_handoff_and_local_static_verify(self):
        before = self.files()
        relative = "docs/ARTIST_HANDOFF.json"
        content = json_bytes(ARTIST).decode("utf-8") + "\n"
        verified = []

        def respond(payload, step):
            names = {schema["function"]["name"] for schema in payload["tools"]}
            self.assertEqual(names, {"list_project_files", "read_text_file", "write_text_file",
                                     "verify_project", "create_phaser_game"})
            observed = results(payload["messages"])
            if step == 1:
                return {"tool_calls": [
                    tool("list_project_files", "list", {}),
                    tool("read_text_file", "notes", {"path": "docs/PROJECT_NOTES.md"}),
                ]}
            if step == 2:
                self.assertTrue(observed["list"]["ok"])
                self.assertIn("src/main.js", observed["list"]["result"]["files"])
                self.assertIn(CANARY, observed["notes"]["result"]["content"])
                return {"tool_calls": [
                    tool("write_text_file", "handoff", {"path": relative, "content": content}),
                    tool("verify_project", "verify", {}),
                ]}
            if step == 3:
                self.assertEqual(observed["handoff"], {"ok": True, "result": {"written": relative}})
                check = observed["verify"]["result"]
                self.assertIs(check["ok"], True)
                self.assertEqual(check["project_type"], "phaser")
                verified.append(check)
                return {"tool_calls": [tool("read_text_file", "readback", {"path": relative})]}
            if step == 4:
                self.assertEqual(observed["readback"]["result"]["content"], content)
                return {"content": FINAL}
            raise AssertionError("Unexpected scripted provider call")

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (0, FINAL, ""))
        self.assertEqual(len(fake.calls), 4)
        self.assertEqual((self.project / relative).read_bytes(), content.encode("utf-8"))
        after = self.files()
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertEqual(set(after) - set(before), {relative, ".pixelforge/traces.jsonl"})
        trace = self.trace()
        self.assertEqual([(e["tool"], e["ok"]) for e in trace if e["event"] == "tool_result"],
                         [("list_project_files", True), ("read_text_file", True),
                          ("write_text_file", True), ("verify_project", True),
                          ("read_text_file", True)])
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), verified[0])
        self.assertEqual(self.files(), after)  # standalone static verify is read-only

    def test_actual_read_only_registry_rejects_model_mutation_and_counts_only_evidence(self):
        before = self.files()
        forbidden = self.project / "docs/no-mutation.json"

        def respond(payload, step):
            names = {schema["function"]["name"] for schema in payload["tools"]}
            self.assertEqual(names, {"list_project_files", "read_text_file"})
            if step == 1:
                return {"tool_calls": [
                    tool("write_text_file", "write-denied", {"path": "docs/no-mutation.json", "content": CANARY}),
                    tool("verify_project", "verify-denied", {}),
                    tool("read_text_file", "read", {"path": "src/main.js"}),
                ]}
            observed = results(payload["messages"])
            self.assertFalse(observed["write-denied"]["ok"])
            self.assertFalse(observed["verify-denied"]["ok"])
            self.assertEqual(observed["read"]["result"]["content"], SOURCE)
            return {"content": "Read-only synthetic review; no edits or tests."}

        fake, code, out, err = self.ask(respond, read_only=True)
        self.assertEqual(code, 0)
        self.assertEqual(len(fake.calls), 2)
        self.assertIn("Read-only synthetic review", out)
        evidence = json.loads(err)["review_evidence"]
        self.assertEqual(evidence["reply_status"], "final_reply_received")
        self.assertEqual(evidence["tool_results"]["read_text_file"]["success"], 1)
        self.assertEqual(evidence["tool_results"]["other_requests"]["error"], 2)
        self.assertTrue(all(value == "not_run" for value in evidence["checks"].values()))
        self.assertFalse(forbidden.exists())
        self.assertFalse((self.project / ".pixelforge").exists())
        self.assertEqual(self.files(), before)
        self.assertNotIn(CANARY, err)
        self.assertNotIn(KEY, err)

    def test_actual_runtime_rejects_invalid_tool_call_batch_before_any_selected_mutation(self):
        before = self.files()

        def respond(_payload, step):
            self.assertEqual(step, 1)
            return {"tool_calls": [
                tool("write_text_file", "same-id", {"path": "docs/unwanted", "content": CANARY}),
                tool("read_text_file", "same-id", {"path": "src/main.js"}),
            ]}

        fake, code, out, err = self.ask(respond)
        self.assertEqual(code, 1)
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(out, "")
        self.assertNotIn(CANARY, err)
        self.assertNotIn(KEY, err)
        self.assertIn("duplicate tool-call IDs", err)
        after = self.files()
        self.assertEqual(set(after) - set(before), {".pixelforge/traces.jsonl"})
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertFalse(any(e["event"] == "tool_result" for e in self.trace()))

    def test_actual_agent_additional_and_duplicate_argument_keys_do_not_write(self):
        """Malformed model action arguments cannot mutate the selected workspace."""
        before = self.files()
        first = "docs/extra-denied.json"
        second = "docs/duplicate-denied.json"
        malformed = (
            '{"path":"docs/ignored.json","path":"' + second
            + '","content":"' + CANARY + '"}'
        )
        observed_batch = []

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("write_text_file", "extra", {
                        "path": first, "content": CANARY, "unexpected": CANARY,
                    }),
                    tool("write_text_file", "duplicate", raw_arguments=malformed),
                    tool("read_text_file", "valid-read", {"path": "src/main.js"}),
                ]}
            observed_batch.append(results(payload["messages"]))
            return {"content": "Synthetic action-admission review finished."}

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (0, "Synthetic action-admission review finished.", ""))
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(len(observed_batch), 1)
        result = observed_batch[0]
        self.assertTrue(result["valid-read"]["ok"])
        self.assertFalse(result["extra"]["ok"])
        self.assertFalse(result["duplicate"]["ok"])
        self.assertNotIn(CANARY, json.dumps(result["extra"]))
        self.assertNotIn(CANARY, json.dumps(result["duplicate"]))
        self.assertFalse((self.project / first).exists())
        self.assertFalse((self.project / second).exists())
        after = self.files()
        self.assertEqual(set(after) - set(before), {".pixelforge/traces.jsonl"})
        self.assertEqual({k: after[k] for k in before}, before)

    def test_actual_agent_manifest_duplicate_keys_rejected_then_repaired(self):
        """A malformed manifest cannot masquerade as a successful static check."""
        duplicate = (
            '{"name":"ambiguous","name":"a3-fixture","scripts":{"build":"not-run"},'
            '"dependencies":{"phaser":"^3.90.0"}}'
        )
        observations = []

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("write_text_file", "inject-manifest", {"path": "package.json", "content": duplicate}),
                    tool("verify_project", "invalid-verify", {}),
                ]}
            observed = results(payload["messages"])
            if step == 2:
                self.assertTrue(observed["inject-manifest"]["ok"])
                observations.append(observed["invalid-verify"]["result"])
                return {"tool_calls": [
                    tool("write_text_file", "repair-manifest", {"path": "package.json",
                         "content": json_bytes(MANIFEST).decode("utf-8")}),
                    tool("verify_project", "repaired-verify", {}),
                ]}
            observations.append(observed["repaired-verify"]["result"])
            return {"content": "Synthetic manifest observation and repair finished."}

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (0, "Synthetic manifest observation and repair finished.", ""))
        self.assertEqual(len(fake.calls), 3)
        self.assertEqual(len(observations), 2)
        self.assertFalse(observations[0]["ok"])
        self.assertFalse(next(c for c in observations[0]["checks"] if c["name"] == "package_json")["ok"])
        self.assertTrue(observations[1]["ok"])
        self.assertEqual((self.project / "package.json").read_bytes(), json_bytes(MANIFEST))
        self.assertEqual((self.project / "src/main.js").read_text(), SOURCE)

    def test_actual_agent_verifier_does_not_open_or_disclose_linked_outside_index(self):
        # The old verify tool read this outside synthetic file even though
        # a direct read_text_file request to the same link was denied.
        outside = self.temp / "outside-index.html"
        outside.write_text(
            '<!doctype html><script type="module" src="/src/' + CANARY + '.js"></script>',
            encoding="utf-8",
        )
        target = self.project / "index.html"
        target.unlink()
        self.symlink(target, outside)
        original_path_open = Path.open
        original_safe_read = Workspace.read_text
        unsafe_opens = []
        safe_reads = []
        reply = []

        def observed_open(path, *args, **kwargs):
            if path == target:
                unsafe_opens.append(path)
            return original_path_open(path, *args, **kwargs)

        def observed_safe_read(workspace, relative, *args, **kwargs):
            safe_reads.append(relative)
            return original_safe_read(workspace, relative, *args, **kwargs)

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("read_text_file", "direct-read", {"path": "index.html"}),
                    tool("verify_project", "verify", {}),
                ]}
            reply.append(results(payload["messages"]))
            return {"content": "Synthetic linked index refused."}

        with (patch.object(Path, "open", observed_open),
              patch.object(Workspace, "read_text", observed_safe_read)):
            fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (0, "Synthetic linked index refused.", ""))
        self.assertEqual(len(fake.calls), 2)
        self.assertFalse(reply[0]["direct-read"]["ok"])
        self.assertEqual(unsafe_opens, [])
        self.assertEqual(safe_reads, ["index.html", "package.json"])
        result = reply[0]["verify"]["result"]
        self.assertFalse(result["ok"])
        self.assertFalse(next(c for c in result["checks"] if c["name"] == "html_entry")["ok"])
        self.assertNotIn(CANARY, json.dumps(result))
        self.assertNotIn(str(outside), json.dumps(result))
        self.assertTrue(target.is_symlink())
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(json.loads(out), result)
        self.assertNotIn(CANARY, out)
        self.assertIn(CANARY, outside.read_text(encoding="utf-8"))

    def test_actual_agent_linked_src_is_not_static_ok_and_regular_repair_passes(self):
        outside = self.temp / "outside-source.js"
        outside.write_text("// " + CANARY, encoding="utf-8")
        target = self.project / "src/main.js"
        target.unlink()
        self.symlink(target, outside)
        reply = []

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("read_text_file", "direct-read", {"path": "src/main.js"}),
                    tool("verify_project", "verify", {}),
                ]}
            reply.append(results(payload["messages"]))
            return {"content": "Synthetic linked source refused."}

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (0, "Synthetic linked source refused.", ""))
        self.assertEqual(len(fake.calls), 2)
        self.assertFalse(reply[0]["direct-read"]["ok"])
        check = reply[0]["verify"]["result"]
        self.assertFalse(check["ok"])
        self.assertFalse(next(c for c in check["checks"] if c["name"] == "entrypoint")["ok"])
        self.assertFalse(next(c for c in check["checks"] if c["name"] == "html_entry")["ok"])
        self.assertNotIn(CANARY, json.dumps(check))
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(json.loads(out), check)
        self.assertEqual(outside.read_text(encoding="utf-8"), "// " + CANARY)
        target.unlink()
        target.write_text(SOURCE, encoding="utf-8")
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(json.loads(out)["ok"])

    def test_local_module_links_and_link_loops_fail_closed_across_metadata_backends(self):
        outside = self.temp / "outside-module.js"
        outside.write_text("// " + CANARY, encoding="utf-8")
        module = self.project / "src/other.js"
        (self.project / "index.html").write_text(
            '<script type="module" src="./src/other.js?v=1#boot"></script>', encoding="utf-8"
        )
        for portable in (False, True):
            if not portable and not Workspace._supports_descriptor_paths():
                continue
            with (self.subTest(portable=portable),
                  patch.object(Workspace, "_supports_descriptor_paths", return_value=not portable)):
                for kind in ("symlink", "hardlink", "self-loop", "regular"):
                    with self.subTest(kind=kind):
                        if kind == "symlink":
                            self.symlink(module, outside)
                        elif kind == "hardlink":
                            self.hardlink(outside, module)
                        elif kind == "self-loop":
                            self.symlink(module, "other.js")
                        else:
                            module.write_text("export {};", encoding="utf-8")
                        try:
                            code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
                            result = json.loads(out)
                            expected = kind == "regular"
                            self.assertEqual((code, err), (0 if expected else 2, ""))
                            self.assertEqual(result["ok"], expected)
                            self.assertEqual(next(
                                c for c in result["checks"] if c["name"] == "html_entry"
                            )["ok"], expected)
                            self.assertNotIn(CANARY, out)
                            self.assertNotIn(str(outside), out)
                        finally:
                            module.unlink()
        self.assertEqual(outside.read_text(encoding="utf-8"), "// " + CANARY)

    def test_static_entry_parent_symlink_and_hardlinked_html_refused_without_read(self):
        source = self.project / "src"
        outside_source = self.temp / "outside-src"
        source.rename(outside_source)
        self.symlink(source, outside_source, directory=True)
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (2, ""))
        failed = {c["name"]: c["ok"] for c in json.loads(out)["checks"]}
        self.assertFalse(failed["entrypoint"])
        self.assertFalse(failed["html_entry"])
        self.assertNotIn(CANARY, out)
        self.assertNotIn(str(outside_source), out)

        source.unlink()
        outside_source.rename(source)
        outside_html = self.temp / "hardlinked-html.html"
        outside_html.write_text(
            '<script type="module" src="/src/' + CANARY + '.js"></script>', encoding="utf-8"
        )
        index = self.project / "index.html"
        index.unlink()
        self.hardlink(outside_html, index)
        original = Workspace.read_text
        observed = []

        def safe_read(workspace, relative, *args, **kwargs):
            observed.append(relative)
            return original(workspace, relative, *args, **kwargs)

        with patch.object(Workspace, "read_text", safe_read):
            code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(observed, ["package.json"])
        checks = {c["name"]: c["ok"] for c in json.loads(out)["checks"]}
        self.assertTrue(checks["entrypoint"])
        self.assertFalse(checks["html_entry"])
        self.assertNotIn(CANARY, out)
        self.assertNotIn(str(outside_html), out)

    def test_guarded_html_identity_change_after_bounded_read_is_not_verified(self):
        original = Workspace.read_text
        index = self.project / "index.html"
        observations = []

        def replace_after_read(workspace, relative, *args, **kwargs):
            result = original(workspace, relative, *args, **kwargs)
            if relative == "index.html":
                replacement = index.with_name("replacement.html")
                replacement.write_text("<p>changed after read</p>", encoding="utf-8")
                os.replace(replacement, index)
                observations.append(True)
            return result

        with patch.object(Workspace, "read_text", replace_after_read):
            code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(observations, [True])
        result = json.loads(out)
        self.assertFalse(result["ok"])
        self.assertEqual(next(c for c in result["checks"] if c["name"] == "html_entry"), {
            "name": "html_entry", "ok": False, "detail": "index.html changed during verification.",
        })

    def test_optional_javascript_index_absence_stays_valid_linked_index_fails(self):
        manifest = dict(MANIFEST)
        manifest.pop("dependencies")
        (self.project / "package.json").write_bytes(json_bytes(manifest))
        outside = self.temp / "outside-optional.html"
        outside.write_text('<script type="module">/*' + CANARY + '*/</script>', encoding="utf-8")
        index = self.project / "index.html"
        index.unlink()
        self.symlink(index, outside)
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (2, ""))
        self.assertFalse(json.loads(out)["ok"])
        self.assertNotIn(CANARY, out)
        index.unlink()
        code, out, err = self.invoke(["verify", "--workspace", str(self.project)])
        self.assertEqual((code, err), (0, ""))
        result = json.loads(out)
        self.assertTrue(result["ok"])
        self.assertFalse(any(c["name"] == "html_entry" for c in result["checks"]))

    def test_actual_cross_turn_duplicate_rejects_whole_new_navigation_batch(self):
        bulk = self.project / "aa-bulk"
        selected = self.project / "zz-selected"
        bulk.mkdir()
        selected.mkdir()
        for index in range(205):
            (bulk / f"item-{index:03}.txt").write_text("synthetic", encoding="utf-8")
        (selected / "known.txt").write_text("synthetic chosen", encoding="utf-8")
        before = self.files()
        observed_directories = []
        original = Workspace.list_model_files

        def list_model_files(workspace, directory="."):
            observed_directories.append(directory)
            return original(workspace, directory)

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("write_text_file", "retained", {
                        "path": "docs/first-retained.txt", "content": "first permitted action",
                    }),
                    tool("list_project_files", "seen", {}),
                ]}
            self.assertEqual(step, 2)
            first = results(payload["messages"])
            self.assertTrue(first["retained"]["ok"])
            self.assertTrue(first["seen"]["result"]["truncated"])
            return {"tool_calls": [
                tool("list_project_files", "new-list", {"directory": "zz-selected"}),
                # This duplicate is from an earlier provider turn, not
                # merely a repeated ID within one message.
                tool("write_text_file", "seen", {
                    "path": "docs/forbidden-late-write.txt", "content": CANARY,
                }),
            ]}

        with patch.object(Workspace, "list_model_files", list_model_files):
            fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(len(fake.calls), 2)
        self.assertIn("duplicate tool-call IDs", err)
        self.assertNotIn(CANARY, err)
        self.assertEqual(observed_directories, ["."])
        self.assertEqual((self.project / "docs/first-retained.txt").read_text(), "first permitted action")
        self.assertFalse((self.project / "docs/forbidden-late-write.txt").exists())
        after = self.files()
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertEqual(set(after) - set(before), {
            "docs/first-retained.txt", ".pixelforge/traces.jsonl",
        })
        self.assertEqual([(e["tool"], e["ok"]) for e in self.trace() if e["event"] == "tool_result"],
                         [("write_text_file", True), ("list_project_files", True)])

    def test_actual_provider_contradictory_finish_reason_never_dispatches_write(self):
        before = self.files()

        def respond(_payload, step):
            self.assertEqual(step, 1)
            return ({"content": "Synthetic final stop.", "tool_calls": [
                tool("write_text_file", "contradictory", {
                    "path": "docs/no-stop-write.txt", "content": CANARY,
                }),
            ]}, "stop")

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(len(fake.calls), 1)
        self.assertIn("final stop but also returned tool calls", err)
        self.assertNotIn(CANARY, err)
        self.assertEqual(self.files(), before)
        self.assertFalse((self.project / "docs/no-stop-write.txt").exists())

    def test_actual_http_provider_extra_tool_fields_never_enter_next_history(self):
        ordinary = tool("read_text_file", "read-one", {"path": "src/main.js"})
        augmented = json.loads(json_bytes(ordinary))
        augmented["extension"] = CANARY
        augmented["function"]["provider_extension"] = CANARY

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [augmented]}
            assistant = payload["messages"][-2]
            self.assertEqual(assistant["role"], "assistant")
            self.assertEqual(assistant["tool_calls"], [ordinary])
            self.assertNotIn(CANARY, json.dumps(assistant["tool_calls"]))
            self.assertEqual(results(payload["messages"])["read-one"]["result"]["content"], SOURCE)
            return {"content": "Synthetic provider extras not forwarded as protocol history."}

        fake, code, out, err = self.ask(respond, read_only=True)
        self.assertEqual((code, out.strip()), (0, "Synthetic provider extras not forwarded as protocol history."))
        self.assertEqual(len(fake.calls), 2)
        evidence = json.loads(err)["review_evidence"]
        self.assertEqual(evidence["tool_results"]["read_text_file"]["success"], 1)
        self.assertFalse((self.project / ".pixelforge").exists())

    def test_actual_http_agent_truncated_listing_narrows_known_directory_read_only(self):
        bulk = self.project / "aa-bulk"
        chosen = self.project / "zz-selected"
        bulk.mkdir()
        chosen.mkdir()
        for index in range(205):
            (bulk / f"item-{index:03}.txt").write_text("synthetic", encoding="utf-8")
        known = "zz-selected/known.txt"
        (self.project / known).write_text("chosen synthetic metadata", encoding="utf-8")
        (self.project / ".env").write_text(CANARY, encoding="utf-8")
        before = self.files()

        def respond(payload, step):
            schemas = {item["function"]["name"]: item["function"]["parameters"]
                       for item in payload["tools"]}
            self.assertEqual(set(schemas), {"list_project_files", "read_text_file"})
            self.assertEqual(schemas["list_project_files"]["properties"]["directory"],
                             {"type": "string"})
            observed = results(payload["messages"])
            if step == 1:
                return {"tool_calls": [tool("list_project_files", "initial", {})]}
            if step == 2:
                first = observed["initial"]["result"]
                self.assertEqual(len(first["files"]), 200)
                self.assertIs(first["truncated"], True)
                self.assertNotIn(known, first["files"])
                self.assertNotIn(".env", first["files"])
                return {"tool_calls": [
                    tool("list_project_files", "directory", {"directory": "zz-selected"}),
                    tool("list_project_files", "outside-denied", {"directory": "../"}),
                ]}
            if step == 3:
                self.assertEqual(observed["directory"], {"ok": True, "result": {"files": [known]}})
                self.assertFalse(observed["outside-denied"]["ok"])
                self.assertNotIn(str(self.project), json.dumps(observed["outside-denied"]))
                return {"tool_calls": [tool("read_text_file", "known", {"path": known})]}
            self.assertEqual(observed["known"]["result"]["content"], "chosen synthetic metadata")
            return {"content": "Truncated observation narrowed to an explicit selected directory."}

        fake, code, out, err = self.ask(respond, read_only=True)
        self.assertEqual((code, out.strip()), (0, "Truncated observation narrowed to an explicit selected directory."))
        self.assertEqual(len(fake.calls), 4)
        evidence = json.loads(err)["review_evidence"]
        self.assertEqual(evidence["tool_results"]["list_project_files"]["success"], 2)
        self.assertEqual(evidence["tool_results"]["list_project_files"]["error"], 1)
        self.assertEqual(evidence["tool_results"]["read_text_file"]["success"], 1)
        self.assertTrue(all(value == "not_run" for value in evidence["checks"].values()))
        self.assertNotIn(CANARY, err)
        self.assertFalse((self.project / ".pixelforge").exists())
        self.assertEqual(self.files(), before)

        # The operator-facing local inspect contract remains the old
        # bounded list plus stderr notice, not the model-specific envelope.
        code, out, err = self.invoke(["inspect", "--workspace", str(self.project), "--json"])
        self.assertEqual(code, 0)
        operator = json.loads(out)
        self.assertEqual(set(operator), {"files"})
        self.assertEqual(len(operator["files"]), 200)
        self.assertIn("Showing only the first 200 project files", err)
        self.assertEqual(self.files(), before)

    def test_actual_http_agent_opaque_listing_fails_safely_and_read_only_evidence_recovers(self):
        if os.name != "posix":
            self.skipTest("POSIX opaque filename fixture unavailable.")
        opaque = os.fsencode(self.project) + b"/opaque-synthetic-\xff.txt"
        try:
            fd = os.open(opaque, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except (OSError, UnicodeError):
            self.skipTest("Filesystem does not permit opaque filename fixture.")
        with os.fdopen(fd, "wb") as file:
            file.write(b"synthetic")
        self.assertTrue(any("opaque-synthetic-" in name
                            for name in Workspace(self.project, create=False).list_files()))
        observed = []

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("list_project_files", "opaque-list", {}),
                    tool("read_text_file", "known-read", {"path": "src/main.js"}),
                ]}
            observed.append(results(payload["messages"]))
            return {"content": "Opaque listing refused; known selected path reviewed."}

        fake, code, out, err = self.ask(respond, read_only=True)
        self.assertEqual((code, out.strip()), (0, "Opaque listing refused; known selected path reviewed."))
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(observed[0]["opaque-list"], {
            "ok": False, "error": "Project listing contains a filename that is not valid UTF-8 text.",
        })
        self.assertEqual(observed[0]["known-read"]["result"]["content"], SOURCE)
        self.assertNotIn("opaque-synthetic-", json.dumps(observed[0]["opaque-list"]))
        evidence = json.loads(err)["review_evidence"]
        self.assertEqual(evidence["tool_results"]["list_project_files"]["error"], 1)
        self.assertEqual(evidence["tool_results"]["read_text_file"]["success"], 1)
        self.assertTrue(all(value == "not_run" for value in evidence["checks"].values()))
        self.assertFalse((self.project / ".pixelforge").exists())

    def test_injected_invalid_verifier_result_does_not_poison_next_http_provider_request(self):
        before = self.files()
        observations = []

        class MalformedFixtureVerifier:
            def as_dict(self):
                # Deliberately invalid extension result, not an actual
                # verifier observation. Nothing may serialize this canary.
                return {"ok": True, "nonfinite": float("nan"), "detail": CANARY}

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [
                    tool("verify_project", "invalid-result", {}),
                    tool("read_text_file", "known-read", {"path": "src/main.js"}),
                ]}
            observations.append(results(payload["messages"]))
            return {"content": "Malformed tool result refused without hiding the successful read."}

        with patch("pixelforge.tools.verify_project", return_value=MalformedFixtureVerifier()) as verify:
            fake, code, out, err = self.ask(respond)
        verify.assert_called_once()
        self.assertEqual((code, out.strip(), err), (
            0, "Malformed tool result refused without hiding the successful read.", "",
        ))
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual(observations[0]["invalid-result"], {
            "ok": False, "error": "Tool operation returned an invalid result.",
        })
        self.assertNotIn(CANARY, json.dumps(observations[0]["invalid-result"]))
        self.assertEqual(observations[0]["known-read"]["result"]["content"], SOURCE)
        after = self.files()
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertEqual(set(after) - set(before), {".pixelforge/traces.jsonl"})
        events = [event for event in self.trace() if event["event"] == "tool_result"]
        self.assertEqual([(event["tool"], event["ok"]) for event in events], [
            ("verify_project", False), ("read_text_file", True),
        ])

    def test_actual_agent_animation_draft_then_explicit_local_metadata_review(self):
        # The versioned synthetic example is an explicit fixture, not
        # generated pixels or independent license/permission evidence.
        example_file = Path(__file__).resolve().parents[1] / "docs/animation-handoff-example.json"
        complete = json.loads(example_file.read_bytes())
        pending = json.loads(example_file.read_bytes())
        pending["assets"][0]["source"] = {"kind": "authorized", "permission_confirmed": False}
        pending["assets"][0]["clips"][0]["timing"]["value"] = 10
        documents = {
            "docs/animation-pending.json": json_bytes(pending).decode("utf-8") + "\n",
            "docs/animation-review.json": json_bytes(complete).decode("utf-8") + "\n",
        }
        before = self.files()

        def respond(payload, step):
            if step == 1:
                # Scripted provider writes two drafts selected by this test.
                # The agent has no animation execution or asset generation tool.
                names = {schema["function"]["name"] for schema in payload["tools"]}
                self.assertNotIn("review_handoff", names)
                return {"tool_calls": [
                    tool("write_text_file", f"draft-{n}", {"path": path, "content": text})
                    for n, (path, text) in enumerate(documents.items())
                ]}
            observed = results(payload["messages"])
            for n, path in enumerate(documents):
                self.assertEqual(observed[f"draft-{n}"], {"ok": True, "result": {"written": path}})
            return {"content": "Draft metadata saved for explicit review; no asset or runtime checked."}

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (
            0, "Draft metadata saved for explicit review; no asset or runtime checked.", "",
        ))
        self.assertEqual(len(fake.calls), 2)
        after = self.files()
        self.assertEqual({name: after[name] for name in before}, before)
        self.assertEqual(set(after) - set(before), {*documents, ".pixelforge/traces.jsonl"})
        self.assertEqual(list((self.project / "assets").iterdir()), [])

        def selected_cli(data, mode="json", entry=animation_handoff.main):
            # Explicit caller selection: supply bytes as stdin. Standalone
            # review must not access a workspace, provider config or transport.
            out, err = io.StringIO(), io.StringIO()
            with (
                patch.object(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(data))),
                patch.object(Workspace, "__init__", side_effect=AssertionError("No workspace access.")),
                patch.object(config.Settings, "from_env", side_effect=AssertionError("No model config.")),
                patch.object(urllib.request, "urlopen", side_effect=AssertionError("No model transport.")),
                patch.dict(os.environ, {"PIXELFORGE_API_KEY": CANARY + "\ninvalid"}),
                redirect_stdout(out), redirect_stderr(err),
            ):
                status = entry(["--stdin", "--format", mode])
            return status, out.getvalue(), err.getvalue()

        for path, expected_status, expected_exit in (
            ("docs/animation-pending.json", "needs_decisions", 1),
            ("docs/animation-review.json", "consistent", 0),
        ):
            with self.subTest(path=path):
                # Only the explicitly chosen, saved text is read; no automatic
                # use of arbitrary model content or discovered asset paths.
                data = Workspace(self.project, create=False).read_text(path).encode("utf-8")
                self.assertEqual(data, documents[path].encode("utf-8"))
                parsed = animation_handoff.read_manifest(io.BytesIO(data))
                expected = animation_handoff.review_handoff(parsed)
                status, out, err = selected_cli(data)
                self.assertEqual((status, err), (expected_exit, ""))
                self.assertEqual(json.loads(out), expected)
                self.assertEqual(expected["status"], expected_status)
                self.assertEqual(expected["acceptance"], {
                    "declared_metadata_checked": True, "asset_files": "not_read",
                    "permission": "not_verified", "visual_quality": "not_run",
                    "frame_rendering": "not_run", "runtime_timing": "not_run",
                    "gameplay": "not_run", "device": "not_run",
                })
                self.assertNotIn(CANARY, out)
                self.assertNotIn(KEY, out)
                status, markdown, err = selected_cli(data, "markdown")
                self.assertEqual((status, err), (expected_exit, ""))
                self.assertIn("No asset file, image, permission, game or device was inspected.", markdown)
        invalid = json.loads(json_bytes(complete))
        invalid["assets"][0]["id"] = "../" + CANARY
        status, out, err = selected_cli(json_bytes(invalid))
        self.assertEqual((status, out), (2, ""))
        self.assertNotIn(CANARY, err)
        self.assertNotIn(KEY, err)
        self.assertEqual(self.files(), after)

        # The caller can explicitly choose both saved declarations as a
        # separate animation revision review. No guessed file alignment,
        # model request, asset read or general plan operation is involved.
        selector = Workspace(self.project, create=False)
        chosen_before = animation_handoff.read_manifest(io.BytesIO(
            selector.read_text("docs/animation-pending.json").encode("utf-8")
        ))
        chosen_after = animation_handoff.read_manifest(io.BytesIO(
            selector.read_text("docs/animation-review.json").encode("utf-8")
        ))
        pair = {"schema": animation_handoff_diff.INPUT_SCHEMA,
                "before": chosen_before, "after": chosen_after}
        revision = animation_handoff_diff.compare_handoffs(chosen_before, chosen_after)
        self.assertEqual(revision["comparison_status"], "compared")
        self.assertEqual((revision["before_status"], revision["after_status"]),
                         ("needs_decisions", "consistent"))
        asset = revision["assets"][0]
        self.assertEqual(asset["changed_values"]["source"], {
            "before": {"kind": "authorized", "permission_confirmed": False},
            "after": {"kind": "original", "permission_confirmed": None},
        })
        clip = next(item for item in asset["clips"] if item["id"] == "idle")
        self.assertEqual(clip["declared_cycle_before"], {"numerator_ms": 200, "denominator": 1})
        self.assertEqual(clip["declared_cycle_after"], {"numerator_ms": 500, "denominator": 3})
        self.assertEqual(clip["declared_cycle_change"], "shorter")
        self.assertEqual(revision["acceptance"], {
            "asset_files": "not_read", "permission": "not_verified", "rendering": "not_run",
            "gameplay": "not_run", "device": "not_run",
        })
        status, out, err = selected_cli(json_bytes(pair), entry=animation_handoff_diff.main)
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(json.loads(out), revision)
        status, markdown, err = selected_cli(json_bytes(pair), "markdown",
                                             entry=animation_handoff_diff.main)
        self.assertEqual((status, err), (0, ""))
        self.assertIn("200 ms", markdown)
        self.assertIn("500/3 ms", markdown)
        reverse = {"schema": animation_handoff_diff.INPUT_SCHEMA,
                   "before": chosen_after, "after": chosen_before}
        status, out, err = selected_cli(json_bytes(reverse), entry=animation_handoff_diff.main)
        self.assertEqual((status, err), (1, ""))
        self.assertEqual(json.loads(out)["after_status"], "needs_decisions")

        # Independently export a schematic of the already selected metadata.
        # This is vector layout of declarations, never an image or asset read.
        schematic = animation_handoff_svg.build_schematic(
            chosen_after, asset_id="player", page=1, theme="dark",
        )
        self.assertEqual((schematic.asset_id, schematic.page, schematic.page_count,
                          schematic.metadata_status), ("player", 1, 1, "consistent"))

        def selected_svg(data, asset_id="player"):
            out, err = io.StringIO(), io.StringIO()
            with (
                patch.object(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(data))),
                patch.object(Workspace, "__init__", side_effect=AssertionError("No workspace access.")),
                patch.object(config.Settings, "from_env", side_effect=AssertionError("No model config.")),
                patch.object(urllib.request, "urlopen", side_effect=AssertionError("No model transport.")),
                redirect_stdout(out), redirect_stderr(err),
            ):
                status = animation_handoff_svg.main(
                    ["--stdin", "--asset", asset_id, "--page", "1", "--theme", "dark"],
                )
            return status, out.getvalue(), err.getvalue()

        status, svg, err = selected_svg(documents["docs/animation-review.json"].encode("utf-8"))
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(svg, schematic.svg)
        root = ET.fromstring(svg)
        namespace = "{http://www.w3.org/2000/svg}"
        self.assertEqual(root.tag, namespace + "svg")
        self.assertIsNotNone(root.find(namespace + "title"))
        self.assertIsNotNone(root.find(namespace + "desc"))
        text = " ".join(root.itertext())
        self.assertIn("500/3 ms", text)
        self.assertIn("No actual image, sprite pixels", text)
        for element in root.iter():
            self.assertNotIn(element.tag.split("}")[-1], {"script", "image", "foreignObject"})
            self.assertFalse(any(key.endswith("href") for key in element.attrib))
        status, svg, err = selected_svg(documents["docs/animation-pending.json"].encode("utf-8"))
        self.assertEqual((status, err), (1, ""))
        self.assertEqual(ET.fromstring(svg).tag, namespace + "svg")
        status, svg, err = selected_svg(
            documents["docs/animation-review.json"].encode("utf-8"),
            asset_id="../" + CANARY,
        )
        self.assertEqual((status, svg), (2, ""))
        self.assertNotIn(CANARY, err)
        self.assertEqual(self.files(), after)

    def test_actual_asset_manifest_agent_and_explicit_binary_integrity_are_separate_from_animation(self):
        # Create selected synthetic test bytes ourselves; no binary generator
        # or asset network operation is exposed to this scripted provider.
        png = synthetic_rgba_sheet()
        asset_path = self.project / "assets/player.png"
        asset_path.write_bytes(png)
        digest = hashlib.sha256(png).hexdigest()
        declared = {
            "schema": asset_integrity.MANIFEST_SCHEMA,
            "assets": [{
                "id": "player", "path": "assets/player.png", "sha256": digest,
                "kind": "sprite_sheet", "width": 48, "height": 16,
                "frame_width": 16, "frame_height": 16,
            }],
        }
        metadata = (Path(__file__).resolve().parents[1]
                    / "docs/animation-handoff-example.json").read_bytes()
        pending_plan = json.loads(metadata)
        pending_plan["assets"][0]["source"] = {"kind": "authorized", "permission_confirmed": False}
        pending_bytes = json_bytes(pending_plan)
        manifest_text = json_bytes(declared).decode("utf-8")
        before = self.files()

        def respond(payload, step):
            names = {item["function"]["name"] for item in payload["tools"]}
            self.assertNotIn("verify_local_assets", names)
            self.assertNotIn("review_handoff", names)
            self.assertNotIn("verify_sprite_alignment", names)
            if step == 1:
                return {"tool_calls": [
                    tool("write_text_file", "asset-manifest", {
                        "path": "pixelforge-assets.json", "content": manifest_text,
                    }),
                    tool("write_text_file", "animation-contract", {
                        "path": "docs/animation-contract.json", "content": metadata.decode("utf-8"),
                    }),
                    tool("write_text_file", "pending-animation-contract", {
                        "path": "docs/animation-pending.json", "content": pending_bytes.decode("utf-8"),
                    }),
                    tool("verify_project", "static-only", {}),
                ]}
            observed = results(payload["messages"])
            self.assertTrue(observed["asset-manifest"]["ok"])
            self.assertTrue(observed["animation-contract"]["ok"])
            self.assertTrue(observed["pending-animation-contract"]["ok"])
            self.assertTrue(observed["static-only"]["result"]["ok"])
            self.assertNotIn("asset_integrity", observed["static-only"]["result"])
            return {"content": "Synthetic declarations saved; asset and animation review still explicit."}

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (
            0, "Synthetic declarations saved; asset and animation review still explicit.", "",
        ))
        self.assertEqual(len(fake.calls), 2)
        after = self.files()
        self.assertEqual({name: after[name] for name in before}, before)
        self.assertEqual(set(after) - set(before), {
            "pixelforge-assets.json", "docs/animation-contract.json", "docs/animation-pending.json",
            ".pixelforge/traces.jsonl",
        })
        self.assertEqual(after["pixelforge-assets.json"], manifest_text.encode("utf-8"))
        self.assertEqual(after["docs/animation-contract.json"], metadata)
        self.assertEqual(after["docs/animation-pending.json"], pending_bytes)
        self.assertEqual(after["assets/player.png"], png)

        # Separately select the fixed manifest in the chosen project and
        # the exact handoff bytes. Neither operation depends on model config
        # or an actual provider. Asset status does not include paths/digests.
        with (
            patch.object(config.Settings, "from_env", side_effect=AssertionError("No model config.")),
            patch.object(urllib.request, "urlopen", side_effect=AssertionError("No model transport.")),
        ):
            integrity = asset_integrity.verify_local_assets(self.project)
            asset_integrity.validate_asset_result(integrity)
            picked = Workspace(self.project, create=False).read_text("docs/animation-contract.json").encode("utf-8")
            animation = animation_handoff.review_handoff(
                animation_handoff.read_manifest(io.BytesIO(picked))
            )
        self.assertEqual(animation["status"], "consistent")
        self.assertEqual(animation["acceptance"]["asset_files"], "not_read")
        self.assertEqual(animation["acceptance"]["permission"], "not_verified")
        self.assertEqual(animation["acceptance"]["gameplay"], "not_run")
        self.assertEqual(self.files(), after)
        if integrity["issue_code"] == "descriptor_paths_unavailable":
            self.assertEqual(integrity["status"], "unverified")
            self.assertFalse(integrity["ok"])
            self.skipTest("Local pinned-descriptor asset profile unavailable on this platform.")
        self.assertEqual(integrity, {
            "schema": asset_integrity.RESULT_SCHEMA, "profile": asset_integrity.PROFILE,
            "ok": True, "status": "verified_profile", "selected_count": 1,
            "verified_count": 1, "failed_position": None, "issue_code": "none",
            "caveats": list(asset_integrity.CAVEATS),
        })
        safe = json.dumps(integrity)
        self.assertNotIn("assets/player.png", safe)
        self.assertNotIn(digest, safe)
        self.assertNotIn("player", safe)
        self.assertNotIn(str(self.project), safe)

        # A separate explicit alignment API connects the original selected
        # artist bytes with the *actual* chosen PNG profile, not with a
        # previously supplied success status or merely a matching ID.
        with (
            patch.object(config.Settings, "from_env", side_effect=AssertionError("No model config.")),
            patch.object(urllib.request, "urlopen", side_effect=AssertionError("No model transport.")),
        ):
            aligned = sprite_alignment.verify_sprite_alignment(self.project, picked)
            sprite_alignment.validate_sprite_alignment_result(aligned)
            selected_pending = Workspace(self.project, create=False).read_text(
                "docs/animation-pending.json"
            ).encode("utf-8")
            unresolved = sprite_alignment.verify_sprite_alignment(self.project, selected_pending)
            sprite_alignment.validate_sprite_alignment_result(unresolved)
        self.assertEqual(aligned, {
            "schema": sprite_alignment.RESULT_SCHEMA, "status": "aligned_geometry",
            "geometry_aligned": True, "planning_status": "consistent",
            "planned_asset_count": 1, "planned_frame_count": 3, "selected_asset_count": 1,
            "verified_asset_count": 1, "verified_frame_count": 3, "verified_grid_frame_count": 3,
            "failed_asset_position": None, "failed_frame_position": None,
            "issue_code": "none", "integrity_issue_code": None,
            "caveats": list(sprite_alignment.CAVEATS),
        })
        self.assertTrue(unresolved["geometry_aligned"])
        self.assertEqual(unresolved["planning_status"], "needs_decisions")
        self.assertEqual(unresolved["verified_grid_frame_count"], 3)
        for report in (aligned, unresolved):
            wire = json.dumps(report)
            for private in (digest, "assets/player.png", str(self.project), "player"):
                self.assertNotIn(private, wire)
        out, err = io.StringIO(), io.StringIO()
        status = sprite_alignment.run(["--workspace", str(self.project)],
                                      stdin=io.BytesIO(picked), stdout=out, stderr=err)
        self.assertEqual((status, err.getvalue()), (0, ""))
        self.assertEqual(json.loads(out.getvalue()), aligned)
        self.assertEqual(self.files(), after)

        # Invalid grid geometry is rejected before acquiring PNG payloads.
        mismatched = json.loads(picked)
        mismatched["assets"][0]["frames"][0]["rect"]["x"] = 1
        with (
            patch.object(asset_integrity, "_read_selected", wraps=asset_integrity._read_selected) as reads,
            patch.object(asset_integrity, "_verify_png_profile", wraps=asset_integrity._verify_png_profile) as profile,
        ):
            rejected = sprite_alignment.verify_sprite_alignment(self.project, json_bytes(mismatched))
        sprite_alignment.validate_sprite_alignment_result(rejected)
        self.assertEqual([call.args[1] for call in reads.call_args_list], [asset_integrity.MANIFEST_NAME])
        profile.assert_not_called()
        self.assertEqual((rejected["geometry_aligned"], rejected["issue_code"],
                          rejected["verified_asset_count"], rejected["verified_frame_count"]),
                         (False, "frame_not_declared_grid_cell", 0, 0))

        # Independent actual binary change leaves the declared animation
        # contract consistent but invalidates the explicitly recorded checksum.
        changed = synthetic_rgba_sheet(changed=True)
        self.assertNotEqual(changed, png)
        asset_path.write_bytes(changed)
        invalid = asset_integrity.verify_local_assets(self.project)
        asset_integrity.validate_asset_result(invalid)
        self.assertEqual((invalid["status"], invalid["issue_code"],
                          invalid["verified_count"], invalid["failed_position"]),
                         ("invalid", "asset_digest_mismatch", 0, 1))
        self.assertEqual(animation_handoff.review_handoff(json.loads(picked)), animation)
        self.assertNotIn(digest, json.dumps(invalid))
        now_misaligned = sprite_alignment.verify_sprite_alignment(self.project, picked)
        sprite_alignment.validate_sprite_alignment_result(now_misaligned)
        self.assertEqual((now_misaligned["geometry_aligned"], now_misaligned["issue_code"],
                          now_misaligned["integrity_issue_code"], now_misaligned["verified_frame_count"]),
                         (False, "asset_file_failed", "asset_digest_mismatch", 0))
        self.assertEqual(now_misaligned["planning_status"], "consistent")

        # A link to identical outside bytes is not a selected safe file.
        outside = self.temp / "outside-player.png"
        outside.write_bytes(png)
        asset_path.unlink()
        self.symlink(asset_path, outside)
        with patch.object(asset_integrity, "_verify_png_profile", wraps=asset_integrity._verify_png_profile) as check:
            linked = asset_integrity.verify_local_assets(self.project)
        check.assert_not_called()
        asset_integrity.validate_asset_result(linked)
        self.assertFalse(linked["ok"])
        self.assertEqual(linked["issue_code"], "asset_path_invalid")
        self.assertNotIn(str(outside), json.dumps(linked))
        self.assertNotIn(digest, json.dumps(linked))
        self.assertEqual(outside.read_bytes(), png)
        linked_alignment = sprite_alignment.verify_sprite_alignment(self.project, picked)
        sprite_alignment.validate_sprite_alignment_result(linked_alignment)
        self.assertEqual((linked_alignment["geometry_aligned"], linked_alignment["issue_code"],
                          linked_alignment["integrity_issue_code"]),
                         (False, "asset_file_failed", "asset_path_invalid"))
        self.assertNotIn(str(outside), json.dumps(linked_alignment))

    def test_actual_explicit_asset_selection_drafts_private_manifest_then_caller_saves(self):
        png = synthetic_rgba_sheet()
        (self.project / "assets/player.png").write_bytes(png)
        digest = hashlib.sha256(png).hexdigest()
        selection = {
            "schema": asset_manifest_draft.SELECTION_SCHEMA,
            "assets": [{"id": "player", "path": "assets/player.png",
                        "kind": "sprite_sheet", "frame_width": 16, "frame_height": 16}],
        }
        selected_bytes = json_bytes(selection)
        before = self.files()

        def respond(payload, step):
            names = {item["function"]["name"] for item in payload["tools"]}
            self.assertNotIn("draft_asset_manifest", names)
            self.assertNotIn("review_asset_selection", names)
            observed = results(payload["messages"])
            if step == 1:
                return {"tool_calls": [
                    tool("list_project_files", "selected-assets", {"directory": "assets"}),
                ]}
            if step == 2:
                self.assertEqual(observed["selected-assets"], {
                    "ok": True, "result": {"files": ["assets/player.png"]},
                })
                return {"tool_calls": [
                    tool("write_text_file", "selection-only", {
                        "path": "docs/selected-assets.json", "content": selected_bytes.decode("utf-8"),
                    }),
                ]}
            self.assertTrue(observed["selection-only"]["ok"])
            return {"content": "Explicit synthetic selection saved; no manifest drafted or written automatically."}

        fake, code, out, err = self.ask(respond)
        self.assertEqual((code, out.strip(), err), (
            0, "Explicit synthetic selection saved; no manifest drafted or written automatically.", "",
        ))
        self.assertEqual(len(fake.calls), 3)
        after_agent = self.files()
        self.assertEqual({k: after_agent[k] for k in before}, before)
        self.assertEqual(set(after_agent) - set(before), {"docs/selected-assets.json", ".pixelforge/traces.jsonl"})
        self.assertFalse((self.project / asset_integrity.MANIFEST_NAME).exists())
        actual_selection = Workspace(self.project, create=False).read_text("docs/selected-assets.json").encode("utf-8")
        self.assertEqual(actual_selection, selected_bytes)

        with (patch.object(config.Settings, "from_env", side_effect=AssertionError("No model config.")),
              patch.object(urllib.request, "urlopen", side_effect=AssertionError("No model transport."))):
            missing = asset_integrity.verify_local_assets(self.project)
            status = asset_manifest_draft.review_asset_selection(self.project, actual_selection)
            draft = asset_manifest_draft.draft_asset_manifest(self.project, actual_selection)
        asset_manifest_draft.validate_asset_draft_report(status)
        self.assertEqual(draft.report, status)
        self.assertEqual(self.files(), after_agent)
        if status["issue_code"] == "descriptor_paths_unavailable":
            self.assertFalse(status["eligible_for_manifest"])
            self.assertIsNone(draft.private_manifest)
            self.skipTest("Local pinned-descriptor asset profile unavailable on this platform.")
        self.assertEqual(missing["issue_code"], "manifest_missing")
        self.assertEqual(status, {
            "schema": asset_manifest_draft.RESULT_SCHEMA, "status": "verified_selection",
            "eligible_for_manifest": True, "selected_count": 1, "verified_count": 1,
            "failed_position": None, "issue_code": "none", "integrity_issue_code": None,
            "caveats": list(asset_manifest_draft.CAVEATS),
        })
        self.assertNotIn("assets/player.png", json.dumps(status))
        self.assertNotIn(digest, json.dumps(status))
        self.assertNotIn("player", json.dumps(status))
        expected = {"schema": asset_integrity.MANIFEST_SCHEMA, "assets": [{
            **selection["assets"][0], "width": 48, "height": 16, "sha256": digest,
        }]}
        self.assertEqual(draft.private_manifest, expected)

        def explicit_draft_cli(mode, data):
            stdout, stderr = io.StringIO(), io.StringIO()
            with (patch.object(config.Settings, "from_env", side_effect=AssertionError("No model config.")),
                  patch.object(urllib.request, "urlopen", side_effect=AssertionError("No model transport."))):
                rc = asset_manifest_draft.run(["--workspace", str(self.project), mode],
                                              stdin=io.BytesIO(data), stdout=stdout, stderr=stderr)
            return rc, stdout.getvalue(), stderr.getvalue()

        rc, out, err = explicit_draft_cli("--status", actual_selection)
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(json.loads(out), status)
        rc, out, err = explicit_draft_cli("--manifest", actual_selection)
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(json.loads(out), expected)

        # A selected missing second asset cannot produce a partial private
        # manifest even when the first asset was actually verified.
        incomplete = json.loads(actual_selection)
        incomplete["assets"].append({"id": "missing", "path": "assets/missing.png", "kind": "image"})
        incomplete_bytes = json_bytes(incomplete)
        rejected = asset_manifest_draft.draft_asset_manifest(self.project, incomplete_bytes)
        self.assertFalse(rejected.report["eligible_for_manifest"])
        self.assertEqual(rejected.report["verified_count"], 1)
        self.assertEqual(rejected.report["failed_position"], 2)
        self.assertIsNone(rejected.private_manifest)
        rc, out, err = explicit_draft_cli("--manifest", incomplete_bytes)
        self.assertEqual((rc, out), (1, ""))
        self.assertEqual(json.loads(err), rejected.report)
        self.assertNotIn("assets/missing.png", err)
        self.assertNotIn(digest, err)
        self.assertEqual(self.files(), after_agent)

        # Explicit caller action, distinct from the agent and draft API.
        private_text = json_bytes(draft.private_manifest).decode("utf-8")
        Workspace(self.project, create=False).write_text(asset_integrity.MANIFEST_NAME, private_text)
        self.assertTrue(asset_integrity.verify_local_assets(self.project)["ok"])
        self.assertEqual((self.project / asset_integrity.MANIFEST_NAME).read_bytes(), private_text.encode("utf-8"))
        after_save = self.files()
        self.assertEqual(set(after_save) - set(after_agent), {asset_integrity.MANIFEST_NAME})
        self.assertEqual(after_save["assets/player.png"], png)
        # A subsequent draft does not replace the now-existing manifest.
        repeated = asset_manifest_draft.draft_asset_manifest(self.project, actual_selection)
        self.assertEqual(repeated.private_manifest, expected)
        self.assertEqual(self.files(), after_save)

    def test_explicit_host_selected_change_review_through_real_provider_without_default_activation(self):
        workspace = Workspace(self.project, create=False)
        name = "review_selected_workspace_changes"
        selected = ["docs/PROJECT_NOTES.md", "src/main.js", "docs/future.txt"]
        for builder in (build_registry, build_review_registry):
            self.assertNotIn(name, {item["function"]["name"] for item in builder(workspace).schemas()})
        registry = build_review_registry(workspace)
        evidence = ReviewEvidence()
        before = self.files()
        reads = []
        original_read = Workspace.read_text
        new_content = "Host-authorized changed synthetic content " + CANARY

        def observed_read(obj, path, *args, **kwargs):
            reads.append(path)
            return original_read(obj, path, *args, **kwargs)

        # The host chooses and locks the paths; no model is allowed to
        # supply a path list or cause reading at registration/schema time.
        with patch.object(Workspace, "read_text", observed_read):
            registry.register(create_selected_workspace_review_tool(workspace, selected))
            self.assertEqual(reads, [])

            def respond(payload, step):
                schema = next(item["function"]["parameters"] for item in payload["tools"]
                              if item["function"]["name"] == name)
                self.assertEqual(set(schema["properties"]), {"action"})
                self.assertFalse(schema["additionalProperties"])
                observed = results(payload["messages"])
                if step == 1:
                    return {"tool_calls": [
                        tool(name, "before-capture", {"action": "compare"}),
                        tool(name, "path-denied", {"action": "capture", "paths": ["../" + CANARY]}),
                        tool(name, "capture", {"action": "capture"}),
                    ]}
                if step == 2:
                    self.assertFalse(observed["before-capture"]["ok"])
                    self.assertFalse(observed["path-denied"]["ok"])
                    baseline = observed["capture"]["result"]
                    self.assertEqual(baseline["phase"], "baseline")
                    self.assertEqual(baseline["entries"], [
                        {"position": 1, "state": "observed"}, {"position": 2, "state": "observed"},
                        {"position": 3, "state": "missing"},
                    ])
                    self.assertEqual(reads, selected)
                    # Explicit synthetic host changes, not model tool writes.
                    (self.project / selected[0]).write_text(new_content, encoding="utf-8")
                    (self.project / selected[2]).write_text("host-created", encoding="utf-8")
                    return {"tool_calls": [
                        tool(name, "compare", {"action": "compare"}),
                        tool(name, "recapture-denied", {"action": "capture"}),
                    ]}
                compared = observed["compare"]["result"]
                self.assertEqual(compared["phase"], "comparison")
                self.assertEqual([entry["change"] for entry in compared["entries"]],
                                 ["changed", "unchanged", "created"])
                self.assertEqual([entry["position"] for entry in compared["entries"]], [1, 2, 3])
                self.assertEqual((compared["counts"]["changed"], compared["counts"]["unchanged"],
                                  compared["counts"]["created"]), (1, 1, 1))
                self.assertFalse(observed["recapture-denied"]["ok"])
                for report in (observed["capture"]["result"], compared):
                    wire = json.dumps(report)
                    for private in (*selected, CANARY, new_content, str(self.project),
                                    hashlib.sha256(new_content.encode("utf-8")).hexdigest()):
                        self.assertNotIn(private, wire)
                    self.assertTrue(all(value == "not_run" for value in report["checks"].values()))
                return {"content": "Host-selected ordinal content observations compared."}

            fake = ScriptedTransport(respond)
            provider = OpenAICompatibleProvider(ENDPOINT, MODEL, KEY, 5)
            runtime = AgentRuntime(provider, registry, max_steps=5, review_evidence=evidence)
            with patch.object(urllib.request, "urlopen", side_effect=fake):
                output = runtime.run(PROMPT, system_prompt="Host-approved explicit selected-text review only.")
            self.assertEqual(output, "Host-selected ordinal content observations compared.")
            self.assertEqual(len(fake.calls), 3)
            self.assertEqual(reads, selected + selected)
        report = evidence.as_dict()
        self.assertEqual(report["reply_status"], "final_reply_received")
        self.assertEqual(report["tool_results"]["other_requests"]["success"], 2)
        self.assertEqual(report["tool_results"]["other_requests"]["error"], 3)
        self.assertTrue(all(value == "not_run" for value in report["checks"].values()))
        after = self.files()
        self.assertEqual(set(after) - set(before), {selected[2]})
        self.assertEqual({k: after[k] for k in before if k != selected[0]},
                         {k: v for k, v in before.items() if k != selected[0]})
        self.assertEqual(after[selected[0]], new_content.encode("utf-8"))
        self.assertFalse((self.project / ".pixelforge").exists())

    def test_actual_authority_preflight_refuses_encoded_host_then_explicit_path_retry(self):
        selected = self.temp / "new-workspace"
        bad_endpoint = "https://fixture%0A" + CANARY + ".invalid/v1"
        prohibited_requests = []

        def forbidden(request, **_):
            prohibited_requests.append(request)
            raise AssertionError("Malformed authority must not obtain a provider request.")

        with patch.dict(os.environ, {"PIXELFORGE_BASE_URL": bad_endpoint}):
            code, out, err = self.invoke(["check-config"])
            self.assertEqual((code, err), (2, ""))
            setup = json.loads(out)
            self.assertFalse(setup["ok"])
            endpoint_check = next(row for row in setup["checks"]
                                  if row["setting"] == "PIXELFORGE_BASE_URL")
            self.assertFalse(endpoint_check["ok"])
            self.assertNotIn(CANARY, out)
            self.assertNotIn(KEY, out)
            code, out, err = self.invoke([
                "ask", "--workspace", str(selected), "--prompt", PROMPT,
            ], transport=forbidden)
        self.assertEqual((code, out), (1, ""))
        self.assertFalse(prohibited_requests)
        self.assertFalse(selected.exists())
        self.assertNotIn(CANARY, err)
        self.assertNotIn(KEY, err)

        # Percent-encoded path bytes are allowed, distinct from percent
        # escapes in an authority. The actual provider adapter must preserve
        # the explicit selected request path and the valid ordinary write.
        good_endpoint = "https://local-fixture.invalid/a%20b/%D0%B1/v1"

        def respond(payload, step):
            if step == 1:
                return {"tool_calls": [tool("write_text_file", "explicit-write", {
                    "path": "docs/selected.txt", "content": "synthetic selected file",
                })]}
            self.assertEqual(results(payload["messages"])["explicit-write"], {
                "ok": True, "result": {"written": "docs/selected.txt"},
            })
            return {"content": "Explicit configured path and selected workspace verified by fixture."}

        with patch.dict(os.environ, {"PIXELFORGE_BASE_URL": good_endpoint}):
            fake, code, out, err = self.ask(respond, workspace=selected, endpoint=good_endpoint)
        self.assertEqual((code, out.strip(), err), (
            0, "Explicit configured path and selected workspace verified by fixture.", "",
        ))
        self.assertEqual(len(fake.calls), 2)
        self.assertEqual((selected / "docs/selected.txt").read_text(), "synthetic selected file")
        self.assertNotIn(KEY, (selected / ".pixelforge/traces.jsonl").read_text())
        self.assertFalse((self.project / "docs/selected.txt").exists())

    def test_actual_diagnose_withholds_synthetic_configured_echo_without_changing_transport(self):
        # An explicitly synthetic credential, never an actual user's key.
        # The fake provider reflects it literally and once-percent encoded.
        encoded_key = "".join(f"%{ord(character):02X}" for character in KEY)
        endpoint = ENDPOINT + "/" + encoded_key
        offered = ["ordinary-one", "prefix-" + KEY, "encoded-" + encoded_key,
                   "ordinary-one", "ordinary-two"]
        calls = []
        before = self.files()

        def respond(request, *, timeout):
            self.assertEqual(timeout, 5)
            self.assertEqual(request.get_header("Authorization"), "Bearer " + KEY)
            calls.append((request.get_method(), request.full_url))
            if request.get_method() == "GET":
                self.assertEqual(request.full_url, endpoint + "/models")
                data = {"data": [{"id": ident} for ident in offered]}
            else:
                self.assertEqual(request.full_url, endpoint + "/chat/completions")
                self.assertEqual(json.loads(request.data), {
                    "model": MODEL, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 1,
                })
                data = {"choices": [{"message": {"content": KEY}, "finish_reason": "stop"}]}
            body = json_bytes(data)
            response = io.BytesIO(body)
            response.status = 200
            response.headers = Message()
            response.headers["Content-Length"] = str(len(body))
            return response

        with patch.dict(os.environ, {"PIXELFORGE_BASE_URL": endpoint}):
            code, out, err = self.invoke(["diagnose"], transport=respond)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(calls, [
            ("GET", endpoint + "/models"), ("POST", endpoint + "/chat/completions"),
        ])
        report = json.loads(out)
        self.assertTrue(report["models"])  # structurally valid list, independent chat
        self.assertTrue(report["chat_completions"])
        self.assertEqual(report["endpoint"], "<endpoint omitted>")
        self.assertEqual(report["model_ids"], ["ordinary-one", "ordinary-two"])
        self.assertIn("Model list display omitted 2 distinct id(s) containing credential-like text.",
                      report["diagnostics"])
        self.assertNotIn(KEY, out)
        self.assertNotIn(encoded_key, out)
        self.assertEqual(self.files(), before)

    def test_actual_invalid_credential_preflight_prevents_workspace_and_provider_request(self):
        """Local credential validation must precede any provider or workspace access."""
        selected = self.temp / "never-created"
        bad_key = CANARY + "\ninvalid"
        with patch.dict(os.environ, {"PIXELFORGE_API_KEY": bad_key}):
            fake, code, out, err = self.ask(
                lambda *_: {"content": "Fixture must not receive this request."},
                workspace=selected, key=bad_key,
            )
        self.assertEqual(code, 1)
        self.assertEqual(len(fake.calls), 0)
        self.assertEqual(out, "")
        self.assertFalse(selected.exists())
        self.assertNotIn(CANARY, err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
