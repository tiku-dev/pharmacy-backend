"""
ASGI entrypoint for Django + Django Channels.

Routes standard HTTP requests to Django views and WebSocket connections
(ws://.../ws/...) to our real-time stock ping consumers.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Initialize Django HTTP application before importing channel routes
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from requests_engine.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': URLRouter(websocket_urlpatterns),
})
