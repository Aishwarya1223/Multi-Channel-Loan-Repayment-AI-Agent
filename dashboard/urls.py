# dashboard/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='dashboard_home'),
    path('api/conversations/volume/', views.api_conversation_volume, name='api_conversation_volume'),
    path('api/overdue/summary/', views.api_overdue_summary, name='api_overdue_summary'),
]
