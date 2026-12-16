"""
Parses incoming WhatsApp replies from pharmacists and turns them into
live StockResponse records + real-time WebSocket updates for the patient.

Supported reply examples (French & English):
- "OUI 4500" or "YES 4500" or "DISPO 4500"
- "OUI REQ-4821 4500" (explicit request code)
- "NON" or "NO" or "RUPTURE" or "NON REQ-4821"
- Interactive button IDs: "OUT_OF_STOCK:<request_id>"
"""

import re
from pharmacies.models import Pharmacy
from requests_engine.models import StockRequest, StockResponse
from requests_engine.realtime import notify_patient_new_response
from requests_engine.serializers import StockResponseSerializer
from .models import WhatsAppMessageLog
from .services import normalize_phone_digits, send_whatsapp_text

POSITIVE_WORDS = {'OUI', 'YES', 'DISPO', 'DISPONIBLE', 'AVAILABLE', 'OK'}
NEGATIVE_WORDS = {'NON', 'NO', 'RUPTURE', 'INDISPO', 'OUT', 'NONE'}


def find_pharmacy_by_whatsapp(sender_phone):
    """Match an incoming WhatsApp phone number against registered pharmacies."""
    sender_digits = normalize_phone_digits(sender_phone)
    if not sender_digits:
        return None
    for pharmacy in Pharmacy.objects.all():
        if normalize_phone_digits(pharmacy.whatsapp_number) == sender_digits:
            return pharmacy
    return None


def parse_reply_text(text):
    """
    Extract (is_available, quoted_price_xaf, short_code) from a pharmacist's reply.
    Returns None if the message cannot be understood as a stock reply.
    """
    clean = (text or '').strip().upper()
    if not clean:
        return None

    # Look for an optional explicit request code like REQ-4821
    code_match = re.search(r'REQ-\d{4}', clean)
    short_code = code_match.group(0) if code_match else None

    # Remove the request code before extracting the price so its 4 digits aren't mistaken for XAF
    without_code = re.sub(r'REQ-\d{4}', '', clean).strip()
    tokens = re.findall(r'[A-Z]+', without_code)

    if any(word in NEGATIVE_WORDS for word in tokens):
        return (False, None, short_code)

    if any(word in POSITIVE_WORDS for word in tokens):
        price_match = re.search(r'\b(\d{2,7})\b', without_code)
        price = int(price_match.group(1)) if price_match else None
        if price is None:
            return None
        return (True, price, short_code)

    return None


def process_incoming_whatsapp_message(sender_phone, message_text, wa_message_id='', raw_payload=None):
    """
    Main inbound pipeline called by both the live Meta Webhook and the local Simulator.
    Returns a summary dict describing what happened.
    """
    pharmacy = find_pharmacy_by_whatsapp(sender_phone)

    log_entry = WhatsAppMessageLog.objects.create(
        direction=WhatsAppMessageLog.Direction.INBOUND,
        phone_number=sender_phone,
        pharmacy=pharmacy,
        message_body=message_text,
        wa_message_id=wa_message_id,
        delivery_status=WhatsAppMessageLog.DeliveryStatus.RECEIVED,
        raw_payload=raw_payload or {},
    )

    if pharmacy is None:
        return {'handled': False, 'reason': 'Unknown pharmacy WhatsApp number.'}

    parsed = parse_reply_text(message_text)
    if parsed is None:
        send_whatsapp_text(
            to_phone=pharmacy.whatsapp_number,
            body_text='Format non reconnu. Répondez "OUI 4500" ou "NON". / Reply "YES 4500" or "NO".',
            pharmacy=pharmacy,
        )
        return {'handled': False, 'reason': 'Unrecognized reply format. Expected e.g. "OUI 4500" or "NON".'}

    is_available, quoted_price, short_code = parsed

    # Find the target StockRequest (either by explicit short_code or latest pinged request)
    if short_code:
        stock_request = StockRequest.objects.filter(short_code=short_code).first()
    else:
        stock_request = (
            StockRequest.objects.filter(pinged_pharmacies=pharmacy)
            .exclude(status=StockRequest.Status.EXPIRED)
            .order_by('-created_at')
            .first()
        )

    if stock_request is None:
        return {'handled': False, 'reason': 'No matching active stock request found for this pharmacy.'}

    log_entry.stock_request = stock_request
    log_entry.save(update_fields=['stock_request'])

    stock_response, _ = StockResponse.objects.update_or_create(
        request=stock_request,
        pharmacy=pharmacy,
        defaults={
            'is_available': is_available,
            'quoted_price_xaf': quoted_price,
            'pharmacist_note': f'Via WhatsApp: {message_text.strip()}',
            'channel': StockResponse.Channel.WHATSAPP,
        },
    )

    if is_available and stock_request.status == StockRequest.Status.OPEN:
        stock_request.status = StockRequest.Status.MATCHED
        stock_request.save(update_fields=['status'])

    # Push live quote to the patient's browser immediately
    response_payload = StockResponseSerializer(stock_response).data
    notify_patient_new_response(str(stock_request.id), response_payload)

    # Send a brief confirmation back to the pharmacist
    confirm_text = (
        f'Merci! Offre enregistrée pour {stock_request.short_code}: {quoted_price} XAF.'
        if is_available
        else f'Noté: Rupture enregistrée pour {stock_request.short_code}.'
    )
    send_whatsapp_text(
        to_phone=pharmacy.whatsapp_number,
        body_text=confirm_text,
        pharmacy=pharmacy,
        stock_request=stock_request,
    )

    return {
        'handled': True,
        'request_id': str(stock_request.id),
        'short_code': stock_request.short_code,
        'response': response_payload,
    }
