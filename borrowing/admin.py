from django.contrib import admin
from django.utils.html import format_html

from .models import BorrowingRequest

@admin.register(BorrowingRequest)
class BorrowingRequestAdmin(admin.ModelAdmin):
    list_display = ['requester', 'vehicle', 'date_needed', 'time_needed', 'status_badge', 'created_at']
    list_filter = ['status', 'date_needed']
    search_fields = ['requester__username', 'vehicle__plate_number', 'purpose']
    readonly_fields = ['created_at']
    list_select_related = ['requester', 'vehicle', 'approved_by']
    date_hierarchy = 'date_needed'
    list_per_page = 25
    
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

    @admin.display(description='Status', ordering='status')
    def status_badge(self, obj):
        return format_html(
            '<span class="admin-pill admin-pill-{}">{}</span>',
            obj.status,
            obj.get_status_display(),
        )
