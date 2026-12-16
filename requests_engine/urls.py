from django.urls import path
from . import views

urlpatterns = [
    path('requests/', views.request_list_create, name='stock-request-list-create'),
    path('requests/pharmacy-inbox/', views.pharmacy_inbox, name='pharmacy-inbox'),
    path('requests/<uuid:request_id>/', views.request_detail, name='stock-request-detail'),
    path('requests/<uuid:request_id>/respond/', views.respond_to_request, name='stock-request-respond'),
    path('reservations/', views.create_reservation, name='reservation-create'),
]
