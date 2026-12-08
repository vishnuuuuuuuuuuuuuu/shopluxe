"""Shopping cart models supporting guest sessions and authenticated users."""

from decimal import Decimal
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from products.models import Product


class Cart(models.Model):
    """Represents a customer's shopping cart (by user or guest session)."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='cart',
        null=True,
        blank=True,
    )
    session_key = models.CharField(
        max_length=40, null=True, blank=True, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        if self.user:
            return f'Cart ({self.user.username})'
        return f'Guest Cart ({self.session_key})'

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.select_related('product'))

    @property
    def subtotal(self):
        total = Decimal('0.00')
        for item in self.items.select_related('product'):
            total += item.line_total
        return total


class CartItem(models.Model):
    """Individual line item inside a Cart."""

    cart = models.ForeignKey(
        Cart, on_delete=models.CASCADE, related_name='items'
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='cart_items'
    )
    quantity = models.PositiveIntegerField(
        default=1, validators=[MinValueValidator(1)]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['cart', 'product'],
                name='unique_product_per_cart',
            )
        ]

    @property
    def line_total(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'
