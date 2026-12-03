from __future__ import annotations

from typing import Any

import msgspec.json
from channels.generic import websocket

from django_msgspec import enc_hook


class JsonWebsocketConsumer(websocket.JsonWebsocketConsumer):
    """Synchronous JSON WebSocket consumer that uses msgspec."""

    @classmethod
    def decode_json(cls, text_data: str) -> Any:
        return msgspec.json.decode(text_data)

    @classmethod
    def encode_json(cls, content: Any) -> str:
        return msgspec.json.encode(content, enc_hook=enc_hook).decode()


class AsyncJsonWebsocketConsumer(websocket.AsyncJsonWebsocketConsumer):
    """Asynchronous JSON WebSocket consumer that uses msgspec."""

    @classmethod
    async def decode_json(cls, text_data: str) -> Any:
        return msgspec.json.decode(text_data)

    @classmethod
    async def encode_json(cls, content: Any) -> str:
        return msgspec.json.encode(content, enc_hook=enc_hook).decode()
