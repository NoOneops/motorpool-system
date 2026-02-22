from django.contrib import admin
from .models import MaintenanceRecord

@admin.register(MaintenanceRecord)
class MaintenanceRecordAdmin(admin.ModelAdmin):
    list_display = ['vehicle', 'maintenance_type', 'date_performed', 'cost', 'mileage_at_service']
    list_filter = ['maintenance_type', 'date_performed', 'vehicle']
    search_fields = ['vehicle__plate_number', 'description', 'performed_by']
    date_hierarchy = 'date_performed'
    
    fieldsets = (
        ('Vehicle & Service Info', {
            'fields': ('vehicle', 'maintenance_type', 'description', 'performed_by')
        }),
        ('Service Details', {
            'fields': ('date_performed', 'mileage_at_service', 'cost')
        }),
        ('Next Service Schedule', {
            'fields': ('next_service_mileage', 'next_service_date', 'notes')
        }),
    )