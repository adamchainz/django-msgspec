=========
Changelog
=========

Unreleased
----------

* Fix :func:`django_msgspec.enc_hook` to support all ``str`` subclasses, such as Django REST framework’s ``ErrorDetail``.
  Previously, encoding a ``str`` subclass other than ``SafeString`` raised ``TypeError``, so with :class:`django_msgspec.rest_framework.JSONRenderer`, every Django REST framework error response, such as for validation errors or permission denials, crashed with a 500 error.

* Extend :func:`django_msgspec.enc_hook` to support ``int``, ``float``, ``decimal.Decimal``, and ``bytes`` subclasses, which msgspec does not encode natively.
  Previously, encoding them raised ``TypeError``.

* Make :class:`django_msgspec.rest_framework.JSONRenderer` encode with a ``msgspec.json.Encoder`` built once per renderer class, from class attributes, rather than calling ``msgspec.json.encode()`` for every response.
  This avoids per-response encoder setup, and lets subclasses configure the encoder without overriding ``render()``.

* **Backwards incompatible:** Make :class:`django_msgspec.rest_framework.JSONRenderer` encode ``decimal.Decimal`` values as JSON numbers, rather than strings, identically to Django REST framework’s ``JSONRenderer``, which converts them with ``float()``.
  This changes output for raw ``Decimal`` values in response data, such as from ``SerializerMethodField``\s, but not for ``DecimalField``, which outputs strings by default.
  To restore the previous behaviour, subclass the renderer and set the new :attr:`~django_msgspec.rest_framework.JSONRenderer.decimal_format` attribute to ``"string"``.

* Require msgspec 0.22+, for its support of a callable ``decimal_format``.

* Add :func:`django_msgspec.rest_framework.enc_hook`, which supports the extra types that Django REST framework’s ``JSONEncoder`` does, where msgspec doesn’t encode them natively: ``QuerySet``\s, ``ipaddress`` types, ``bytes`` subclasses, objects with ``tolist()`` such as NumPy arrays, mappings, and other iterables such as generators.
  Make it the default for :class:`django_msgspec.rest_framework.JSONRenderer`, which previously raised ``TypeError`` for these types.
  The renderer docs also now list the types whose output still differs from Django REST framework’s.

* Support Python 3.15.

  `PR #6 <https://github.com/adamchainz/django-msgspec/pull/6>`__.

* Drop Python 3.10 support.

  `PR #11 <https://github.com/adamchainz/django-msgspec/pull/11>`__.

* Switch package build backend from setuptools to `uv_build <https://docs.astral.sh/uv/concepts/build-backend/>`__.
  This makes builds with uv about nine times faster, since uv runs the backend natively, without creating a build environment or spawning a Python process.
  Additionally, source distributions no longer include test files, which setuptools previously included incompletely, missing the files needed to actually run them.

  `PR #7 <https://github.com/adamchainz/django-msgspec/pull/7>`__.

1.0.1 (2026-08-07)
------------------

* Fix :func:`django_msgspec.enc_hook` to support Django’s ``SafeString``, as returned by Django’ss ``mark_safe()``.
  Previously, encoding a ``SafeString`` raised ``TypeError``.

1.0.0 (2026-07-28)
------------------

* Initial release.
