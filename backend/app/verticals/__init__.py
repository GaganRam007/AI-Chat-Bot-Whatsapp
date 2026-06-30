"""
Base classes and registry for vertical-specific message handlers.
Each vertical defines how WhatsApp messages are parsed and responded to.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class MessageHandler(ABC):
    """Abstract base for a vertical's message handling logic."""

    @abstractmethod
    def handle(self, message: str, business, sender: str) -> str:
        """
        Process an incoming WhatsApp message.
        Return TwiML string.
        """


_registry: dict[str, MessageHandler] = {}


def register_vertical(name: str, handler: MessageHandler) -> None:
    _registry[name] = handler


def get_handler(vertical: str) -> MessageHandler | None:
    return _registry.get(vertical)


def list_verticals() -> list[str]:
    return list(_registry.keys())


# Register built-in verticals
from .retail import RetailHandler  # noqa: E402
from .appointments import AppointmentHandler  # noqa: E402

register_vertical("retail", RetailHandler())
register_vertical("appointments", AppointmentHandler())
