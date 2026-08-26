from django.contrib import admin
from django.utils.html import format_html

from .models import Vehicle

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ['plate_number', 'brand', 'model', 'vehicle_type', 'status_badge', 'mileage']
    list_filter = ['status', 'vehicle_type']
    search_fields = ['plate_number', 'brand', 'model']
    list_per_page = 25

    @admin.display(description='Status', ordering='status')
    def status_badge(self, obj):
        return format_html(
            '<span class="admin-pill admin-pill-{}">{}</span>',
            obj.status,
            obj.get_status_display(),
        )
