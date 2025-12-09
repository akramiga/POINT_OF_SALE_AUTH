from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from staff.models import Staff

# Create your tests here.



User = get_user_model()

class StaffAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        # create admin user and staff profile
        self.admin_user = User.objects.create_user(username='admin', email='admin@example.com', password='adminpass')
        self.admin_staff = Staff.objects.create(user=self.admin_user, role='admin')

        self.manager_user = User.objects.create_user(username='mgr', email='mgr@example.com', password='mgrpass')
        self.manager_staff = Staff.objects.create(user=self.manager_user, role='manager')

        self.waiter_user = User.objects.create_user(username='wait', email='wait@example.com', password='waitpass')
        self.waiter_staff = Staff.objects.create(user=self.waiter_user, role='waiter')

    def test_waiter_cannot_create_staff(self):
        self.client.login(username='wait', password='waitpass')
        resp = self.client.post('/api/staff/create/', {'email':'x@example.com','role':'waiter','password':'pwd123'})
        self.assertIn(resp.status_code, (401,403))

    def test_manager_cannot_create_admin(self):
        self.client.login(username='mgr', password='mgrpass')
        resp = self.client.post('/api/staff/create/', {'email':'y@example.com','role':'admin','password':'pwd123'})
        # serializer should return 400 with role error
        self.assertEqual(resp.status_code, 400)

    def test_admin_can_create_manager(self):
        self.client.login(username='admin', password='adminpass')
        resp = self.client.post('/api/staff/create/', {'email':'newmgr@example.com','role':'manager','password':'pwd123'})
        self.assertEqual(resp.status_code, 201)
