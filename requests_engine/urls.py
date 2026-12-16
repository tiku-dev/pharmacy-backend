from django.urls import path
from . import views

urlpatterns = [
    path('requests/', views.StockRequestListCreateView.as_view(), name='stock-request-list-create'),
    path('requests/pharmacy-inbox/', views.PharmacyInboxView.as_view(), name='pharmacy-inbox'),
    path('requests/<uuid:request_id>/', views.StockRequestDetailView.as_view(), name='stock-request-detail'),
    path('requests/<uuid:request_id>/respond/', views.RespondToRequestView.as_view(), name='stock-request-respond'),
    path('reservations/', views.CreateReservationView.as_view(), name='reservation-create'),
]
