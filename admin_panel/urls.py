from django.urls import path
from . import views

urlpatterns = [
    path('overview/', views.AdminOverviewView.as_view(), name='admin-overview'),
    path('pharmacies/', views.AdminPharmacyListCreateView.as_view(), name='admin-pharmacies'),
    path('pharmacies/<uuid:pharmacy_id>/', views.AdminPharmacyDetailView.as_view(), name='admin-pharmacy-detail'),
    path('medications/', views.AdminMedicationListCreateView.as_view(), name='admin-medications'),
    path('medications/<uuid:medication_id>/', views.AdminMedicationDetailView.as_view(), name='admin-medication-detail'),
    path('users/', views.AdminUserListView.as_view(), name='admin-users'),
    path('users/<uuid:user_id>/', views.AdminUserDetailView.as_view(), name='admin-user-detail'),
    path('activity/', views.AdminActivityView.as_view(), name='admin-activity'),
    path('requests/<uuid:request_id>/', views.AdminStockRequestDetailView.as_view(), name='admin-request-detail'),
    path('reservations/<uuid:reservation_id>/', views.AdminReservationDetailView.as_view(), name='admin-reservation-detail'),
    path('whatsapp-logs/', views.AdminWhatsAppLogsView.as_view(), name='admin-whatsapp-logs'),
]
