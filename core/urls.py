from django.urls import path
from . import views

urlpatterns = [
    path('', views.homepage, name='homepage'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('vehicle/<int:vehicle_id>/', views.vehicle_detail, name='vehicle_detail'),
    path('request/<int:vehicle_id>/', views.request_vehicle, name='request_vehicle'),
    path('reports/', views.admin_reports, name='admin_reports'),
]