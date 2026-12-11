from __future__ import annotations

from typing import Any

from django.utils.functional import Promise


def enc_hook(obj: Any) -> Any:
    if isinstance(obj, Promise):
        return str(obj)
    if isinstance(obj, str):
        # msgspec only encodes exact str instances natively, passing subclasses
        # such as SafeString here. Convert to exact str (str() would return
        # SafeString unchanged, since it overrides __str__()).
        return obj[:]
    raise TypeError
