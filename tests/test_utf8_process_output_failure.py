"""Preserve documented exit codes when real process output cannot be delivered."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

_SOURCE = Path(__file__).resolve().parents[1] / "src"
_CASES = [
    (["guide", "--lang", "en", "--utf8"],
     b"PixelForge guide: could not write the complete UTF-8 guide to stdout.\n", 0),
    (["guide", "--lang", "tg", "--utf8"],
     b"PixelForge guide: could not write the complete UTF-8 guide to stdout.\n", 0),
    (["brief", "--prompt", "tile fixture", "--format", "markdown", "--utf8"],
     b"PixelForge brief: could not write the complete UTF-8 Markdown to stdout.\n", 0),
    (["verify", "--workspace", "missing-fixture", "--lang", "en", "--utf8"],
     b"PixelForge verify: could not write the complete UTF-8 static verification summary to stdout.\n", 2),
    (["check-config", "--lang", "en", "--utf8"],
     b"PixelForge error: Could not write the complete UTF-8 setup report.\n", 2),
]


def _environment(unbuffered):
    keep = {"SYSTEMROOT", "WINDIR", "LANG", "LC_ALL", "TMP", "TEMP", "TMPDIR"}
    env = {key: value for key, value in os.environ.items() if key.upper() in keep}
    env.update(PYTHONPATH=str(_SOURCE), PYTHONDONTWRITEBYTECODE="1")
    if unbuffered:
        env["PYTHONUNBUFFERED"] = "1"
    return env


@pytest.mark.parametrize("entry", [
    ["-m", "pixelforge.cli"],
    ["-c", "from pixelforge.cli import console_main; console_main()"],
], ids=["module", "console-entry"])
@pytest.mark.parametrize("unbuffered", [False, True], ids=["buffered", "unbuffered"])
@pytest.mark.parametrize("args, diagnostic, normal_exit", _CASES)
def test_closed_pipe_has_fixed_error_and_exit_one(entry, unbuffered, args, diagnostic,
                                                 normal_exit, tmp_path):
    command = [sys.executable, "-B", *entry, *args]
    env = _environment(unbuffered)
    # A normal sink is a separate control; the failure is delivery, not rendering.
    normal = subprocess.run(command, input=b"", capture_output=True, cwd=tmp_path,
                            env=env, timeout=10, check=False)
    assert normal.returncode == normal_exit
    assert normal.stdout.endswith(b"\n") and not normal.stderr
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        result = subprocess.run(command, input=b"", stdout=write_fd, stderr=subprocess.PIPE,
                                cwd=tmp_path, env=env, timeout=10, check=False)
    finally:
        os.close(write_fd)
    assert result.returncode == 1
    assert result.stderr == diagnostic


@pytest.mark.parametrize("entry", [
    ["-m", "pixelforge.cli"],
    ["-c", "from pixelforge.cli import console_main; console_main()"],
], ids=["module", "console-entry"])
@pytest.mark.parametrize("unbuffered", [False, True], ids=["buffered", "unbuffered"])
@pytest.mark.parametrize("args, diagnostic", [
    (["inspect", "--workspace", "."],
     b"PixelForge inspect: could not write the complete project listing to stdout. Check your output destination.\n"),
    (["inspect", "--workspace", ".", "--json"],
     b"PixelForge inspect: could not write the complete project listing to stdout. Check your output destination.\n"),
    (["plan", "--preview", "--prompt", "tile fixture"],
     b"PixelForge plan preview: could not write the complete request messages to stdout. No provider contacted; check your output destination.\n"),
])
def test_closed_text_pipe_preserves_exit_two(entry, unbuffered, args, diagnostic, tmp_path):
    (tmp_path / "fixture.txt").write_text("toy", encoding="utf-8")
    command = [sys.executable, "-B", *entry, *args]
    env = _environment(unbuffered)
    normal = subprocess.run(command, input=b"", capture_output=True, cwd=tmp_path,
                            env=env, timeout=10, check=False)
    assert normal.returncode == 0 and normal.stdout.endswith(b"\n")
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        result = subprocess.run(command, input=b"", stdout=write_fd, stderr=subprocess.PIPE,
                                cwd=tmp_path, env=env, timeout=10, check=False)
    finally:
        os.close(write_fd)
    assert result.returncode == 2 and result.stderr == diagnostic


_MOCK_MODEL = """
import io, json, os, socket, sys
from unittest.mock import patch
from pixelforge.cli import console_main
os.environ.update(PIXELFORGE_BASE_URL='https://fixture.invalid/v1', PIXELFORGE_MODEL='fixture')
sys.argv = ['pixelforge', *sys.argv[1:]]
wire = io.BytesIO(json.dumps({'choices': [{'message': {'content': 'Proposed fixture draft.'}}]}).encode())
def forbid(*args, **kwargs):
    raise AssertionError('no live network')
count = 0
def complete(*args, **kwargs):
    global count
    count += 1
    assert count == 1, 'no retry'
    return wire
with patch('urllib.request.urlopen', side_effect=complete), patch.object(socket.socket, 'connect', forbid), patch.object(socket, 'getaddrinfo', forbid):
    console_main()
"""


@pytest.mark.parametrize("unbuffered", [False, True], ids=["buffered", "unbuffered"])
@pytest.mark.parametrize("args, diagnostic", [
    (["plan", "--prompt", "tile fixture"],
     b"PixelForge plan: could not write the complete reply to stdout. The model request may already have completed; check your output destination before making another request.\n"),
    (["ask", "--read-only", "--workspace", ".", "--prompt", "tile fixture"],
     b"PixelForge ask: could not write the complete reply to stdout. The model request may already have completed; check the workspace before retrying.\n"),
])
def test_closed_mock_model_reply_pipe_preserves_warning_and_exit_two(unbuffered, args,
                                                                    diagnostic, tmp_path):
    command = [sys.executable, "-B", "-c", _MOCK_MODEL, *args]
    env = _environment(unbuffered)
    normal = subprocess.run(command, input=b"", capture_output=True, cwd=tmp_path,
                            env=env, timeout=10, check=False)
    assert normal.returncode == 0 and normal.stdout.endswith(b"Proposed fixture draft.\n")
    read_fd, write_fd = os.pipe()
    os.close(read_fd)
    try:
        result = subprocess.run(command, input=b"", stdout=write_fd, stderr=subprocess.PIPE,
                                cwd=tmp_path, env=env, timeout=10, check=False)
    finally:
        os.close(write_fd)
    assert result.returncode == 2 and result.stderr == diagnostic
