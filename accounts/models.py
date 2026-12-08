"""Customer profile model extending Django's built-in User."""

from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Stores contact and default shipping details for each user."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile'
    )
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Profile: {self.user.username}'


class SellerProfile(models.Model):
    """Stores business/store details and approval status for seller accounts."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='seller_profile'
    )
    store_name = models.CharField(max_length=150, unique=True)
    phone = models.CharField(max_length=20, blank=True)
    business_address = models.TextField(blank=True)
    gst_or_tax_id = models.CharField(max_length=60, blank=True)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Seller: {self.store_name} ({self.user.username})'


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    """Automatically create a UserProfile whenever a User is registered."""
    if created:
        UserProfile.objects.get_or_create(user=instance)
    else:
        UserProfile.objects.get_or_create(user=instance)
