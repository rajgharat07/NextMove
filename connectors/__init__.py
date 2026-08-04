"""Wire up connectors. mock always works; pull needs tokens."""

from __future__ import annotations

from connectors.attio import AttioConnector
from connectors.base import Connector
from connectors.docs import DocsConnector
from connectors.gmail import GmailConnector
from connectors.linear import LinearConnector
from connectors.slack import SlackConnector
from config import Settings, get_settings


def build_connectors(settings: Settings | None = None) -> list[Connector]:
    s = settings or get_settings()
    mode = s.connector_mode
    return [
        GmailConnector(mode=mode),
        SlackConnector(mode=mode),
        LinearConnector(mode=mode),
        AttioConnector(mode=mode, token=s.attio_token),
        DocsConnector(mode=mode),
    ]


def connector_names(connectors: list[Connector] | None = None) -> list[str]:
    cons = connectors or build_connectors()
    return [c.name for c in cons]
