from django.db import models
from django.contrib.auth.models import User
from vehicles.models import Vehicle

class DriverLog(models.Model):
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='driver_logs')
    driver = models.ForeignKey(User, on_delete=models.CASCADE)
    date_used = models.DateField()
    time_out = models.TimeField()
    time_in = models.TimeField(null=True, blank=True)
    purpose = models.TextField()
    destination = models.CharField(max_length=200)
    mileage_out = models.IntegerField()
    mileage_in = models.IntegerField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.vehicle.plate_number} - {self.driver.username} ({self.date_used})"
    
    @property
    def trip_distance(self):
        """Calculate trip distance"""
        if self.mileage_in is not None and self.mileage_out is not None:
            return self.mileage_in - self.mileage_out
        return None
    
    class Meta:
        ordering = ['-date_used', '-time_out']