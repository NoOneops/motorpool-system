from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path('', views.homepage, name='homepage'),
    path('login/', views.CustomLoginView.as_view(template_name='core/login.html', redirect_authenticated_user=True), name='login'),
    path('register/', views.register, name='register'),
    path('logout/', auth_views.LogoutView.as_view(next_page='homepage'), name='logout'),
    path('my-requests/', views.my_requests, name='my_requests'),
    path('my-requests/<int:request_id>/edit/', views.edit_request, name='edit_request'),
    path('my-requests/<int:request_id>/delete/', views.delete_request, name='delete_request'),
    path('vehicle/<int:vehicle_id>/', views.vehicle_detail, name='vehicle_detail'),
    path('request/<int:vehicle_id>/', views.request_vehicle, name='request_vehicle'),
    path('reports/', views.admin_reports, name='admin_reports'),
    path('staff-requests/', views.staff_requests, name='staff_requests'),
    path('staff-requests/<int:request_id>/<str:action>/', views.update_request_status, name='update_request_status'),
]
