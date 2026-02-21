from django.urls import path
from . import views

urlpatterns = [
    path('', views.homepage, name='homepage'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('request/<int:vehicle_id>/', views.request_vehicle, name='request_vehicle'),
]