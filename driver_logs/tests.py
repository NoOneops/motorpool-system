from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase

from driver_logs.models import DriverLog
from vehicles.models import Vehicle


class DriverLogModelTests(TestCase):
    def setUp(self):
        self.driver = User.objects.create_user(username='driver', password='driverpass')
        self.vehicle = Vehicle.objects.create(
            plate_number='DRIVER123',
            vehicle_type='Van',
            brand='DriverBrand',
            model='DriverModel',
            year=2022,
            capacity=8,
            status='available',
            mileage=5000,
        )

    def test_trip_distance_zero_is_returned_for_same_mileage(self):
        log = DriverLog.objects.create(
            vehicle=self.vehicle,
            driver=self.driver,
            date_used=date.today(),
            time_out=time(8, 0),
            time_in=time(10, 0),
            purpose='Short trip',
            destination='Site',
            mileage_out=100,
            mileage_in=100,
        )

        self.assertEqual(log.trip_distance, 0)

    def test_trip_distance_is_none_when_mileage_in_is_missing(self):
        log = DriverLog.objects.create(
            vehicle=self.vehicle,
            driver=self.driver,
            date_used=date.today(),
            time_out=time(8, 0),
            purpose='Ongoing trip',
            destination='Site',
            mileage_out=100,
        )

        self.assertIsNone(log.trip_distance)
