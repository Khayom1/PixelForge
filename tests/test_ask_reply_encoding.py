"""Lossless ask replies after one mocked request, without retries or real models."""

import io
import json
import socket
import sys
import urllib.request

import pytest

from pixelforge import cli


@pytest.mark.parametrize("review", [False, True], ids=["edit", "read-only"])
@pytest.mark.parametrize(("encoding", "errors"), [
    ("ascii", "strict"), ("ascii", "replace"), ("ascii", "ignore"),
    ("ascii", "backslashreplace"), ("utf-8", "strict"),
])
def test_ask_reply_never_silently_loses_multilingual_text(
    review, encoding, errors, tmp_path, monkeypatch, capsys
):
    def forbidden(*_args, **_kwargs):
        pytest.fail("No real provider or connection is allowed")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setenv("PIXELFORGE_BASE_URL", "https://reply-fixture.invalid/v1")
    monkeypatch.setenv("PIXELFORGE_MODEL", "synthetic-reply")
    monkeypatch.setenv("PIXELFORGE_TIMEOUT", "5")
    monkeypatch.setenv("PIXELFORGE_MAX_STEPS", "1")
    monkeypatch.delenv("PIXELFORGE_API_KEY", raising=False)
    workspace = tmp_path / "game"
    workspace.mkdir()
    source = workspace / "notes.txt"
    source.write_text("Ordinary project fixture.\n", encoding="utf-8")
    prompt, reply = "Нақшаи боғ", "Ҷавоби сохта: ҳаракати ароба. 日本語"
    requests = []

    def scripted(request, *, timeout):
        assert request.full_url == "https://reply-fixture.invalid/v1/chat/completions"
        assert timeout == 5
        assert not request.has_header("Authorization")
        data = json.loads(request.data)
        assert data["messages"][1] == {"role": "user", "content": prompt}
        requests.append(data)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": reply}}]}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", scripted)
    argv = ["pixelforge", "ask", "--workspace", str(workspace), "--prompt", prompt]
    if review:
        argv.extend(["--read-only", "--review-evidence"])
    monkeypatch.setattr(sys, "argv", argv)
    raw = io.BytesIO()
    terminal = io.TextIOWrapper(raw, encoding=encoding, errors=errors, write_through=True)
    with monkeypatch.context() as stream:
        stream.setattr(sys, "stdout", terminal)
        if encoding == "ascii":
            with pytest.raises(SystemExit) as stopped:
                cli.main()
            assert stopped.value.code == 2
            assert raw.getvalue() == b""
        else:
            cli.main()
            assert raw.getvalue() == (reply + "\n").encode("utf-8")
        assert sys.stdout is terminal
    stderr = capsys.readouterr().err
    if encoding == "ascii":
        assert "the reply requires UTF-8 output" in stderr
        assert "check the workspace before retrying" in stderr
    else:
        assert "requires UTF-8" not in stderr
    if review:
        evidence = json.loads(stderr.splitlines()[0])
        assert evidence["review_evidence"]["reply_status"] == "final_reply_received"
        assert not (workspace / ".pixelforge").exists()
    else:
        assert (workspace / ".pixelforge" / "traces.jsonl").is_file()
    assert len(requests) == 1
    assert source.read_text(encoding="utf-8") == "Ordinary project fixture.\n"
