Django REST framework
=====================

.. module:: django_msgspec.rest_framework

Extensions for using msgspec with |Django REST framework|__.

.. |Django REST framework| replace:: Django REST framework
__ https://www.django-rest-framework.org/

When using these, install django-msgspec with its ``drf`` extra to ensure Django REST framework compatibility, for example:

.. code-block:: console

    $ python -m pip install 'django-msgspec[drf]'

Then configure Django REST framework to swap the default JSON renderer and parser with the msgspec-based ones, for example:

.. code-block:: python

    REST_FRAMEWORK = {
        "DEFAULT_RENDERER_CLASSES": [
            "django_msgspec.rest_framework.JSONRenderer",
        ],
        "DEFAULT_PARSER_CLASSES": [
            "django_msgspec.rest_framework.JSONParser",
        ],
    }

.. autoclass:: JSONRenderer

   A subclass of |JSONRenderer|__ that serializes response data with a ``msgspec.json.Encoder``.

   .. |JSONRenderer| replace:: ``rest_framework.renderers.JSONRenderer``
   __ https://www.django-rest-framework.org/api-guide/renderers/#jsonrenderer

   The renderer uses msgspec’s native serialization path where possible, with :func:`django_msgspec.rest_framework.enc_hook` configured as msgspec’s ``enc_hook`` callable for the extra types that Django REST framework supports, plus Django types such as lazy translation strings.

   The encoder’s options come from class attributes, described below.
   Each renderer class builds its encoder once, on first use, and reuses it for all responses.

   .. attribute:: enc_hook

      The callable passed as msgspec’s ``enc_hook`` parameter.
      Defaults to :func:`django_msgspec.rest_framework.enc_hook`.

   Customize msgspec’s ``enc_hook`` parameter by subclassing.
   Fall back to :func:`django_msgspec.rest_framework.enc_hook`, rather than :func:`django_msgspec.enc_hook`, to keep support for Django REST framework’s extra types:

   .. code-block:: python

       import pathlib

       from django_msgspec.rest_framework import JSONRenderer
       from django_msgspec.rest_framework import enc_hook as base_enc_hook


       class MyJSONRenderer(JSONRenderer):
           @staticmethod
           def enc_hook(obj):
               if isinstance(obj, pathlib.Path):
                   return str(obj)
               return base_enc_hook(obj)

   .. attribute:: decimal_format

      Passed as msgspec’s ``decimal_format`` parameter, which controls how ``decimal.Decimal`` values are encoded.
      The default matches Django REST framework’s ``JSONRenderer``: values are converted with ``float()`` and encoded as JSON numbers, identically to Django REST framework, and non-finite values, such as ``Decimal("NaN")``, raise ``ValueError``.

      Set it to ``"string"`` to encode them as JSON strings, which preserves their precision for clients that parse JSON numbers as floating point:

      .. code-block:: python

          from django_msgspec.rest_framework import JSONRenderer


          class MyJSONRenderer(JSONRenderer):
              decimal_format = "string"

      Alternatively, set it to ``"number"`` to encode them as JSON numbers with their exact digits, for example ``Decimal("1.10")`` as ``1.10`` rather than ``1.1``, or to a callable, as described in |msgspec’s Encoder documentation|__.

      .. |msgspec’s Encoder documentation| replace:: msgspec’s ``Encoder`` documentation
      __ https://msgspec.dev/api#msgspec.json.Encoder

      This only affects raw ``Decimal`` values that reach the renderer, such as those returned by ``SerializerMethodField``\s or put in hand-built ``Response`` data.
      Django REST framework’s ``DecimalField`` outputs strings by default, per its |COERCE_DECIMAL_TO_STRING setting|__, so its values are unaffected.

      .. |COERCE_DECIMAL_TO_STRING setting| replace:: ``COERCE_DECIMAL_TO_STRING`` setting
      __ https://www.django-rest-framework.org/api-guide/settings/#coerce_decimal_to_string

   **Differences from Django REST framework’s encoder**

   Django REST framework’s ``JSONRenderer`` encodes data with its own ``JSONEncoder`` class.
   This renderer matches its output for most types, but msgspec encodes some types natively, without calling ``enc_hook``, and its output for them differs:

   .. list-table::
      :header-rows: 1

      * - Type
        - Django REST framework
        - msgspec
      * - ``float``
        - Python’s formatting, e.g. ``1e+16``, with ``ValueError`` for non-finite values
        - Exponents without ``+`` or leading zeros, e.g. ``1e16``, and ``null`` for non-finite values
      * - ``datetime.timedelta``
        - String of total seconds, e.g. ``"90.0"``
        - ISO 8601 duration string, e.g. ``"PT90S"``
      * - ``bytes``, but not subclasses
        - Decoded as UTF-8 text
        - Base64-encoded string
      * - ``list`` and ``dict`` subclasses
        - Encoded with their own ``__iter__()`` or ``items()`` methods, if they override them
        - Encoded from their underlying ``list`` or ``dict`` storage, ignoring such overrides, so for example Django’s form ``ErrorList`` encodes as ``[]``

   If you need Django REST framework’s output for these types, convert such values before they reach the renderer, for example in your serializers.

.. function:: enc_hook(obj)

   A function for use with msgspec’s ``enc_hook`` parameter that matches Django REST framework’s ``JSONEncoder`` for the types that msgspec does not encode natively.
   It’s the default for :attr:`JSONRenderer.enc_hook`.
   Following the order of Django REST framework’s ``JSONEncoder.default()``, it encodes:

   * ``ipaddress`` addresses, networks, and interfaces as strings.
   * ``QuerySet``\s as lists.
   * ``bytes`` subclasses as text, decoded as UTF-8.
     msgspec encodes ``bytes`` itself natively, as base64, as described above.
   * Objects with a ``tolist()`` method, such as NumPy arrays and scalars, with that method.
   * Other objects with ``__getitem__()``, such as ``types.MappingProxyType``, as dicts, if ``dict()`` can convert them.
     Like Django REST framework, other such objects, such as ``collections.deque``, raise ``TypeError``.
   * Other iterables, such as generators, ``itertools.chain`` objects, and dict views, as lists.

   For all other types, it falls back to :func:`django_msgspec.enc_hook`.
   The other utilities in this package, such as :class:`django_msgspec.http.JsonResponse`, use :func:`django_msgspec.enc_hook` and so don’t support these types.

.. autoclass:: JSONParser

   A subclass of |JSONParser|__ that parses request data with ``msgspec.json.decode()``.

   .. |JSONParser| replace:: ``rest_framework.parsers.JSONParser``
   __ https://www.django-rest-framework.org/api-guide/parsers/#jsonparser

Testing
-------

.. module:: django_msgspec.rest_framework.test

The following test case classes mirror |DRF’s test case classes|__, with django-msgspec’s :class:`APIClient` as ``client_class`` and django-msgspec’s JSON assertion methods:

.. |DRF’s test case classes| replace:: DRF’s test case classes
__ https://www.django-rest-framework.org/api-guide/testing/#api-test-cases

.. autoclass:: APISimpleTestCase

.. autoclass:: APITransactionTestCase

.. autoclass:: APITestCase

.. autoclass:: APILiveServerTestCase

Use them like DRF’s built-in classes:

.. code-block:: python

    from django_msgspec.rest_framework.test import APITestCase


    class MyAPITests(APITestCase):
        def test_create_account(self):
            response = self.client.post(
                "/accounts/",
                {"name": "DabApps"},
                format="json",
            )
            assert response.status_code == 201

.. autoclass:: APIClient

   A subclass of both :class:`django_msgspec.test.Client` and |APIClient|__.

   .. |APIClient| replace:: ``rest_framework.test.APIClient``
   __ https://www.django-rest-framework.org/api-guide/testing/#apiclient
