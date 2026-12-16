"""
Management command to seed realistic Yaoundé pharmacies (ONPC-verified + Garde),
demo accounts, and a curated Cameroonian medication catalog.

Run with:
    python manage.py seed_cameroon_data
"""

from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from medications.models import Medication
from pharmacies.models import Pharmacy


YAOUNDE_PHARMACIES = [
    {
        'name': 'Pharmacie de Bastos',
        'neighborhood': 'Bastos',
        'address_landmark': 'Carrefour Bastos, face station Total',
        'latitude': 3.8902,
        'longitude': 11.5145,
        'onpc_license_number': 'ONPC-CE-2018-0101',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': True,
        'opening_hours': '24h/24 (De Garde)',
        'phone_number': '+237677100001',
        'whatsapp_number': '+237677100001',
    },
    {
        'name': 'Pharmacie du Melen',
        'neighborhood': 'Melen',
        'address_landmark': 'Carrefour Melen, à côté du CHU Yaoundé',
        'latitude': 3.8615,
        'longitude': 11.4968,
        'onpc_license_number': 'ONPC-CE-2019-0142',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': True,
        'opening_hours': '24h/24 (De Garde)',
        'phone_number': '+237677100002',
        'whatsapp_number': '+237677100002',
    },
    {
        'name': 'Pharmacie Biyem-Assi Acacia',
        'neighborhood': 'Biyem-Assi',
        'address_landmark': 'Rond-point Acacia, immeuble Express Union',
        'latitude': 3.8396,
        'longitude': 11.4842,
        'onpc_license_number': 'ONPC-CE-2020-0215',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': True,
        'opening_hours': '24h/24 (De Garde)',
        'phone_number': '+237677100003',
        'whatsapp_number': '+237677100003',
    },
    {
        'name': 'Pharmacie de Mendong',
        'neighborhood': 'Mendong',
        'address_landmark': 'Entrée Simbock, face boulangerie Select',
        'latitude': 3.8295,
        'longitude': 11.4690,
        'onpc_license_number': 'ONPC-CE-2021-0309',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': False,
        'opening_hours': '07:30 - 21:00',
        'phone_number': '+237677100004',
        'whatsapp_number': '+237677100004',
    },
    {
        'name': 'Pharmacie Ngoa-Ekelle Campus',
        'neighborhood': 'Ngoa-Ekelle',
        'address_landmark': 'Descente Université de Yaoundé I, face Château',
        'latitude': 3.8568,
        'longitude': 11.5038,
        'onpc_license_number': 'ONPC-CE-2017-0088',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': False,
        'opening_hours': '07:30 - 20:30',
        'phone_number': '+237677100005',
        'whatsapp_number': '+237677100005',
    },
    {
        'name': 'Pharmacie du Soleil (Poste Centrale)',
        'neighborhood': 'Centre-Ville',
        'address_landmark': 'Avenue Kennedy, près de la Poste Centrale',
        'latitude': 3.8648,
        'longitude': 11.5194,
        'onpc_license_number': 'ONPC-CE-2015-0024',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': True,
        'opening_hours': '24h/24 (De Garde)',
        'phone_number': '+237677100006',
        'whatsapp_number': '+237677100006',
    },
    {
        'name': 'Pharmacie d’Essos',
        'neighborhood': 'Essos',
        'address_landmark': 'Avenue Germaine Ahidjo, carrefour Hôtel du Plateau',
        'latitude': 3.8685,
        'longitude': 11.5398,
        'onpc_license_number': 'ONPC-CE-2019-0177',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': False,
        'opening_hours': '08:00 - 20:30',
        'phone_number': '+237677100007',
        'whatsapp_number': '+237677100007',
    },
    {
        'name': 'Pharmacie d’Odza',
        'neighborhood': 'Odza',
        'address_landmark': 'Borne 10, route de l’aéroport Nsimalen',
        'latitude': 3.8054,
        'longitude': 11.5292,
        'onpc_license_number': 'ONPC-CE-2022-0411',
        'is_verified': True,
        'is_open': False,
        'is_on_garde': False,
        'opening_hours': '08:00 - 19:30',
        'phone_number': '+237677100008',
        'whatsapp_number': '+237677100008',
    },
    {
        'name': 'Pharmacie de Nlongkak',
        'neighborhood': 'Nlongkak',
        'address_landmark': 'Rond-point Nlongkak, face BICEC',
        'latitude': 3.8809,
        'longitude': 11.5228,
        'onpc_license_number': 'ONPC-CE-2018-0129',
        'is_verified': True,
        'is_open': True,
        'is_on_garde': False,
        'opening_hours': '07:30 - 20:30',
        'phone_number': '+237677100009',
        'whatsapp_number': '+237677100009',
    },
    {
        'name': 'Pharmacie de Tsinga',
        'neighborhood': 'Tsinga',
        'address_landmark': 'Carrefour Tsinga, près du Palais des Congrès',
        'latitude': 3.8834,
        'longitude': 11.5015,
        'onpc_license_number': 'ONPC-CE-2020-0263',
        'is_verified': True,
        'is_open': False,
        'is_on_garde': False,
        'opening_hours': '08:00 - 20:00',
        'phone_number': '+237677100010',
        'whatsapp_number': '+237677100010',
    },
]


CAMEROON_MEDICATIONS = [
    # Antimalarials / Antipaludéens
    ('Coartem 80/480', 'Artemether / Lumefantrine', 'Tablet', '80mg/480mg (6 tabs)', 'Antimalarial / Antipaludéen', 3500, True),
    ('Coartem Dispersible', 'Artemether / Lumefantrine', 'Tablet', '20mg/120mg (Pediatric)', 'Antimalarial / Antipaludéen', 2200, True),
    ('Lonart DS', 'Artemether / Lumefantrine', 'Tablet', '80mg/480mg', 'Antimalarial / Antipaludéen', 3200, True),
    ('Artefan 80/480', 'Artemether / Lumefantrine', 'Tablet', '80mg/480mg', 'Antimalarial / Antipaludéen', 2800, True),
    ('Artesunate Injectable', 'Artesunate', 'Injection', '60mg vial', 'Antimalarial / Antipaludéen', 4500, True),
    ('Maloxine', 'Sulfadoxine / Pyrimethamine', 'Tablet', '500mg/25mg', 'Antimalarial / Antipaludéen', 1200, False),
    # Analgesics & Antipyretics / Antalgiques
    ('Doliprane 1000mg', 'Paracetamol / Paracétamol', 'Tablet', '1000mg (Box of 8)', 'Analgesic / Antalgique', 1200, False),
    ('Doliprane 500mg', 'Paracetamol / Paracétamol', 'Tablet', '500mg (Box of 16)', 'Analgesic / Antalgique', 1000, False),
    ('Doliprane Sirop Pédiatrique', 'Paracetamol / Paracétamol', 'Syrup', '2.4% 100ml', 'Analgesic / Antalgique', 1800, False),
    ('Efferalgan 1000mg', 'Paracetamol / Paracétamol', 'Effervescent Tablet', '1000mg', 'Analgesic / Antalgique', 1500, False),
    ('Paracétamol Générique 500mg', 'Paracetamol / Paracétamol', 'Tablet', '500mg (Blister 10)', 'Analgesic / Antalgique', 300, False),
    ('Ibuprofène 400mg', 'Ibuprofen / Ibuprofène', 'Tablet', '400mg', 'Anti-inflammatory / Anti-inflammatoire', 1100, False),
    ('Spasfon Lyoc', 'Phloroglucinol', 'Tablet', '80mg', 'Antispasmodic / Antispasmodique', 2600, False),
    # Antibiotics / Antibiotiques
    ('Amoxicilline 500mg', 'Amoxicillin / Amoxicilline', 'Capsule', '500mg (Box of 12)', 'Antibiotic / Antibiotique', 1500, True),
    ('Augmentin 1g', 'Amoxicillin / Clavulanic Acid', 'Tablet', '1g (Box of 12)', 'Antibiotic / Antibiotique', 6500, True),
    ('Augmentin Nourrisson', 'Amoxicillin / Clavulanic Acid', 'Syrup', '100mg/12.5mg ml', 'Antibiotic / Antibiotique', 4800, True),
    ('Azithromycine 500mg', 'Azithromycin / Azithromycine', 'Tablet', '500mg (Box of 3)', 'Antibiotic / Antibiotique', 3500, True),
    ('Ciprofloxacine 500mg', 'Ciprofloxacin / Ciprofloxacine', 'Tablet', '500mg (Box of 10)', 'Antibiotic / Antibiotique', 2500, True),
    ('Flagyl 500mg', 'Metronidazole / Métronidazole', 'Tablet', '500mg', 'Antibiotic / Antibiotique', 1400, True),
    ('Ceftriaxone 1g', 'Ceftriaxone', 'Injection', '1g IV/IM', 'Antibiotic / Antibiotique', 2800, True),
    # Respiratory & Allergy
    ('Ventoline Spray', 'Salbutamol', 'Inhaler', '100mcg/dose', 'Asthma / Asthme', 3800, True),
    ('Cétirizine 10mg', 'Cetirizine / Cétirizine', 'Tablet', '10mg', 'Antihistamine / Allergie', 1600, False),
    ('Rhinathiol Sirop Adulte', 'Carbocisteine / Carbocistéine', 'Syrup', '5% 125ml', 'Cough / Toux', 3200, False),
    # Chronic Care (Hypertension & Diabetes)
    ('Amlodipine 5mg', 'Amlodipine', 'Tablet', '5mg (Box of 30)', 'Hypertension', 3000, True),
    ('Amlodipine 10mg', 'Amlodipine', 'Tablet', '10mg (Box of 30)', 'Hypertension', 4200, True),
    ('Losartan 50mg', 'Losartan', 'Tablet', '50mg (Box of 30)', 'Hypertension', 4800, True),
    ('Glucophage 850mg', 'Metformin / Metformine', 'Tablet', '850mg (Box of 30)', 'Diabetes / Diabète', 2900, True),
    ('Insuline Lantus SoloStar', 'Insulin Glargine', 'Injection', '100 UI/ml Pen', 'Diabetes / Diabète', 12500, True),
    # Digestive & Rehydration
    ('SRO (Sels de Réhydratation Orale)', 'Oral Rehydration Salts (ORS)', 'Sachet', '20.5g', 'Rehydration / Pédiatrie', 250, False),
    ('Smecta', 'Diosmectite', 'Sachet', '3g (Box of 18)', 'Digestive / Diarrhée', 3400, False),
    ('Oméprazole 20mg', 'Omeprazole / Oméprazole', 'Capsule', '20mg (Box of 14)', 'Gastric / Estomac', 2100, False),
    ('Gaviscon Suspension', 'Sodium Alginate / Bicarbonate', 'Syrup', '250ml', 'Gastric / Reflux', 4200, False),
    # Vitamins & First Aid
    ('Bétadine Dermique 10%', 'Povidone-Iodine', 'Solution', '125ml', 'Antiseptic / Premiers Soins', 2800, False),
    ('Fer + Acide Folique', 'Ferrous Sulfate / Folic Acid', 'Tablet', '200mg/0.4mg', 'Supplement / Grossesse', 1200, False),
    ('Vitamine C 500mg', 'Ascorbic Acid / Acide Ascorbique', 'Tablet', '500mg', 'Vitamin / Vitamine', 1000, False),
    ('Zinc 20mg Dispersible', 'Zinc Sulfate', 'Tablet', '20mg (Blister 10)', 'Pediatric / Pédiatrie', 800, False),
]


class Command(BaseCommand):
    help = 'Seeds verified Yaoundé pharmacies, demo accounts, and Cameroonian medications.'

    def handle(self, *args, **options):
        # 1. Create demo users (idempotent)
        patient, _ = User.objects.get_or_create(
            phone_number='+237690000001',
            defaults={
                'full_name': 'Amina Njoya (Patient)',
                'role': User.Role.PATIENT,
                'language_pref': User.Language.FR,
            },
        )
        patient.set_password('password123')
        patient.save()

        pharmacist, _ = User.objects.get_or_create(
            phone_number='+237677100001',
            defaults={
                'full_name': 'Dr. Jean-Paul Mbarga (Pharmacien)',
                'role': User.Role.PHARMACIST,
                'language_pref': User.Language.FR,
            },
        )
        pharmacist.set_password('password123')
        pharmacist.save()

        admin_user, created = User.objects.get_or_create(
            phone_number='+237699999999',
            defaults={
                'full_name': 'Admin ONPC',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()

        # 2. Seed Yaoundé pharmacies
        garde_expiry = timezone.now() + timedelta(days=5)
        for idx, data in enumerate(YAOUNDE_PHARMACIES):
            defaults = {
                **data,
                'city': 'Yaoundé',
                'owner': pharmacist if idx < 3 else None,
                'garde_valid_until': garde_expiry if data['is_on_garde'] else None,
            }
            Pharmacy.objects.update_or_create(
                onpc_license_number=data['onpc_license_number'],
                defaults=defaults,
            )

        # 3. Seed Cameroonian medications
        for brand, inn, form, strength, category, price, rx in CAMEROON_MEDICATIONS:
            Medication.objects.update_or_create(
                brand_name=brand,
                dosage_form=form,
                defaults={
                    'generic_name_inn': inn,
                    'strength': strength,
                    'category': category,
                    'reference_price_xaf': price,
                    'requires_prescription': rx,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {Pharmacy.objects.count()} Yaoundé pharmacies and '
                f'{Medication.objects.count()} medications.'
            )
        )
