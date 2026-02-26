from django.db import models
from vehicles.models import Vehicle

class InventoryItem(models.Model):
    CATEGORY_CHOICES = [
        ('engine', 'Engine Parts'),
        ('body', 'Body Parts'),
        ('electrical', 'Electrical'),
        ('tires', 'Tires & Wheels'),
        ('fluids', 'Fluids & Lubricants'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    description = models.TextField(blank=True, null=True)
    quantity = models.IntegerField(default=0)
    minimum_quantity = models.IntegerField(default=5, help_text="Alert when stock falls below this")
    unit = models.CharField(max_length=50, default='piece')  # piece, liter, kg, etc.
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    supplier = models.CharField(max_length=200, blank=True, null=True)
    last_restocked = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.name} ({self.quantity} {self.unit})"
    
    @property
    def is_low_stock(self):
        """Check if stock is below minimum"""
        return self.quantity <= self.minimum_quantity
    
    @property
    def status(self):
        """Get stock status"""
        if self.quantity == 0:
            return 'Out of Stock'
        elif self.is_low_stock:
            return 'Low Stock'
        else:
            return 'In Stock'
    
    class Meta:
        ordering = ['name']


class InventoryUsage(models.Model):
    """Track when parts are used"""
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name='usage_records')
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    quantity_used = models.IntegerField()
    date_used = models.DateField()
    purpose = models.TextField()
    used_by = models.CharField(max_length=100)
    
    def __str__(self):
        return f"{self.item.name} - {self.quantity_used} {self.item.unit} ({self.date_used})"
    
    class Meta:
        ordering = ['-date_used']