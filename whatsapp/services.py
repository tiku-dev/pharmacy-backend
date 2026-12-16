"""
Meta WhatsApp Cloud API client.

How it works:
- If WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID are set in backend/.env,
  messages are sent live via Meta's Graph API.
- If they are blank, it runs in Local Sandbox Mode: the exact message is saved
  in WhatsAppMessageLog so you can inspect and reply to it from the dashboard.
"""

import requests
from django.conf import settings

from .models import WhatsAppMessageLog


def normalize_phone_digits(phone_number):
    """Strip +, spaces, and dashes to get pure digits (e.g. '237677000001')."""
    return ''.join(ch for ch in (phone_number or '') if ch.isdigit())


def is_whatsapp_live_configured():
    return bool(settings.WHATSAPP_ACCESS_TOKEN and settings.WHATSAPP_PHONE_NUMBER_ID)


def send_whatsapp_text(to_phone, body_text, pharmacy=None, stock_request=None):
    """
    Send a WhatsApp text message via Meta Cloud API (or log it in Sandbox Mode).
    Returns the created WhatsAppMessageLog record.
    """
    to_digits = normalize_phone_digits(to_phone)
    payload = {
        'messaging_product': 'whatsapp',
        'to': to_digits,
        'type': 'text',
        'text': {'preview_url': False, 'body': body_text},
    }

    if not is_whatsapp_live_configured():
        # Local Sandbox Mode — no external HTTP call required
        return WhatsAppMessageLog.objects.create(
            direction=WhatsAppMessageLog.Direction.OUTBOUND,
            phone_number=to_phone,
            pharmacy=pharmacy,
            stock_request=stock_request,
            message_body=body_text,
            delivery_status=WhatsAppMessageLog.DeliveryStatus.SANDBOX,
            raw_payload=payload,
        )

    url = (
        f'https://graph.facebook.com/{settings.WHATSAPP_API_VERSION}/'
        f'{settings.WHATSAPP_PHONE_NUMBER_ID}/messages'
    )
    headers = {
        'Authorization': f'Bearer {settings.WHATSAPP_ACCESS_TOKEN}',
        'Content-Type': 'application/json',
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=10)
        resp_json = resp.json() if resp.content else {}
        if resp.ok:
            msg_id = ''
            messages = resp_json.get('messages') or []
            if messages:
                msg_id = messages[0].get('id', '')
            return WhatsAppMessageLog.objects.create(
                direction=WhatsAppMessageLog.Direction.OUTBOUND,
                phone_number=to_phone,
                pharmacy=pharmacy,
                stock_request=stock_request,
                message_body=body_text,
                wa_message_id=msg_id,
                delivery_status=WhatsAppMessageLog.DeliveryStatus.SENT,
                raw_payload=resp_json,
            )
        return WhatsAppMessageLog.objects.create(
            direction=WhatsAppMessageLog.Direction.OUTBOUND,
            phone_number=to_phone,
            pharmacy=pharmacy,
            stock_request=stock_request,
            message_body=body_text,
            delivery_status=WhatsAppMessageLog.DeliveryStatus.FAILED,
            raw_payload=resp_json,
        )
    except requests.RequestException as exc:
        return WhatsAppMessageLog.objects.create(
            direction=WhatsAppMessageLog.Direction.OUTBOUND,
            phone_number=to_phone,
            pharmacy=pharmacy,
            stock_request=stock_request,
            message_body=body_text,
            delivery_status=WhatsAppMessageLog.DeliveryStatus.FAILED,
            raw_payload={'error': str(exc)},
        )


def send_stock_ping_to_pharmacy(pharmacy, stock_request):
    """Format and dispatch a bilingual stock-check ping to a pharmacy's WhatsApp."""
    body = (
        f'[PharmaCM Alert {stock_request.short_code}]\n'
        f'Demande / Request: {stock_request.meds_summary()}\n'
        f'Notes: {stock_request.notes or "—"}\n\n'
        f'Répondez / Reply:\n'
        f'• OUI {stock_request.short_code} <PRIX_XAF>  (ex: OUI 4500)\n'
        f'• NON {stock_request.short_code}  (rupture / out of stock)'
    )
    return send_whatsapp_text(
        to_phone=pharmacy.whatsapp_number,
        body_text=body,
        pharmacy=pharmacy,
        stock_request=stock_request,
    )
