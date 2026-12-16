"""
Class-Based Views (DRF APIView) for WhatsApp Cloud API webhook,
local reply simulator, and delivery logs.
"""

from django.conf import settings
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import WhatsAppMessageLog
from .parser import process_incoming_whatsapp_message
from .services import is_whatsapp_live_configured


def extract_meta_messages(payload):
    """
    Extract (sender_phone, message_text, wa_message_id) tuples from Meta's
    standard WhatsApp Cloud API webhook JSON structure.
    """
    extracted = []
    for entry in payload.get('entry', []):
        for change in entry.get('changes', []):
            value = change.get('value', {})
            for msg in value.get('messages', []):
                sender = msg.get('from', '')
                msg_id = msg.get('id', '')
                msg_type = msg.get('type')
                text = ''
                if msg_type == 'text':
                    text = msg.get('text', {}).get('body', '')
                elif msg_type == 'interactive':
                    button = msg.get('interactive', {}).get('button_reply', {})
                    text = button.get('title') or button.get('id', '')
                if sender and text:
                    extracted.append((sender, text, msg_id))
    return extracted


class WhatsAppWebhookView(APIView):
    """
    GET: Meta Webhook verification handshake.
    POST: Live inbound WhatsApp messages from pharmacists.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        mode = request.query_params.get('hub.mode')
        token = request.query_params.get('hub.verify_token')
        challenge = request.query_params.get('hub.challenge')

        if mode == 'subscribe' and token == settings.WHATSAPP_VERIFY_TOKEN:
            return HttpResponse(challenge or '', status=200)
        return HttpResponse('Invalid verify token', status=403)

    def post(self, request):
        messages = extract_meta_messages(request.data or {})
        results = [
            process_incoming_whatsapp_message(
                sender_phone=sender,
                message_text=text,
                wa_message_id=msg_id,
                raw_payload=request.data,
            )
            for sender, text, msg_id in messages
        ]
        return Response({'status': 'ok', 'processed': len(results), 'results': results})


class SimulateWhatsAppReplyView(APIView):
    """
    Dev & Demo helper: simulates a pharmacist replying from WhatsApp by
    running their message through the exact same parser as Meta's live webhook.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        whatsapp_number = (request.data.get('whatsapp_number') or '').strip()
        message = (request.data.get('message') or '').strip()

        if not whatsapp_number or not message:
            return Response(
                {'detail': 'whatsapp_number and message are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = process_incoming_whatsapp_message(
            sender_phone=whatsapp_number,
            message_text=message,
            wa_message_id='simulated-local',
            raw_payload={'simulated': True, 'from': whatsapp_number, 'body': message},
        )
        http_status = status.HTTP_200_OK if result.get('handled') else status.HTTP_400_BAD_REQUEST
        return Response(result, status=http_status)


class WhatsAppLogsView(APIView):
    """Return WhatsApp Cloud API mode (LIVE vs SANDBOX) and recent message logs."""

    permission_classes = [AllowAny]

    def get(self, request):
        pharmacy_id = request.query_params.get('pharmacy_id')
        qs = WhatsAppMessageLog.objects.all()
        if pharmacy_id:
            qs = qs.filter(pharmacy_id=pharmacy_id)

        logs = [
            {
                'id': str(log.id),
                'direction': log.direction,
                'phone_number': log.phone_number,
                'pharmacy_name': log.pharmacy.name if log.pharmacy else None,
                'request_short_code': log.stock_request.short_code if log.stock_request else None,
                'message_body': log.message_body,
                'delivery_status': log.delivery_status,
                'created_at': log.created_at.isoformat(),
            }
            for log in qs[:30]
        ]

        return Response({
            'mode': 'LIVE' if is_whatsapp_live_configured() else 'SANDBOX',
            'webhook_path': '/api/whatsapp/webhook/',
            'logs': logs,
        })
