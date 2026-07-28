from datetime import datetime, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from borrowing.models import BorrowingRequest
from vehicles.models import Vehicle


class BookingRequestTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.vehicle = Vehicle.objects.create(
            plate_number='TEST123',
            vehicle_type='Sedan',
            brand='TestBrand',
            model='TestModel',
            year=2020,
            capacity=4,
            status='available',
            mileage=12000,
        )

    def test_request_vehicle_requires_login(self):
        url = reverse('request_vehicle', args=[self.vehicle.id])
        response = self.client.get(url, secure=True)

        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_login_page_is_available(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign in')

    def test_staff_can_approve_pending_request(self):
        staff_user = User.objects.create_user(username='staff', password='staffpass', is_staff=True)
        BorrowingRequest.objects.create(
            requester=self.user,
            vehicle=self.vehicle,
            purpose='Staff approval test',
            date_needed=timezone.localdate() + timedelta(days=2),
            time_needed=datetime.strptime('09:00', '%H:%M').time(),
            expected_return_date=timezone.localdate() + timedelta(days=2),
            expected_return_time=datetime.strptime('15:00', '%H:%M').time(),
            status='pending',
        )

        self.client.force_login(staff_user)
        response = self.client.post(reverse('update_request_status', args=[1, 'approve']), follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'approved')
        self.assertEqual(BorrowingRequest.objects.get(id=1).status, 'approved')

    def test_unavailable_vehicle_cannot_be_requested(self):
        self.vehicle.status = 'maintenance'
        self.vehicle.save()
        self.client.force_login(self.user)

        url = reverse('request_vehicle', args=[self.vehicle.id])
        response = self.client.post(url, follow=True, secure=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.redirect_chain[-1][0], 'https://testserver' + reverse('vehicle_detail', args=[self.vehicle.id]))
        self.assertEqual(BorrowingRequest.objects.count(), 0)

    def test_past_start_datetime_is_rejected(self):
        self.client.force_login(self.user)
        now = timezone.localtime(timezone.now())
        request_start = now - timedelta(hours=1)
        request_end = now

        url = reverse('request_vehicle', args=[self.vehicle.id])
        response = self.client.post(
            url,
            data={
                'purpose': 'Business trip',
                'date_needed': request_start.date().isoformat(),
                'time_needed': request_start.time().strftime('%H:%M'),
                'expected_return_date': request_end.date().isoformat(),
                'expected_return_time': request_end.time().strftime('%H:%M'),
            },
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BorrowingRequest.objects.count(), 0)
        self.assertContains(response, 'The requested start date and time must be in the future.')

    def test_overlapping_approved_booking_blocks_new_request(self):
        self.client.force_login(self.user)
        requester = self.user
        approved_start = timezone.localdate() + timedelta(days=1)
        approved_end = approved_start

        BorrowingRequest.objects.create(
            requester=requester,
            vehicle=self.vehicle,
            purpose='Existing booking',
            date_needed=approved_start,
            time_needed=datetime.strptime('09:00', '%H:%M').time(),
            expected_return_date=approved_end,
            expected_return_time=datetime.strptime('14:00', '%H:%M').time(),
            status='approved',
        )

        url = reverse('request_vehicle', args=[self.vehicle.id])
        response = self.client.post(
            url,
            data={
                'purpose': 'Overlapping booking',
                'date_needed': approved_start.isoformat(),
                'time_needed': '13:00',
                'expected_return_date': approved_end.isoformat(),
                'expected_return_time': '15:00',
            },
            secure=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(BorrowingRequest.objects.count(), 1)
        self.assertContains(response, 'This vehicle is already booked from')
