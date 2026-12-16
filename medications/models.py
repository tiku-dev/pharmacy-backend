"""
Master Cameroonian Medication Catalog.

Stores brand names (e.g. 'Doliprane 1000mg', 'Coartem 80/480'),
their INN active ingredients (e.g. 'Paracetamol', 'Artemether/Lumefantrine'),
and XAF reference prices so patients know fair market pricing before visiting.
"""

import uuid
from django.db import models


class Medication(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    brand_name = models.CharField(max_length=150, db_index=True)
    generic_name_inn = models.CharField(max_length=180, db_index=True)
    dosage_form = models.CharField(max_length=60, default='Tablet')
    strength = models.CharField(max_length=60, blank=True)
    category = models.CharField(max_length=80, blank=True)
    reference_price_xaf = models.PositiveIntegerField(
        help_text='Estimated reference price in CFA Francs (XAF)',
    )
    requires_prescription = models.BooleanField(default=False)

    class Meta:
        ordering = ['brand_name']

    def __str__(self):
        return f'{self.brand_name} ({self.generic_name_inn}) — {self.reference_price_xaf} XAF'
