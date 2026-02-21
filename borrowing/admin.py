from django.contrib import admin
from .models import BorrowingRequest

@admin.register(BorrowingRequest)
class BorrowingRequestAdmin(admin.ModelAdmin):
    list_display = ['requester', 'vehicle', 'date_needed', 'status', 'created_at']
    list_filter = ['status', 'date_needed']
    search_fields = ['requester__username', 'vehicle__plate_number', 'purpose']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Request Information', {
            'fields': ('requester', 'vehicle', 'purpose')
        }),
        ('Schedule', {
            'fields': ('date_needed', 'time_needed', 'expected_return_date', 'expected_return_time')
        }),
        ('Status', {
            'fields': ('status', 'approved_by', 'admin_notes', 'created_at')
        }),
    )