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

    def create_borrowing_request(self, *, requester=None, status='pending'):
        request_date = timezone.localdate() + timedelta(days=3)
        return BorrowingRequest.objects.create(
            requester=requester or self.user,
            vehicle=self.vehicle,
            purpose='Original trip purpose',
            date_needed=request_date,
            time_needed=datetime.strptime('09:00', '%H:%M').time(),
            expected_return_date=request_date,
            expected_return_time=datetime.strptime('15:00', '%H:%M').time(),
            status=status,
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

    def test_requester_can_edit_own_pending_request(self):
        borrowing_request = self.create_borrowing_request()
        self.client.force_login(self.user)
        new_date = timezone.localdate() + timedelta(days=5)

        response = self.client.post(
            reverse('edit_request', args=[borrowing_request.id]),
            data={
                'purpose': 'Updated official trip',
                'date_needed': new_date.isoformat(),
                'time_needed': '10:00',
                'expected_return_date': new_date.isoformat(),
                'expected_return_time': '16:30',
            },
            follow=True,
        )

        borrowing_request.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'updated successfully')
        self.assertEqual(borrowing_request.purpose, 'Updated official trip')
        self.assertEqual(borrowing_request.date_needed, new_date)
        self.assertEqual(borrowing_request.time_needed.strftime('%H:%M'), '10:00')
        self.assertEqual(borrowing_request.status, 'pending')

    def test_requester_can_delete_own_pending_request(self):
        borrowing_request = self.create_borrowing_request()
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('delete_request', args=[borrowing_request.id]),
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'deleted')
        self.assertFalse(BorrowingRequest.objects.filter(id=borrowing_request.id).exists())

    def test_approved_request_cannot_be_edited_or_deleted(self):
        borrowing_request = self.create_borrowing_request(status='approved')
        self.client.force_login(self.user)

        edit_response = self.client.get(
            reverse('edit_request', args=[borrowing_request.id]),
            follow=True,
        )
        delete_response = self.client.post(
            reverse('delete_request', args=[borrowing_request.id]),
            follow=True,
        )

        borrowing_request.refresh_from_db()
        self.assertContains(edit_response, 'Only pending requests can be edited.')
        self.assertContains(delete_response, 'Only pending requests can be deleted.')
        self.assertEqual(borrowing_request.status, 'approved')

    def test_user_cannot_edit_or_delete_another_users_request(self):
        other_user = User.objects.create_user(username='otheruser', password='otherpass')
        borrowing_request = self.create_borrowing_request(requester=other_user)
        self.client.force_login(self.user)

        edit_response = self.client.get(reverse('edit_request', args=[borrowing_request.id]))
        delete_response = self.client.post(reverse('delete_request', args=[borrowing_request.id]))

        self.assertEqual(edit_response.status_code, 404)
        self.assertEqual(delete_response.status_code, 404)
        self.assertTrue(BorrowingRequest.objects.filter(id=borrowing_request.id).exists())

    def test_my_requests_shows_actions_only_for_pending_requests(self):
        pending_request = self.create_borrowing_request()
        approved_request = self.create_borrowing_request(status='approved')
        self.client.force_login(self.user)

        response = self.client.get(reverse('my_requests'))

        self.assertContains(response, reverse('edit_request', args=[pending_request.id]))
        self.assertContains(response, reverse('delete_request', args=[pending_request.id]))
        self.assertNotContains(response, reverse('edit_request', args=[approved_request.id]))
        self.assertNotContains(response, reverse('delete_request', args=[approved_request.id]))
        self.assertContains(response, 'Locked after review')
