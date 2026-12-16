from django.urls import path
from . import views

urlpatterns = [
    path('', views.pharmacy_list_create, name='pharmacy-list-create'),
    path('garde/', views.garde_directory, name='pharmacy-garde-directory'),
    path('mine/', views.my_pharmacies, name='pharmacy-mine'),
    path('<uuid:pharmacy_id>/status/', views.update_pharmacy_status, name='pharmacy-status'),
]
