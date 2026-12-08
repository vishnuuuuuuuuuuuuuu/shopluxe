"""Core store configuration and contact inquiry models."""

from decimal import Decimal
from django.db import models
from django.db.utils import OperationalError, ProgrammingError


class StoreSettings(models.Model):
    """Stores site-wide storefront configuration editable from Custom Admin."""

    store_name = models.CharField(max_length=120, default='SHOPLUXE')
    tagline = models.CharField(max_length=200, default='EVERYTHING YOU NEED.')
    store_email = models.EmailField(default='support@shopluxe.com')
    contact_number = models.CharField(max_length=30, default='+1 234 567 8900')
    store_address = models.TextField(
        default='123 Commerce St, New York, NY 10001, USA'
    )
    shipping_charge = models.DecimalField(
        max_digits=8, decimal_places=2, default=Decimal('5.99')
    )
    free_shipping_threshold = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal('50.00')
    )
    store_logo = models.ImageField(upload_to='store/', blank=True, null=True)
    promo_bar_text = models.CharField(
        max_length=255,
        default='FOR MODERN WEBSITE DESIGN, CONTACT US!',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Store Settings'
        verbose_name_plural = 'Store Settings'

    def __str__(self):
        return self.store_name

    @classmethod
    def get_settings(cls):
        """Return the active store settings row, creating defaults if empty."""
        try:
            obj = cls.objects.first()
            if obj is None:
                obj = cls.objects.create()
            return obj
        except (OperationalError, ProgrammingError):
            # Safe fallback before initial migrations are applied
            return cls(
                store_name='SHOPLUXE',
                tagline='EVERYTHING YOU NEED.',
                store_email='support@shopluxe.com',
                contact_number='+1 234 567 8900',
                store_address='123 Commerce St, New York, NY 10001, USA',
                shipping_charge=Decimal('5.99'),
                free_shipping_threshold=Decimal('50.00'),
                promo_bar_text='FOR MODERN WEBSITE DESIGN, CONTACT US!',
            )


class ContactMessage(models.Model):
    """Customer inquiries submitted via the Contact Us page."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.subject}'
