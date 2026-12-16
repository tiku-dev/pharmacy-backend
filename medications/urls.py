from django.urls import path
from . import views

urlpatterns = [
    path('search/', views.MedicationSearchView.as_view(), name='medication-search'),
]
