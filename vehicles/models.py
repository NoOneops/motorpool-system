from django.db import models

class Vehicle(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('in_use', 'In Use'),
        ('maintenance', 'Under Maintenance'),
    ]
    
    plate_number = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=50)
    brand = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    year = models.IntegerField()
    capacity = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    mileage = models.IntegerField(default=0)
    last_maintenance = models.DateField(null=True, blank=True)
    image = models.ImageField(upload_to='vehicle_images/', null=True, blank=True)
    
    def __str__(self):
        return f"{self.plate_number} - {self.brand} {self.model}"