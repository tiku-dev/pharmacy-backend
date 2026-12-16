"""
Class-Based View (DRF APIView) for Smart Medicine Search (FR/EN).
"""

from django.db.models import Q
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from pharmacies.geo import attach_distances_and_filter
from pharmacies.models import Pharmacy
from pharmacies.serializers import PharmacySerializer
from .models import Medication
from .serializers import MedicationSerializer


class MedicationSearchView(APIView):
    """
    GET /api/medications/search/?q=doliprane&lat=3.848&lng=11.502

    Searches brand names, INN active ingredients, and categories, and pairs
    results with the top 6 nearest open/on-garde verified pharmacies.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        query = (request.query_params.get('q') or '').strip()

        meds_qs = Medication.objects.all()
        if query:
            meds_qs = meds_qs.filter(
                Q(brand_name__icontains=query)
                | Q(generic_name_inn__icontains=query)
                | Q(category__icontains=query)
            )

        medications = meds_qs[:30]

        try:
            lat = float(request.query_params['lat']) if request.query_params.get('lat') else None
            lng = float(request.query_params['lng']) if request.query_params.get('lng') else None
        except ValueError:
            lat, lng = None, None

        open_pharmacies_qs = Pharmacy.objects.filter(is_verified=True).filter(
            Q(is_open=True) | Q(is_on_garde=True)
        )
        nearby = attach_distances_and_filter(open_pharmacies_qs, lat=lat, lng=lng)[:6]

        return Response({
            'query': query,
            'medications': MedicationSerializer(medications, many=True).data,
            'nearby_pharmacies': PharmacySerializer(nearby, many=True).data,
        })
