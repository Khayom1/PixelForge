"""Offline artist metadata handoff: actual entrypoint, bounded shape and semantics."""

from __future__ import annotations

import copy
import io
import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from pixelforge import animation_handoff as ah

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "docs" / "animation-handoff-example.json"
MARK = "<script>private-fixture</script>/not/a/path"


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def asset(raw):
    return raw["assets"][0]


def codes(r):
    return {x["code"] for x in r["issues"]}


def run_cli(tmp_path, *flags, input_bytes=None):
    env = dict(os.environ)
    env.update(
        PYTHONPATH=str(ROOT / "src"),
        PYTHONDONTWRITEBYTECODE="1",
        PIXELFORGE_BASE_URL="https://should-not-be-used.invalid",
        PIXELFORGE_API_KEY=MARK,
        PIXELFORGE_MODEL=MARK,
        PIXELFORGE_TIMEOUT="not-a-number",
        PIXELFORGE_MAX_STEPS="not-a-number",
        PYTHONIOENCODING="ascii",
    )
    return subprocess.run(
        [sys.executable, "-B", "-m", "pixelforge.animation_handoff", *flags],
        cwd=tmp_path, env=env, input=input_bytes, capture_output=True, timeout=10, check=False,
    )


def test_complete_actual_example_is_metadata_consistent_not_a_game_acceptance():
    raw = example()
    before = copy.deepcopy(raw)
    result = ah.review_handoff(raw)
    assert raw == before
    assert result == ah.review_handoff(raw)
    assert result["schema"] == ah.OUTPUT_SCHEMA
    assert result["status"] == "consistent"
    assert result["issues"] == []
    assert result["summary"] == {
        "asset_count": 1, "frame_count": 3, "clip_count": 2, "transition_count": 3,
        "conflict_count": 0, "decision_count": 0,
    }
    a = result["assets"][0]
    assert a["provenance"] == "declared_original"
    assert a["frames"] == asset(raw)["frames"]
    assert a["transitions"] == asset(raw)["transitions"]
    loop, once = a["clips"]
    assert loop["sequence"] == ["idle_a", "idle_b"]
    assert loop["resolved_entries"] == 2
    assert loop["declared_cycle_duration"] == {"numerator_ms": 500, "denominator": 3}
    assert once["sequence"] == ["idle_b", "action_a", "idle_a"]
    assert once["declared_cycle_duration"] == {"numerator_ms": 235, "denominator": 1}
    assert result["acceptance"] == {
        "declared_metadata_checked": True, "asset_files": "not_read",
        "permission": "not_verified", "visual_quality": "not_run",
        "frame_rendering": "not_run", "runtime_timing": "not_run",
        "gameplay": "not_run", "device": "not_run",
    }
    # Output and input have no shared mutable metadata.
    a["frames"][0]["rect"]["x"] = 99
    a["clips"][0]["sequence"].append("unrelated")
    a["transitions"][0]["from"] = "unrelated"
    assert raw == before


def test_template_explicitly_leaves_choices_open():
    raw = ah.template_handoff()
    r = ah.review_handoff(raw)
    assert r["status"] == "needs_decisions"
    assert codes(r) == {"source_undecided", "sheet_undecided", "frames_undecided", "clips_undecided"}
    assert r["summary"]["decision_count"] == 4
    assert r["summary"]["conflict_count"] == 0
    assert ah.template_handoff() == raw


def test_explicit_unknowns_are_not_invented():
    raw = example()
    a = asset(raw)
    first = a["frames"][0]
    first.update(rect=None, anchor=None, collision=None)
    a["sheet"] = None
    c = a["clips"][0]
    for field in ("timing", "playback", "completion", "anchor_policy",
                  "collision_policy", "restart", "interruption"):
        c[field] = None
    # No known-duration or source geometry invented.
    r = ah.review_handoff(raw)
    assert r["status"] == "needs_decisions"
    assert r["assets"][0]["sheet"] is None
    assert r["assets"][0]["frames"][0]["rect"] is None
    assert r["assets"][0]["clips"][0]["declared_cycle_duration"] is None
    assert {
        "sheet_undecided", "rect_undecided", "anchor_undecided", "collision_undecided",
        "timing_undecided", "playback_undecided", "completion_undecided",
        "anchor_policy_undecided", "collision_policy_undecided", "restart_undecided",
        "interruption_undecided",
    } <= codes(r)


@pytest.mark.parametrize(("source", "provenance", "status", "issue"), [
    ({"kind": "authorized", "permission_confirmed": True}, "declared_authorized", "consistent", None),
    ({"kind": "authorized", "permission_confirmed": False}, "permission_unconfirmed", "needs_decisions", "permission_unconfirmed"),
    ({"kind": "authorized", "permission_confirmed": None}, "permission_unconfirmed", "needs_decisions", "permission_unconfirmed"),
    ({"kind": "original", "permission_confirmed": True}, "declared_original", "inconsistent", "permission_not_applicable"),
    ({"kind": "undecided", "permission_confirmed": None}, "undecided", "needs_decisions", "source_undecided"),
])
def test_provenance_declarations_do_not_verify_licenses(source, provenance, status, issue):
    raw = example()
    asset(raw)["source"] = source
    r = ah.review_handoff(raw)
    assert r["status"] == status
    assert r["assets"][0]["provenance"] == provenance
    assert r["acceptance"]["permission"] == "not_verified"
    if issue:
        assert issue in codes(r)


def test_source_geometry_outside_atlas_and_anchor_conflict():
    raw = example()
    f = asset(raw)["frames"][0]
    f["rect"]["x"] = 45
    f["anchor"]["x"] = 17
    f["collision"]["width"] = 18
    r = ah.review_handoff(raw)
    assert r["status"] == "inconsistent"
    assert {"rect_outside_sheet", "anchor_outside_frame", "collision_outside_frame_review"} <= codes(r)
    assert any(i["frame"] == 1 and i["asset"] == 1 for i in r["issues"])


def test_exact_rect_alias_allowed_but_partial_overlap_requires_review():
    raw = example()
    a = asset(raw)
    a["frames"][1]["rect"] = copy.deepcopy(a["frames"][0]["rect"])
    assert ah.review_handoff(raw)["status"] == "consistent"
    a["frames"][1]["rect"]["x"] += 1
    r = ah.review_handoff(raw)
    assert r["status"] == "needs_decisions"
    assert [i for i in r["issues"] if i["code"] == "overlap_review"] == [{
        "code": "overlap_review", "severity": "decision", "asset": 1, "frame": 2, "other_frame": 1,
    }]


def test_intended_variable_anchor_and_collision_not_treated_as_corruption():
    raw = example()
    a = asset(raw)
    a["frames"][1]["anchor"]["x"] = 3
    a["frames"][1]["collision"] = {"kind": "none"}
    r = ah.review_handoff(raw)
    assert r["status"] == "inconsistent"
    assert {"anchor_varies", "collision_varies"} <= codes(r)
    for c in a["clips"]:
        c["anchor_policy"] = c["collision_policy"] = "variable"
    assert ah.review_handoff(raw)["status"] == "consistent"
    a["clips"][0]["collision_policy"] = "none"
    assert "collision_expected_none" in codes(ah.review_handoff(raw))
    for f in a["frames"]:
        f["collision"] = {"kind": "none"}
    assert ah.review_handoff(raw)["status"] == "consistent"


def test_duplicate_frame_references_are_ambiguous_and_missing_are_distinct():
    raw = example()
    a = asset(raw)
    a["frames"][1]["id"] = a["frames"][0]["id"]
    r = ah.review_handoff(raw)
    assert {"duplicate_frame", "frame_reference_ambiguous", "frame_reference_missing"} <= codes(r)
    refs = [i for i in r["issues"] if i["code"] == "frame_reference_ambiguous"]
    assert all(set(i) == {"code", "severity", "asset", "clip", "reference"} for i in refs)
    assert r["assets"][0]["clips"][0]["resolved_entries"] == 0


def test_duplicates_across_asset_clip_and_transition_locations():
    raw = example()
    raw["assets"].append(copy.deepcopy(asset(raw)))
    a = asset(raw)
    a["clips"][1]["id"] = a["clips"][0]["id"]
    a["transitions"].append(copy.deepcopy(a["transitions"][0]))
    r = ah.review_handoff(raw)
    assert {"duplicate_asset", "duplicate_clip", "duplicate_transition",
            "transition_reference_ambiguous"} <= codes(r)
    assert r["status"] == "inconsistent"


def test_declared_timing_mismatch_and_repeated_frames_are_not_same_issue():
    raw = example()
    a = asset(raw)
    a["clips"][1]["timing"]["values"] = [100, 100]
    r = ah.review_handoff(raw)
    assert "duration_count_mismatch" in codes(r)
    assert r["assets"][0]["clips"][1]["declared_cycle_duration"] is None
    a["clips"][1]["frames"] = ["idle_a", "idle_a"]
    r = ah.review_handoff(raw)
    assert r["status"] == "consistent"
    assert r["assets"][0]["clips"][1]["declared_cycle_duration"] == {"numerator_ms": 200, "denominator": 1}


def test_one_shot_edges_missing_ambiguous_unexpected_and_interruption():
    raw = example()
    a = asset(raw)
    a["transitions"] = [t for t in a["transitions"] if t["trigger"] != "completion"]
    assert "completion_edge_missing" in codes(ah.review_handoff(raw))
    a["transitions"].extend([
        {"from": "action", "to": "idle", "trigger": "completion"},
        {"from": "action", "to": "action", "trigger": "completion"},
    ])
    assert "completion_edge_ambiguous" in codes(ah.review_handoff(raw))
    a["clips"][1]["completion"] = "hold"
    a["clips"][1]["interruption"] = "not_interruptible"
    r = ah.review_handoff(raw)
    assert {"completion_edge_unexpected", "interrupt_edge_conflict"} <= codes(r)
    a["clips"][1]["interruption"] = "not_applicable"
    assert "one_shot_interruption_conflict" in codes(ah.review_handoff(raw))
    a["clips"][1]["playback"] = "loop"
    assert "loop_completion_conflict" in codes(ah.review_handoff(raw))


def test_unknown_transition_reference_fails_without_inventing_an_edge():
    raw = example()
    a = asset(raw)
    for t in a["transitions"]:
        if t["trigger"] == "completion":
            t["to"] = "not_defined"
    r = ah.review_handoff(raw)
    assert "transition_reference_missing" in codes(r)
    assert "completion_edge_missing" not in codes(r)
    assert r["status"] == "inconsistent"


@pytest.mark.parametrize(("where", "value", "code"), [
    (("schema",), "unknown", "schema_mismatch"),
    (("assets",), [], "asset_count"),
    (("assets",0,"id"), MARK, "identifier"),
    (("assets",0,"source","kind"), "download", "asset_shape"),
    (("assets",0,"source","permission_confirmed"), 1, "asset_shape"),
    (("assets",0,"sheet","width"), 0, "asset_shape"),
    (("assets",0,"sheet","height"), 4097, "asset_shape"),
    (("assets",0,"frames",0,"rect","x"), -1, "frame_shape"),
    (("assets",0,"frames",0,"rect","width"), True, "frame_shape"),
    (("assets",0,"frames",0,"anchor","x"), 3.5, "frame_shape"),
    (("assets",0,"frames",0,"collision","kind"), "unknown", "frame_shape"),
    (("assets",0,"clips",0,"frames"), "idle_a", "clip_shape"),
    (("assets",0,"clips",0,"timing","value"), 0, "clip_shape"),
    (("assets",0,"clips",0,"timing","value"), 241, "clip_shape"),
    (("assets",0,"clips",1,"timing","values"), [True], "clip_shape"),
    (("assets",0,"clips",1,"timing","values"), [60001], "clip_shape"),
    (("assets",0,"clips",0,"playback"), "sometimes", "clip_shape"),
    (("assets",0,"clips",0,"completion"), "fake", "clip_shape"),
    (("assets",0,"clips",0,"restart"), 1, "clip_shape"),
    (("assets",0,"transitions",0,"trigger"), "unknown", "transition_shape"),
])
def test_invalid_shape_fixed_error(where, value, code):
    raw = example()
    cursor = raw
    for field in where[:-1]:
        cursor = cursor[field]
    cursor[where[-1]] = value
    with pytest.raises(ah.HandoffInputError) as error:
        ah.review_handoff(raw)
    assert error.value.code == code
    assert MARK not in str(error.value)


@pytest.mark.parametrize(("location", "code"), [
    ((), "schema_mismatch"), (("assets",0), "asset_shape"),
    (("assets",0,"frames",0), "frame_shape"), (("assets",0,"clips",0), "clip_shape"),
    (("assets",0,"transitions",0), "transition_shape"),
    (("assets",0,"source"), "asset_shape"),
])
def test_extra_fields_never_become_report_text(location, code):
    raw = example()
    cur = raw
    for key in location:
        cur = cur[key]
    cur["private_path"] = MARK
    with pytest.raises(ah.HandoffInputError) as e:
        ah.review_handoff(raw)
    assert e.value.code == code and MARK not in str(e.value)


def test_count_limits_aggregate_and_no_truncation():
    raw = example()
    raw["assets"] = [copy.deepcopy(asset(raw)) for _ in range(ah.MAX_ASSETS+1)]
    with pytest.raises(ah.HandoffInputError, match="bounded"):
        ah.review_handoff(raw)
    raw = example()
    a = asset(raw)
    a["frames"] = [copy.deepcopy(a["frames"][0]) for _ in range(129)]
    raw["assets"].append(copy.deepcopy(a))
    with pytest.raises(ah.HandoffInputError, match="bounded"):
        ah.review_handoff(raw)
    raw = example()
    c = asset(raw)["clips"][0]
    c["frames"] = ["idle_a"] * 1022
    with pytest.raises(ah.HandoffInputError, match="bounded"):
        ah.review_handoff(raw)
    raw = example()
    a = asset(raw)
    a["clips"][0]["timing"] = {"kind":"durations_ms","values":[1]*1022}
    with pytest.raises(ah.HandoffInputError, match="bounded"):
        ah.review_handoff(raw)


@pytest.mark.parametrize(("payload","code"), [
    (b"", "input_missing"), (b"\xff", "invalid_utf8"),
    (b"{", "invalid_json"), (b'{"a":1,"a":2}', "duplicate_key"),
    (b'{"nested":{"a":1,"a":2}}', "duplicate_key"),
    (b'{"a":NaN}', "invalid_number"), (b'{"a":1.2}', "invalid_number"),
    (b'{"a":Infinity}', "invalid_number"), (b'{"a":1e999}', "invalid_number"),
    (b'{"a":1234567890123}', "invalid_number"),
    (b"[" * 4000 + b"]" * 4000, "structure_limit"),
    (b" " * (ah.MAX_INPUT_BYTES+1), "input_too_large"),
])
def test_input_boundaries_no_raw_diagnostics(payload, code):
    with pytest.raises(ah.HandoffInputError) as err:
        ah.read_manifest(io.BytesIO(payload))
    assert err.value.code == code and MARK not in str(err.value)


def test_depth_guard_ignores_strings_and_preserves_escaped_quotes():
    sample = {"str": '"' + "\\" + "[" * 100 + "]" * 100}
    assert ah.read_manifest(io.BytesIO(json.dumps(sample).encode())) == sample
    boundary = "[" * ah.MAX_JSON_DEPTH + "0" + "]" * ah.MAX_JSON_DEPTH
    assert ah.read_manifest(io.BytesIO(boundary.encode())) is not None
    with pytest.raises(ah.HandoffInputError, match="nesting"):
        ah.read_manifest(io.BytesIO(("["+boundary+"]").encode()))


def test_exact_max_input_optional_bom_and_short_reads():
    raw = example()
    payload = b"\xef\xbb\xbf" + json.dumps(raw, separators=(",", ":")).encode()
    payload += b" " * (ah.MAX_INPUT_BYTES-len(payload))

    class Slow(io.BytesIO):
        def read(self, count=-1):
            return super().read(min(count, 377))

    assert ah.read_manifest(Slow(payload)) == raw


def test_markdown_report_is_deterministic_editable_and_no_false_acceptance():
    raw = example()
    md = ah.format_handoff_markdown(raw)
    assert md == ah.format_handoff_markdown(raw) and md.isascii()
    assert "| `idle_a` | 0, 0, 16, 16 | 8, 16 |" in md
    assert "`idle_a` -> `idle_b`" in md
    assert "500/3 ms" in md and "235 ms" in md
    assert "Transition `action` -> `idle` on completion." in md
    assert "No metadata contradictions were reported. Acceptance remains untested." in md
    assert md.count("- [ ]") == 5 and "- [x]" not in md
    assert "No asset file, image, permission, game or device was inspected." in md


def test_actual_cli_roundtrip_template_and_metadata_with_invalid_provider_env(tmp_path):
    private = tmp_path / "private-project-notes.txt"
    private.write_text(MARK, encoding="utf-8")
    t = run_cli(tmp_path, "--template")
    assert t.returncode == 0 and not t.stderr
    pending = run_cli(tmp_path, "--stdin", input_bytes=t.stdout)
    assert pending.returncode == 1 and not pending.stderr
    assert json.loads(pending.stdout)["status"] == "needs_decisions"
    raw = EXAMPLE.read_bytes()
    actual = run_cli(tmp_path, "--stdin", input_bytes=raw)
    assert actual.returncode == 0 and not actual.stderr
    assert json.loads(actual.stdout) == ah.review_handoff(example())
    md = run_cli(tmp_path, "--stdin", "--format", "markdown", input_bytes=raw)
    assert md.returncode == 0 and not md.stderr and md.stdout.decode() == ah.format_handoff_markdown(example())
    invalid = run_cli(tmp_path, "--stdin", input_bytes=b'{"private_path":"'+MARK.encode()+b'"}')
    assert invalid.returncode == 2 and not invalid.stdout and MARK.encode() not in invalid.stderr
    conflict = example()
    asset(conflict)["frames"][0]["rect"]["x"] = 4096
    rejected = run_cli(tmp_path, "--stdin", input_bytes=json.dumps(conflict).encode())
    assert rejected.returncode == 1 and not rejected.stderr
    assert json.loads(rejected.stdout)["status"] == "inconsistent"
    assert list(tmp_path.iterdir()) == [private] and private.read_text() == MARK


def test_cli_actual_run_no_provider_no_workspace_or_network(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Metadata-only handoff reached forbidden native/network path")
    monkeypatch.setattr(socket, "socket", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)
    monkeypatch.setattr(subprocess, "Popen", deny)
    monkeypatch.setenv("PIXELFORGE_MODEL", MARK)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(EXAMPLE.read_bytes()), encoding="ascii"))
    out, err = io.StringIO(), io.StringIO()
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)
    assert ah.main(["--stdin"]) == 0
    assert json.loads(out.getvalue())["status"] == "consistent" and err.getvalue() == ""


def test_partial_output_refusal_and_no_raw_exception(monkeypatch):
    class Short:
        def write(self, text):
            return len(text)-1
        def flush(self):
            raise AssertionError("Must not flush a known partial write")

    monkeypatch.setattr(sys,"stdout",Short())
    stderr=io.StringIO()
    monkeypatch.setattr(sys,"stderr",stderr)
    assert ah.main(["--template"]) == 2
    assert "complete" in stderr.getvalue() and MARK not in stderr.getvalue()



@pytest.mark.skipif(not Path("/dev/full").exists(), reason="platform has no failing output sink")
def test_real_process_output_failure_preserves_fixed_exit(tmp_path):
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    with Path("/dev/full").open("wb") as sink:
        result = subprocess.run(
            [sys.executable, "-B", "-m", "pixelforge.animation_handoff", "--template"],
            cwd=tmp_path, env=env, stdout=sink, stderr=subprocess.PIPE, check=False, timeout=10,
        )
    assert result.returncode == 2
    assert result.stderr == (
        b"PixelForge animation handoff: Could not write the complete animation handoff result.\n"
    )


@pytest.mark.parametrize("sink", [None, io.StringIO()])
def test_missing_or_closed_stdout_fixed_diagnostic(monkeypatch, sink):
    if sink is not None:
        sink.close()
    out = io.StringIO()
    monkeypatch.setattr(sys, "stdout", sink)
    monkeypatch.setattr(sys, "stderr", out)
    assert ah.main(["--template"]) == 2
    assert "complete" in out.getvalue()
