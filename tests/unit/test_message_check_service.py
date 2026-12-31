"""Tests for the non-sending message check service."""

from __future__ import annotations

from pathlib import Path

import pytest

from elsterctl.application.message_check import MessageCheckRequest, MessageCheckService
from elsterctl.cli.root import cli
from click.testing import CliRunner


class _FakeEricClient:
    def __init__(self) -> None:
        self.last_kwargs = None

    def check_xml(self, **kwargs):
        self.last_kwargs = kwargs
        return "<EricAntwort><Hinweis /></EricAntwort>"


def _write_file(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_message_check_service_passes_check_hints(tmp_path: Path) -> None:
    xml_path = _write_file(tmp_path / "message.xml", "<Elster />")

    created: list = []
    base_client = _FakeEricClient

    class RecordingEricClient(base_client):
        def __init__(self) -> None:
            super().__init__()
            created.append(self)

    service = MessageCheckService(eric_client_factory=RecordingEricClient)
    result = service.check(
        MessageCheckRequest(
            xml_path=xml_path,
            data_type_version="SonstigeNachrichten_22",
            check_hints=True,
        )
    )

    assert result.result_code == 0
    assert "<Hinweis />" in result.eric_response_xml
    assert created[0].last_kwargs is not None
    assert created[0].last_kwargs["check_hints"] is True
    assert created[0].last_kwargs["data_type_version"] == "SonstigeNachrichten_22"


def test_message_check_service_requires_xml_file(tmp_path: Path) -> None:
    service = MessageCheckService(eric_client_factory=_FakeEricClient)

    with pytest.raises(ValueError, match="XML file not found"):
        service.check(
            MessageCheckRequest(
                xml_path=tmp_path / "missing.xml",
                data_type_version="SonstigeNachrichten_22",
            )
        )


def test_message_check_cli_command(monkeypatch, tmp_path: Path) -> None:
    xml_path = _write_file(tmp_path / "message.xml", "<Elster />")

    monkeypatch.setattr(
        "elsterctl.application.message_check.MessageCheckService.check",
        lambda self, request: type(
            "R", (), {"result_code": 0, "eric_response_xml": "<EricAntwort />"}
        )(),
    )

    runner = CliRunner()
    result = runner.invoke(
        cli,
        [
            "message",
            "check",
            "--xml",
            str(xml_path),
            "--data-type-version",
            "SonstigeNachrichten_22",
            "--hinweise",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "ERiC result code: 0" in result.output


def test_message_check_service_passes_ignore_release_date(tmp_path: Path) -> None:
    xml_path = _write_file(tmp_path / "message.xml", "<Elster />")

    created: list = []
    base_client = _FakeEricClient

    class RecordingEricClient(base_client):
        def __init__(self) -> None:
            super().__init__()
            created.append(self)

    service = MessageCheckService(eric_client_factory=RecordingEricClient)
    service.check(
        MessageCheckRequest(
            xml_path=xml_path,
            data_type_version="SonstigeNachrichten_22",
            ignore_release_date=True,
        )
    )

    assert created[0].last_kwargs is not None
    assert created[0].last_kwargs["ignore_release_date"] is True
