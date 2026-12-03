from __future__ import annotations

from asgiref.sync import async_to_sync
from django.utils.safestring import mark_safe

from django_msgspec.channels import AsyncJsonWebsocketConsumer, JsonWebsocketConsumer


class TestJsonWebsocketConsumer:
    def test_decode_json(self) -> None:
        result = JsonWebsocketConsumer.decode_json('{"key":"value"}')
        assert result == {"key": "value"}

    def test_encode_json(self) -> None:
        result = JsonWebsocketConsumer.encode_json({"key": "value"})
        assert result == '{"key":"value"}'

    def test_encode_json_uses_django_enc_hook(self) -> None:
        result = JsonWebsocketConsumer.encode_json({"value": mark_safe("<b>")})
        assert result == '{"value":"<b>"}'


class TestAsyncJsonWebsocketConsumer:
    def test_decode_json(self) -> None:
        result = async_to_sync(AsyncJsonWebsocketConsumer.decode_json)(
            '{"key":"value"}'
        )
        assert result == {"key": "value"}

    def test_encode_json(self) -> None:
        result = async_to_sync(AsyncJsonWebsocketConsumer.encode_json)({"key": "value"})
        assert result == '{"key":"value"}'

    def test_encode_json_uses_django_enc_hook(self) -> None:
        result = async_to_sync(AsyncJsonWebsocketConsumer.encode_json)(
            {"value": mark_safe("<b>")}
        )
        assert result == '{"value":"<b>"}'
