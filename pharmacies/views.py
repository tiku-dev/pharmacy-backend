"""
Class-Based Views (DRF APIView) for pharmacies, offline garde directory,
and pharmacist open/garde status controls.
"""

from datetime import timedelta
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .geo import attach_distances_and_filter
from .models import Pharmacy
from .serializers import PharmacySerializer


def parse_float(value):
    """Safely parse optional query string floats like ?lat=3.848."""
    try:
        return float(value) if value not in (None, '') else None
    except (TypeError, ValueError):
        return None


class PharmacyListCreateView(APIView):
    """
    GET: List pharmacies with optional GPS radius, city, garde, and open filters.
    POST: Register a new pharmacy with its ONPC license number.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        queryset = Pharmacy.objects.all()

        city = request.query_params.get('city')
        if city:
            queryset = queryset.filter(city__icontains=city)

        if request.query_params.get('verified_only') == 'true':
            queryset = queryset.filter(is_verified=True)

        if request.query_params.get('on_garde') == 'true':
            queryset = queryset.filter(is_on_garde=True)

        if request.query_params.get('open_only') == 'true':
            queryset = queryset.filter(is_open=True) | queryset.filter(is_on_garde=True)

        lat = parse_float(request.query_params.get('lat'))
        lng = parse_float(request.query_params.get('lng'))
        radius_km = parse_float(request.query_params.get('radius_km'))

        pharmacies = attach_distances_and_filter(queryset, lat=lat, lng=lng, radius_km=radius_km)
        return Response(PharmacySerializer(pharmacies, many=True).data)

    def post(self, request):
        serializer = PharmacySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        owner = request.user if request.user.is_authenticated else None
        pharmacy = serializer.save(owner=owner, is_verified=False)
        return Response(PharmacySerializer(pharmacy).data, status=status.HTTP_201_CREATED)


class GardeDirectoryView(APIView):
    """
    Lightweight endpoint returning the current week's 'Pharmacies de Garde'.
    Cached on the patient's device so it works even with zero mobile data.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        queryset = Pharmacy.objects.filter(is_on_garde=True, is_verified=True)
        city = request.query_params.get('city')
        if city:
            queryset = queryset.filter(city__icontains=city)

        lat = parse_float(request.query_params.get('lat'))
        lng = parse_float(request.query_params.get('lng'))
        pharmacies = attach_distances_and_filter(queryset, lat=lat, lng=lng)

        return Response({
            'cached_at': timezone.now().isoformat(),
            'count': len(pharmacies),
            'pharmacies': PharmacySerializer(pharmacies, many=True).data,
        })


class MyPharmaciesView(APIView):
    """
    Return pharmacies owned by the logged-in pharmacist.
    If not logged in (demo mode), returns all verified pharmacies for testing.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated and request.user.pharmacies.exists():
            queryset = request.user.pharmacies.all()
        else:
            queryset = Pharmacy.objects.filter(is_verified=True)
        return Response(PharmacySerializer(queryset, many=True).data)


class UpdatePharmacyStatusView(APIView):
    """1-tap Pharmacy Dashboard control to toggle Open/Closed or On-Garde status."""

    permission_classes = [AllowAny]

    def patch(self, request, pharmacy_id):
        pharmacy = get_object_or_404(Pharmacy, id=pharmacy_id)

        if 'is_open' in request.data:
            pharmacy.is_open = bool(request.data['is_open'])

        if 'is_on_garde' in request.data:
            pharmacy.is_on_garde = bool(request.data['is_on_garde'])
            if pharmacy.is_on_garde:
                hours = int(request.data.get('garde_hours', 24))
                pharmacy.garde_valid_until = timezone.now() + timedelta(hours=hours)
                pharmacy.is_open = True
            else:
                pharmacy.garde_valid_until = None

        pharmacy.save()
        return Response(PharmacySerializer(pharmacy).data)
