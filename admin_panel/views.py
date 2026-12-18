"""
Class-Based Views (DRF APIView) powering the PharmaCM Admin Dashboard.

Every endpoint here is protected by `IsAdminRole` (SimpleJWT Bearer token
belonging to a user with role='ADMIN' or is_staff=True).
"""

from datetime import timedelta
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import UserSerializer
from medications.models import Medication
from medications.serializers import MedicationSerializer
from pharmacies.models import Pharmacy
from requests_engine.models import Reservation, StockRequest
from requests_engine.serializers import ReservationSerializer, StockRequestSerializer
from whatsapp.models import WhatsAppMessageLog
from whatsapp.services import is_whatsapp_live_configured
from .permissions import IsAdminRole
from .serializers import AdminPharmacySerializer


class AdminOverviewView(APIView):
    """GET /api/admin/overview/ -> KPI counts + pending ONPC pharmacy approvals."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        pending_pharmacies = (
            Pharmacy.objects.filter(is_verified=False)
            .select_related('owner')
            .order_by('-created_at')
        )

        return Response({
            'kpis': {
                'users_total': User.objects.count(),
                'patients_count': User.objects.filter(role=User.Role.PATIENT).count(),
                'pharmacists_count': User.objects.filter(role=User.Role.PHARMACIST).count(),
                'admins_count': User.objects.filter(role=User.Role.ADMIN).count(),
                'pharmacies_total': Pharmacy.objects.count(),
                'pharmacies_verified': Pharmacy.objects.filter(is_verified=True).count(),
                'pharmacies_pending': pending_pharmacies.count(),
                'pharmacies_on_garde': Pharmacy.objects.filter(is_on_garde=True).count(),
                'medications_total': Medication.objects.count(),
                'requests_total': StockRequest.objects.count(),
                'requests_open': StockRequest.objects.filter(status=StockRequest.Status.OPEN).count(),
                'reservations_held': Reservation.objects.filter(status=Reservation.Status.HELD).count(),
                'whatsapp_logs_total': WhatsAppMessageLog.objects.count(),
            },
            'whatsapp_mode': 'LIVE' if is_whatsapp_live_configured() else 'SANDBOX',
            'pending_pharmacies': AdminPharmacySerializer(pending_pharmacies, many=True).data,
        })


class AdminPharmacyListCreateView(APIView):
    """GET/POST /api/admin/pharmacies/ -> Search all pharmacies or create a new one."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        q = (request.query_params.get('q') or '').strip()
        qs = Pharmacy.objects.select_related('owner').all().order_by('is_verified', '-is_on_garde', 'name')
        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(neighborhood__icontains=q)
                | Q(city__icontains=q)
                | Q(onpc_license_number__icontains=q)
                | Q(email__icontains=q)
            )
        return Response(AdminPharmacySerializer(qs, many=True).data)

    def post(self, request):
        serializer = AdminPharmacySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        is_verified = bool(request.data.get('is_verified', True))
        pharmacy = serializer.save(is_verified=is_verified)
        return Response(AdminPharmacySerializer(pharmacy).data, status=status.HTTP_201_CREATED)


class AdminPharmacyDetailView(APIView):
    """GET/PATCH/DELETE /api/admin/pharmacies/<id>/ -> Inspect, verify ONPC, toggle Garde/Open, edit, or delete."""

    permission_classes = [IsAdminRole]

    def get(self, request, pharmacy_id):
        pharmacy = get_object_or_404(Pharmacy.objects.select_related('owner'), id=pharmacy_id)
        return Response(AdminPharmacySerializer(pharmacy).data)

    def patch(self, request, pharmacy_id):
        pharmacy = get_object_or_404(Pharmacy.objects.select_related('owner'), id=pharmacy_id)

        editable_fields = [
            'name',
            'address_landmark',
            'neighborhood',
            'city',
            'latitude',
            'longitude',
            'onpc_license_number',
            'opening_hours',
            'phone_number',
            'whatsapp_number',
            'email',
        ]
        for field in editable_fields:
            if field in request.data:
                setattr(pharmacy, field, request.data[field])

        if 'is_verified' in request.data:
            pharmacy.is_verified = bool(request.data['is_verified'])

        if 'is_open' in request.data:
            pharmacy.is_open = bool(request.data['is_open'])

        if 'is_on_garde' in request.data:
            pharmacy.is_on_garde = bool(request.data['is_on_garde'])
            if pharmacy.is_on_garde:
                pharmacy.garde_valid_until = timezone.now() + timedelta(hours=24)
                pharmacy.is_open = True
            else:
                pharmacy.garde_valid_until = None

        pharmacy.save()
        return Response(AdminPharmacySerializer(pharmacy).data)

    def delete(self, request, pharmacy_id):
        pharmacy = get_object_or_404(Pharmacy, id=pharmacy_id)
        pharmacy.delete()
        return Response({'deleted': True})


class AdminMedicationListCreateView(APIView):
    """GET/POST /api/admin/medications/ -> Search master catalog or add a new drug."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        q = (request.query_params.get('q') or '').strip()
        qs = Medication.objects.all()
        if q:
            qs = qs.filter(
                Q(brand_name__icontains=q)
                | Q(generic_name_inn__icontains=q)
                | Q(category__icontains=q)
            )
        return Response(MedicationSerializer(qs, many=True).data)

    def post(self, request):
        serializer = MedicationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        med = serializer.save()
        return Response(MedicationSerializer(med).data, status=status.HTTP_201_CREATED)


class AdminMedicationDetailView(APIView):
    """PATCH/DELETE /api/admin/medications/<id>/ -> Edit reference price/INN/Rx or delete."""

    permission_classes = [IsAdminRole]

    def patch(self, request, medication_id):
        med = get_object_or_404(Medication, id=medication_id)
        serializer = MedicationSerializer(med, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, medication_id):
        med = get_object_or_404(Medication, id=medication_id)
        med.delete()
        return Response({'deleted': True})


class AdminUserListView(APIView):
    """GET /api/admin/users/ -> List & search all platform users."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        q = (request.query_params.get('q') or '').strip()
        qs = User.objects.all().order_by('-created_at')
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(phone_number__icontains=q))

        data = [
            {
                **UserSerializer(u).data,
                'is_active': u.is_active,
                'is_staff': u.is_staff,
            }
            for u in qs
        ]
        return Response(data)


class AdminUserDetailView(APIView):
    """PATCH/DELETE /api/admin/users/<id>/ -> Change role, suspend/activate, or delete."""

    permission_classes = [IsAdminRole]

    def patch(self, request, user_id):
        target = get_object_or_404(User, id=user_id)

        if target.id == request.user.id and request.data.get('is_active') is False:
            return Response(
                {'detail': 'You cannot suspend your own admin account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if 'role' in request.data and request.data['role'] in User.Role.values:
            target.role = request.data['role']
            target.is_staff = target.role == User.Role.ADMIN

        if 'is_active' in request.data:
            target.is_active = bool(request.data['is_active'])

        if 'full_name' in request.data:
            target.full_name = str(request.data['full_name']).strip()

        target.save()
        return Response({
            **UserSerializer(target).data,
            'is_active': target.is_active,
            'is_staff': target.is_staff,
        })

    def delete(self, request, user_id):
        target = get_object_or_404(User, id=user_id)
        if target.id == request.user.id:
            return Response(
                {'detail': 'You cannot delete your own admin account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target.delete()
        return Response({'deleted': True})


class AdminActivityView(APIView):
    """GET /api/admin/activity/ -> Recent stock broadcasts and 2-hour reservations."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        requests_qs = StockRequest.objects.all().prefetch_related(
            'pinged_pharmacies', 'responses', 'reservations'
        )[:30]
        reservations_qs = Reservation.objects.all().select_related('request', 'pharmacy')[:30]

        return Response({
            'requests': StockRequestSerializer(requests_qs, many=True, context={'request': request}).data,
            'reservations': ReservationSerializer(reservations_qs, many=True).data,
        })


class AdminStockRequestDetailView(APIView):
    """PATCH/DELETE /api/admin/requests/<id>/ -> Override request status or delete."""

    permission_classes = [IsAdminRole]

    def patch(self, request, request_id):
        stock_req = get_object_or_404(StockRequest, id=request_id)
        new_status = request.data.get('status')
        if new_status in StockRequest.Status.values:
            stock_req.status = new_status
            stock_req.save(update_fields=['status'])
        return Response(StockRequestSerializer(stock_req, context={'request': request}).data)

    def delete(self, request, request_id):
        stock_req = get_object_or_404(StockRequest, id=request_id)
        stock_req.delete()
        return Response({'deleted': True})


class AdminReservationDetailView(APIView):
    """PATCH /api/admin/reservations/<id>/ -> Mark 2-hour hold as PICKED_UP, HELD, or EXPIRED."""

    permission_classes = [IsAdminRole]

    def patch(self, request, reservation_id):
        reservation = get_object_or_404(Reservation, id=reservation_id)
        new_status = request.data.get('status')
        if new_status in Reservation.Status.values:
            reservation.status = new_status
            reservation.save(update_fields=['status'])
        return Response(ReservationSerializer(reservation).data)


class AdminWhatsAppLogsView(APIView):
    """GET /api/admin/whatsapp-logs/ -> Global WhatsApp message audit log."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        direction = (request.query_params.get('direction') or '').upper()
        qs = WhatsAppMessageLog.objects.select_related('pharmacy', 'stock_request')
        if direction in ('OUTBOUND', 'INBOUND'):
            qs = qs.filter(direction=direction)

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
            for log in qs[:60]
        ]
        return Response({
            'mode': 'LIVE' if is_whatsapp_live_configured() else 'SANDBOX',
            'logs': logs,
        })
