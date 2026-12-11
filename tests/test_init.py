from __future__ import annotations

from decimal import Decimal
from inspect import getsource
from textwrap import dedent

import msgspec.json
import pytest
from django.core.serializers.json import DjangoJSONEncoder
from django.test import SimpleTestCase
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy

from django_msgspec import enc_hook


class EncHookTests(SimpleTestCase):
    def test_promise(self):
        assert enc_hook(gettext_lazy("hello")) == "hello"

    def test_safestring(self):
        assert enc_hook(mark_safe("<b>")) == "<b>"

    def test_safestring_encode(self):
        assert msgspec.json.encode(mark_safe("<b>"), enc_hook=enc_hook) == b'"<b>"'

    def test_str_subclass(self):
        class MyStr(str):
            pass

        result = enc_hook(MyStr("hello"))

        assert result == "hello"
        assert type(result) is str

    def test_str_subclass_encode(self):
        class MyStr(str):
            pass

        result = msgspec.json.encode({"key": MyStr("hello")}, enc_hook=enc_hook)

        assert result == b'{"key":"hello"}'

    def test_bytes_subclass(self):
        class MyBytes(bytes):
            def __bytes__(self):
                return b"overridden"  # pragma: no cover

        result = enc_hook(MyBytes(b"hello"))

        assert result == b"hello"
        assert type(result) is bytes

    def test_bytes_subclass_encode(self):
        class MyBytes(bytes):
            pass

        result = msgspec.json.encode(MyBytes(b"hello"), enc_hook=enc_hook)

        assert result == msgspec.json.encode(b"hello")

    def test_int_subclass(self):
        class MyInt(int):
            def __int__(self):
                return 999  # pragma: no cover

        result = enc_hook(MyInt(5))

        assert result == 5
        assert type(result) is int

    def test_int_subclass_encode(self):
        class MyInt(int):
            pass

        assert msgspec.json.encode(MyInt(5), enc_hook=enc_hook) == b"5"

    def test_float_subclass(self):
        class MyFloat(float):
            def __float__(self):
                return 9.9  # pragma: no cover

        result = enc_hook(MyFloat(1.5))

        assert result == 1.5
        assert type(result) is float

    def test_float_subclass_encode(self):
        class MyFloat(float):
            pass

        assert msgspec.json.encode(MyFloat(1.5), enc_hook=enc_hook) == b"1.5"

    def test_decimal_subclass(self):
        class MyDecimal(Decimal):
            pass

        result = enc_hook(MyDecimal("1.10"))

        assert result == Decimal("1.10")
        assert type(result) is Decimal

    def test_decimal_subclass_encode(self):
        class MyDecimal(Decimal):
            pass

        result = msgspec.json.encode(MyDecimal("1.10"), enc_hook=enc_hook)

        assert result == b'"1.10"'

    def test_unsupported_type(self):
        with pytest.raises(TypeError):
            enc_hook(object())

    def test_django_json_encoder_source(self):
        """
        Monitor DjangoJSONEncoder for new types that may need handling.
        """
        source = getsource(DjangoJSONEncoder)
        expected = dedent(
            """\
            class DjangoJSONEncoder(json.JSONEncoder):
                \"\"\"
                JSONEncoder subclass that knows how to encode date/time, decimal types, and
                UUIDs.
                \"\"\"

                def default(self, o):
                    # See "Date Time String Format" in the ECMA-262 specification.
                    if isinstance(o, datetime.datetime):
                        r = o.isoformat()
                        if o.microsecond:
                            r = r[:23] + r[26:]
                        if r.endswith("+00:00"):
                            r = r.removesuffix("+00:00") + "Z"
                        return r
                    elif isinstance(o, datetime.date):
                        return o.isoformat()
                    elif isinstance(o, datetime.time):
                        if is_aware(o):
                            raise ValueError("JSON can't represent timezone-aware times.")
                        r = o.isoformat()
                        if o.microsecond:
                            r = r[:12]
                        return r
                    elif isinstance(o, datetime.timedelta):
                        return duration_iso_string(o)
                    elif isinstance(o, (decimal.Decimal, uuid.UUID, Promise)):
                        return str(o)
                    else:
                        return super().default(o)
            """
        )
        assert source == expected
