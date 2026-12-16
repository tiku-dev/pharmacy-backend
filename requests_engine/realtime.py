"""
Helper functions to push real-time events over Django Channels WebSockets.

Any view (REST API or WhatsApp webhook) can call these simple functions to
instantly update connected Patient trackers and Pharmacy dashboards.
"""

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


def _send_group_event(group_name, event_type, payload):
    """Safely send a JSON event to a Django Channels group."""
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': 'broadcast_message',
            'event': event_type,
            'data': payload,
        },
    )


def notify_pharmacy_new_request(pharmacy_id, request_payload):
    """Push a new incoming stock ping to a specific pharmacy's dashboard."""
    _send_group_event(f'pharmacy_{pharmacy_id}', 'new_stock_request', request_payload)


def notify_patient_new_response(request_id, response_payload):
    """Push a pharmacist's In-Stock / Out-of-Stock reply to the patient's tracker."""
    _send_group_event(f'request_{request_id}', 'stock_response', response_payload)


def notify_reservation_created(request_id, pharmacy_id, reservation_payload):
    """Notify both the patient and the pharmacy when a 2-hour hold is confirmed."""
    _send_group_event(f'request_{request_id}', 'reservation_confirmed', reservation_payload)
    _send_group_event(f'pharmacy_{pharmacy_id}', 'new_reservation', reservation_payload)
