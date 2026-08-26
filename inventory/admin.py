from django.contrib import admin
from django.utils.html import format_html
from .models import InventoryItem, InventoryUsage

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'quantity', 'unit', 'status', 'is_low_stock']
    list_filter = ['category', 'last_restocked']
    search_fields = ['name', 'description', 'supplier']
    
    fieldsets = (
        ('Item Information', {
            'fields': ('name', 'category', 'description')
        }),
        ('Stock Details', {
            'fields': ('quantity', 'minimum_quantity', 'unit', 'unit_price')
        }),
        ('Supplier & Notes', {
            'fields': ('supplier', 'last_restocked', 'notes')
        }),
    )
    
    def status(self, obj):
        """Display stock status as a consistent admin badge."""
        css_class = {
            'Out of Stock': 'rejected',
            'Low Stock': 'pending',
            'In Stock': 'approved',
        }[obj.status]
        return format_html(
            '<span class="admin-pill admin-pill-{}">{}</span>',
            css_class,
            obj.status,
        )

@admin.register(InventoryUsage)
class InventoryUsageAdmin(admin.ModelAdmin):
    list_display = ['item', 'vehicle', 'quantity_used', 'date_used', 'used_by']
    list_filter = ['date_used', 'vehicle', 'item']
    search_fields = ['item__name', 'vehicle__plate_number', 'purpose', 'used_by']
    date_hierarchy = 'date_used'
    
    fieldsets = (
        ('Usage Information', {
            'fields': ('item', 'vehicle', 'quantity_used', 'date_used')
        }),
        ('Details', {
            'fields': ('purpose', 'used_by')
        }),
    )
