"""
REST API views for:
1. Patient Prescription Broadcast ("Ping Nearby Pharmacies")
2. Pharmacist 1-Tap Stock Responses
3. Simulated Click-and-Hold Reservations (accepts any XAF amount -> 2h lock)
"""

import json
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from pharmacies.geo import attach_distances_and_filter, haversine_km
from pharmacies.models import Pharmacy
from whatsapp.services import send_stock_ping_to_pharmacy
from .models import Reservation, StockRequest, StockResponse
from .realtime import (
    notify_patient_new_response,
    notify_pharmacy_new_request,
    notify_reservation_created,
)
from .serializers import (
    ReservationSerializer,
    StockRequestSerializer,
    StockResponseSerializer,
)


def _parse_meds_list(raw_meds):
    """Accept requested_meds as either a JSON string (multipart form) or a Python list."""
    if isinstance(raw_meds, list):
        return raw_meds
    if isinstance(raw_meds, str) and raw_meds.strip():
        try:
            parsed = json.loads(raw_meds)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            # Fallback: comma-separated medication names
            return [{'name': m.strip(), 'quantity': 1} for m in raw_meds.split(',') if m.strip()]
    return []


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def request_list_create(request):
    """
    GET: List recent StockRequests (useful for patient history).
    POST: Create a new Prescription Broadcast and ping the 5-10 closest open pharmacies
          via both WebSockets and WhatsApp.
    """
    if request.method == 'GET':
        qs = StockRequest.objects.all()[:20]
        serializer = StockRequestSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    requested_meds = _parse_meds_list(request.data.get('requested_meds'))
    prescription_file = request.FILES.get('prescription_image')

    if not requested_meds and not prescription_file:
        return Response(
            {'detail': 'Please add at least one medication or upload a prescription photo.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    patient_lat = float(request.data.get('patient_lat') or 3.8480)
    patient_lng = float(request.data.get('patient_lng') or 11.5021)
    radius_km = float(request.data.get('radius_km') or 8.0)

    stock_request = StockRequest.objects.create(
        patient=request.user if request.user.is_authenticated else None,
        patient_name=(request.data.get('patient_name') or 'Patient').strip(),
        patient_phone=(request.data.get('patient_phone') or '').strip(),
        prescription_image=prescription_file,
        requested_meds=requested_meds,
        notes=(request.data.get('notes') or '').strip(),
        patient_lat=patient_lat,
        patient_lng=patient_lng,
        radius_km=radius_km,
    )

    # Step 1: Find the 5-10 closest open or on-garde verified pharmacies
    open_verified = Pharmacy.objects.filter(is_verified=True).filter(
        Q(is_open=True) | Q(is_on_garde=True)
    )
    nearby = attach_distances_and_filter(
        open_verified,
        lat=patient_lat,
        lng=patient_lng,
        radius_km=radius_km,
    )[:10]

    # Fallback: if no pharmacy is inside the chosen radius, ping the 5 closest open pharmacies
    if not nearby:
        nearby = attach_distances_and_filter(open_verified, lat=patient_lat, lng=patient_lng)[:5]

    stock_request.pinged_pharmacies.set(nearby)

    # Step 2: Serialize once, then notify each pinged pharmacy via WebSocket + WhatsApp
    serialized = StockRequestSerializer(stock_request, context={'request': request}).data
    for pharmacy in nearby:
        notify_pharmacy_new_request(str(pharmacy.id), serialized)
        send_stock_ping_to_pharmacy(pharmacy, stock_request)

    return Response(serialized, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([AllowAny])
def request_detail(request, request_id):
    """Fetch full details and live pharmacy quotes for a single StockRequest."""
    stock_request = get_object_or_404(StockRequest, id=request_id)
    serializer = StockRequestSerializer(stock_request, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def pharmacy_inbox(request):
    """
    Return incoming broadcasts and active 2-hour reservations for a specific pharmacy.
    Query param: ?pharmacy_id=<uuid>
    """
    pharmacy_id = request.query_params.get('pharmacy_id')
    if not pharmacy_id:
        return Response(
            {'detail': 'pharmacy_id query parameter is required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    pharmacy = get_object_or_404(Pharmacy, id=pharmacy_id)
    incoming = (
        StockRequest.objects.filter(pinged_pharmacies=pharmacy)
        .prefetch_related('responses', 'reservations')[:25]
    )

    # Annotate each request with distance from the pharmacy for pharmacist convenience
    requests_data = []
    for req in incoming:
        item = StockRequestSerializer(req, context={'request': request}).data
        item['distance_from_pharmacy_km'] = haversine_km(
            pharmacy.latitude, pharmacy.longitude, req.patient_lat, req.patient_lng
        )
        # Highlight this pharmacy's own response if already answered
        my_resp = req.responses.filter(pharmacy=pharmacy).first()
        item['my_response'] = StockResponseSerializer(my_resp).data if my_resp else None
        requests_data.append(item)

    reservations = Reservation.objects.filter(pharmacy=pharmacy).select_related('request', 'pharmacy')[:20]

    return Response({
        'requests': requests_data,
        'reservations': ReservationSerializer(reservations, many=True).data,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def respond_to_request(request, request_id):
    """
    Pharmacist 1-tap reply from the Web Dashboard:
    Body: { pharmacy_id, is_available, quoted_price_xaf, pharmacist_note }
    """
    stock_request = get_object_or_404(StockRequest, id=request_id)
    pharmacy_id = request.data.get('pharmacy_id')
    pharmacy = get_object_or_404(Pharmacy, id=pharmacy_id)

    is_available = bool(request.data.get('is_available', True))
    quoted_price = request.data.get('quoted_price_xaf')
    if is_available:
        try:
            quoted_price = int(quoted_price)
        except (TypeError, ValueError):
            return Response(
                {'detail': 'Please enter a valid price in XAF when marking In Stock.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
    else:
        quoted_price = None

    stock_response, _ = StockResponse.objects.update_or_create(
        request=stock_request,
        pharmacy=pharmacy,
        defaults={
            'is_available': is_available,
            'quoted_price_xaf': quoted_price,
            'pharmacist_note': (request.data.get('pharmacist_note') or '').strip(),
            'channel': StockResponse.Channel.DASHBOARD,
        },
    )

    if is_available and stock_request.status == StockRequest.Status.OPEN:
        stock_request.status = StockRequest.Status.MATCHED
        stock_request.save(update_fields=['status'])

    payload = StockResponseSerializer(stock_response).data
    notify_patient_new_response(str(stock_request.id), payload)

    return Response(payload, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def create_reservation(request):
    """
    Simulated Click-and-Hold Reservation (no live payment gateway).
    Accepts any XAF amount entered by the patient and locks stock for 2 hours.
    Body: { response_id, patient_name, patient_phone, payment_method, entered_amount_xaf }
    """
    response_id = request.data.get('response_id')
    stock_response = get_object_or_404(StockResponse, id=response_id, is_available=True)

    # Prevent duplicate reservations on the same quote
    if hasattr(stock_response, 'reservation'):
        return Response(ReservationSerializer(stock_response.reservation).data)

    try:
        entered_amount = int(request.data.get('entered_amount_xaf'))
        if entered_amount <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return Response(
            {'detail': 'Please enter a positive XAF amount to proceed with the hold.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    payment_method = request.data.get('payment_method', Reservation.PaymentMethod.MTN_MOMO)
    if payment_method not in Reservation.PaymentMethod.values:
        payment_method = Reservation.PaymentMethod.MTN_MOMO

    reservation = Reservation.objects.create(
        request=stock_response.request,
        response=stock_response,
        pharmacy=stock_response.pharmacy,
        patient_name=(request.data.get('patient_name') or stock_response.request.patient_name or 'Patient').strip(),
        patient_phone=(request.data.get('patient_phone') or stock_response.request.patient_phone or '+237600000000').strip(),
        payment_method=payment_method,
        entered_amount_xaf=entered_amount,
    )

    stock_response.request.status = StockRequest.Status.RESERVED
    stock_response.request.save(update_fields=['status'])

    payload = ReservationSerializer(reservation).data
    notify_reservation_created(
        str(stock_response.request.id),
        str(stock_response.pharmacy.id),
        payload,
    )

    return Response(payload, status=status.HTTP_201_CREATED)
