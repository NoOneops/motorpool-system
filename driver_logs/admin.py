from django.contrib import admin
from .models import DriverLog

@admin.register(DriverLog)
class DriverLogAdmin(admin.ModelAdmin):
    list_display = ['vehicle', 'driver', 'date_used', 'time_out', 'time_in', 'destination', 'trip_distance']
    list_filter = ['date_used', 'vehicle', 'driver']
    search_fields = ['vehicle__plate_number', 'driver__username', 'destination', 'purpose']
    date_hierarchy = 'date_used'
    
    fieldsets = (
        ('Trip Information', {
            'fields': ('vehicle', 'driver', 'date_used', 'purpose', 'destination')
        }),
        ('Time & Mileage', {
            'fields': ('time_out', 'time_in', 'mileage_out', 'mileage_in')
        }),
        ('Additional Notes', {
            'fields': ('notes',)
        }),
    )