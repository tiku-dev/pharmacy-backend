from django.urls import path
from . import views

urlpatterns = [
    path('', views.PharmacyListCreateView.as_view(), name='pharmacy-list-create'),
    path('garde/', views.GardeDirectoryView.as_view(), name='pharmacy-garde-directory'),
    path('mine/', views.MyPharmaciesView.as_view(), name='pharmacy-mine'),
    path('<uuid:pharmacy_id>/status/', views.UpdatePharmacyStatusView.as_view(), name='pharmacy-status'),
]
