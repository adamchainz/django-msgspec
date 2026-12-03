Django Channels
===============

.. module:: django_msgspec.channels

Extensions for using msgspec with `Django Channels`__.

__ https://channels.readthedocs.io/

Install django-msgspec with its ``channels`` extra:

.. code-block:: console

    $ python -m pip install 'django-msgspec[channels]'

Use the provided consumers as drop-in replacements for Channels’ JSON WebSocket consumers:

.. code-block:: python

    from django_msgspec.channels import AsyncJsonWebsocketConsumer


    class ChatConsumer(AsyncJsonWebsocketConsumer):
        async def receive_json(self, content):
            await self.send_json({"received": content})

.. autoclass:: JsonWebsocketConsumer

   A subclass of ``channels.generic.websocket.JsonWebsocketConsumer`` that encodes and decodes JSON with ``msgspec``.
   Encoding uses :func:`django_msgspec.enc_hook` to support additional Django types.

.. autoclass:: AsyncJsonWebsocketConsumer

   A subclass of ``channels.generic.websocket.AsyncJsonWebsocketConsumer`` that encodes and decodes JSON with ``msgspec``.
   Encoding uses :func:`django_msgspec.enc_hook` to support additional Django types.
