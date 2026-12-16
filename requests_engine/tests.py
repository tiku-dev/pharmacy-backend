"""
Automated tests covering the core backend workflows:
1. Haversine geospatial distance calculation
2. Smart FR/EN medication search (brand name & INN)
3. Prescription broadcast pinging nearby open/garde pharmacies + WhatsApp log
4. WhatsApp webhook verification handshake & pharmacist reply parsing (OUI 4500 / NON)
5. Simulated Click-and-Hold reservation with any fake XAF amount
"""

from django.test import TestCase
from rest_framework.test import APIClient

from medications.models import Medication
from pharmacies.geo import haversine_km
from pharmacies.models import Pharmacy
from requests_engine.models import Reservation, StockRequest, StockResponse
from whatsapp.models import WhatsAppMessageLog


class PharmacyPlatformAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.pharmacy_bastos = Pharmacy.objects.create(
            name='Pharmacie de Bastos',
            neighborhood='Bastos',
            address_landmark='Carrefour Bastos',
            city='Yaoundé',
            latitude=3.8902,
            longitude=11.5145,
            onpc_license_number='ONPC-TEST-001',
            is_verified=True,
            is_open=True,
            is_on_garde=True,
            phone_number='+237677100001',
            whatsapp_number='+237677100001',
        )
        self.pharmacy_closed = Pharmacy.objects.create(
            name='Pharmacie Fermée',
            neighborhood='Odza',
            address_landmark='Borne 10',
            city='Yaoundé',
            latitude=3.8054,
            longitude=11.5292,
            onpc_license_number='ONPC-TEST-002',
            is_verified=True,
            is_open=False,
            is_on_garde=False,
            phone_number='+237677100002',
            whatsapp_number='+237677100002',
        )

        self.med_coartem = Medication.objects.create(
            brand_name='Coartem 80/480',
            generic_name_inn='Artemether / Lumefantrine',
            dosage_form='Tablet',
            reference_price_xaf=3500,
        )

    def test_haversine_distance_yaounde(self):
        # Distance between Bastos and Odza in Yaoundé is roughly 9-10 km
        dist = haversine_km(3.8902, 11.5145, 3.8054, 11.5292)
        self.assertGreater(dist, 8.0)
        self.assertLess(dist, 11.0)

    def test_smart_medicine_search_by_brand_and_inn(self):
        res_brand = self.client.get('/api/medications/search/?q=coartem')
        self.assertEqual(res_brand.status_code, 200)
        self.assertEqual(len(res_brand.data['medications']), 1)

        res_inn = self.client.get('/api/medications/search/?q=artemether')
        self.assertEqual(res_inn.status_code, 200)
        self.assertEqual(len(res_inn.data['medications']), 1)

    def test_broadcast_whatsapp_reply_and_fake_amount_reservation(self):
        # 1. Patient broadcasts a prescription near Bastos
        create_res = self.client.post(
            '/api/requests/',
            {
                'patient_name': 'Paul',
                'patient_phone': '+237690112233',
                'requested_meds': [{'name': 'Coartem 80/480', 'quantity': 1}],
                'patient_lat': 3.8890,
                'patient_lng': 11.5140,
                'radius_km': 5.0,
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, 201)
        request_id = create_res.data['id']
        stock_req = StockRequest.objects.get(id=request_id)

        # Only open/on-garde verified pharmacy should be pinged
        self.assertEqual(stock_req.pinged_pharmacies.count(), 1)
        self.assertEqual(stock_req.pinged_pharmacies.first().id, self.pharmacy_bastos.id)

        # Outbound WhatsApp ping should be logged (Sandbox mode)
        self.assertTrue(
            WhatsAppMessageLog.objects.filter(
                direction=WhatsAppMessageLog.Direction.OUTBOUND,
                stock_request=stock_req,
            ).exists()
        )

        # 2. Pharmacist replies via WhatsApp Webhook ("OUI 3600")
        meta_webhook_payload = {
            'entry': [
                {
                    'changes': [
                        {
                            'value': {
                                'messages': [
                                    {
                                        'from': '237677100001',
                                        'id': 'wamid.test123',
                                        'type': 'text',
                                        'text': {'body': 'OUI 3600'},
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
        wa_res = self.client.post('/api/whatsapp/webhook/', meta_webhook_payload, format='json')
        self.assertEqual(wa_res.status_code, 200)
        self.assertEqual(wa_res.data['processed'], 1)

        stock_resp = StockResponse.objects.get(request=stock_req, pharmacy=self.pharmacy_bastos)
        self.assertTrue(stock_resp.is_available)
        self.assertEqual(stock_resp.quoted_price_xaf, 3600)
        self.assertEqual(stock_resp.channel, StockResponse.Channel.WHATSAPP)

        # 3. Patient reserves using any fake XAF amount (e.g. 500 XAF)
        hold_res = self.client.post(
            '/api/reservations/',
            {
                'response_id': str(stock_resp.id),
                'patient_name': 'Paul',
                'patient_phone': '+237690112233',
                'payment_method': 'MTN_MOMO',
                'entered_amount_xaf': 500,
            },
            format='json',
        )
        self.assertEqual(hold_res.status_code, 201)
        self.assertEqual(hold_res.data['entered_amount_xaf'], 500)
        self.assertTrue(hold_res.data['pickup_code'].startswith('PHM-'))
        self.assertEqual(Reservation.objects.count(), 1)

        stock_req.refresh_from_db()
        self.assertEqual(stock_req.status, StockRequest.Status.RESERVED)

    def test_whatsapp_webhook_verification_handshake(self):
        res = self.client.get(
            '/api/whatsapp/webhook/?hub.mode=subscribe&hub.verify_token=pharmacy_cm_verify_token&hub.challenge=12345'
        )
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.content.decode(), '12345')
