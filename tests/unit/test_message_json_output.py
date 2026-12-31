"""Tests for --json output on message send/check."""

from __future__ import annotations

import json
from pathlib import Path

from click.testing import CliRunner

from elsterctl.application.message_check import MessageCheckResult
from elsterctl.application.message_send import MessageSendResult
from elsterctl.cli.root import cli


def _write(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_message_send_json_output(monkeypatch, tmp_path: Path) -> None:
    xml_path = _write(
        tmp_path / "message.xml",
        "<TransferHeader><Testmerker>700000004</Testmerker></TransferHeader>",
    )
    cert_path = _write(tmp_path / "cert.pfx", "dummy")

    def _fake_send(self, request):
        _ = (self, request)
        return MessageSendResult(
            0, "ticket-1", "<EricAntwort />", "<ServerAntwort />"
        )

    monkeypatch.setattr(
        "elsterctl.application.message_send.MessageSendService.send", _fake_send
    )

    result = CliRunner().invoke(
        cli,
        [
            "--transfer-mode",
            "test",
            "message",
            "send",
            "--xml",
            str(xml_path),
            "--certificate",
            str(cert_path),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["result_code"] == 0
    assert payload["transfer_ticket"] == "ticket-1"
    assert payload["pdf_path"] is None
    assert payload["pdf_written"] is None
    assert payload["eric_response_xml"] == "<EricAntwort />"
    assert payload["server_response_xml"] == "<ServerAntwort />"


def test_message_check_json_output(monkeypatch, tmp_path: Path) -> None:
    xml_path = _write(tmp_path / "message.xml", "<Elster />")

    monkeypatch.setattr(
        "elsterctl.application.message_check.MessageCheckService.check",
        lambda self, request: MessageCheckResult(0, "<EricAntwort><Hinweis /></EricAntwort>"),
    )

    result = CliRunner().invoke(
        cli,
        [
            "message",
            "check",
            "--xml",
            str(xml_path),
            "--data-type-version",
            "SonstigeNachrichten_22",
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["result_code"] == 0
    assert payload["eric_response_xml"] == "<EricAntwort><Hinweis /></EricAntwort>"
