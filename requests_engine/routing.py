from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/requests/(?P<request_id>[0-9a-f-]+)/$', consumers.StockRequestConsumer.as_asgi()),
    re_path(r'ws/pharmacy/(?P<pharmacy_id>[0-9a-f-]+)/$', consumers.PharmacyInboxConsumer.as_asgi()),
]
