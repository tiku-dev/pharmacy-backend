"""
WebSocket consumers for real-time stock pings and live pharmacy quotes.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer


class BaseGroupConsumer(AsyncWebsocketConsumer):
    """Reusable consumer that subscribes a WebSocket client to a single channel group."""

    group_name = ''

    async def connect(self):
        self.group_name = self.get_group_name()
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if self.group_name:
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def broadcast_message(self, event):
        """Forward events emitted by `realtime.py` directly to the browser."""
        await self.send(text_data=json.dumps({
            'event': event['event'],
            'data': event['data'],
        }))

    def get_group_name(self):
        raise NotImplementedError


class StockRequestConsumer(BaseGroupConsumer):
    """Patient listens here for live pharmacy quotes on a specific StockRequest."""

    def get_group_name(self):
        request_id = self.scope['url_route']['kwargs']['request_id']
        return f'request_{request_id}'


class PharmacyInboxConsumer(BaseGroupConsumer):
    """Pharmacist listens here for live incoming patient stock pings & reservations."""

    def get_group_name(self):
        pharmacy_id = self.scope['url_route']['kwargs']['pharmacy_id']
        return f'pharmacy_{pharmacy_id}'
