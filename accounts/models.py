"""
Custom User model for patients, pharmacists, and admins.

Users sign in with their Cameroon phone number (e.g. +237677000001)
instead of an email or username.
"""

import uuid
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    """Helper manager for creating regular users and admin superusers."""

    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError('A phone number is required.')
        user = self.model(phone_number=phone_number.strip(), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault('role', User.Role.ADMIN)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(phone_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        PATIENT = 'PATIENT', 'Patient'
        PHARMACIST = 'PHARMACIST', 'Pharmacist'
        ADMIN = 'ADMIN', 'Admin'

    class Language(models.TextChoices):
        FR = 'FR', 'Français'
        EN = 'EN', 'English'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=25, unique=True, db_index=True)
    full_name = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=15, choices=Role.choices, default=Role.PATIENT)
    language_pref = models.CharField(max_length=2, choices=Language.choices, default=Language.FR)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = []

    def __str__(self):
        return f'{self.full_name or self.phone_number} ({self.role})'
