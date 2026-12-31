"""Application service for validating a Sonstige Nachricht without sending it."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from elsterctl.infrastructure.eric.client import EricClient


@dataclass(frozen=True)
class MessageCheckRequest:
    """Input data for a non-sending validation / hint check."""

    xml_path: Path
    data_type_version: str
    check_hints: bool = False
    ignore_release_date: bool = False


@dataclass(frozen=True)
class MessageCheckResult:
    """Result of a validation run."""

    result_code: int
    eric_response_xml: str


class MessageCheckService:
    """Coordinates the ERiC validation call (no ELSTER transfer)."""

    def __init__(self, eric_client_factory: type[EricClient] = EricClient) -> None:
        self._eric_client_factory = eric_client_factory

    def check(self, request: MessageCheckRequest) -> MessageCheckResult:
        if not request.xml_path.exists():
            raise ValueError(f"XML file not found: {request.xml_path}")

        xml_payload = request.xml_path.read_text(encoding="utf-8")

        eric_client = self._eric_client_factory()
        eric_response_xml = eric_client.check_xml(
            xml_payload=xml_payload,
            data_type_version=request.data_type_version,
            check_hints=request.check_hints,
            ignore_release_date=request.ignore_release_date,
        )

        return MessageCheckResult(result_code=0, eric_response_xml=eric_response_xml)
