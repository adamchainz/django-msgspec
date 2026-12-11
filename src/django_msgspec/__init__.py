from __future__ import annotations

from decimal import Decimal
from typing import Any

from django.utils.functional import Promise


def enc_hook(obj: Any) -> Any:
    if isinstance(obj, Promise):
        return str(obj)
    # msgspec only encodes exact instances of these types natively, passing
    # subclasses here. Convert them to the exact type, ignoring any overridden
    # conversion methods, like the json module does.
    if isinstance(obj, (str, bytes)):
        # str() would return SafeString unchanged, since it overrides
        # __str__(), but slicing returns an exact copy.
        return obj[:]
    if isinstance(obj, int):
        return int.__int__(obj)
    if isinstance(obj, float):
        return float.__float__(obj)
    if isinstance(obj, Decimal):
        return Decimal(obj)
    raise TypeError
