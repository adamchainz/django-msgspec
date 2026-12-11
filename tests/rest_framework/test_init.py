from __future__ import annotations

import array
import collections
import datetime
import decimal
import ipaddress
import itertools
import types
from collections.abc import Callable
from io import BytesIO
from typing import Any
from zoneinfo import ZoneInfo

import msgspec.json
import pytest
from django.forms.utils import ErrorList
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy
from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail, ParseError
from rest_framework.permissions import BasePermission
from rest_framework.renderers import JSONRenderer as DRFJSONRenderer
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from django_msgspec.rest_framework import JSONParser, JSONRenderer, enc_hook
from tests.testapp.models import Widget


class EncHookTests(TestCase):
    def assert_matches_drf(self, make_value: Callable[[], Any], expected: Any) -> None:
        """
        Check enc_hook's output, and that JSONRenderer renders like DRF's
        JSONRenderer. make_value is called per encode, for single-use values
        like generators.
        """
        assert enc_hook(make_value()) == expected
        result = JSONRenderer().render({"value": make_value()})
        assert result == DRFJSONRenderer().render({"value": make_value()})

    def test_ipv4_address(self):
        self.assert_matches_drf(lambda: ipaddress.IPv4Address("192.0.2.1"), "192.0.2.1")

    def test_ipv6_address(self):
        self.assert_matches_drf(lambda: ipaddress.IPv6Address("::1"), "::1")

    def test_ipv4_network(self):
        self.assert_matches_drf(
            lambda: ipaddress.IPv4Network("192.0.2.0/24"), "192.0.2.0/24"
        )

    def test_ipv6_network(self):
        self.assert_matches_drf(
            lambda: ipaddress.IPv6Network("2001:db8::/32"), "2001:db8::/32"
        )

    def test_ipv4_interface(self):
        self.assert_matches_drf(
            lambda: ipaddress.IPv4Interface("192.0.2.1/24"), "192.0.2.1/24"
        )

    def test_ipv6_interface(self):
        self.assert_matches_drf(lambda: ipaddress.IPv6Interface("::1/64"), "::1/64")

    def test_queryset(self):
        Widget.objects.create(name="a")
        Widget.objects.create(name="b")

        self.assert_matches_drf(
            lambda: Widget.objects.order_by("name").values_list("name", flat=True),
            ["a", "b"],
        )

    def test_queryset_values(self):
        Widget.objects.create(name="a")

        self.assert_matches_drf(
            lambda: Widget.objects.values("name"),
            [{"name": "a"}],
        )

    def test_tolist(self):
        class FakeArray:
            def tolist(self):
                return [1, 2]

        self.assert_matches_drf(FakeArray, [1, 2])

    def test_array(self):
        self.assert_matches_drf(lambda: array.array("i", [1, 2]), [1, 2])

    def test_generator(self):
        self.assert_matches_drf(lambda: (i for i in range(2)), [0, 1])

    def test_itertools_chain(self):
        self.assert_matches_drf(lambda: itertools.chain([1], [2]), [1, 2])

    def test_map(self):
        self.assert_matches_drf(lambda: map(str, [1]), ["1"])

    def test_dict_keys(self):
        self.assert_matches_drf(lambda: {"a": 1}.keys(), ["a"])

    def test_dict_items(self):
        self.assert_matches_drf(lambda: {"a": 1}.items(), [("a", 1)])

    def test_mapping(self):
        self.assert_matches_drf(lambda: types.MappingProxyType({"a": 1}), {"a": 1})

    def test_getitem_not_mapping(self):
        # Like DRF, objects with __getitem__ are converted with dict(), so
        # non-mappings like deque raise TypeError.
        with pytest.raises(TypeError):
            enc_hook(collections.deque([1]))
        with pytest.raises(TypeError):
            JSONRenderer().render({"value": collections.deque([1])})
        with pytest.raises(TypeError):
            DRFJSONRenderer().render({"value": collections.deque([1])})

    def test_str_subclass(self):
        self.assert_matches_drf(lambda: ErrorDetail("bad", code="invalid"), "bad")

    def test_str_subclass_empty(self):
        self.assert_matches_drf(lambda: mark_safe(""), "")

    def test_promise(self):
        self.assert_matches_drf(lambda: gettext_lazy("hello"), "hello")

    def test_unsupported_type(self):
        with pytest.raises(TypeError):
            enc_hook(object())

    def test_bytes_subclass(self):
        class MyBytes(bytes):
            pass

        self.assert_matches_drf(lambda: MyBytes("café".encode()), "café")

    def test_bytes_subclass_empty(self):
        class MyBytes(bytes):
            pass

        self.assert_matches_drf(lambda: MyBytes(b""), "")

    def test_int_subclass(self):
        class MyInt(int):
            pass

        self.assert_matches_drf(lambda: MyInt(5), 5)

    def test_float_subclass(self):
        class MyFloat(float):
            pass

        self.assert_matches_drf(lambda: MyFloat(1.5), 1.5)

    def test_decimal_subclass(self):
        class MyDecimal(decimal.Decimal):
            pass

        self.assert_matches_drf(lambda: MyDecimal("1.10"), decimal.Decimal("1.10"))

    def test_renderer_default(self):
        assert JSONRenderer.enc_hook is enc_hook


class JSONRendererTests(SimpleTestCase):
    def test_basic(self):
        result = JSONRenderer().render({"key": "value"})
        assert result == b'{"key":"value"}'
        assert msgspec.json.decode(result) == {"key": "value"}

    def test_none(self):
        assert JSONRenderer().render(None) == b""

    def test_indent_from_media_type(self):
        result = JSONRenderer().render(
            {"key": ["value"]}, accepted_media_type="application/json; indent=4"
        )
        assert result == b'{\n    "key": [\n        "value"\n    ]\n}'

    def test_indent_from_context(self):
        result = JSONRenderer().render({"key": "value"}, renderer_context={"indent": 2})
        assert result == b'{\n  "key": "value"\n}'

    def test_datetime_utc_native(self):
        result = JSONRenderer().render(
            {"value": datetime.datetime(2024, 1, 1, tzinfo=ZoneInfo("UTC"))}
        )
        assert msgspec.json.decode(result) == {"value": "2024-01-01T00:00:00Z"}

    def test_custom_enc_hook(self):
        class Thing:
            pass

        def thing_enc_hook(obj):
            if isinstance(obj, Thing):
                return "thing"
            raise TypeError  # pragma: no cover

        class ThingJSONRenderer(JSONRenderer):
            enc_hook = staticmethod(thing_enc_hook)

        result = ThingJSONRenderer().render({"value": Thing()})
        assert msgspec.json.decode(result) == {"value": "thing"}

        # Subclass's enc_hook doesn't leak into the base class.
        with pytest.raises(TypeError):
            JSONRenderer().render({"value": Thing()})

    def test_custom_enc_hook_staticmethod_decorator(self):
        class Thing:
            pass

        class ThingJSONRenderer(JSONRenderer):
            @staticmethod
            def enc_hook(obj):
                if isinstance(obj, Thing):
                    return "thing"
                return enc_hook(obj)

        result = ThingJSONRenderer().render(
            {
                "value": Thing(),
                "lazy": gettext_lazy("hello"),
                "generator": (i for i in range(2)),
            }
        )
        assert msgspec.json.decode(result) == {
            "value": "thing",
            "lazy": "hello",
            "generator": [0, 1],
        }

    def test_list_and_dict_subclasses_native(self):
        # msgspec encodes list and dict subclasses natively, without enc_hook,
        # so ErrorList encodes its underlying list, which is empty.
        errors = ErrorList(["Bad."])

        assert JSONRenderer().render({"value": errors}) == b'{"value":[]}'
        assert DRFJSONRenderer().render({"value": errors}) == b'{"value":["Bad."]}'

    def test_encoder_reused(self):
        encoder = JSONRenderer._get_encoder()

        assert JSONRenderer._get_encoder() is encoder
        assert isinstance(encoder, msgspec.json.Encoder)

    def test_encoder_per_subclass(self):
        class SubJSONRenderer(JSONRenderer):
            pass

        base_encoder = JSONRenderer._get_encoder()
        sub_encoder = SubJSONRenderer._get_encoder()

        assert sub_encoder is not base_encoder
        assert SubJSONRenderer._get_encoder() is sub_encoder
        assert JSONRenderer._get_encoder() is base_encoder

    def test_decimal(self):
        result = JSONRenderer().render({"value": decimal.Decimal("1.5")})
        assert result == b'{"value":1.5}'

    def test_decimal_matches_drf(self):
        data = {
            "values": [
                decimal.Decimal(value)
                for value in [
                    "0",
                    "-0",
                    "1.10",
                    "1E+2",
                    "0.1000000000000000055511151231257827",
                    "123456789012345678901234567890",
                    "1E+16",
                    "1E-8",
                    "5E-324",
                ]
            ]
        }

        result = JSONRenderer().render(data)

        assert result == DRFJSONRenderer().render(data)
        assert result == (
            b'{"values":[0.0,-0.0,1.1,100.0,0.1,1.2345678901234568e+29,'
            b"1e+16,1e-08,5e-324]}"
        )

    def test_decimal_non_finite(self):
        for value in ["NaN", "Infinity", "-Infinity", "1E+400"]:
            with pytest.raises(ValueError, match="Out of range float values"):
                JSONRenderer().render({"value": decimal.Decimal(value)})
            with pytest.raises(ValueError, match="Out of range float values"):
                DRFJSONRenderer().render({"value": decimal.Decimal(value)})

    def test_decimal_format_number(self):
        class NumberDecimalJSONRenderer(JSONRenderer):
            decimal_format = "number"

        result = NumberDecimalJSONRenderer().render({"value": decimal.Decimal("1.10")})
        assert result == b'{"value":1.10}'

    def test_decimal_format_string(self):
        class StringDecimalJSONRenderer(JSONRenderer):
            decimal_format = "string"

        result = StringDecimalJSONRenderer().render({"value": decimal.Decimal("1.5")})
        assert result == b'{"value":"1.5"}'

        # Subclass's decimal_format doesn't leak into the base class.
        result = JSONRenderer().render({"value": decimal.Decimal("1.5")})
        assert result == b'{"value":1.5}'

    def test_timedelta(self):
        result = JSONRenderer().render({"value": datetime.timedelta(seconds=1)})
        assert msgspec.json.decode(result) == {"value": "PT1S"}

    def test_error_detail(self):
        result = JSONRenderer().render(
            {"detail": ErrorDetail("Not found.", code="not_found")}
        )
        assert result == b'{"detail":"Not found."}'


class NameSerializer(serializers.Serializer):  # type: ignore[misc]
    name = serializers.CharField(max_length=3)


class ValidatingView(APIView):  # type: ignore[misc]
    authentication_classes: list[type] = []
    permission_classes: list[type] = []
    renderer_classes = [JSONRenderer]
    parser_classes = [JSONParser]

    def post(self, request):
        serializer = NameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.data)  # pragma: no cover


class DenyAll(BasePermission):  # type: ignore[misc]
    def has_permission(self, request, view):
        return False


class DeniedView(APIView):  # type: ignore[misc]
    authentication_classes: list[type] = []
    permission_classes = [DenyAll]
    renderer_classes = [JSONRenderer]

    def get(self, request):  # pragma: no cover
        return Response({})


# Avoid AnonymousUser, which requires django.contrib.auth.
@override_settings(REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
class JSONRendererErrorResponseTests(SimpleTestCase):
    factory = APIRequestFactory()

    def test_validation_error(self):
        request = self.factory.post("/", {"name": "toolong"}, format="json")

        response = ValidatingView.as_view()(request)
        response.render()

        assert response.status_code == 400
        assert msgspec.json.decode(response.content) == {
            "name": ["Ensure this field has no more than 3 characters."]
        }

    def test_permission_denied(self):
        request = self.factory.get("/")

        response = DeniedView.as_view()(request)
        response.render()

        assert response.status_code == 403
        assert msgspec.json.decode(response.content) == {
            "detail": "You do not have permission to perform this action."
        }


class JSONParserTests(SimpleTestCase):
    def test_basic(self):
        result = JSONParser().parse(BytesIO(b'{"key":"value"}'))
        assert result == {"key": "value"}

    def test_non_utf8_encoding(self):
        data = '{"key":"£"}'.encode("utf-16")
        result = JSONParser().parse(
            BytesIO(data), parser_context={"encoding": "utf-16"}
        )
        assert result == {"key": "£"}

    def test_invalid_json_raises_parse_error(self):
        with pytest.raises(ParseError, match="JSON parse error"):
            JSONParser().parse(BytesIO(b"not valid json"))
