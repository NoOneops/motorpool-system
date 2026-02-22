from django.db import models
from vehicles.models import Vehicle

class MaintenanceRecord(models.Model):
    MAINTENANCE_TYPES = [
        ('oil_change', 'Oil Change'),
        ('tire_rotation', 'Tire Rotation'),
        ('brake_service', 'Brake Service'),
        ('engine_repair', 'Engine Repair'),
        ('body_repair', 'Body Repair'),
        ('general_checkup', 'General Checkup'),
        ('other', 'Other'),
    ]
    
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='maintenance_records')
    maintenance_type = models.CharField(max_length=50, choices=MAINTENANCE_TYPES)
    description = models.TextField()
    date_performed = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    mileage_at_service = models.IntegerField()
    performed_by = models.CharField(max_length=100)
    next_service_mileage = models.IntegerField(null=True, blank=True)
    next_service_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.vehicle.plate_number} - {self.get_maintenance_type_display()} ({self.date_performed})"
    
    class Meta:
        ordering = ['-date_performed']