from django.db import models
from django.contrib.auth.models import User
from vehicles.models import Vehicle

class BorrowingRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed'),
    ]
    
    requester = models.ForeignKey(User, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    purpose = models.TextField()
    date_needed = models.DateField()
    time_needed = models.TimeField()
    expected_return_date = models.DateField()
    expected_return_time = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_requests')
    admin_notes = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.requester.username} - {self.vehicle.plate_number} - {self.date_needed}"
    
    class Meta:
        ordering = ['-created_at']