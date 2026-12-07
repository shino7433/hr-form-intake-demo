import json
import subprocess
from types import SimpleNamespace

import pytest

from intake.extract import ExtractError, extract_api, extract_cli
from intake.schema import SCHEMA

PDF = b"%PDF-1.4 dummy"


class FakeMessages:
    def __init__(self, payload, stop_reason="end_turn"):
        self.payload, self.stop_reason, self.kwargs = payload, stop_reason, None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(stop_reason=self.stop_reason,
                               content=[SimpleNamespace(type="text", text=json.dumps(self.payload, ensure_ascii=False))])


def fake_client(payload, stop_reason="end_turn"):
    m = FakeMessages(payload, stop_reason)
    return SimpleNamespace(beta=SimpleNamespace(messages=m)), m


def test_schema_is_strict_and_nullable():
    assert SCHEMA["additionalProperties"] is False
    assert set(SCHEMA["required"]) == set(SCHEMA["properties"])
    assert "null" in SCHEMA["properties"]["postal_code"]["type"]


def test_extract_api_sends_document(tmp_path):
    p = tmp_path / "a.pdf"
    p.write_bytes(PDF)
    client, m = fake_client({"form_type": "address_change", "unreadable": []})
    out = extract_api(p, client, model="claude-opus-5-5")
    assert out["form_type"] == "address_change"
    k = m.kwargs
    assert k["model"] == "claude-opus-5-5"
    doc = k["messages"][0]["content"][0]
    assert doc["type"] == "document" and doc["source"]["media_type"] == "application/pdf"
    assert k["output_config"]["format"]["type"] == "json_schema"
    assert "tool_choice" not in k
    assert k["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in k["betas"]


def test_extract_api_refusal_raises(tmp_path):
    p = tmp_path / "a.pdf"
    p.write_bytes(PDF)
    client, _ = fake_client({}, stop_reason="refusal")
    with pytest.raises(ExtractError):
        extract_api(p, client, model="claude-opus-5-5")


def test_extract_cli_parses_fenced_json(tmp_path, monkeypatch):
    p = tmp_path / "a.pdf"
    p.write_bytes(PDF)
    body = {"result": "```json\n{\"form_type\": \"name_change\", \"unreadable\": []}\n```", "is_error": False}

    def fake_run(cmd, **kw):
        assert cmd[0] == "claude" and "-p" in cmd and str(p) in " ".join(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(body), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert extract_cli(p)["form_type"] == "name_change"


def test_extract_cli_error_raises(tmp_path, monkeypatch):
    p = tmp_path / "a.pdf"
    p.write_bytes(PDF)
    monkeypatch.setattr(subprocess, "run",
                        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, stdout="", stderr="boom"))
    with pytest.raises(ExtractError):
        extract_cli(p)
