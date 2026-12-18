"""
Automated tests for the Admin Dashboard API:
- Verifies RBAC (anonymous & non-admin users are blocked with 401/403)
- Verifies Admin overview, ONPC pharmacy verification, medication CRUD, and user management
"""

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from medications.models import Medication
from pharmacies.models import Pharmacy


class AdminPanelAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.patient = User.objects.create_user(
            phone_number='+237690000111',
            password='password123',
            full_name='Test Patient',
            role=User.Role.PATIENT,
        )
        self.admin = User.objects.create_superuser(
            phone_number='+237699999111',
            password='admin123',
            full_name='Admin ONPC',
        )
        self.pharmacist = User.objects.create_user(
            phone_number='+237677555001',
            password='password123',
            full_name='Dr. Claire Fotso',
            role=User.Role.PHARMACIST,
            language_pref=User.Language.FR,
        )
        self.pending_pharmacy = Pharmacy.objects.create(
            owner=self.pharmacist,
            name='Pharmacie Nouvelle',
            neighborhood='Melen',
            address_landmark='Face CHU',
            city='Yaoundé',
            latitude=3.8615,
            longitude=11.4968,
            onpc_license_number='ONPC-PENDING-001',
            is_verified=False,
            is_open=True,
            phone_number='+237677555001',
            whatsapp_number='+237677555001',
            email='nouvelle@pharma.cm',
        )

    def _auth_as(self, user):
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_non_admin_is_blocked(self):
        # Anonymous -> 401
        res_anon = self.client.get('/api/admin/overview/')
        self.assertEqual(res_anon.status_code, 401)

        # Patient -> 403
        self._auth_as(self.patient)
        res_patient = self.client.get('/api/admin/overview/')
        self.assertEqual(res_patient.status_code, 403)

    def test_admin_can_verify_pharmacy_manage_meds_and_users(self):
        self._auth_as(self.admin)

        # 1. Overview KPIs + pending queue (includes owner_detail & email)
        overview = self.client.get('/api/admin/overview/')
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.data['kpis']['pharmacies_pending'], 1)
        pending_item = overview.data['pending_pharmacies'][0]
        self.assertEqual(pending_item['email'], 'nouvelle@pharma.cm')
        self.assertEqual(pending_item['owner_detail']['full_name'], 'Dr. Claire Fotso')

        # 1b. Admin detail endpoint returns full submitted info
        detail_res = self.client.get(f'/api/admin/pharmacies/{self.pending_pharmacy.id}/')
        self.assertEqual(detail_res.status_code, 200)
        self.assertEqual(detail_res.data['owner_detail']['phone_number'], '+237677555001')
        self.assertIn('created_at', detail_res.data)
        self.assertEqual(detail_res.data['address_landmark'], 'Face CHU')

        # 2. Approve pending pharmacy ONPC license
        verify_res = self.client.patch(
            f'/api/admin/pharmacies/{self.pending_pharmacy.id}/',
            {'is_verified': True, 'is_on_garde': True},
            format='json',
        )
        self.assertEqual(verify_res.status_code, 200)
        self.assertTrue(verify_res.data['is_verified'])
        self.assertTrue(verify_res.data['is_on_garde'])

        # 3. Create & edit medication
        create_med = self.client.post(
            '/api/admin/medications/',
            {
                'brand_name': 'Efferalgan 500mg',
                'generic_name_inn': 'Paracetamol',
                'dosage_form': 'Tablet',
                'reference_price_xaf': 1200,
                'requires_prescription': False,
            },
            format='json',
        )
        self.assertEqual(create_med.status_code, 201)
        med_id = create_med.data['id']

        patch_med = self.client.patch(
            f'/api/admin/medications/{med_id}/',
            {'reference_price_xaf': 1400},
            format='json',
        )
        self.assertEqual(patch_med.status_code, 200)
        self.assertEqual(Medication.objects.get(id=med_id).reference_price_xaf, 1400)

        # 4. Update user role
        patch_user = self.client.patch(
            f'/api/admin/users/{self.patient.id}/',
            {'role': 'PHARMACIST', 'is_active': False},
            format='json',
        )
        self.assertEqual(patch_user.status_code, 200)
        self.assertEqual(patch_user.data['role'], 'PHARMACIST')
        self.assertFalse(patch_user.data['is_active'])
