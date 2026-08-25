from django.contrib.auth.models import User, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase
from django.urls import reverse

from vehicles.models import Vehicle
from inventory.models import InventoryItem


PERMISSION_DENIED_MESSAGE = 'You do not have permission to access the Admin Panel.'


class AdminAuthTests(TestCase):
    def setUp(self):
        # create an available vehicle
        self.vehicle = Vehicle.objects.create(
            plate_number='ADM123',
            vehicle_type='Sedan',
            brand='Make',
            model='Model',
            year=2021,
            capacity=4,
            status='available',
            mileage=1000,
        )

    def test_anonymous_can_view_homepage(self):
        response = self.client.get(reverse('homepage'))
        self.assertEqual(response.status_code, 200)
        # homepage lists available vehicles
        self.assertContains(response, 'Available Vehicles')
        self.assertContains(response, self.vehicle.plate_number)

    def test_anonymous_request_vehicle_redirects_to_login(self):
        url = reverse('request_vehicle', args=[self.vehicle.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_admin_root_redirects_to_site_login(self):
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])
        self.assertIn('next=%2Fadmin%2F', response['Location'] or '')

    def test_admin_login_path_redirects_to_site_login_with_admin_next(self):
        response = self.client.get('/admin/login/')
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])
        # ensure next refers to /admin/ (URL-encoded)
        self.assertIn('next=%2Fadmin%2F', response['Location'] or '')

    def test_staff_login_at_site_login_redirects_to_admin(self):
        staff = User.objects.create_user(username='staff', password='staffpass', is_staff=True)
        response = self.client.post(reverse('login'), {'username': 'staff', 'password': 'staffpass'})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].endswith('/admin/'))

    def test_normal_user_does_not_see_admin_panel_link_on_pages(self):
        user = User.objects.create_user(username='normal', password='userpass')
        self.client.force_login(user)
        # homepage
        response = self.client.get(reverse('homepage'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Admin Panel')
        # my_requests
        response = self.client.get(reverse('my_requests'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Admin Panel')
        # vehicle detail
        response = self.client.get(reverse('vehicle_detail', args=[self.vehicle.id]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Admin Panel')
        # request form (requires login) - ensure link absence
        response = self.client.get(reverse('request_vehicle', args=[self.vehicle.id]), follow=True)
        # final page should be the request form page or redirect; ensure admin not present in rendered pages
        self.assertNotContains(response, 'Admin Panel')

    def test_normal_user_cannot_access_admin_and_sees_message(self):
        user = User.objects.create_user(username='normal2', password='userpass')
        self.client.force_login(user)
        response = self.client.get('/admin/', follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, PERMISSION_DENIED_MESSAGE)
        self.assertEqual(response.request['PATH_INFO'], reverse('homepage'))

    def test_staff_user_sees_admin_panel_link_on_pages(self):
        staff = User.objects.create_user(username='staff2', password='staffpass', is_staff=True)
        self.client.force_login(staff)
        # homepage
        response = self.client.get(reverse('homepage'))
        self.assertContains(response, 'Admin Panel')
        # my_requests
        response = self.client.get(reverse('my_requests'))
        self.assertContains(response, 'Admin Panel')
        # vehicle detail
        response = self.client.get(reverse('vehicle_detail', args=[self.vehicle.id]))
        self.assertContains(response, 'Admin Panel')

    def test_limited_staff_view_permissions_and_denied_actions(self):
        # Create a staff user with permission to view InventoryItem only
        staff = User.objects.create_user(username='limited', password='pass', is_staff=True)
        # Retrieve permission via content type (app label + model)
        ct = ContentType.objects.get(app_label='inventory', model='inventoryitem')
        perm_view = Permission.objects.get(content_type=ct, codename='view_inventoryitem')
        staff.user_permissions.add(perm_view)
        staff.save()

        # create an inventory item so the admin has at least one model to show
        InventoryItem.objects.create(name='Oil', category='fluids', quantity=10)

        self.client.force_login(staff)
        # Admin index should be accessible and show inventory app but not vehicles
        response = self.client.get(reverse('admin:index'))
        self.assertEqual(response.status_code, 200)
        # inventory change list should be linked from admin index
        change_list_url = reverse('admin:inventory_inventoryitem_changelist')
        self.assertContains(response, change_list_url)
        # vehicle change list should NOT be visible to this limited staff
        vehicle_change_list_url = reverse('admin:vehicles_vehicle_changelist')
        self.assertNotContains(response, vehicle_change_list_url)

        # Access the inventory changelist
        resp_changelist = self.client.get(change_list_url)
        self.assertEqual(resp_changelist.status_code, 200)
        self.assertContains(resp_changelist, 'Oil')

        # View the detail/change page in read-only mode
        item = InventoryItem.objects.get(name='Oil')
        change_url = reverse('admin:inventory_inventoryitem_change', args=[item.pk])
        resp_change = self.client.get(change_url)
        self.assertEqual(resp_change.status_code, 200)
        # Ensure no save/delete buttons are present for view-only user
        self.assertNotContains(resp_change, 'name="_save"')
        self.assertNotContains(resp_change, 'name="_continue"')
        self.assertNotContains(resp_change, 'name="_addanother"')
        self.assertNotContains(resp_change, 'deletelink')

        # Ensure POST to change does not modify the object
        old_name = item.name
        post_change = self.client.post(change_url, {'name': 'HACKED', 'category': item.category, 'quantity': item.quantity}, follow=True)
        item.refresh_from_db()
        self.assertEqual(item.name, old_name)

        # Attempt to access add page (GET and POST) - should not allow adding
        add_url = reverse('admin:inventory_inventoryitem_add')
        get_add = self.client.get(add_url)
        self.assertNotEqual(get_add.status_code, 200)
        post_add = self.client.post(add_url, {'name': 'NewItem', 'category': 'other', 'quantity': 1})
        self.assertEqual(InventoryItem.objects.filter(name='NewItem').count(), 0)

        # Attempt delete via GET/POST - should not delete
        delete_url = reverse('admin:inventory_inventoryitem_delete', args=[item.pk])
        get_delete = self.client.get(delete_url)
        self.assertNotEqual(get_delete.status_code, 200)
        post_delete = self.client.post(delete_url, {'post': 'yes'})
        # object should still exist
        self.assertTrue(InventoryItem.objects.filter(pk=item.pk).exists())

        # Ensure vehicle admin URLs are not accessible
        vehicle_add_url = reverse('admin:vehicles_vehicle_add')
        vehicle_change_url = reverse('admin:vehicles_vehicle_change', args=[self.vehicle.pk])
        vehicle_delete_url = reverse('admin:vehicles_vehicle_delete', args=[self.vehicle.pk])
        for url in (vehicle_change_list_url, vehicle_add_url, vehicle_change_url, vehicle_delete_url):
            r = self.client.get(url)
            # should not be allowed
            self.assertNotEqual(r.status_code, 200)

    def test_superuser_sees_all_models(self):
        superuser = User.objects.create_superuser(username='root', password='rootpass', email='root@example.com')
        self.client.force_login(superuser)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)
        # superuser should see vehicles change list link
        self.assertContains(response, '/admin/vehicles/vehicle/')