from django.urls import path
from . import views

urlpatterns = [
    path('search/', views.search_medications, name='medication-search'),
]
