from __future__ import annotations

import math
from collections.abc import Callable
from decimal import Decimal
from typing import Any, Literal

import msgspec.json
from django.conf import settings
from rest_framework.exceptions import ParseError
from rest_framework.parsers import JSONParser as BaseJSONParser
from rest_framework.renderers import JSONRenderer as BaseJSONRenderer

from django_msgspec import enc_hook as django_msgspec_enc_hook


def _decimal_as_float(obj: Decimal) -> msgspec.Raw:
    # Match DRF's JSONEncoder, which encodes Decimal with float(), and the
    # json module's float formatting and rejection of non-finite values.
    value = float(obj)
    if not math.isfinite(value):
        raise ValueError(f"Out of range float values are not JSON compliant: {value!r}")
    return msgspec.Raw(repr(value).encode())


class JSONRenderer(BaseJSONRenderer):  # type: ignore[misc]
    enc_hook: Callable[[Any], Any] = staticmethod(django_msgspec_enc_hook)
    decimal_format: Literal["string", "number"] | Callable[[Decimal], Any] = (
        staticmethod(_decimal_as_float)
    )

    @classmethod
    def _get_encoder(cls) -> msgspec.json.Encoder:
        # DRF instantiates renderers per request, so cache one encoder per
        # class. Check the class's own __dict__ so that subclasses don't reuse
        # a parent class's encoder, which may have different options.
        try:
            encoder: msgspec.json.Encoder = cls.__dict__["_encoder"]
        except KeyError:
            encoder = msgspec.json.Encoder(
                enc_hook=cls.enc_hook,
                decimal_format=cls.decimal_format,
            )
            cls._encoder = encoder
        return encoder

    def render(
        self,
        data: Any,
        accepted_media_type: str | None = None,
        renderer_context: dict[str, Any] | None = None,
    ) -> bytes:
        if data is None:
            return b""

        renderer_context = renderer_context or {}
        indent = self.get_indent(accepted_media_type, renderer_context)

        ret: bytes = self._get_encoder().encode(data)
        if indent is not None:
            ret = msgspec.json.format(ret, indent=indent)
        return ret


class JSONParser(BaseJSONParser):  # type: ignore[misc]
    renderer_class = JSONRenderer

    def parse(
        self,
        stream: Any,
        media_type: str | None = None,
        parser_context: dict[str, Any] | None = None,
    ) -> Any:
        parser_context = parser_context or {}
        encoding = parser_context.get("encoding", settings.DEFAULT_CHARSET)
        data = stream.read()

        if isinstance(data, bytes) and encoding.lower().replace("_", "-") not in (
            "utf-8",
            "utf8",
        ):
            data = data.decode(encoding)

        try:
            return msgspec.json.decode(data)
        except ValueError as exc:
            raise ParseError(f"JSON parse error - {exc}") from exc
