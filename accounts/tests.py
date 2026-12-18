"""
Automated tests for SimpleJWT authentication:
- Patient registration + JWT login + /me/ + token refresh
- Atomic Pharmacy registration (Pharmacist user + Pharmacy record + JWT)
"""

from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from pharmacies.models import Pharmacy


class AuthSimpleJWTTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_patient_register_login_me_and_refresh(self):
        # 1. Register patient
        reg = self.client.post(
            '/api/auth/register/',
            {
                'phone_number': '+237691112233',
                'full_name': 'Marie Claire',
                'password': 'secret123',
                'role': 'PATIENT',
                'language_pref': 'FR',
            },
            format='json',
        )
        self.assertEqual(reg.status_code, 201)
        self.assertIn('access', reg.data)
        self.assertIn('refresh', reg.data)
        self.assertEqual(reg.data['user']['role'], 'PATIENT')

        # 2. Access protected /api/auth/me/ with Bearer JWT
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['access']}")
        me = self.client.get('/api/auth/me/')
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data['phone_number'], '+237691112233')

        # 3. Refresh token via SimpleJWT TokenRefreshView
        ref = self.client.post(
            '/api/auth/token/refresh/',
            {'refresh': reg.data['refresh']},
            format='json',
        )
        self.assertEqual(ref.status_code, 200)
        self.assertIn('access', ref.data)

        # 4. Login with phone + password
        self.client.credentials()
        login = self.client.post(
            '/api/auth/login/',
            {'phone_number': '+237691112233', 'password': 'secret123'},
            format='json',
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn('access', login.data)

    def test_pharmacy_registration_creates_pharmacist_and_pharmacy(self):
        res = self.client.post(
            '/api/auth/register-pharmacy/',
            {
                'full_name': 'Dr. Samuel Eto',
                'phone_number': '+237677998877',
                'password': 'pharma123',
                'pharmacy_name': 'Pharmacie de l’Espoir',
                'onpc_license_number': 'ONPC-CE-2026-9999',
                'city': 'Yaoundé',
                'neighborhood': 'Omnisports',
                'address_landmark': 'Face Stade Ahmadou Ahidjo',
                'latitude': 3.8841,
                'longitude': 11.5401,
                'whatsapp_number': '+237677998877',
                'email': 'contact@pharmacie-espoir.cm',
            },
            format='json',
        )
        self.assertEqual(res.status_code, 201)
        self.assertIn('access', res.data)
        self.assertEqual(res.data['user']['role'], 'PHARMACIST')
        self.assertEqual(res.data['pharmacy']['name'], 'Pharmacie de l’Espoir')
        self.assertEqual(res.data['pharmacy']['email'], 'contact@pharmacie-espoir.cm')
        self.assertFalse(res.data['pharmacy']['is_verified'])

        # Newly registered pharmacy appears in /api/pharmacies/mine/ for its owner
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        mine = self.client.get('/api/pharmacies/mine/')
        self.assertEqual(mine.status_code, 200)
        self.assertEqual(len(mine.data), 1)
        self.assertEqual(mine.data[0]['onpc_license_number'], 'ONPC-CE-2026-9999')
        self.assertEqual(User.objects.filter(role='PHARMACIST').count(), 1)
        self.assertEqual(Pharmacy.objects.count(), 1)
