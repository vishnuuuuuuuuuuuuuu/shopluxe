"""Wishlist models connected to authenticated users."""

from django.contrib.auth.models import User
from django.db import models
from products.models import Product


class Wishlist(models.Model):
    """One wishlist per registered user, linked to Products via WishlistItem."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='wishlist'
    )
    products = models.ManyToManyField(
        Product, through='WishlistItem', related_name='wishlisted_by'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'Wishlist ({self.user.username})'


class WishlistItem(models.Model):
    """Through model storing saved products and timestamps."""

    wishlist = models.ForeignKey(
        Wishlist, on_delete=models.CASCADE, related_name='items'
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='wishlist_items'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['wishlist', 'product'],
                name='unique_product_per_wishlist',
            )
        ]

    def __str__(self):
        return f'{self.wishlist.user.username} -> {self.product.name}'
